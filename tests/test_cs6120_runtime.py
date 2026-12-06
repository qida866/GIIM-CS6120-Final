"""驻留统计不能把模型目录或配置冒充 GPU 运行证据。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from src.cs6120.runtime import runtime


async def test_runtime_requires_loaded_model() -> None:
    provider = SimpleNamespace(model="qwen3:4b", _request=AsyncMock(return_value={"models": []}))
    assert (await runtime(provider))["state"] == "NOT_LOADED"


async def test_runtime_sanitizes_gpu_evidence() -> None:
    provider = SimpleNamespace(
        model="qwen3:4b",
        _request=AsyncMock(
            return_value={
                "models": [
                    {
                        "name": "qwen3:4b",
                        "size": 100,
                        "size_vram": 100,
                        "digest": "abc",
                        "private_path": "/secret",
                    }
                ]
            }
        ),
    )
    observed = await runtime(provider)
    assert observed["state"] == "GPU_RESIDENT" and observed["gpu_fraction"] == 1
    assert "private_path" not in observed
