"""将已经用于演示或提示开发的文章及事件链隔离到开发集。"""

import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "evaluation/event_lab/development_exclusions.json"


def quarantine(rows: list[dict], manifest: Path = MANIFEST) -> tuple[list[dict], dict]:
    exposed = set(json.loads(manifest.read_text())["article_ids"])
    chains: set[str] = set()
    moved: set[str] = set()
    changed = True
    while changed:
        changed = False
        for row in rows:
            ids = {row["article_a"].get("article_id"), row["article_b"].get("article_id")}
            if ids & exposed or set(row["event_chain_ids"]) & chains:
                if row["pair_id"] not in moved:
                    moved.add(row["pair_id"])
                    exposed.update(ids - {None})
                    chains.update(row["event_chain_ids"])
                    changed = True
    return [
        dict(row, split="validation") if row["pair_id"] in moved else dict(row) for row in rows
    ], {
        "development_pairs": sorted(moved),
        "policy": "Previously exposed articles and transitively shared event chains are development-only. Original candidate records are preserved.",
    }
