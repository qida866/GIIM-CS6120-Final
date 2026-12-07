"""只读课程状态接口和受控固定提示推理；不返回凭据或内部地址。"""

import asyncio
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Literal
from fastapi.responses import Response
from src.cs6120.exports import measured_export
from src.cs6120.runtime import runtime
from src.cs6120.progress import annotation_progress, annotation_state_counts, frozen_split_status

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from src.cs6120.evaluation import evaluation
from src.event_lab.api import get_lab
from src.event_lab.service import LabService
from src.event_lab.resources import before_generation
from src.llm.ollama import LocalModelError
from src.llm.schema import LLMMessage, LLMRequest

router = APIRouter(prefix="/cs6120", tags=["cs6120"])


@router.get("/progress")
async def progress() -> dict:
    path = os.getenv("CS6120_REVIEW_DB")
    if not path:
        raise HTTPException(503, "Human annotation ledger not configured")
    try:
        data = await asyncio.to_thread(annotation_progress, Path(path))
        frozen = os.getenv("CS6120_FROZEN_DATASET_DIR")
        data["evaluation_split"] = (
            await asyncio.to_thread(frozen_split_status, Path(frozen))
            if frozen
            else {"status": "NOT_CONFIGURED"}
        )
        return data
    except Exception:
        raise HTTPException(
            503, "Human annotation progress unavailable; no counts assumed"
        ) from None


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
            annotation_state_counts, Path(review_path)
        )
    data = {
        key: data[key]
        for key in (
            "status",
            "verified_at",
            "unique_real_indexed_articles",
            "total_vectors",
            "valid_dense_vectors",
            "coverage",
            "target_reached",
            "indexed_languages",
            "indexed_sources",
            "database",
            "vector_config",
            "manifest_articles",
            "missing_publication_dates",
            "annotation_counts",
        )
        if key in data
    }
    data["freshness"] = (
        "Snapshot at verified_at; refresh with scripts.cs6120_verify after indexing changes."
    )
    return data


@router.get("/evaluation")
async def evaluation_status(historical: bool = False) -> dict:
    formal = os.getenv("CS6120_FORMAL_EVALUATION_DIR")
    path = os.getenv("CS6120_EVALUATION_DIR") if historical or not formal else formal
    if not path or not (Path(path) / "evaluation_config.json").is_file():
        return {
            "status": "NOT_STARTED" if path else "NOT_CONFIGURED",
            "detail": "Formal human-reviewed evaluation has not started.",
            "primary_kind": "formal_pending",
        }
    try:
        data = await asyncio.to_thread(evaluation, Path(path))
        cfg = data["provenance"].get("configuration", {})
        human = cfg.get("annotation_sources") == ["human_reviewed"]
        data["primary_kind"] = (
            "formal" if formal and not historical and human else "historical_smoke"
        )
        if formal and not historical and not human:
            raise ValueError("Formal output must identify human-reviewed labels")
        expected = data["expected_predictions"]
        complete = (
            expected is not None
            and expected > 0
            and data["recorded_predictions"] == expected
            and len(data["paired_cases"]) * 2 == expected
        )
        data["completion_status"] = "COMPLETE" if complete else "PARTIAL_OR_UNKNOWN"
        data["paired_completed"] = len(data["paired_cases"])
        a, b = data["modes"].get("LLM_WITHOUT_RAG"), data["modes"].get("LLM_WITH_RAG")
        data["differences"] = {
            metric: b[metric] - a[metric]
            for metric in ("accuracy", "macro_f1")
            if a and b and a.get(metric) is not None and b.get(metric) is not None
        }
        # Public provenance is an allowlist, never arbitrary local configuration.
        keep = {
            "dataset_sha256",
            "corpus_sha256",
            "prompt_version",
            "prompt_sha256",
            "model",
            "encoder",
            "modes",
            "split",
            "top_k",
            "temperature",
            "context_length",
            "max_output_tokens",
            "keep_alive_seconds",
            "seed",
            "include_undated",
            "annotation_sources",
            "expected_predictions",
            "limitations",
            "code_sha256",
            "protocol_sha256",
            "mode_order",
        }
        data["provenance"] = {
            "created_at": data["provenance"].get("created_at"),
            "configuration": {k: v for k, v in cfg.items() if k in keep},
        }
        return data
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
    # Freeze the actual server implementation and retrieval corpus, without paths.
    root = Path(__file__).resolve().parents[1]
    sources = sorted((root / "event_lab").glob("*.py")) + [
        root / "llm/ollama.py",
        root / "llm/schema.py",
    ]
    result["evaluation_protocol"] = {
        "code_sha256": hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest(),
        "corpus_sha256": getattr(lab.retriever, "fingerprint", None),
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
                "prefill_batch_size": getattr(lab.provider, "batch_size", None),
                "keep_alive_seconds": getattr(lab.provider, "keep_alive", None),
                "seed": 42,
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
async def evaluation_export(
    format: Literal["json", "csv"] = "json", historical: bool = False
) -> Response:
    data = await evaluation_status(historical=historical)
    if "modes" not in data:
        raise HTTPException(503, "No recorded evaluation available")
    return measured_export(data, format)
