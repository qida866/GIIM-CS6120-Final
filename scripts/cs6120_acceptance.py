"""人工复核完成门禁与不可变评估快照；绝不自动批准候选。"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile

from scripts.cs6120_reviewed import convert
from src.cs6120.review_store import ReviewStore
from src.event_lab.dataset import load_dataset


def readiness(store: ReviewStore, expected: int = 500, minimum: int = 300) -> dict:
    counts = store.listing("all", 0, 0)["counts"]
    approved = store.approved()
    labels = Counter(r["label"] for r in approved)
    splits = Counter(r["split"] for r in approved)
    blockers = []
    if sum(counts.values()) != expected:
        blockers.append("candidate_count_mismatch")
    if counts.get("pending", 0) or counts.get("needs_review", 0):
        blockers.append("human_review_incomplete")
    if len(approved) < minimum:
        blockers.append("insufficient_approved_pairs")
    if set(labels) != {"SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT"}:
        blockers.append("missing_approved_relationship_class")
    if not splits.get("test") or not splits.get("validation"):
        blockers.append("missing_validation_or_test_split")
    if any(not r["reviewer"] or not r["reviewed_at"] for r in approved):
        blockers.append("missing_human_review_attribution")
    return {
        "status": "READY" if not blockers else "BLOCKED",
        "blockers": blockers,
        "counts": counts,
        "approved": len(approved),
        "labels": dict(labels),
        "splits": dict(splits),
        "expected": expected,
        "minimum_approved": minimum,
    }


def freeze(
    database: Path, corpus: Path, output: Path, expected: int = 500, minimum: int = 300
) -> dict:
    if output.exists():
        manifest = json.loads((output / "manifest.json").read_text())
        if (
            hashlib.sha256((output / "reviewed.jsonl").read_bytes()).hexdigest()
            != manifest["dataset_sha256"]
        ):
            raise ValueError("Frozen evaluation dataset changed")
        if hashlib.sha256(corpus.read_bytes()).hexdigest() != manifest["corpus_sha256"]:
            raise ValueError("Frozen corpus changed")
        load_dataset(output / "reviewed.jsonl")
        return manifest
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="review-freeze-", dir=output.parent) as directory:
        staging = Path(directory)
        # SQLite 备份提供一致快照，不锁住或修改正在使用的复核账本。
        with sqlite3.connect(f"file:{database.resolve()}?mode=ro", uri=True) as source:
            with sqlite3.connect(staging / "review.sqlite3") as target:
                source.backup(target)
        store = ReviewStore(staging / "review.sqlite3")
        ready = readiness(store, expected, minimum)
        if ready["status"] != "READY":
            return ready
        rows = store.approved()
        (staging / "approved.json").write_text(json.dumps({"pairs": rows}, ensure_ascii=False))
        report = convert(staging / "approved.json", staging / "reviewed.jsonl", corpus)
        validated, _ = load_dataset(staging / "reviewed.jsonl")
        if not {"validation", "test"} <= {r.split for r in validated}:
            raise ValueError("Development quarantine leaves no held-out test or validation split")
        manifest = {
            **ready,
            **report,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "corpus_sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(),
            "warning": "Review completion is not inter-annotator agreement. Inspect broader event-chain leakage before interpreting final scores.",
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2))
        staging.rename(output)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "freeze"])
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--expected", type=int, default=500)
    parser.add_argument("--minimum-approved", type=int, default=300)
    args = parser.parse_args()
    if args.expected < 1 or not 1 <= args.minimum_approved <= args.expected:
        parser.error("Invalid review thresholds")
    if not args.database.is_file():
        parser.error("Existing review database required")
    if args.command == "freeze" and (not args.corpus or not args.output):
        parser.error("freeze requires corpus and output")
    result = (
        freeze(args.database, args.corpus, args.output, args.expected, args.minimum_approved)
        if args.command == "freeze"
        else readiness(ReviewStore(args.database), args.expected, args.minimum_approved)
    )
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "READY" else 75)


if __name__ == "__main__":
    main()
