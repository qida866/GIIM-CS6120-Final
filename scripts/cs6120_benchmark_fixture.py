"""使用正式分类服务冻结实际检索提示，不调用模型或生成伪预测。"""

import json
from pathlib import Path

from src.embedding import EmbeddingClient
from src.event_lab.encoding import Encoder
from src.event_lab.retrieval import Retriever
from src.event_lab.schemas import Pair
from src.event_lab.service import LabService
from src.llm.ollama import OllamaClient
from src.llm.schema import LLMRequest
from src.vector_store import QdrantVectorStore


class Captured(Exception):
    """仅截获正式服务生成的请求，不调用模型、不制造预测。"""


class CaptureProvider(OllamaClient):
    async def chat(self, request: LLMRequest) -> None:
        self.captured = request.model_dump(mode="json")
        raise Captured


async def prepare(examples: Path, output: Path) -> None:
    provider = CaptureProvider()
    encoder = Encoder(EmbeddingClient())
    store = QdrantVectorStore()
    service = LabService(encoder, Retriever(encoder, store), provider)
    rows = []
    try:
        for index in (0, 2, 4):
            item = json.loads(examples.read_text())["examples"][index]
            pair = Pair(**{k: v for k, v in item.items() if k in Pair.model_fields})
            for mode in ("LLM_WITHOUT_RAG", "LLM_WITH_RAG"):
                try:
                    await service.classify(pair.model_copy(update={"inference_mode": mode}))
                except Captured:
                    request = provider.captured
                    data = json.loads(request["messages"][1]["content"])
                    rows.append(
                        {
                            "example": item["name"],
                            "mode": mode,
                            "request": request,
                            "source_urls": item["source_urls"],
                            "context": data["retrieved_reports"],
                            "provenance": item["provenance"],
                        }
                    )
                else:
                    raise RuntimeError("Prompt preparation failed before provider call")
        with output.open("x") as stream:
            json.dump(
                {
                    "encoder": encoder.identity,
                    "corpus": service.retriever.fingerprint,
                    "rows": rows,
                },
                stream,
                ensure_ascii=False,
                indent=2,
            )
    finally:
        await provider.close()
        await store.close()
