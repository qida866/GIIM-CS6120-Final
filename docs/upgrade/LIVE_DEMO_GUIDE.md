# Live demo guide

Start the isolated stack using END_TO_END_DEPLOYMENT.md. On a small Docker VM, finish offline evaluations before starting the API. Check `/api/v1/ready` and `/api/v1/event-lab/health`; model catalog availability alone is not an inference guarantee.

1. Open `http://127.0.0.1:18005/event-lab` and select **bridge-SAME_EVENT**. Explain that the English/Chinese reports are explicitly fictional inputs, while the output is computed live.
2. Click **Inspect encoding**. Identify BGE-M3, 1024 dimensions, tokenizer counts, chunks and actual cosine similarity. Explain why semantic similarity is not a calibrated event probability.
3. Choose **Compare both LLM modes** and click **Analyze pair**. Allow up to five minutes; CPU generation can take tens of seconds per mode. The UI prevents a second request while busy.
4. Compare the predictions, explanation, uncertainty and latency. Both modes use the same Qwen model digest and decoding settings. An unchanged answer does not show RAG is useless; a changed answer does not show improvement.
5. Inspect retrieved Chinese/English evidence, dates, sources, scores, excerpts and Cited/Not cited flags. The model gets text, not numerical vectors. Discuss the irrelevant third excerpt in the recorded bridge example and why retrieval score alone is insufficient.
6. Select a **FOLLOW_UP_EVENT** example and explain the difference between a collapse and a later investigation. Use the recorded evaluation artifact if time does not permit another slow live generation; label it as recorded evidence.
7. Inspect an **UNRELATED_EVENT** example and the scalar baseline. The training-fitted thresholds can fail on multilingual pairs; do not adjust them during the demonstration.
8. Show structured errors with an invalid input or too-small context budget. Unsupported citations are rejected, not quietly deleted from an otherwise successful answer. Avoid stopping unrelated services to demonstrate failure.
9. Review the measured evaluation report and retained failures. State that the tiny authored set is a functional test, not independent accuracy evidence or research novelty.

The JSON export button creates an analysis file in a normal browser. The in-app browser's download event was not observed in automation; confirm download support before relying on it in a live talk. Evaluation files provide an independently verified export path.

Presentable accomplishments: self-hosted open-weight structured inference, multilingual encoder transparency, real versioned vector retrieval, deterministic source-reference validation, bounded serving, reproducible failure-inclusive evaluation and preservation of an existing application/agent suite. Do not claim semantic truth verification, production reliability, native GPU success, global language coverage, fine-tuning or an established RAG quality improvement.
