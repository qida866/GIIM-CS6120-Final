"""实验 API 契约回归。"""

from typing import Any


async def test_actual_route_schema_and_examples(async_client: Any) -> None:
    response = await async_client.get("/api/v1/event-lab/examples")
    assert response.status_code == 200 and len(response.json()["examples"]) == 6
    from src.main import app
    from src.event_lab.api import get_lab

    app.dependency_overrides[get_lab] = lambda: object()
    try:
        response = await async_client.post(
            "/api/v1/event-lab/classify",
            json={"article_a": {"text": ""}, "article_b": {"text": "B"}},
        )
    finally:
        app.dependency_overrides.pop(get_lab, None)
    # 注入依赖以避免在隔离测试中初始化模型。
    assert response.status_code in (422,)


async def test_encode_route_and_busy_limit(async_client: Any) -> None:
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from src.main import app
    from src.event_lab.api import get_lab
    from src.event_lab.schemas import Encoding

    enc = Encoding(
        model="BAAI/bge-m3",
        revision="r",
        fingerprint="f",
        dimension=1024,
        semantic_similarity=0.5,
        input_tokens=[1, 2],
        chunks=[1, 1],
        latency_ms=1,
    )
    lab = SimpleNamespace(
        gate=asyncio.Lock(), encoder=SimpleNamespace(pair=AsyncMock(return_value=(enc, None, None)))
    )
    app.dependency_overrides[get_lab] = lambda: lab
    body = {"article_a": {"text": "English"}, "article_b": {"text": "中文"}}
    try:
        response = await async_client.post("/api/v1/event-lab/encode", json=body)
        assert response.status_code == 200 and response.json()["dimension"] == 1024
        async with lab.gate:
            response = await async_client.post("/api/v1/event-lab/encode", json=body)
        assert response.status_code == 429 and response.json()["detail"]["code"] == "event_lab_busy"
    finally:
        app.dependency_overrides.pop(get_lab, None)
