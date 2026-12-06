# Implemented Event Lab architecture

```mermaid
flowchart TD
 U[User article pair] --> UI[Existing vanilla frontend: Event Lab page]
 UI --> API[FastAPI typed lab router: bounded concurrency]
 API --> E[Existing BGE-M3: tokenize, chunk, normalize]
 E --> S[Cosine and training-fitted baseline]
 E --> Q[Existing Qdrant client: separate versioned corpus]
 C[Permitted authored corpus] --> E
 Q --> B[Deduplicate, time filter, attributed text budget]
 API --> N[Pair-only prompt]
 B --> R[Pair plus untrusted evidence prompt]
 N --> O[Self-hosted Ollama Qwen3]
 R --> O
 O --> V[Pydantic and deterministic citation ID/quote validation]
 V --> UI
 EV[Split-aware resumable evaluator] --> E
 EV --> N
 EV --> R
 EV --> M[Failure-inclusive metrics and error analysis]
 PG[PostgreSQL: existing API readiness/storage] --> API
 OLD[Existing ingestion, HDBSCAN, event continuity, ADK/MCP] -. preserved .-> API
```

BGE-M3 is embedded in the API/CLI process, not a new embedding network service. Qdrant remains the vector database. Postgres is initialized for the existing application; the lab adds no relational schema and does not write pair predictions there. Predictions are returned to users or written only by the explicit evaluation runner.

The new lab is additive. Original semantic retrieval, cross-lingual pipeline matching, LLM verification, event continuity and the read-only ADK/MCP agents retain their existing implementations. The lab's three-way labels and Ollama service do not replace pipeline labels or route existing agents to an untested model. Only the shared legacy LLMClient gains an explicitly selected local provider branch.
