"""异步演示任务的并发边界、所有者隔离和失败可见性。"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response
from httpx import AsyncClient, ASGITransport
import pytest
from src.cs6120.jobs import router
from src.event_lab.api import get_lab


async def test_jobs_run_once_preserve_failure_and_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    app = FastAPI()
    app.include_router(router)

    @app.middleware("http")
    async def owner(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.cs6120_user = request.headers.get("x-test-user", "one")
        return await call_next(request)

    gate = asyncio.Event()

    async def execution(*args: object) -> SimpleNamespace:
        await gate.wait()
        return SimpleNamespace(
            model_dump=lambda **kwargs: {"status": "SUCCESS", "prediction": "SAME_EVENT"}
        )

    execute = AsyncMock(side_effect=execution)
    monkeypatch.setattr("src.cs6120.jobs.execute", execute)
    app.dependency_overrides[get_lab] = lambda: SimpleNamespace(gate=asyncio.Lock())
    body = {
        "operation": "compare",
        "pair": {"article_a": {"text": "A"}, "article_b": {"text": "B"}},
    }
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        first = await c.post("/cs6120/analyses", json=body)
        job = first.json()["job_id"]
        assert (await c.post("/cs6120/analyses", json=body)).status_code == 429
        assert (
            await c.get("/cs6120/analyses/" + job, headers={"x-test-user": "two"})
        ).status_code == 404
        assert (await c.get(f"/cs6120/analyses/{job}/export")).status_code == 409
        gate.set()
        await asyncio.sleep(0)
        result = (await c.get("/cs6120/analyses/" + job)).json()
        assert result["status"] == "COMPLETED" and execute.await_count == 1
        exported = await c.get(f"/cs6120/analyses/{job}/export")
        assert exported.status_code == 200 and exported.json() == result["result"]
        assert exported.headers["content-disposition"].startswith("attachment;")
        assert exported.headers["cache-control"] == "no-store"
        assert (
            await c.get(f"/cs6120/analyses/{job}/export", headers={"x-test-user": "two"})
        ).status_code == 404
        execute.side_effect = RuntimeError("private secret diagnostic")
        job = (await c.post("/cs6120/analyses", json=body)).json()["job_id"]
        await asyncio.sleep(0)
        result = (await c.get("/cs6120/analyses/" + job)).json()
        assert result["status"] == "FAILED" and "private secret" not in str(result)
        assert (await c.get(f"/cs6120/analyses/{job}/export")).status_code == 409
