"""单进程有界推理作业，短轮询避免 HTTPS 代理等待整次推理。"""

import asyncio
import json
import time
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict
from typing import Literal

from src.event_lab.api import execute, get_lab
from src.event_lab.schemas import Pair
from src.event_lab.service import LabService

router = APIRouter(prefix="/cs6120/analyses", tags=["cs6120"])


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Literal["classify", "compare", "encode"]
    pair: Pair


def records(request: Request) -> dict:
    if not hasattr(request.app.state, "cs6120_jobs"):
        request.app.state.cs6120_jobs = {}
    jobs = request.app.state.cs6120_jobs
    for key, value in list(jobs.items()):
        if (
            value["status"] != "RUNNING"
            and time.monotonic() - value.get("completed", value["created"]) > 600
        ):
            del jobs[key]
    return jobs


@router.post("")
async def submit(body: Submission, request: Request, lab: LabService = Depends(get_lab)) -> dict:
    jobs = records(request)
    if lab.gate.locked() or any(j["status"] == "RUNNING" for j in jobs.values()):
        raise HTTPException(429, "Analysis busy; no hidden queue")
    if len(jobs) >= 32:
        raise HTTPException(429, "Result capacity reached; retry after expiry")
    job_id = str(uuid4())
    job = {
        "status": "RUNNING",
        "owner": getattr(request.state, "cs6120_user", "local"),
        "created": time.monotonic(),
    }
    jobs[job_id] = job

    async def worker() -> None:
        try:
            result = await execute(lab, body.pair, body.operation)
            job.update(status="COMPLETED", result=result.model_dump(mode="json"))
        except asyncio.CancelledError:
            job.update(status="FAILED", error="Server shutdown interrupted analysis")
            raise
        except HTTPException as exc:
            job.update(status="FAILED", error=exc.detail, http_status=exc.status_code)
        except Exception:
            job.update(status="FAILED", error="Analysis failed; inspect private server diagnostics")
        finally:
            job["completed"] = time.monotonic()

    job["task"] = asyncio.create_task(worker())
    return {"job_id": job_id, "status": "RUNNING", "expires_after_completion_seconds": 600}


@router.get("/{job_id}")
async def poll(job_id: str, request: Request) -> dict:
    job = records(request).get(job_id)
    if not job or job["owner"] != getattr(request.state, "cs6120_user", "local"):
        raise HTTPException(404, "Unknown or expired analysis; results do not survive restart")
    return {k: v for k, v in job.items() if k in {"status", "result", "error", "http_status"}}


@router.get("/{job_id}/export")
async def export(job_id: str, request: Request) -> Response:
    """下载当前用户的已完成结果，保持相同过期与访问控制。"""
    job = await poll(job_id, request)
    if job["status"] != "COMPLETED":
        raise HTTPException(409, "No completed result available")
    return Response(
        json.dumps(job["result"], ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="giim-event-lab-analysis.json"',
            "Cache-Control": "no-store",
        },
    )
