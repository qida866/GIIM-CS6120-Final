"""独立复核、固定批次与盲审；不将模型建议转换为人工批准。"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from .review_store import ReviewStore

LABELS = {"SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT", "UNSURE"}


class TeamStore(ReviewStore):
    def __init__(self, path: Path) -> None:
        super().__init__(path)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS assignments (
                    pair_id TEXT, reviewer TEXT, batch TEXT, PRIMARY KEY(pair_id,reviewer));
                CREATE TABLE IF NOT EXISTS votes (
                    pair_id TEXT, reviewer TEXT, label TEXT, notes TEXT, state TEXT,
                    version INTEGER, updated_at TEXT, PRIMARY KEY(pair_id,reviewer));
                CREATE TABLE IF NOT EXISTS vote_history (
                    pair_id TEXT, reviewer TEXT, version INTEGER, data TEXT,
                    PRIMARY KEY(pair_id,reviewer,version));
                CREATE TABLE IF NOT EXISTS adjudications (
                    pair_id TEXT, version INTEGER, data TEXT, PRIMARY KEY(pair_id,version));
            """)

    def assign(self, reviewers: list[str], overlap: int = 60) -> dict:
        if len(reviewers) != 3 or len(set(reviewers)) != 3 or any(not r for r in reviewers):
            raise ValueError("Exactly three distinct reviewer usernames required")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            ids = [r[0] for r in db.execute("SELECT id FROM pairs ORDER BY id")]
            if not 0 <= overlap <= len(ids):
                raise ValueError("Invalid overlap size")
            ids.sort(key=lambda key: hashlib.sha256(("cs6120-team-v1:" + key).encode()).hexdigest())
            planned = []
            for i, key in enumerate(ids):
                planned.append((key, reviewers[i % 3], f"primary-{i % 3 + 1}"))
                if i < overlap:
                    planned.append((key, reviewers[(i + 1) % 3], "independent-overlap"))
            existing = [tuple(r) for r in db.execute("SELECT * FROM assignments")]
            if existing and set(existing) != set(planned):
                raise ValueError("Assignments already frozen; preserve existing work")
            db.executemany("INSERT OR IGNORE INTO assignments VALUES (?,?,?)", planned)
        return {
            "pairs": len(ids),
            "independent_overlap": overlap,
            "workloads": {r: sum(a[1] == r for a in planned) for r in reviewers},
        }

    def enabled(self) -> bool:
        with self.connect() as db:
            return bool(db.execute("SELECT count(*) FROM assignments").fetchone()[0])

    def assigned(self, reviewer: str, offset: int = 0, pending: bool = True) -> dict:
        with self.connect() as db:
            rows = db.execute(
                """SELECT p.*, a.batch, v.label own_label, v.notes own_notes,
                v.state own_state, v.version own_version FROM assignments a
                JOIN pairs p ON p.id=a.pair_id LEFT JOIN votes v
                ON v.pair_id=a.pair_id AND v.reviewer=a.reviewer
                WHERE a.reviewer=? ORDER BY p.id""",
                (reviewer,),
            ).fetchall()
        progress = {
            "assigned": len(rows),
            "submitted": sum(r["own_state"] == "submitted" for r in rows),
        }
        visible = [r for r in rows if not pending or r["own_state"] != "submitted"]
        result = []
        for raw in visible[offset : offset + 1]:
            row = dict(raw)
            candidate = json.loads(row["data"])
            candidate = {
                k: candidate[k] for k in ("pair_id", "article_a", "article_b", "source_urls")
            }
            result.append(
                {
                    "candidate": candidate,
                    "batch": row["batch"],
                    "final_state": row["state"],
                    "label": row["own_label"] or "UNSURE",
                    "notes": row["own_notes"] or "",
                    "state": row["own_state"] or "pending",
                    "version": row["own_version"] or 0,
                }
            )
        return {
            "progress": progress,
            "remaining_in_view": len(visible),
            "rows": result,
            "offset": offset,
            "blind": True,
        }

    def vote(
        self, pair_id: str, reviewer: str, version: int, label: str, notes: str, state: str
    ) -> dict:
        if label not in LABELS or state not in {"draft", "submitted"}:
            raise ValueError("Invalid independent review")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM assignments WHERE pair_id=? AND reviewer=?", (pair_id, reviewer)
            ).fetchone():
                raise PermissionError("Pair is not assigned to this reviewer")
            parent = db.execute("SELECT state FROM pairs WHERE id=?", (pair_id,)).fetchone()
            if parent[0] in {"approved", "rejected"}:
                raise ValueError("Adjudicated pair is frozen; request owner review")
            old = db.execute(
                "SELECT * FROM votes WHERE pair_id=? AND reviewer=?", (pair_id, reviewer)
            ).fetchone()
            if old and old["state"] == "submitted":
                raise ValueError(
                    "Submitted independent review is frozen; use owner adjudication for corrections"
                )
            if (old["version"] if old else 0) != version:
                raise ValueError("Review version conflict; reload")
            if old:
                db.execute(
                    "INSERT INTO vote_history VALUES (?,?,?,?)",
                    (pair_id, reviewer, version, json.dumps(dict(old))),
                )
            db.execute(
                "INSERT OR REPLACE INTO votes VALUES (?,?,?,?,?,?,?)",
                (
                    pair_id,
                    reviewer,
                    label,
                    notes,
                    state,
                    version + 1,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return {"status": state, "version": version + 1, "human_approved": False}

    def adjudication_queue(self, offset: int = 0) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                """SELECT p.* FROM pairs p WHERE p.state NOT IN ('approved','rejected')
                AND EXISTS(SELECT 1 FROM assignments a WHERE a.pair_id=p.id)
                AND NOT EXISTS(SELECT 1 FROM assignments a LEFT JOIN votes v
                ON a.pair_id=v.pair_id AND a.reviewer=v.reviewer WHERE a.pair_id=p.id
                AND (v.state IS NULL OR v.state!='submitted')) ORDER BY p.id LIMIT 1 OFFSET ?""",
                (offset,),
            ).fetchall()
            output = []
            for raw in rows:
                row = self.unpack(raw)
                row["candidate"].pop("suggested_label", None)
                row["candidate"].pop("suggestion_reason", None)
                reviews = [
                    dict(v)
                    for v in db.execute(
                        "SELECT * FROM votes WHERE pair_id=? ORDER BY reviewer", (row["id"],)
                    )
                ]
                row.update(reviews=reviews, signature=vote_signature(reviews))
                output.append(row)
        return output


def vote_signature(rows: list[dict]) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
