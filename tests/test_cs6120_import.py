"""许可快照导入严格校验来源、重复、未知日期与摘要边界。"""

import hashlib
import json
from pathlib import Path
import pytest
from scripts import cs6120_import


def test_import_snapshot_dedup_and_unknown_dates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = {
        "title": "News report",
        "pageid": 1,
        "lang": "en",
        "url": "https://en.wikinews.org/wiki/News",
        "text": ["A real-format test article. " * 40],
        "date": "2012-01-02",
        "type": "title",
    }
    other = {
        **base,
        "lang": "zh",
        "url": "https://zh.wikinews.org/wiki/Article",
        "text": ["测试新闻正文。" * 30],
        "date": "2012年1月3日",
    }
    rows = [
        base,
        base,
        other,
        {**base, "url": "http://127.0.0.1/secret"},
        {**base, "url": "https://en.wikinews.org/wiki/Empty", "text": []},
    ]
    path = tmp_path / "snapshot.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(ValueError, match="checksum"):
        cs6120_import.prepare(path)
    monkeypatch.setattr(cs6120_import, "SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
    accepted, stats = cs6120_import.prepare(path)
    assert len(accepted) == 2 and stats["known_dates"] == 1
    assert accepted[1]["document"]["published_at"] is None
    assert accepted[1]["document"]["original_date"] == "2012年1月3日"
    assert len(accepted[0]["document"]["text"]) == 600
    assert len(accepted[0]["full_text"]) > 600
    assert stats["rejected"] == {
        "duplicate_url_or_text": 1,
        "invalid_source_url": 1,
        "empty_or_short_article": 1,
    }
