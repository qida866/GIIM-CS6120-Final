"""Live aggregate-only annotation status; never creates or writes the review ledger."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

LABELS = {"SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT"}


def annotation_progress(path: Path) -> dict:
    with sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True, timeout=1) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        pairs = db.execute("SELECT id,state,label,reviewer,reviewed_at FROM pairs").fetchall()
        assignments = db.execute("SELECT pair_id,reviewer FROM assignments").fetchall()
        votes = db.execute(
            "SELECT pair_id,reviewer,label FROM votes WHERE state='submitted'"
        ).fetchall()
        decisions = set(r[0] for r in db.execute("SELECT DISTINCT pair_id FROM adjudications"))
    assigned = set(assignments)
    by_pair = defaultdict(list)
    completed = set()
    for pair, reviewer, label in votes:
        if (pair, reviewer) in assigned:
            by_pair[pair].append(label)
            completed.add((pair, reviewer))
    workloads = Counter(pair for pair, _ in assigned)
    approved = sum(
        state == "approved"
        and label in LABELS
        and bool(reviewer and stamp)
        and pair in decisions
        and len(by_pair[pair]) == workloads[pair]
        and workloads[pair] > 0
        for pair, state, label, reviewer, stamp in pairs
    )
    rejected = sum(state == "rejected" for _, state, *_ in pairs)
    unfinished = {pair for pair, state, *_ in pairs if state not in {"approved", "rejected"}}
    disagreements = sum(len(set(by_pair[pair])) > 1 for pair in unfinished)
    unsure = sum("UNSURE" in by_pair[pair] for pair in unfinished)
    total = len(pairs)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "source": "live_transactional_review_ledger",
        "total_candidate_pairs": total,
        "state_counts": dict(Counter(state for _, state, *_ in pairs)),
        "assigned_reviews": len(assigned),
        "completed_reviewer_assignments": len(completed),
        "human_approved_pairs": approved,
        "rejected_pairs": rejected,
        "pending_pairs": total - approved - rejected,
        "double_reviewed_pairs": sum(
            n > 1 and len(by_pair[pair]) == n for pair, n in workloads.items()
        ),
        "overlap_assigned_pairs": sum(n > 1 for n in workloads.values()),
        "unresolved_disagreements": disagreements,
        "unresolved_unsure_pairs": unsure,
        "eligible_approved_pairs": approved,
        "completion_percentage": round(100 * approved / total, 2) if total else 0,
        "review_completion_percentage": round(100 * len(completed) / len(assigned), 2)
        if assigned
        else 0,
        "finalization_percentage": round(100 * (approved + rejected) / total, 2) if total else 0,
        "all_pairs_human_approved": total > 0 and approved == total,
        "note": "Independent submission, final human approval and rejection are different states. Rejected pairs are excluded from formal evaluation.",
    }


def annotation_state_counts(path: Path) -> dict:
    """Legacy aggregate counts without constructing a write-capable review store."""
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1) as db:
        db.execute("PRAGMA query_only=ON")
        return dict(db.execute("SELECT state,count(*) FROM pairs GROUP BY state"))


def frozen_split_status(directory: Path) -> dict:
    """Only aggregate metadata from the immutable, human-reviewed evaluation export."""
    import hashlib
    import json

    manifest = json.loads((directory / "manifest.json").read_text())
    raw = (directory / "reviewed.jsonl").read_bytes()
    if (
        manifest.get("status") != "READY"
        or hashlib.sha256(raw).hexdigest() != manifest["dataset_sha256"]
    ):
        raise ValueError("Invalid frozen dataset")
    rows = [json.loads(line) for line in raw.splitlines() if line]
    if any(row.get("annotation_source") != "human_reviewed" for row in rows):
        raise ValueError("Unreviewed dataset")
    splits = Counter(row["split"] for row in rows)
    return {
        "status": "FROZEN_VERIFIED",
        "test_pairs": splits["test"],
        "validation_pairs": splits["validation"],
        "dataset_sha256": manifest["dataset_sha256"],
        "frozen_at": manifest["created_at"],
    }
