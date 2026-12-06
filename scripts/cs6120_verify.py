"""生成机器可读的实时数据库/向量核验报告；输出目录必须是新目录。"""

import argparse
import asyncio
import json
from pathlib import Path
from src.cs6120.corpus_audit import audit
from src.db.session import AsyncSessionLocal
from src.event_lab.retrieval import corpus
from src.vector_store import QdrantVectorStore


async def run(args: argparse.Namespace) -> None:
    docs, fingerprint = corpus()
    store = QdrantVectorStore()
    try:
        async with AsyncSessionLocal() as session:
            result = await audit(
                session, await store._get_client(), args.collection, docs, fingerprint
            )
        args.output.mkdir(parents=True, exist_ok=False)
        for name in ("corpus_statistics.json", "corpus_validation.json"):
            (args.output / name).write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(json.dumps(result, indent=2, ensure_ascii=False))
    finally:
        await store.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", required=True)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args()))
