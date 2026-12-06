"""课程页面、真实路由、受控推理与失效模型的模拟集成验证。"""

import asyncio
import base64
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from src.event_lab.api import get_lab
from src.llm.ollama import LocalModelError
from src.llm.schema import LLMResponse, LLMUsage
from src.main import app


async def test_pages_and_missing_reports(
    async_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CS6120_REPORT_DIR", raising=False)
    monkeypatch.delenv("CS6120_EVALUATION_DIR", raising=False)
    for path in ["/cs6120", "/corpus", "/evaluation", "/system-status"]:
        assert (await async_client.get(path)).status_code == 200
    assert (await async_client.get("/api/v1/cs6120/corpus")).json()["status"] == "NOT_VERIFIED"
    assert (await async_client.get("/api/v1/cs6120/evaluation")).json()[
        "status"
    ] == "NOT_CONFIGURED"


async def test_authenticated_fixed_model_probe(
    async_client: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    salt = "aa" * 16
    password = "test-not-an-active-secret"
    path = tmp_path / "auth.json"
    path.write_text(
        json.dumps(
            {
                "tester": {
                    "salt": salt,
                    "hash": hashlib.pbkdf2_hmac(
                        "sha256", password.encode(), bytes.fromhex(salt), 200000
                    ).hex(),
                    "role": "viewer",
                }
            }
        )
    )
    monkeypatch.setenv("CS6120_AUTH_FILE", str(path))
    headers = {
        "Authorization": "Basic " + base64.b64encode(("tester:" + password).encode()).decode()
    }
    response = LLMResponse(
        content='{"status":"ready","greeting":"你好"}',
        model="qwen3:4b",
        model_digest="digest",
        finish_reason="stop",
        usage=LLMUsage(prompt_tokens=10, completion_tokens=8, total_tokens=18),
    )
    provider = SimpleNamespace(
        model="qwen3:4b",
        chat=AsyncMock(return_value=response),
        _request=AsyncMock(return_value={"models": []}),
    )
    lab = SimpleNamespace(gate=asyncio.Lock(), provider=provider, encoder=SimpleNamespace())
    app.dependency_overrides[get_lab] = lambda: lab
    try:
        assert (await async_client.post("/api/v1/cs6120/model-test", json={})).status_code == 401
        r = await async_client.post("/api/v1/cs6120/model-test", headers=headers, json={})
        assert r.status_code == 200 and r.json()["usage"]["total_tokens"] == 18
        request = provider.chat.call_args.args[0]
        assert request.max_tokens == 64 and request.model == "qwen3:4b"
        provider.chat.side_effect = LocalModelError("private detail not shown")
        r = await async_client.post("/api/v1/cs6120/model-test", headers=headers, json={})
        assert r.status_code == 503 and "private detail" not in r.text
        async with lab.gate:
            assert (
                await async_client.post("/api/v1/cs6120/model-test", headers=headers, json={})
            ).status_code == 429
    finally:
        app.dependency_overrides.pop(get_lab, None)
        if hasattr(app.state, "cs6120_last_inference"):
            del app.state.cs6120_last_inference


async def test_review_api_persists_and_exports_approved_only(
    async_client: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.cs6120.review_store import ReviewStore
    from tests.test_cs6120_review import candidate

    password = "test-only-review-password"
    salt = "bb" * 16
    auth = tmp_path / "access.json"
    auth.write_text(
        json.dumps(
            {
                "reviewer": {
                    "salt": salt,
                    "hash": hashlib.pbkdf2_hmac(
                        "sha256", password.encode(), bytes.fromhex(salt), 200000
                    ).hex(),
                    "role": "reviewer",
                }
            }
        )
    )
    db = tmp_path / "review.sqlite3"
    ReviewStore(db).import_rows([candidate()])
    monkeypatch.setenv("CS6120_AUTH_FILE", str(auth))
    monkeypatch.setenv("CS6120_REVIEW_DB", str(db))
    headers = {
        "Authorization": "Basic " + base64.b64encode(("reviewer:" + password).encode()).decode()
    }
    assert (await async_client.get("/api/v1/cs6120/review/export", headers=headers)).json()[
        "count"
    ] == 0
    body = {"version": 0, "label": "SAME_EVENT", "state": "approved", "notes": "=NOT_A_FORMULA"}
    r = await async_client.post("/api/v1/cs6120/review/pairs/pair-1", headers=headers, json=body)
    assert r.status_code == 200 and r.json()["version"] == 1
    assert (
        await async_client.post("/api/v1/cs6120/review/pairs/pair-1", headers=headers, json=body)
    ).status_code == 409
    exported = (await async_client.get("/api/v1/cs6120/review/export", headers=headers)).json()
    assert exported["count"] == 1 and exported["pairs"][0]["reviewer"] == "reviewer"
    csv = (await async_client.get("/api/v1/cs6120/review/export?format=csv", headers=headers)).text
    assert "'=NOT_A_FORMULA" in csv
