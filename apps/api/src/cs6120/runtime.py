"""只公开实际模型驻留统计，不暴露本机路径或内部服务地址。"""

from src.llm.ollama import OllamaClient, LocalModelError


async def runtime(provider: OllamaClient) -> dict:
    try:
        data = await provider._request("GET", "/api/ps")
        model = next((r for r in data.get("models", []) if r.get("name") == provider.model), None)
        if model is None:
            return {
                "state": "NOT_LOADED",
                "note": "Run the authenticated inference probe to measure active residency.",
            }
        total, gpu = model.get("size", 0), model.get("size_vram", 0)
        return {
            "state": "GPU_RESIDENT" if gpu > 0 else "CPU_RESIDENT",
            "model": provider.model,
            "model_digest": model.get("digest"),
            "resident_bytes": total,
            "gpu_resident_bytes": gpu,
            "gpu_fraction": gpu / total if total else None,
            "context_length": model.get("context_length"),
            "note": "Observed Ollama runtime residency; backend type requires host runtime evidence.",
        }
    except (LocalModelError, TimeoutError, KeyError, TypeError):
        return {"state": "UNAVAILABLE", "note": "Runtime residency could not be verified."}
