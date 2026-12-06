"""本地持久化人工复核账本；事务版本校验保留并发编辑与历史。"""

from datetime import datetime, timezone
from contextlib import contextmanager
from collections.abc import Iterator
import json
from pathlib import Path
import sqlite3


class ReviewStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pairs (id TEXT PRIMARY KEY, data TEXT NOT NULL,
                  state TEXT NOT NULL DEFAULT 'pending', label TEXT, notes TEXT NOT NULL DEFAULT '',
                  reviewer TEXT, reviewed_at TEXT, version INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS history (pair_id TEXT, version INTEGER, data TEXT,
                  PRIMARY KEY(pair_id, version));
            """)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def import_rows(self, rows: list[dict]) -> int:
        if len({r["pair_id"] for r in rows}) != len(rows):
            raise ValueError("Duplicate candidate IDs")
        added = 0
        with self.connect() as db:
            for row in rows:
                data = json.dumps(row, sort_keys=True, ensure_ascii=False)
                old = db.execute("SELECT data FROM pairs WHERE id=?", (row["pair_id"],)).fetchone()
                if old and old["data"] != data:
                    raise ValueError("Candidate changed; preserve original review dataset")
                if not old:
                    db.execute("INSERT INTO pairs(id,data) VALUES (?,?)", (row["pair_id"], data))
                    added += 1
        return added

    @staticmethod
    def unpack(row: sqlite3.Row) -> dict:
        item = dict(row)
        item["candidate"] = json.loads(item.pop("data"))
        return item

    def listing(self, state: str, offset: int, limit: int = 20) -> dict:
        with self.connect() as db:
            counts = {
                r[0]: r[1] for r in db.execute("SELECT state,count(*) FROM pairs GROUP BY state")
            }
            rows = db.execute(
                "SELECT * FROM pairs WHERE (?='all' OR state=?) ORDER BY id LIMIT ? OFFSET ?",
                (state, state, limit, offset),
            ).fetchall()
        return {"counts": counts, "rows": [self.unpack(r) for r in rows], "offset": offset}

    def save(
        self, pair_id: str, version: int, label: str, state: str, notes: str, reviewer: str
    ) -> dict:
        if state not in {"approved", "needs_review", "rejected"} or label not in {
            "SAME_EVENT",
            "FOLLOW_UP_EVENT",
            "UNRELATED_EVENT",
        }:
            raise ValueError("Invalid review contract")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT * FROM pairs WHERE id=?", (pair_id,)).fetchone()
            if old is None:
                raise KeyError(pair_id)
            if old["version"] != version:
                raise ValueError("Review version conflict; reload before saving")
            stamp = datetime.now(timezone.utc).isoformat()
            db.execute(
                "INSERT INTO history VALUES (?,?,?)", (pair_id, version, json.dumps(dict(old)))
            )
            db.execute(
                "UPDATE pairs SET label=?,state=?,notes=?,reviewer=?,reviewed_at=?,version=version+1 WHERE id=?",
                (label, state, notes, reviewer, stamp, pair_id),
            )
            return self.unpack(db.execute("SELECT * FROM pairs WHERE id=?", (pair_id,)).fetchone())

    def approved(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM pairs WHERE state='approved' ORDER BY id").fetchall()
        result = []
        for row in rows:
            item = self.unpack(row)
            pair = item["candidate"]
            result.append(
                {
                    "pair_id": row["id"],
                    "split": pair["split"],
                    "event_chain_ids": pair["event_chain_ids"],
                    "article_a": pair["article_a"],
                    "article_b": pair["article_b"],
                    "article_a_id": pair["article_a"]["article_id"],
                    "article_b_id": pair["article_b"]["article_id"],
                    "article_a_language": pair["article_a"]["language"],
                    "article_b_language": pair["article_b"]["language"],
                    "ground_truth_label": row["label"],
                    "label": row["label"],
                    "as_of": pair["as_of"],
                    "annotation_source": "human_reviewed",
                    "reviewer": row["reviewer"],
                    "reviewed_at": row["reviewed_at"],
                    "version": row["version"],
                    "notes": row["notes"],
                    "source_urls": pair["source_urls"],
                    "provenance": "Explicit human approval; consult private independent-review and adjudication records for reviewer overlap and provenance.",
                }
            )
        return result
