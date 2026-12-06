"""可续跑评估保留证据并拒绝配置漂移。"""

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from src.event_lab.dataset import load_dataset
from scripts.event_lab import evaluate


async def test_resume_preserves_completed_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows, digest = load_dataset(Path("evaluation/event_lab/pairs.jsonl"))
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps({"dataset_hash": digest}))
    monkeypatch.setenv("EVENT_LAB_BASELINE_PATH", str(baseline))
    result = SimpleNamespace(
        model_dump=lambda **kw: {
            "status": "SUCCESS",
            "prediction": "SAME_EVENT",
            "timing": {"total_ms": 1},
        }
    )
    service = SimpleNamespace(
        provider=SimpleNamespace(
            metadata=AsyncMock(return_value={"name": "qwen3:4b", "digest": "frozen"}),
            temperature=0,
            max_tokens=128,
            context=8192,
            batch_size=64,
            num_gpu=0,
            timeout=120,
        ),
        encoder=SimpleNamespace(initialize=AsyncMock(return_value={"fingerprint": "enc"})),
        retriever=SimpleNamespace(fingerprint="corpus"),
        classify=AsyncMock(return_value=result),
    )
    args = argparse.Namespace(
        model="qwen3:4b",
        output=tmp_path / "eval",
        modes=["LLM_WITHOUT_RAG"],
        top_k=3,
        split="test",
        resume=False,
    )
    await evaluate(args, rows, digest, service)
    predictions = args.output / "predictions.jsonl"
    initial = hashlib.sha256(predictions.read_bytes()).hexdigest()
    assert service.classify.await_count == 6
    args.resume = True
    await evaluate(args, rows, digest, service)
    assert service.classify.await_count == 6
    assert hashlib.sha256(predictions.read_bytes()).hexdigest() == initial
    assert len(list(args.output.glob("summary-*"))) == 1
    args.top_k = 5
    with pytest.raises(ValueError, match="Resume configuration"):
        await evaluate(args, rows, digest, service)
    args.top_k = 3
    with predictions.open("a") as stream:
        stream.write(predictions.read_text().splitlines()[0] + "\n")
    with pytest.raises(ValueError, match="Duplicate saved predictions"):
        await evaluate(args, rows, digest, service)
    assert not (args.output / ".running").exists()
