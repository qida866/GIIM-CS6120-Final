# Natural language encoding and dense embeddings

The lab wraps GIIM's existing `EmbeddingClient`, retaining **BAAI/bge-m3**. It does not replace the ingestion pipeline's encoder. Verified local snapshot: `5617a9f61b028005a4858fdac845db406aefb181`.

1. Normalize title + text with Unicode NFKC and whitespace collapsing. Preserve language; do not translate Chinese into English.
2. Use the loaded BGE-M3 tokenizer to obtain actual token IDs. Reject empty text or more than 4096 tokens. API text limit is additionally 6000 characters/article; the existing HTTP body limit still applies.
3. Decode windows of 384 tokens, stride 320 (64-token overlap), and batch-encode with the existing Sentence Transformers model.
4. Require 1024 finite dimensions and nonzero norm, normalize each chunk, average chunk vectors and normalize the article vector.
5. Compute cosine similarity from actual normalized article vectors. Index corpus chunk vectors; query with the two article vectors.

The process-local cache holds at most 32 encoded articles and uses normalized text hashes. A single configured encoder instance is immutable for its process lifetime. The encoder fingerprint includes snapshot revision, model, dimension, chunk size/stride and normalization strategy. Qdrant collection names include both encoder and corpus fingerprints. A new snapshot creates a separate collection rather than mixing vectors.

`POST /api/v1/event-lab/encode` returns model/revision/fingerprint, dimension, actual token counts, chunk counts, encoding latency and cosine. It works independently of model generation. Context token upper bounds elsewhere are UTF-8 byte bounds, **not** BGE tokenizer counts and not claimed exact Qwen counts.

## What the quantities mean

- Lexical similarity measures shared spelling/strings. Deduplication uses a lexical heuristic.
- Dense embeddings represent learned semantic associations; their coordinates are not human-readable statements.
- Cosine similarity measures vector alignment. It is not a calibrated probability or proof of event identity.
- Two articles about an incident and its investigation can be very similar while describing different developments. Participants, action, time and location matter.
- RAG uses vector similarity to select natural-language excerpts. The LLM consumes those excerpts, not arrays of 1024 numbers.

Actual authored EN/ZH Cedar-collapse pair: 16/20 tokenizer tokens, one chunk each, dimension 1024, cosine approximately 0.771905. The fixture suite includes follow-up and unrelated pairs; see measured evaluation results for their scores. These examples demonstrate mechanics, not general multilingual accuracy. English/Chinese were exercised; Spanish/French inputs are accepted but not independently benchmarked.

Chunk averaging can lose temporal detail and overrepresent overlap. Dense-only retrieval can rank topically related but irrelevant stories highly. Long-text unit tests verify window boundaries and rejection; no long-document research benchmark is claimed. [BGE-M3 license](https://huggingface.co/BAAI/bge-m3/blob/main/LICENSE).
