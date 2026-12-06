"""本地实验 API；单工作进程有界并发，输入不进入日志。"""

import asyncio
import logging
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from src.llm.ollama import LocalModelError, OllamaClient
from .encoding import Encoder, LabError
from .retrieval import Retriever
from .schemas import Comparison, Encoding, Pair, Result, Retrieval
from .service import LabService
from .resources import release_enabled
from src.embedding import EmbeddingClient

router = APIRouter(prefix="/event-lab", tags=["event-lab"])
log = logging.getLogger(__name__)


def get_lab(request: Request) -> LabService:
    if not hasattr(request.app.state, "event_lab"):
        encoder = Encoder(
            EmbeddingClient() if release_enabled() else request.app.state.embedding_client
        )
        request.app.state.event_lab = LabService(
            encoder, Retriever(encoder, request.app.state.vector_store), OllamaClient()
        )
    return request.app.state.event_lab


@router.get("/health")
async def health(lab: LabService = Depends(get_lab)) -> dict:
    try:
        model = await lab.provider.metadata()
        return {
            "status": "ready",
            "provider": "ollama",
            "model": model,
            "external_paid_api_required": False,
        }
    except (LocalModelError, TimeoutError) as exc:
        raise HTTPException(
            503,
            detail={
                "code": str(exc) or "local_model_timeout",
                "action": "Start local Ollama and pull the configured model",
            },
        ) from exc


@router.get("/models")
async def models(lab: LabService = Depends(get_lab)) -> dict:
    try:
        return {"provider": "ollama", "models": await lab.provider.models()}
    except LocalModelError as exc:
        raise HTTPException(503, detail={"code": exc.code}) from exc


@router.get("/examples")
async def examples() -> dict:
    import json

    rows = [
        json.loads(entry)
        for entry in Path("evaluation/event_lab/pairs.jsonl").read_text().splitlines()
        if entry
    ]
    return {
        "provenance": "Authored synthetic smoke fixtures, not a research dataset",
        "examples": [
            {
                "name": r["pair_id"] + " (authored " + r["label"] + ")",
                "article_a": r["article_a"],
                "article_b": r["article_b"],
                "as_of": r["as_of"],
            }
            for r in rows
            if r["split"] == "test"
        ],
    }


async def execute(
    lab: LabService, pair: Pair, operation: str
) -> Encoding | Retrieval | Result | Comparison:
    if lab.gate.locked():
        raise HTTPException(
            429, detail={"code": "event_lab_busy", "action": "Retry after the current analysis"}
        )
    request_id = str(uuid4())
    start = time.perf_counter()
    async with lab.gate:
        try:
            async with asyncio.timeout(300):
                if operation == "compare":
                    return await lab.compare(pair)
                if operation == "classify":
                    result = await lab.classify(pair)
                    if result.status == "ERROR":
                        raise HTTPException(
                            503 if result.error.startswith(("rag_", "local_", "model_")) else 422,
                            detail=result.model_dump(mode="json"),
                        )
                    return result
                enc, a, b = await lab.encoder.pair(pair.article_a, pair.article_b)
                return enc if operation == "encode" else await lab.retriever.retrieve(pair, a, b)
        except LabError as exc:
            raise HTTPException(422, detail={"code": str(exc), "request_id": request_id}) from exc
        except (LocalModelError, TimeoutError) as exc:
            raise HTTPException(
                503, detail={"code": str(exc) or "event_lab_timeout", "request_id": request_id}
            ) from exc
        finally:
            log.info(
                "event_lab_request id=%s operation=%s duration_ms=%.1f",
                request_id,
                operation,
                (time.perf_counter() - start) * 1000,
            )


@router.post("/encode", response_model=Encoding)
async def encode(pair: Pair, lab: LabService = Depends(get_lab)) -> Encoding:
    return await execute(lab, pair, "encode")


@router.post("/retrieve", response_model=Retrieval)
async def retrieve(pair: Pair, lab: LabService = Depends(get_lab)) -> Retrieval:
    return await execute(lab, pair, "retrieve")


@router.post("/classify", response_model=Result)
async def classify(pair: Pair, lab: LabService = Depends(get_lab)) -> Result:
    return await execute(lab, pair, "classify")


@router.post("/compare", response_model=Comparison)
async def compare(pair: Pair, lab: LabService = Depends(get_lab)) -> Comparison:
    return await execute(lab, pair, "compare")
