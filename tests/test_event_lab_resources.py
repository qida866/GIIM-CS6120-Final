"""低内存模式释放专用权重，保留向量和原始应用编码器。"""

import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import Mock
import weakref

import pytest
from src.event_lab.resources import before_generation
from src.event_lab.encoding import Encoder, LabError
from src.event_lab.retrieval import Retriever


async def test_release_is_opt_in_and_does_not_clear_vectors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Weights:
        pass

    model = Weights()
    ref = weakref.ref(model)
    encoder = SimpleNamespace(
        lock=asyncio.Lock(),
        client=SimpleNamespace(_model=model, _model_lock=threading.Lock(), _device="cpu"),
        cache={"a": "prepared vectors"},
        identity={"fingerprint": "same"},
    )
    del model
    monkeypatch.delenv("EVENT_LAB_RELEASE_EMBEDDINGS", raising=False)
    await before_generation(encoder)
    assert ref() is not None
    monkeypatch.setenv("EVENT_LAB_RELEASE_EMBEDDINGS", "1")
    await before_generation(encoder)
    assert ref() is None and encoder.client._model is None
    assert encoder.cache == {"a": "prepared vectors"} and encoder.identity["fingerprint"] == "same"


async def test_reload_revalidates_model_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    class Model:
        def __getitem__(self, index: int) -> object:
            return SimpleNamespace(
                auto_model=SimpleNamespace(config=SimpleNamespace(_commit_hash="revision"))
            )

        def get_sentence_embedding_dimension(self) -> int:
            return 1024

    client = SimpleNamespace(_model_name="BAAI/bge-m3", _model=None)
    client._ensure_model_loaded = Mock(side_effect=lambda: setattr(client, "_model", Model()))
    encoder = Encoder(client)
    first = await encoder.initialize()
    client._model = None
    assert await encoder.initialize() == first
    assert client._ensure_model_loaded.call_count == 2
    client._model = None
    encoder.identity = {**first, "fingerprint": "changed"}
    with pytest.raises(LabError, match="identity_changed"):
        await encoder.initialize()


async def test_retrieval_collection_uses_preserved_identity_without_model_reload() -> None:
    encoder = SimpleNamespace(
        identity={"fingerprint": "a" * 64},
        initialize=Mock(side_effect=AssertionError("must not reload")),
    )
    retriever = object.__new__(Retriever)
    retriever.encoder = encoder
    retriever.fingerprint = "b" * 64
    assert await retriever.collection() == "event_lab_" + "a" * 16 + "_" + "b" * 16


def test_cpu_lab_uses_dedicated_client_preserving_giim(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.event_lab import api

    original = SimpleNamespace(_model=object())
    dedicated = SimpleNamespace(_model=object())
    monkeypatch.setenv("EVENT_LAB_RELEASE_EMBEDDINGS", "1")
    monkeypatch.setattr(api, "EmbeddingClient", lambda: dedicated)
    monkeypatch.setattr(api, "Retriever", lambda *args: SimpleNamespace())
    monkeypatch.setattr(api, "OllamaClient", lambda: SimpleNamespace())
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(embedding_client=original, vector_store=object()))
    )
    lab = api.get_lab(request)
    assert lab.encoder.client is dedicated
    assert request.app.state.embedding_client is original and original._model is not None
