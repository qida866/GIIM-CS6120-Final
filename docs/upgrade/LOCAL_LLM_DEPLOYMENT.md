# Self-hosted foundation model

The lab uses the existing typed GIIM LLM interface with an explicit Ollama adapter. Existing `LLM_PROVIDER=deepseek` behavior is preserved for the old application; the isolated lab stack sets `LLM_PROVIDER=ollama` and clears remote API keys. The lab service itself always selects Ollama. No cloud fallback exists.

## Runtime selection and observed hardware

Development host: Apple M5 Pro, 18 CPU cores, 48 GB unified memory, macOS arm64. Docker has approximately 7.75 GiB, shared with existing applications. Do not allocate the host's full memory to Docker or stop unrelated applications just to run this demo.

Native Ollama 0.40.19 loaded Qwen3-8B metadata but generation failed HTTP 500 with `failed to create command queue` / Metal buffer allocation errors. Explicit `num_gpu=0` did not resolve that native failure. Hardware support advertised by an OS is not proof of successful inference.

The supported fallback is the official `ollama/ollama:0.40.19` CPU container and Qwen3-4B Q4_K_M (4.0B parameters; downloaded artifact about 2.50 GB). A direct real generation succeeded in 6.38 s: 18 prompt tokens, 10 generated tokens. This is a readiness probe, not an application benchmark. Subsequent application and evaluation evidence is recorded in FINAL_IMPLEMENTATION_REPORT.md.

The CPU overlay bounds memory to 4 GiB, CPUs to four, parallelism to one, and loaded models to one. Prefill batch size is 64 to reduce peak memory. The pinned runtime's llama-server prompt cache is disabled with `LLAMA_ARG_CACHE_RAM=0`: a longer run otherwise triggered an observed cgroup OOM kill. This is separate from the model's active KV context. Model generation shares hardware with BGE-M3; do not run multiple evaluations or unrelated heavyweight test suites concurrently. The container limit is not a guarantee that the entire stack fits every machine.

## Configuration

| Variable | Default / behavior |
|---|---|
| `OLLAMA_BASE_URL` | Trusted local HTTP origin only; CPU overlay uses `http://ollama:11434` |
| `OLLAMA_MODEL` | `qwen3:8b`; CPU overlay selects `qwen3:4b` |
| `OLLAMA_ALLOWED_MODELS` | Explicit local tag allowlist; CPU overlay limits to 4b |
| `OLLAMA_NUM_GPU` | -1 runtime selection; 0 CPU |
| `OLLAMA_BATCH_SIZE` | 64; validated 1–512 |
| `OLLAMA_CONTEXT_LENGTH` | 8192; validated 2048–16384 |
| `LLM_MAX_OUTPUT_TOKENS` | 1024, bounded to 2048 |
| `LLM_TIMEOUT_SECONDS` | 120; allowed 1–300 |
| `LLM_TEMPERATURE` | 0 for paired evaluation |

Generation uses seed 42, `think=false`, native JSON schema, no streaming, and records model digest before/after inference. Hardware/runtime differences can still change outputs despite a fixed seed. A catalog health check verifies model availability, not the quality of its next response. Real inference must be tested separately.

Only 429/502/503/504 receive one short jittered retry, inside the overall deadline. Timeouts are not replayed because generation might still be running. Unexpected model output, unknown citations, wrong labels, empty/truncated generation and digest changes fail closed. No hidden reasoning is returned. Usage is actual runtime counts when present, otherwise null; local inference has no paid API charge, but uses hardware and electricity.

## Licenses and references

Qwen3 weights use Apache-2.0; retain applicable notices when redistributing. Ollama software and BGE-M3 have their own upstream licenses. None grants rights to publisher articles. This change does not replace the repository's existing license.

- [Official Qwen3-4B registry](https://ollama.com/library/qwen3:4b)
- [Qwen3-8B license](https://huggingface.co/Qwen/Qwen3-8B/blob/main/LICENSE)
- [Ollama native chat API](https://docs.ollama.com/api/chat)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Ollama release](https://github.com/ollama/ollama/releases/tag/v0.40.19)

Use END_TO_END_DEPLOYMENT.md for reproducible startup. Downloading weights needs network access; running the lab needs neither a remote LLM endpoint nor a paid API key.

## Final memory observation

The saved 18-prediction evaluation completed with zero OOM counters, but a later audit after the successful browser run found one OOM-kill event. The daemon remained available and a short real generation recovered in 3.51 seconds. The exact cause is unresolved; shared Docker VM pressure is possible. Do not infer sustained stability from catalog health or the successful evaluation. Establish memory headroom and verify a sustained workload before unattended use. The recovery probe unloaded its model afterward. See [the final report](FINAL_IMPLEMENTATION_REPORT.md) for evidence and scope.
