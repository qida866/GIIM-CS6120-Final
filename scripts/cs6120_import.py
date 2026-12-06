"""校验固定许可数据快照；复用新闻去重流水线，生成独立检索清单。"""

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

from src.cs6120.urls import citation_url
from src.event_lab.encoding import normalize
from src.event_lab.schemas import CorpusDocument
from src.ingestion.deduplicator import deduplicate_and_insert
from src.ingestion.rss_fetcher import ParsedNewsItem
from src.db.session import AsyncSessionLocal

SHA256 = "b03da8d71ada96779e860e29a523a7e9f8bf5de3b595b45fd3c12d53b81958fa"
SOURCE = "https://huggingface.co/datasets/Fumika/Wikinews-multilingual"
LICENSE = "https://creativecommons.org/licenses/by/2.5/"


def prepare(path: Path) -> tuple[list[dict], dict]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unreviewed source snapshot: checksum mismatch")
    accepted, rejected, urls, texts = [], Counter(), set(), set()
    for line in raw.splitlines():
        row = json.loads(line)
        url = row["url"]
        text = normalize("\n".join(row["text"]))
        host = urlsplit(url).hostname
        if citation_url(url)["url"] is None or host != row["lang"] + ".wikinews.org":
            rejected["invalid_source_url"] += 1
            continue
        if len(text) < 80 or not row["title"].strip():
            rejected["empty_or_short_article"] += 1
            continue
        key = hashlib.sha256(text.casefold().encode()).hexdigest()
        if url in urls or key in texts:
            rejected["duplicate_url_or_text"] += 1
            continue
        urls.add(url)
        texts.add(key)
        published = None
        date = row.get("date")
        if isinstance(date, str) and len(date.strip()) == 10:
            try:
                published = datetime.strptime(date.strip(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        article_id = "wikinews:" + hashlib.sha256(url.encode()).hexdigest()[:32]
        doc = CorpusDocument(
            article_id=article_id,
            title=row["title"][:200],
            text=text[:600],
            language=row["lang"],
            published_at=published,
            source="Wikinews " + row["lang"],
            source_url=url,
            permission="licensed",
            provenance=SOURCE + " sha256:" + SHA256,
            event_chain_id="wikinews-linked:" + str(row["pageid"]),
            license_url=LICENSE,
            original_date=date,
            content_note="Title/lead excerpt, first 600 Unicode characters; full available text in PostgreSQL. Dates parsed only when ISO; other dates remain unknown.",
        )
        accepted.append({"document": doc.model_dump(mode="json"), "full_text": text})
    return accepted, {
        "source": SOURCE,
        "sha256": SHA256,
        "license": LICENSE,
        "accepted": len(accepted),
        "rejected": dict(rejected),
        "languages": dict(Counter(r["document"]["language"] for r in accepted)),
        "known_dates": sum(r["document"]["published_at"] is not None for r in accepted),
    }


async def run(args: argparse.Namespace) -> None:
    rows, stats = prepare(args.source)
    data = "".join(json.dumps(r["document"], ensure_ascii=False) + "\n" for r in rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists() and args.output.read_text() != data:
        raise ValueError("Existing manifest differs; choose a new path")
    if not args.output.exists():
        args.output.write_text(data)
    if args.import_database:
        async with AsyncSessionLocal() as session:
            # 固定来源、固定内容；重复执行由原有流水线按 URL 幂等跳过。
            for start in range(0, len(rows), 100):
                items = []
                for row in rows[start : start + 100]:
                    d = row["document"]
                    items.append(
                        ParsedNewsItem(
                            title=d["title"],
                            content=row["full_text"],
                            source_name=d["source"],
                            source_url=d["source_url"],
                            language=d["language"],
                            published_at=d["published_at"],
                            time_quality="verified" if d["published_at"] else "unknown",
                            metadata={
                                "cs6120_article_id": d["article_id"],
                                "license_url": LICENSE,
                                "provenance": d["provenance"],
                                "original_date": d["original_date"],
                                "event_chain_id": d["event_chain_id"],
                            },
                        )
                    )
                await deduplicate_and_insert(items, session)
                print("Imported/checked", min(start + 100, len(rows)), flush=True)
    stats["manifest_sha256"] = hashlib.sha256(data.encode()).hexdigest()
    args.output.with_suffix(".provenance.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--import-database", action="store_true")
    asyncio.run(run(parser.parse_args()))
