"""在配置的独立语料集合中增量索引，不重建或删除已有集合。"""

import argparse
import asyncio
import json
from src.cs6120.indexing import index_corpus
from src.embedding import EmbeddingClient
from src.event_lab.encoding import Encoder
from src.event_lab.retrieval import Retriever
from src.vector_store import QdrantVectorStore


async def run(args: argparse.Namespace) -> None:
    store = QdrantVectorStore()
    try:
        result = await index_corpus(
            Retriever(Encoder(EmbeddingClient()), store), args.batch_size, args.limit
        )
        print(json.dumps(result))
    finally:
        await store.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit", type=int)
    asyncio.run(run(parser.parse_args()))
