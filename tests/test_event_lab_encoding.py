"""实际分块算法与缓存的隔离测试，不下载模型。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from src.event_lab.encoding import Encoder, LabError
from src.event_lab.schemas import Article

from typing import Any


class Tokenizer:
    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return list(range(len(text)))

    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str:
        return "x" * len(ids)


async def test_chunks_cache_and_dimension() -> None:
    async def embed(request: Any) -> Any:
        return SimpleNamespace(
            model_name="BAAI/bge-m3",
            results=[SimpleNamespace(vector=[1.0] + [0.0] * 1023) for _ in request.texts],
        )

    client = SimpleNamespace(
        _model=SimpleNamespace(tokenizer=Tokenizer()), embed=AsyncMock(side_effect=embed)
    )
    encoder = Encoder(client)
    encoder.identity = {"model": "BAAI/bge-m3", "fingerprint": "f", "revision": "r"}
    article = Article(text="中" * 800)
    encoded = await encoder.article(article)
    assert encoded.tokens == 800 and list(map(len, encoded.chunks)) == [384, 384, 160]
    assert len(encoded.pooled) == 1024
    assert await encoder.article(article) is encoded
    assert client.embed.await_count == 1
    with pytest.raises(LabError, match="article_token_limit"):
        await encoder.article(Article(text="x" * 4097))
    client.embed.return_value = None
    client.embed.side_effect = lambda r: SimpleNamespace(model_name="other", results=[])
    with pytest.raises(LabError, match="embedding_model_or_batch_mismatch"):
        await encoder.article(Article(text="new"))
