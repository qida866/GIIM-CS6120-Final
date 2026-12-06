"""仅本地 Ollama 适配器；显式配置，无外部回退。"""

import asyncio
import os
import random
import time
from typing import Any
from urllib.parse import urlsplit

import httpx

from src.llm.schema import LLMRequest, LLMResponse, LLMUsage


class LocalModelError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class OllamaClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        parsed = urlsplit(self.url)
        if (
            parsed.scheme != "http"
            or parsed.hostname
            not in {"localhost", "127.0.0.1", "::1", "host.docker.internal", "ollama"}
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("OLLAMA_BASE_URL must be a trusted local HTTP origin")
        self.model = os.getenv("OLLAMA_MODEL", "qwen3:8b")
        self.allowed = set(os.getenv("OLLAMA_ALLOWED_MODELS", "qwen3:8b,qwen3:4b").split(","))
        if self.model not in self.allowed or any("cloud" in m.lower() for m in self.allowed):
            raise ValueError("Only explicitly allowed local model tags are permitted")
        self.timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "120"))
        self.context = int(os.getenv("OLLAMA_CONTEXT_LENGTH", "8192"))
        self.max_tokens = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1024"))
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0"))
        self.num_gpu = int(os.getenv("OLLAMA_NUM_GPU", "-1"))
        self.batch_size = int(os.getenv("OLLAMA_BATCH_SIZE", "64"))
        self.keep_alive = int(os.getenv("OLLAMA_KEEP_ALIVE_SECONDS", "300"))
        if not 0 <= self.keep_alive <= 600:
            raise ValueError("Invalid OLLAMA_KEEP_ALIVE_SECONDS")
        if not 1 <= self.batch_size <= 512:
            raise ValueError("Invalid OLLAMA_BATCH_SIZE")
        if self.num_gpu < -1 or self.num_gpu > 999:
            raise ValueError("Invalid OLLAMA_NUM_GPU")
        if not 1 <= self.timeout <= 300 or not 2048 <= self.context <= 16384:
            raise ValueError("Invalid local timeout/context limit")
        if not 64 <= self.max_tokens <= 2048 or not 0 <= self.temperature <= 2:
            raise ValueError("Invalid local output/temperature limit")
        self.client = httpx.AsyncClient(
            base_url=self.url,
            timeout=self.timeout,
            trust_env=False,
            follow_redirects=False,
            transport=transport,
        )
        self.metrics = dict(logical_requests=0, attempts=0, prompt_tokens=0, completion_tokens=0)
        self.gate = asyncio.Lock()

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        for attempt in range(2):
            try:
                if path == "/api/chat":
                    self.metrics["attempts"] += 1
                response = await self.client.request(method, path, **kwargs)
                if response.status_code in {429, 502, 503, 504}:
                    if attempt == 0:
                        await asyncio.sleep(random.uniform(0.1, 0.3))
                        continue
                    raise LocalModelError("local_provider_retry_exhausted")
                if response.status_code == 404:
                    raise LocalModelError("model_missing_run_ollama_pull")
                if response.status_code != 200:
                    raise LocalModelError(f"local_provider_http_{response.status_code}")
                if len(response.content) > 2_000_000:
                    raise LocalModelError("local_response_too_large")
                data = response.json()
                if not isinstance(data, dict) or data.get("error"):
                    raise LocalModelError("invalid_local_response")
                return data
            except httpx.TransportError as exc:
                # 超时后不重发可能仍在运行的生成请求。
                raise LocalModelError("local_model_unavailable_or_timeout") from exc
            except ValueError as exc:
                raise LocalModelError("invalid_local_json") from exc
        raise LocalModelError("local_provider_retry_exhausted")

    async def models(self) -> list[dict]:
        data = await self._request("GET", "/api/tags")
        return [
            {
                "name": row["name"],
                "digest": row["digest"],
                "size_bytes": row.get("size"),
                "details": row.get("details", {}),
            }
            for row in data.get("models", [])
            if row.get("name") in self.allowed and row.get("digest") and not row.get("remote_host")
        ]

    async def metadata(self, model: str | None = None) -> dict:
        name = model or self.model
        if name not in self.allowed:
            raise LocalModelError("model_not_allowed")
        found = next((m for m in await self.models() if m["name"] == name), None)
        if not found:
            raise LocalModelError("model_missing_run_ollama_pull")
        show = await self._request("POST", "/api/show", json={"model": name})
        if show.get("remote_host") or show.get("remote_model"):
            raise LocalModelError("remote_model_forbidden")
        return {**found, "provider": "ollama", "capabilities": show.get("capabilities", [])}

    async def chat(self, request: LLMRequest) -> LLMResponse:
        if self.gate.locked():
            raise LocalModelError("local_model_busy_retry_later")
        async with self.gate:
            async with asyncio.timeout(self.timeout):
                return await self._chat(request)

    async def _chat(self, request: LLMRequest) -> LLMResponse:
        import json

        started = time.perf_counter()
        meta = await self.metadata(request.model)
        output = min(request.max_tokens, self.max_tokens)
        messages = [m.model_dump() for m in request.messages]
        # 对 Qwen 的字节回退编码，UTF-8 字节数提供保守的词元上界。
        size = len(json.dumps(messages, ensure_ascii=False).encode())
        if request.response_schema:
            size += len(json.dumps(request.response_schema).encode())
        if size + output + 512 > self.context:
            raise LocalModelError("local_context_budget_exceeded")
        self.metrics["logical_requests"] += 1
        body = {
            "model": meta["name"],
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": request.temperature,
                "num_ctx": self.context,
                "num_gpu": self.num_gpu,
                "num_batch": self.batch_size,
                "num_predict": output,
                "seed": 42,
            },
        }
        if request.response_schema:
            body["format"] = request.response_schema
        raw = await self._request("POST", "/api/chat", json=body)
        message = raw.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise LocalModelError("invalid_local_message")
        content = message["content"]
        if not content or not raw.get("done") or raw.get("done_reason") == "length":
            raise LocalModelError("empty_or_truncated_local_response")
        if (await self.metadata(meta["name"]))["digest"] != meta["digest"]:
            raise LocalModelError("model_changed_during_request")
        incoming, outgoing = raw.get("prompt_eval_count"), raw.get("eval_count")
        self.metrics["prompt_tokens"] += incoming or 0
        self.metrics["completion_tokens"] += outgoing or 0
        return LLMResponse(
            content=content,
            model=meta["name"],
            provider="ollama",
            model_digest=meta["digest"],
            latency_ms=(time.perf_counter() - started) * 1000,
            finish_reason=raw.get("done_reason", "unknown"),
            usage=LLMUsage(
                prompt_tokens=incoming,
                completion_tokens=outgoing,
                total_tokens=incoming + outgoing
                if incoming is not None and outgoing is not None
                else None,
            ),
        )

    async def close(self) -> None:
        await self.client.aclose()
