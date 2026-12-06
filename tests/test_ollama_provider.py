"""真实 HTTPX 适配器与模拟本地服务；不调用任何模型。"""

from typing import Any
import json

import httpx
import pytest

from src.llm import LLMClient
from src.llm.ollama import LocalModelError, OllamaClient
from src.llm.schema import LLMMessage, LLMRequest


@pytest.mark.parametrize(
    "url",
    [
        "https://api.example.com",
        "http://169.254.169.254",
        "http://localhost/path",
        "http://user:pass@localhost",
        "http://localhost?key=x",
    ],
)
def test_remote_origins_forbidden(monkeypatch: Any, url: Any) -> None:
    monkeypatch.setenv("OLLAMA_BASE_URL", url)
    with pytest.raises(ValueError):
        OllamaClient()


async def test_local_client_no_remote_key(monkeypatch: Any) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    client = LLMClient()
    assert isinstance(client._local, OllamaClient)
    await client.close()


@pytest.mark.parametrize(
    "fault", [None, "503", "404", "json", "empty", "truncated", "transport", "message"]
)
async def test_provider_protocol(monkeypatch: Any, fault: Any) -> None:
    calls = []

    async def handle(request: Any) -> Any:
        calls.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen3:8b", "digest": "d"}]})
        if request.url.path == "/api/show":
            return httpx.Response(200, json={"capabilities": ["completion", "thinking"]})
        body = json.loads(request.content)
        assert body["think"] is False and body["stream"] is False
        assert body["format"] == {"type": "object"} and body["options"]["temperature"] == 0
        if fault == "transport":
            raise httpx.ConnectError("sensitive internal data")
        if fault in {"503", "404"}:
            return httpx.Response(int(fault), json={"error": "private provider message"})
        if fault == "json":
            return httpx.Response(200, text="not-json")
        if fault == "message":
            return httpx.Response(200, json={"done": True, "message": []})
        return httpx.Response(
            200,
            json={
                "done": True,
                "done_reason": "length" if fault == "truncated" else "stop",
                "message": {
                    "content": "" if fault == "empty" else '{"ok":true}',
                    "thinking": "NEVER EXPOSE",
                },
                "prompt_eval_count": 10,
                "eval_count": 4,
            },
        )

    client = OllamaClient(httpx.MockTransport(handle))
    request = LLMRequest(
        messages=[LLMMessage(role="user", content="data")],
        temperature=0,
        response_schema={"type": "object"},
    )
    try:
        if fault:
            with pytest.raises(LocalModelError) as caught:
                await client.chat(request)
            assert "private" not in str(caught.value) and "sensitive" not in str(caught.value)
        else:
            result = await client.chat(request)
            assert (
                result.provider == "ollama"
                and result.usage.total_tokens == 14
                and result.model_digest == "d"
            )
            assert "NEVER EXPOSE" not in result.model_dump_json()
        assert calls.count("/api/chat") == (2 if fault == "503" else 1)
    finally:
        await client.close()


async def test_model_selection_and_context_rejected() -> None:
    client = OllamaClient(httpx.MockTransport(lambda r: httpx.Response(200, json={"models": []})))
    try:
        with pytest.raises(LocalModelError, match="model_not_allowed"):
            await client.metadata("qwen3:cloud")
        with pytest.raises(LocalModelError, match="model_missing"):
            await client.metadata()
    finally:
        await client.close()


@pytest.mark.parametrize("case", ["recover", "changed", "remote", "oversize", "timeout"])
async def test_provider_reliability(case: Any) -> None:
    chats = 0
    tags = 0

    async def handle(request: Any) -> Any:
        nonlocal chats, tags
        if request.url.path == "/api/tags":
            tags += 1
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "qwen3:8b",
                            "digest": "changed" if case == "changed" and tags > 1 else "original",
                        }
                    ]
                },
            )
        if request.url.path == "/api/show":
            return httpx.Response(
                200, json={"remote_host": "forbidden"} if case == "remote" else {}
            )
        chats += 1
        if case == "recover" and chats == 1:
            return httpx.Response(503)
        if case == "timeout":
            raise httpx.ReadTimeout("private details")
        return httpx.Response(200, json={"done": True, "message": {"content": "{}"}})

    client = OllamaClient(httpx.MockTransport(handle))
    try:
        req = LLMRequest(
            messages=[LLMMessage(role="user", content="x" * 9000 if case == "oversize" else "data")]
        )
        if case == "recover":
            assert (await client.chat(req)).model_digest == "original"
            assert chats == 2 and client.metrics["attempts"] == 2
        else:
            with pytest.raises(LocalModelError) as exc:
                await client.chat(req)
            assert "private" not in str(exc.value)
            assert chats == (0 if case in {"remote", "oversize"} else 1)
    finally:
        await client.close()
