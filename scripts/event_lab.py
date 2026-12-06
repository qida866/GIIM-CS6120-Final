"""实验语料初始化、训练集阈值拟合和可续跑评估入口。"""

import argparse
import asyncio
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from src.embedding import EmbeddingClient
from src.vector_store import QdrantVectorStore
from src.llm.ollama import OllamaClient
from src.event_lab.encoding import Encoder
from src.event_lab.retrieval import Retriever
from src.event_lab.service import LabService
from src.event_lab.dataset import LabeledPair, load_dataset, write_exclusive
from src.event_lab.baseline import fit
from src.event_lab.schemas import Pair
from scripts.event_lab_report import report
from src.event_lab.instructions import SYSTEM, PROMPT_VERSION
from src.event_lab.protocol import verify_protocol


async def run(args: argparse.Namespace) -> None:
    encoder = Encoder(EmbeddingClient())
    store = QdrantVectorStore()
    provider = OllamaClient()
    retriever = Retriever(encoder, store)
    service = LabService(encoder, retriever, provider)
    try:
        if args.command == "init":
            print(json.dumps(await retriever.initialize_corpus(), indent=2))
            return
        rows, dataset_hash = load_dataset(args.dataset)
        if args.command == "fit":
            fitted = []
            for row in rows:
                if row.split != "train":
                    continue
                enc, _, _ = await encoder.pair(row.article_a, row.article_b)
                fitted.append(
                    {
                        "split": "train",
                        "label": row.label.value,
                        "similarity": enc.semantic_similarity,
                    }
                )
            artifact = fit(fitted, (await encoder.initialize())["fingerprint"], dataset_hash)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            write_exclusive(args.output, artifact)
            print("Fitted training-only baseline:", len(fitted))
            return
        await evaluate(args, rows, dataset_hash, service)
    finally:
        await provider.close()
        await store.close()


async def evaluate(
    args: argparse.Namespace, rows: list[LabeledPair], dataset_hash: str, service: LabService
) -> None:
    meta = await service.provider.metadata(args.model)
    baseline = (
        Path(os.environ["EVENT_LAB_BASELINE_PATH"]) if "EMBEDDING_BASELINE" in args.modes else None
    )
    baseline_data = json.loads(baseline.read_text()) if baseline else None
    if baseline_data and baseline_data["dataset_hash"] != dataset_hash:
        raise ValueError("Baseline must be fitted on this dataset training split")
    # 哈希覆盖实际代码，而非调用者提供的版本声明。
    sources = sorted(Path("apps/api/src/event_lab").glob("*.py")) + [
        Path("apps/api/src/llm/ollama.py"),
        Path(__file__),
        Path("scripts/event_lab_report.py"),
        Path("apps/api/src/llm/schema.py"),
    ]
    code_hash = hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest()
    config = {
        "dataset_sha256": dataset_hash,
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
        "model": meta,
        "encoder": await service.encoder.initialize(),
        "corpus_sha256": service.retriever.fingerprint,
        "baseline_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest() if baseline else None,
        "modes": args.modes,
        "top_k": args.top_k,
        "split": args.split,
        "seed": 42,
        "temperature": service.provider.temperature,
        "max_output_tokens": service.provider.max_tokens,
        "context_length": service.provider.context,
        "prefill_batch_size": service.provider.batch_size,
        "num_gpu": service.provider.num_gpu,
        "keep_alive_seconds": getattr(service.provider, "keep_alive", 300),
        "timeout_seconds": service.provider.timeout,
        "context_budget": 2048,
        "include_undated": getattr(args, "include_undated", False),
        "expected_predictions": sum(r.split == args.split for r in rows) * len(args.modes),
        "annotation_sources": sorted({r.annotation_source for r in rows}),
        "code_sha256": code_hash,
        "limitations": "Inspect annotation_sources and dataset provenance. Authored fixtures are smoke tests, not research performance. Identifier/quote checks do not prove semantic truth.",
    }
    if protocol := os.getenv("CS6120_FROZEN_PROTOCOL"):
        config["protocol_sha256"] = verify_protocol(config, Path(protocol))
    if args.resume:
        saved = json.loads((args.output / "evaluation_config.json").read_text())
        if saved["configuration"] != config:
            raise ValueError("Resume configuration/model/dataset/code changed")
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        write_exclusive(
            args.output / "evaluation_config.json",
            {"created_at": datetime.now(timezone.utc).isoformat(), "configuration": config},
        )
    lock = args.output / ".running"
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        predictions = args.output / "predictions.jsonl"
        previous = (
            [json.loads(entry) for entry in predictions.read_text().splitlines()]
            if predictions.exists()
            else []
        )
        done = {(r["pair_id"], r["mode"]) for r in previous}
        expected = {(r.pair_id, mode) for r in rows if r.split == args.split for mode in args.modes}
        if not done <= expected:
            raise ValueError("Unknown saved prediction pair or mode")
        if len(done) != len(previous):
            raise ValueError("Duplicate saved predictions")
        for row in rows:
            if row.split != args.split:
                continue
            for mode in args.modes:
                if (row.pair_id, mode) in done:
                    continue
                pair = Pair(
                    article_a=row.article_a,
                    article_b=row.article_b,
                    model=meta["name"],
                    inference_mode=mode,
                    top_k=args.top_k,
                    include_undated=getattr(args, "include_undated", False),
                    as_of=row.as_of,
                )
                started = time.perf_counter()
                try:
                    result = (
                        await service.classify(pair, expected_digest=meta["digest"])
                    ).model_dump(mode="json")
                except Exception as exc:
                    result = {
                        "status": "ERROR",
                        "error": type(exc).__name__,
                        "prediction": None,
                        "timing": {"total_ms": (time.perf_counter() - started) * 1000},
                    }
                record = {
                    "pair_id": row.pair_id,
                    "mode": mode,
                    "label": row.label.value,
                    "language_pair": row.article_a.language + "-" + row.article_b.language,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "result": result,
                }
                with predictions.open("a") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                previous.append(record)
                print(row.pair_id, mode, result["status"], flush=True)
        report(args.output, previous)
    finally:
        lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "fit", "evaluate"])
    parser.add_argument("--dataset", type=Path, default=Path("evaluation/event_lab/pairs.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("reports/event_lab"))
    parser.add_argument("--model", default=None)
    parser.add_argument("--split", choices=["validation", "test"], default="test")
    parser.add_argument("--top-k", type=int, choices=[1, 3, 5], default=3)
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=["EMBEDDING_BASELINE", "LLM_WITHOUT_RAG", "LLM_WITH_RAG"],
        default=["EMBEDDING_BASELINE", "LLM_WITHOUT_RAG", "LLM_WITH_RAG"],
    )
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--include-undated", action="store_true")
    asyncio.run(run(parser.parse_args()))
