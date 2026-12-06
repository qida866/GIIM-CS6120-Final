# Modular 5–10 minute presentation and speaker notes

No more specific course duration was found in the available project instructions. The 5-minute version uses slides 1–7; the 10-minute version adds deeper demo/error-analysis discussion.

| Slide | Time | Content | Speaker notes |
|---|---:|---|---|
| 1 Research question | 30s | Cross-lingual News Event Relationship Classification Using RAG | We ask whether multilingual retrieved context changes pair-classification performance; we do not assume it improves accuracy. |
| 2 Three relations | 40s | Same occurrence, distinct directly linked development, unrelated events | Explain main actions versus shared topic. Translation is not a follow-up; a different milestone can be. |
| 3 Corpus and labels | 45s | 14,887 indexed real articles; 33 languages; 500 candidates | Separate retrieval scale from evaluation labels. Missing dates and uneven language coverage matter. Human annotation is unfinished until the actual gate passes. |
| 4 Architecture | 45s | Input → BGE-M3 → Qdrant → attributed text → Qwen → structured validation | Vectors select text; raw vectors are not inserted as language context. Non-RAG omits retrieval. Both use the same self-hosted model. |
| 5 Live demonstration | 90s | Overview → Corpus → Event Lab → evidence link → model probe | Use the exact demo guide; mention asynchronous jobs, warm/cold latency and missing-date warnings. Never pretend a recorded output is live. |
| 6 Experimental evidence | 45s | Paired frozen study; historical smoke only until review completes | Historical six authored examples: non-RAG 5/6, RAG 4/6. This is not the final real-news result. Show failures and provenance before scores. |
| 7 Limitations/conclusion | 45s | Semantic errors, candidate bias, retrieval noise, temporary hosting | Valid citation IDs do not prove generated claims. This project demonstrates an integrated NLP experiment, not a new foundation model. |
| 8 Optional annotation detail | 60s | Blind assignments, overlap, adjudication, kappa | No automatically approved labels; use separate reviewer accounts and preserve disagreements. |
| 9 Optional error analysis | 60s | Discovery failure and later development revisions | Retain the original error. Prompt improvements used exposed development examples; do not claim held-out generalization. |
| 10 Optional reproducibility | 45s | Model/prompt/corpus hashes, resumable records, private source | Freeze before test. Failures remain in denominators. Account/password files and raw databases stay out of source delivery. |

## Likely questions

- **Why BGE-M3?** Existing GIIM multilingual encoder, versioned 1024D normalized vectors; multilingual alignment supports cross-language retrieval. We use its dense mode, not every capability from its paper.
- **Why Qdrant?** Existing cosine vector index and metadata filtering support versioned corpus identity, timestamps and per-article exclusion.
- **Why self-host Qwen?** Reproducible local weights, controlled generation settings, privacy and no paid API dependency for these experiments. Resource limits and model errors remain real.
- **How do embeddings work?** The transformer maps text chunks to vectors; normalized pooling yields article representations. Cosine similarity is a retrieval signal, not a three-class event label.
- **How is context added?** Retrieved excerpts with IDs and metadata become JSON/text in the same model request. Annotation labels and rationales are excluded.
- **Why 10,000+ articles?** The professor required a substantial retrieval corpus separate from several hundred labeled evaluation pairs. Size does not establish relevance or global coverage.
- **How do you avoid leakage?** Input/near-duplicate retrieval exclusion, event-aware split checks, development quarantine, human labels, frozen protocol and immutable resume configuration. Unknown broader chains remain a limitation.
- **Is comparison fair?** Identical model digest, prompt, parser and generation parameters; the deliberate difference is eligible retrieved text. Report retrieval cost and include failed outputs. Formal mode uses the same cold-loading policy for both.
- **Why can RAG fail?** Nearest neighbors may be topically related rather than the same event, missing dates weaken eligibility, and generation can over-weight distracting context.
- **What did you learn?** NLP systems need data provenance, semantic error analysis and reproducible comparison as well as working inference and UI.
- **What are the actual team contributions?** Confirm them from completed human work; the report does not invent assignments as completed contributions.

## Backup

Use the delivery package's **recorded** responses, screenshots, historical confusion matrix and reports. State their timestamp/configuration. If the tunnel or model is unavailable, explain the error and show the recorded example; do not click a fake inference button or hide a failure. The original Discovery failure remains available for discussion even if a later development run classifies it correctly.
