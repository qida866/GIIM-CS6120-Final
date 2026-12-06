"""受限 CPU 演示串行驻留模型，释放权重而不更换编码器或修改原服务。"""

import asyncio
import ctypes
import gc
import logging
import os

log = logging.getLogger(__name__)


def release_enabled() -> bool:
    return os.getenv("EVENT_LAB_RELEASE_EMBEDDINGS") == "1"


def release_weights(client: object) -> None:
    if client._device != "cpu":
        raise ValueError("Embedding release mode requires CPU")
    with client._model_lock:
        client._model = None
        gc.collect()
        # glibc 可以归还空闲堆页；其他系统仍安全地清理 Python 引用。
        trim = getattr(ctypes.CDLL(None), "malloc_trim", None)
        if trim is not None:
            trim(0)
    log.info("event_lab_embedding_weights_released device=cpu")


async def before_generation(encoder: object) -> None:
    if release_enabled():
        async with encoder.lock:
            await asyncio.to_thread(release_weights, encoder.client)
