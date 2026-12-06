"""开发隔离不修改标签，并沿关联事件链传播。"""

import json
from pathlib import Path
from scripts.cs6120_development import quarantine


def test_development_quarantine_is_transitive(tmp_path: Path) -> None:
    manifest = tmp_path / "exposed.json"
    manifest.write_text(json.dumps({"article_ids": ["known"]}))
    rows = [
        {
            "pair_id": str(i),
            "split": "test",
            "label": "FOLLOW_UP_EVENT",
            "article_a": {"article_id": a},
            "article_b": {"article_id": b},
            "event_chain_ids": chains,
        }
        for i, (a, b, chains) in enumerate(
            [
                ("known", "b", ["one"]),
                ("c", "d", ["one", "two"]),
                ("e", "f", ["two"]),
                ("fresh", "new", ["other"]),
            ]
        )
    ]
    output, audit = quarantine(rows, manifest)
    assert [r["split"] for r in output] == ["validation"] * 3 + ["test"]
    assert all(r["split"] == "test" for r in rows)
    assert all(r["label"] == "FOLLOW_UP_EVENT" for r in output)
    assert len(audit["development_pairs"]) == 3
