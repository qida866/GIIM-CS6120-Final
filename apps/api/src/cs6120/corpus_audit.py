"""数据库与向量逐点核验；文章与分块分别计数，不把失效点计入目标。"""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import math

from sqlalchemy import text
from src.cs6120.urls import citation_url
from src.event_lab.encoding import normalize


def point_valid(point: object, documents: dict, fingerprint: str) -> tuple[bool, str]:
    p = point.payload or {}
    doc = documents.get(p.get("article_id"))
    if doc is None or p.get("corpus_fingerprint") != fingerprint:
        return False, "orphan_or_wrong_corpus"
    if any(p.get(k) != v for k, v in doc.model_dump(mode="json").items()):
        return False, "metadata_mismatch"
    v = point.vector
    if (
        not isinstance(v, list)
        or len(v) != 1024
        or not all(math.isfinite(x) for x in v)
        or not any(v)
    ):
        return False, "invalid_vector"
    if (
        not p.get("encoder_fingerprint")
        or p.get("embedding_model") != "BAAI/bge-m3"
        or not p.get("indexed_at")
    ):
        return False, "missing_embedding_provenance"
    return True, "valid"


async def audit(
    session: object, client: object, name: str, documents: list, fingerprint: str
) -> dict:
    result = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "collection": name,
        "corpus_sha256": fingerprint,
        "status": "VERIFIED_SCAN",
        "target": 10000,
    }
    queries = {
        "database": "SELECT count(*) total_articles, count(distinct source_url) unique_urls, count(distinct content_hash) unique_content_hashes, count(*) filter(where source_url='') missing_urls, min(published_at)::text first_published, max(published_at)::text last_published FROM news",
        "database_languages": "SELECT language, count(*) count FROM news GROUP BY language ORDER BY count DESC",
        "database_sources": "SELECT source_name, count(*) count FROM news GROUP BY source_name ORDER BY count DESC",
        "database_dates": "SELECT coalesce(to_char(published_at,'YYYY-MM'),'unknown') AS publication_month, count(*) AS count FROM news GROUP BY publication_month ORDER BY publication_month",
    }
    for key, query in queries.items():
        result[key] = [dict(r) for r in (await session.execute(text(query))).mappings()]
    info = await client.get_collection(name)
    result["vector_config"] = info.config.params.vectors.model_dump(mode="json")
    by_id = {d.article_id: d for d in documents}
    total = valid = 0
    found, invalid, offset, latest = set(), Counter(), None, None
    encoder_ids = set()
    while True:
        points, offset = await client.scroll(
            name, limit=128, offset=offset, with_payload=True, with_vectors=True
        )
        for point in points:
            total += 1
            ok, why = point_valid(point, by_id, fingerprint)
            if not ok:
                invalid[why] += 1
                continue
            valid += 1
            p = point.payload
            encoder_ids.add(p["encoder_fingerprint"])
            found.add(p["article_id"])
            latest = max(latest or p["indexed_at"], p["indexed_at"])
        if offset is None:
            break
    docs = [by_id[key] for key in found]
    real = [
        d
        for d in docs
        if d.permission != "authored_synthetic" and citation_url(d.source_url)["url"]
    ]
    unique_urls = {d.source_url for d in real}
    unique_texts = {hashlib.sha256(normalize(d.text).casefold().encode()).hexdigest() for d in real}
    # 保守采用 URL 与可用文本去重后的较小值，不把翻译或分块当成独立事件。
    unique_real = min(len(unique_urls), len(unique_texts))
    result.update(
        manifest_articles=len(documents),
        indexed_article_ids=len(found),
        total_vectors=total,
        valid_dense_vectors=valid,
        invalid_vectors=dict(invalid),
        missing_article_ids=len(by_id.keys() - found),
        unique_real_indexed_articles=unique_real,
        duplicate_lead_texts=len(real) - len(unique_texts),
        indexed_languages=dict(Counter(d.language for d in docs)),
        indexed_sources=dict(Counter(d.source for d in docs)),
        missing_publication_dates=sum(d.published_at is None for d in docs),
        unsafe_or_missing_urls=sum(citation_url(d.source_url)["url"] is None for d in docs),
        encoder_fingerprints=sorted(encoder_ids),
        last_successful_indexing_at=latest,
        coverage=len(found) / len(documents) if documents else 0,
        target_reached=unique_real >= 10000
        and len({d.language for d in real}) >= 2
        and not invalid
        and len(encoder_ids) == 1,
        failed_embedding_jobs=None,
        ingestion_job_history="Counts alone cannot establish job failures; inspect preserved import/index logs.",
    )
    return result
