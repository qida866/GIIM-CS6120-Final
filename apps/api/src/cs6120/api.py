"""只读课程状态接口和受控固定提示推理；不返回凭据或内部地址。"""

import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Literal
from fastapi.responses import Response
from src.cs6120.exports import measured_export
from src.cs6120.runtime import runtime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from src.cs6120.evaluation import evaluation
from src.cs6120.review_store import ReviewStore
from src.event_lab.api import get_lab
from src.event_lab.service import LabService
from src.event_lab.resources import before_generation
from src.llm.ollama import LocalModelError
from src.llm.schema import LLMMessage, LLMRequest

router = APIRouter(prefix="/cs6120", tags=["cs6120"])


@router.get("/corpus")
async def corpus_status() -> dict:
    root = os.getenv("CS6120_REPORT_DIR")
    if not root or not (Path(root) / "corpus_statistics.json").exists():
        return {
            "status": "NOT_VERIFIED",
            "target_reached": False,
            "detail": "Run the corpus verification command; no counts are assumed.",
        }
    data = json.loads((Path(root) / "corpus_statistics.json").read_text())
    review_path = os.getenv("CS6120_REVIEW_DB")
    data["annotation_counts"] = None
    if review_path and Path(review_path).exists():
        data["annotation_counts"] = await asyncio.to_thread(
            lambda: ReviewStore(Path(review_path)).listing("all", 0, 0)["counts"]
        )
    data["freshness"] = (
        "Snapshot at verified_at; refresh with scripts.cs6120_verify after indexing changes."
    )
    return data


@router.get("/evaluation")
async def evaluation_status() -> dict:
    path = os.getenv("CS6120_EVALUATION_DIR")
    if not path:
        return {"status": "NOT_CONFIGURED", "detail": "No reviewed evaluation output selected."}
    try:
        return await asyncio.to_thread(evaluation, Path(path))
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "Evaluation report unavailable or invalid") from None


@router.get("/status")
async def status(request: Request, lab: LabService = Depends(get_lab)) -> dict:
    result = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "frontend": "SERVED_BY_THIS_API",
        "fastapi": "ONLINE",
        "external_access": "REQUIRES_SEPARATE_DEVICE_VERIFICATION",
        "maintenance": os.getenv("CS6120_MAINTENANCE") == "1",
        "last_inference": getattr(request.app.state, "cs6120_last_inference", None),
        "gpu": await runtime(lab.provider),
    }
    try:
        async with asyncio.timeout(3):
            async with request.app.state.db_engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        result["postgresql"] = "ONLINE"
    except Exception:
        result["postgresql"] = "UNAVAILABLE"
    try:
        async with asyncio.timeout(3):
            result["qdrant"] = "ONLINE" if await lab.retriever.store.health() else "UNAVAILABLE"
    except Exception:
        result["qdrant"] = "UNAVAILABLE"
    result["bge_m3"] = {
        "state": "LOADED" if lab.encoder.client._model is not None else "NOT_LOADED",
        "identity": lab.encoder.identity,
    }
    try:
        model = await lab.provider.metadata()
        result["ollama"] = {
            "state": "REACHABLE",
            "active_model": model,
            "models": await lab.provider.models(),
            "configuration": {
                "context": lab.provider.context,
                "max_output_tokens": lab.provider.max_tokens,
                "temperature": lab.provider.temperature,
                "timeout_seconds": lab.provider.timeout,
            },
            "note": "Model catalog availability does not prove generation; use Test Model Inference.",
        }
    except (LocalModelError, TimeoutError):
        result["ollama"] = {"state": "UNAVAILABLE"}
    return result


@router.post("/model-test")
async def model_test(request: Request, lab: LabService = Depends(get_lab)) -> dict:
    if lab.gate.locked():
        raise HTTPException(429, "Inference busy; retry after current request")
    started = time.perf_counter()
    async with lab.gate:
        try:
            await before_generation(lab.encoder)
            response = await lab.provider.chat(
                LLMRequest(
                    messages=[
                        LLMMessage(
                            role="user",
                            content='Return a JSON object with status "ready" and greeting "Hello / 你好".',
                        )
                    ],
                    model=lab.provider.model,
                    max_tokens=64,
                    temperature=0,
                    response_schema={
                        "type": "object",
                        "properties": {
                            "status": {"type": "string", "enum": ["ready"]},
                            "greeting": {"type": "string"},
                        },
                        "required": ["status", "greeting"],
                        "additionalProperties": False,
                    },
                )
            )
            content = json.loads(response.content)
            if (
                set(content) != {"status", "greeting"}
                or content["status"] != "ready"
                or not isinstance(content["greeting"], str)
            ):
                raise ValueError("Invalid model probe response")
            result = {
                "status": "SUCCESS",
                "provider": "ollama",
                "model": response.model,
                "model_digest": response.model_digest,
                "response": content,
                "latency_ms": (time.perf_counter() - started) * 1000,
                "usage": response.usage.model_dump(),
                "at": datetime.now(timezone.utc).isoformat(),
                "gpu": await runtime(lab.provider),
            }
            request.app.state.cs6120_last_inference = result
            return result
        except (LocalModelError, TimeoutError, ValueError):
            raise HTTPException(
                503, "Real local inference failed; catalog health alone is insufficient"
            ) from None


@router.get("/examples")
async def examples() -> dict:
    path = os.getenv("CS6120_EXAMPLES_PATH")
    if not path or not Path(path).exists():
        return {"examples": [], "provenance": "No licensed examples configured"}
    return json.loads(Path(path).read_text())


@router.get("/evaluation/export")
async def evaluation_export(format: Literal["json", "csv"] = "json") -> Response:
    data = await evaluation_status()
    if "modes" not in data:
        raise HTTPException(503, "No recorded evaluation available")
    return measured_export(data, format)
