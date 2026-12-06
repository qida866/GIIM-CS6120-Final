"""实验输入、证据与输出契约；禁止隐式额外字段。"""

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Label(str, Enum):
    SAME_EVENT = "SAME_EVENT"
    FOLLOW_UP_EVENT = "FOLLOW_UP_EVENT"
    UNRELATED_EVENT = "UNRELATED_EVENT"

    @classmethod
    def _missing_(cls, value: object) -> "Label | None":
        return cls.UNRELATED_EVENT if value == "UNRELATED_EVENTS" else None


class Article(Strict):
    text: str = Field(min_length=1, max_length=6000)
    title: str = Field(default="", max_length=200)
    language: str = Field(default="unknown", pattern=r"^[a-z]{2,8}(?:-[a-z]{2,8})?$")
    published_at: datetime | None = None
    article_id: str | None = Field(default=None, max_length=120)

    @field_validator("published_at")
    @classmethod
    def timezone_required(cls, value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            raise ValueError("Use an ISO timestamp with timezone")
        return value


class Pair(Strict):
    article_a: Article
    article_b: Article
    model: str | None = Field(default=None, max_length=80)
    inference_mode: Literal["EMBEDDING_BASELINE", "LLM_WITHOUT_RAG", "LLM_WITH_RAG"] = (
        "LLM_WITH_RAG"
    )
    top_k: Literal[1, 3, 5] = 3
    context_budget: int = Field(default=2048, ge=256, le=4096)
    similarity_threshold: float = Field(default=0.25, ge=-1, le=1)
    languages: list[str] = Field(default_factory=list, max_length=5)
    sources: list[str] = Field(default_factory=list, max_length=5)
    as_of: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    since: datetime | None = None
    include_undated: bool = False

    @model_validator(mode="after")
    def dates(self) -> "Pair":
        for date in (self.as_of, self.since):
            if date and date.tzinfo is None:
                raise ValueError("Filters require timezone-aware dates")
        if self.since and self.since > self.as_of:
            raise ValueError("since must be before as_of")
        if any(
            a.published_at and a.published_at > self.as_of for a in (self.article_a, self.article_b)
        ):
            raise ValueError("Input articles must exist by the observation cutoff")
        if any(len(s) > 80 for s in self.sources + self.languages):
            raise ValueError("Filter value too long")
        return self


class Evidence(Strict):
    evidence_id: str
    article_id: str
    title: str
    language: str
    published_at: datetime | None
    source: str
    source_url: str | None
    retrieval_score: float
    content_excerpt: str
    rank: int
    license_url: str | None = None


class Citation(Strict):
    evidence_id: str = Field(max_length=160)
    quote: str = Field(min_length=1, max_length=1000)


class Prediction(Strict):
    explanation: str = Field(
        min_length=1,
        max_length=1200,
        description="Briefly state the main action in each input and their relationship. Do not reinterpret the inputs to justify a label.",
    )
    uncertainty: str = Field(min_length=1, max_length=600)
    prediction: Label
    citations: list[Citation] = Field(max_length=5)


class CorpusDocument(Article):
    article_id: str = Field(min_length=1, max_length=120)
    source: str = Field(min_length=1, max_length=100)
    source_url: str | None = Field(default=None, max_length=1000)
    published_at: datetime | None
    original_date: str | None = None
    license_url: str | None = None
    content_note: str = ""
    permission: Literal["authored_synthetic", "licensed", "public_domain"]
    provenance: str = Field(min_length=1, max_length=500)
    event_chain_id: str = Field(min_length=1, max_length=120)

    @field_validator("source_url")
    @classmethod
    def safe_url(cls, value: str | None) -> str | None:
        from urllib.parse import urlsplit

        if value:
            url = urlsplit(value)
            if (
                url.scheme not in {"http", "https"}
                or not url.hostname
                or url.username
                or url.password
            ):
                raise ValueError(
                    "Only public citation URL syntax is allowed; URLs are never fetched"
                )
        return value


class Encoding(Strict):
    model: str
    revision: str
    fingerprint: str
    dimension: int
    semantic_similarity: float
    input_tokens: list[int]
    chunks: list[int]
    latency_ms: float


class Retrieval(Strict):
    status: Literal[
        "SUCCESS", "NO_EVIDENCE", "UNAVAILABLE", "EMPTY_CORPUS", "BUDGET_EXCEEDED", "NOT_REQUESTED"
    ]
    evidence: list[Evidence] = Field(default_factory=list)
    context: str = ""
    context_token_upper_bound: int = 0
    context_token_count: int | None = None
    latency_ms: float = 0
    warnings: list[str] = Field(default_factory=list)
    corpus_fingerprint: str | None = None


class Result(Strict):
    request_id: str
    status: Literal["SUCCESS", "ERROR"]
    prediction: Label | None = None
    provider: str
    model: str
    model_digest: str | None = None
    inference_mode: str
    encoding: Encoding
    explanation: str = ""
    uncertainty: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    retrieved_evidence: list[Evidence] = Field(default_factory=list)
    retrieval_status: str
    context_token_upper_bound: int = 0
    citation_validation: str = "NOT_RUN"
    semantic_claim_verification: str = "NOT_PERFORMED"
    usage: dict | None = None
    warnings: list[str] = Field(default_factory=list)
    timing: dict[str, float]
    error: str | None = None


class Comparison(Strict):
    without_rag: Result
    with_rag: Result
    prediction_changed: bool | None
    note: str = "Changed does not mean improved; correctness requires an independent label."
