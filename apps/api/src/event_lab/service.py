"""配对分类与同模型对照；仅关联校验，不冒充事实核验。"""

import asyncio
import json
import time
from uuid import uuid4

from pydantic import ValidationError

from src.llm.ollama import LocalModelError, OllamaClient
from src.llm.schema import LLMMessage, LLMRequest
from .encoding import Encoded, Encoder, LabError
from .resources import before_generation
from .retrieval import Retriever
from .schemas import Comparison, Encoding, Pair, Prediction, Result, Retrieval

from .instructions import SYSTEM


class LabService:
    def __init__(self, encoder: Encoder, retriever: Retriever, provider: OllamaClient) -> None:
        self.encoder, self.retriever, self.provider = encoder, retriever, provider
        self.gate = asyncio.Lock()

    async def classify(
        self,
        pair: Pair,
        prepared: tuple[Encoding, Encoded, Encoded] | None = None,
        expected_digest: str | None = None,
    ) -> Result:
        start = time.perf_counter()
        enc, a, b = prepared or await self.encoder.pair(pair.article_a, pair.article_b)
        retrieval = Retrieval(status="NOT_REQUESTED")
        if pair.inference_mode == "LLM_WITH_RAG":
            retrieval = await self.retriever.retrieve(pair, a, b)
        result = Result(
            request_id=str(uuid4()),
            status="ERROR",
            provider="ollama",
            model=pair.model or self.provider.model,
            inference_mode=pair.inference_mode,
            encoding=enc,
            retrieval_status=retrieval.status,
            retrieved_evidence=retrieval.evidence,
            context_token_upper_bound=retrieval.context_token_upper_bound,
            warnings=retrieval.warnings,
            timing={
                "encoding_ms": enc.latency_ms,
                "retrieval_ms": retrieval.latency_ms,
                "inference_ms": 0,
                "total_ms": 0,
            },
        )
        inference_started = None
        try:
            if pair.inference_mode == "EMBEDDING_BASELINE":
                from .baseline import predict

                prediction, identity = predict(enc.semantic_similarity, enc.fingerprint)
                result.status = "SUCCESS"
                result.prediction = prediction
                result.provider = "embedding"
                result.model = enc.model
                result.model_digest = identity
                result.explanation = (
                    "Similarity thresholds fitted only on the configured training pairs."
                )
                result.uncertainty = (
                    "Scalar similarity cannot reliably distinguish identity from progression."
                )
            else:
                if retrieval.status in {"UNAVAILABLE", "EMPTY_CORPUS", "BUDGET_EXCEEDED"}:
                    raise LabError("rag_not_executed_" + retrieval.status.lower())
                # URL/排序/许可留在引用账本与界面；模型只需要可归因文本和引用标识。
                fields = {
                    "evidence_id",
                    "title",
                    "language",
                    "published_at",
                    "source",
                    "content_excerpt",
                }
                context = [e.model_dump(mode="json", include=fields) for e in retrieval.evidence]
                data = {
                    "article_a": pair.article_a.model_dump(mode="json"),
                    "article_b": pair.article_b.model_dump(mode="json"),
                    "retrieved_reports": context,
                }
                meta = await self.provider.metadata(pair.model)
                if expected_digest and meta["digest"] != expected_digest:
                    raise LabError("comparison_model_changed")
                await before_generation(self.encoder)
                inference_started = time.perf_counter()
                response = await self.provider.chat(
                    LLMRequest(
                        model=meta["name"],
                        messages=[
                            LLMMessage(role="system", content=SYSTEM),
                            LLMMessage(role="user", content=json.dumps(data, ensure_ascii=False)),
                        ],
                        response_schema=prediction_schema(retrieval),
                        temperature=self.provider.temperature,
                        max_tokens=self.provider.max_tokens,
                    )
                )
                result.timing["inference_ms"] = response.latency_ms or 0
                result.model_digest = response.model_digest
                result.usage = response.usage.model_dump()
                if response.model_digest != meta["digest"]:
                    raise LabError("model_changed")
                prediction = Prediction.model_validate_json(response.content)
                validate_citations(prediction, retrieval)
                result.status = "SUCCESS"
                result.prediction = prediction.prediction
                result.explanation = prediction.explanation
                result.uncertainty = prediction.uncertainty
                result.evidence_ids = [c.evidence_id for c in prediction.citations]
                result.citations = prediction.citations
                result.citation_validation = "IDENTIFIERS_AND_QUOTES_VALID"
                if retrieval.evidence and not prediction.citations:
                    result.warnings.append("retrieved_context_not_cited")
                if retrieval.status == "NO_EVIDENCE":
                    result.warnings.append("no_evidence_answer_uses_input_articles_only")
        except (LabError, LocalModelError, ValidationError, TimeoutError) as exc:
            result.error = (
                "invalid_structured_prediction"
                if isinstance(exc, ValidationError)
                else str(exc) or "inference_timeout"
            )
            result.prediction = None
            result.explanation = ""
            result.evidence_ids = []
            result.citation_validation = "REJECTED" if "citation" in result.error else "NOT_RUN"
        if inference_started is not None and not result.timing["inference_ms"]:
            result.timing["inference_ms"] = (time.perf_counter() - inference_started) * 1000
        result.timing["total_ms"] = (time.perf_counter() - start) * 1000 + (
            enc.latency_ms if prepared else 0
        )
        return result

    async def compare(self, pair: Pair) -> Comparison:
        prepared = await self.encoder.pair(pair.article_a, pair.article_b)
        meta = await self.provider.metadata(pair.model)
        a = await self.classify(
            pair.model_copy(update={"inference_mode": "LLM_WITHOUT_RAG"}), prepared, meta["digest"]
        )
        b = await self.classify(
            pair.model_copy(update={"inference_mode": "LLM_WITH_RAG"}), prepared, meta["digest"]
        )
        changed = a.prediction != b.prediction if a.status == b.status == "SUCCESS" else None
        return Comparison(without_rag=a, with_rag=b, prediction_changed=changed)


def validate_citations(prediction: Prediction, retrieval: Retrieval) -> None:
    ledger = {item.evidence_id: item for item in retrieval.evidence}
    seen = set()
    for citation in prediction.citations:
        if citation.evidence_id not in ledger or citation.evidence_id in seen:
            raise LabError("unsupported_or_duplicate_citation")
        if citation.quote not in ledger[citation.evidence_id].content_excerpt:
            raise LabError("unsupported_citation_quote")
        seen.add(citation.evidence_id)


def prediction_schema(retrieval: Retrieval) -> dict:
    """将可引用标识符约束到实际证据，不放松输出后的校验。"""
    schema = Prediction.model_json_schema()
    if retrieval.evidence:
        schema["$defs"]["Citation"]["properties"]["evidence_id"]["enum"] = [
            item.evidence_id for item in retrieval.evidence
        ]
    else:
        schema["properties"]["citations"]["maxItems"] = 0
    return schema
