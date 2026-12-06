"""正式测试前冻结的模型与提示协议；漂移时拒绝执行。"""

import hashlib
import json
from pathlib import Path

FIELDS = (
    "prompt_version",
    "prompt_sha256",
    "model",
    "encoder",
    "corpus_sha256",
    "top_k",
    "seed",
    "temperature",
    "max_output_tokens",
    "context_length",
    "prefill_batch_size",
    "num_gpu",
    "keep_alive_seconds",
    "context_budget",
    "include_undated",
)


def verify_protocol(config: dict, path: Path) -> str:
    raw = path.read_bytes()
    frozen = json.loads(raw)["configuration"]
    if any(config.get(key) != frozen.get(key) for key in FIELDS):
        raise ValueError("Frozen research protocol changed; do not run the held-out test")
    return hashlib.sha256(raw).hexdigest()
