# Event relationship classification

**SAME_EVENT**: the same bounded occurrence, including translations and different reporting details.
**FOLLOW_UP_EVENT**: distinct developments directly connected in one chain (incident → investigation, announcement → implementation). The pair label is symmetric; it does not identify direction.
**UNRELATED_EVENT**: distinct incidents without that connection. Sharing an entity, topic or place is insufficient.

The system prompt asks the model to compare participants, primary action, time, location and progression. This is instruction-based LLM classification, not a newly trained participant/action extraction model. Existing GIIM matching constraints remain unchanged.

Modes:
- `EMBEDDING_BASELINE`: two scalar cosine thresholds, fitted only on the supplied training split with all three classes. No LLM or retrieved context.
- `LLM_WITHOUT_RAG`: two input articles only.
- `LLM_WITH_RAG`: same model, definitions and decoding plus bounded retrieved reports.
- `/compare`: reuse pair encoding, execute both LLM modes sequentially with the same checked model digest. Prediction changes are descriptive, not claims of improvement.

`POST /api/v1/event-lab/{encode,retrieve,classify,compare}` has typed OpenAPI contracts. `GET .../{health,models,examples}` provides local model catalog and clearly authored examples. `/docs` exposes the running schema. One active analysis per API worker; excess concurrent requests receive 429. The deployment fixes one worker. Overall operation deadline: 300 seconds.

Successful outputs contain the class, concise explanation, required uncertainty, model/digest/provider, actual embedding metadata, retrieval status/evidence, validated citation IDs/quotes, measured timings and runtime token usage when available. No fabricated confidence score or hidden chain of thought is returned. Errors retain diagnostics without presenting rejected explanations as successful answers. Comparisons preserve independent failures in each panel.

A Pydantic schema rejects extra fields, unsupported labels, missing explanation/uncertainty and malformed citations. Schema-constrained decoding supplements rather than replaces validation. Article content never triggers tools, URLs are never fetched, and the local model has no write or shell tool.

An explanation may still be wrong despite schema-valid output and exact quotes. Human review and a labeled evaluation set are needed. The existing ADK/MCP system remains separate and unchanged; this lab does not claim its multi-agent verifier ran on these predictions.
