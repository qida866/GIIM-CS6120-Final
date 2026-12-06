# CS6120 local inference benchmark — December 5, 2026

Native Apple Metal acceleration is now verified on this Mac (Apple M5 Pro, 48 GB RAM). The working course API uses the existing **qwen3:4b Q4_K_M** weights through a separate loopback-only Ollama 0.40.19 process on port 11436. The model digest is `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`. Original GIIM services and the CPU fallback container remain intact.

## Method and scope

`scripts.cs6120_benchmark_fixture` captures the actual LabService prompts and real BGE-M3/Qdrant evidence for three licensed, **unreviewed** article pairs. `scripts.cs6120_benchmark` replays these six frozen prompts through the production provider and strict prediction/citation validator. Model generation is real; no commercial API is used. The recorded fixture hash, model digests, settings and grouped observations are in [latency-benchmark.json](cs6120-evidence/latency-benchmark.json). Private raw measurements remain under `.runs/cs6120/bench-*`.

Every configuration uses temperature 0, seed 42, maximum 1,024 output tokens and identical settings for RAG and non-RAG. Each mode gets its own explicit model unload before a cold request and one immediate warm repeat. Frozen-prompt timings exclude BGE loading, encoding and retrieval; do not describe them as full application latency. This small sequential experiment is not a statistical benchmark, and hardware/runtime or quantization changes can affect generation even at temperature 0.

## Observations

| Configuration | Completed strict-valid outputs | Observed limitations |
|---|---:|---|
| Docker CPU 4B, 8,192 context, batch 64 | 1 | 107.63 s for the first non-RAG cold request; later HTTP 500 and runner killed. CPU run stopped. |
| Native Metal 4B Q4, 8,192/16,384 context, batch 64/256 | 48/48 | Three pairs × two modes × two repeats × four settings. Stable labels, not evidence of label correctness. |
| Native Metal 4B Q4, 4,096 context | 0 model calls | 24 preflight rejections by the conservative context guard; no truncation or weakened guard. |
| Native Metal 4B thinking-2507 Q8, 8,192/batch 64 | 12/12 | Slower on these prompts; no demonstrated quality improvement. |
| Native Metal 8B Q4, 8,192/batch 64 | 8/12 | Four RAG outputs rejected for unsupported or duplicate citations. Not selected for the demo. |

The original CPU observations of 82.5 s non-RAG and 129.7 s RAG are preserved historical runs, not a matched controlled speedup experiment. The new CPU run showed substantial generation time and memory pressure: a killed runner, a roughly 1.1 GiB KV cache and model/compute allocations near the 4 GiB container cap. Merely keeping the CPU model warm did not resolve that failure.

For the selected native **8,192 context / batch 64** setting, the three frozen-prompt timings were:

| Mode | Cold generation wall time (s) | Warm generation wall time (s) |
|---|---|---|
| Non-RAG | 4.59, 3.02, 2.57 | 2.90, 1.66, 1.22 |
| RAG | 4.96, 4.21, 6.04 | 2.98, 2.60, 4.25 |

Batch 256 modestly reduced cold latency; 16,384 context showed little practical benefit here. Batch 64 keeps the existing generation setting while the much larger gain comes from native acceleration. Q8 was 2.13–6.74 seconds on these prompts. The Q8 trial uses a separately tagged thinking-2507 variant, so it is not a pure quantization-only ablation. No broader classification-quality preservation claim can be made without human labels.

## Actual browser end-to-end verification

After connecting the API to Metal, all six predictions from three live comparisons completed through real BGE-M3, Qdrant and Qwen. [Sanitized responses and timing](cs6120-evidence/browser-metal-comparisons.json) preserve the observations, including incorrect explanations.

| Candidate example | Non-RAG inference / total | RAG inference / total | Observed labels |
|---|---|---|---|
| Taipei Game Show, English/Chinese | 3.82 / 6.18 s | 3.55 / 9.93 s | SAME / SAME |
| Discovery launch then landing, English/French | 1.83 / 2.27 s | 2.75 / 14.17 s | SAME / SAME — semantic failure |
| Liu Xiaobo sentence vs Taiwan memorial incident, English/Chinese | 1.89 / 2.72 s | 4.81 / 11.45 s | UNRELATED / UNRELATED |

The live UI comparison runs modes in sequence and shares encoding; these timings are usability observations, not the independent cold/warm fairness experiment above. Retrieval took 4.01–10.98 s and remains a material part of end-to-end latency. The controlled bilingual model probe completed in 1.35 s (27 input + 17 output tokens).

**Quality limitation:** Discovery's distinct launch and landing were conflated. The non-RAG explanation incorrectly described both reports as landing; the RAG explanation treated the same mission as the same occurrence. Retrieved evidence included an unrelated Antares failure. The unrelated example also contains an unsupported date inference in its RAG explanation. Exact citation IDs/quotes passed; that does not validate every generated claim. These failures remain visible and the candidate ledger is unchanged. The earlier Travel Fair follow-up candidate was also labeled SAME in the frozen benchmark. Do not present an all-three-class accuracy success.

## Reproduction and rollback

Start native Ollama from the normal macOS user session using the private `Start Native Qwen.command`, or the updated Desktop launcher. `scripts/cs6120_native.sh` reuses the loopback service, checks the pinned version and does not download models. The current private API override matches `compose.cs6120.metal.yml`: GPU `-1`, context 8192, batch 64, keep-alive 300 seconds, and retained BGE embeddings. Confirm actual inference from System Status. The native process must stay running.

Run frozen benchmarks one at a time, with indexing stopped, into a **new** output directory:

```sh
docker exec giim-event-lab-api-1 python -m scripts.cs6120_benchmark run \
  --fixture /app/.runs/event-lab/cs6120/benchmark-fixture.json \
  --output /app/.runs/event-lab/cs6120/bench-new-run \
  --contexts 8192 --batches 64 --repeat 2 --rows 6 --keep-alive 300
```

Use the recorded settings/digests when reproducing alternatives. Full reviewed evaluation uses keep-alive 0 for **both** modes to remove order-dependent model warm-up advantage. The private `override-cpu-before-metal.json` preserves the earlier CPU configuration; restore it deliberately and recreate only the course API if native inference becomes unavailable. Do not silently fall back to a paid provider or label CPU latency as GPU performance.

## Final delivery: context and action-first output

The final `action-before-label-v3` instructions/schema describe the input actions before selecting a class. The initial verbose v2 prompt at context 8,192 produced two conservative context rejections among twelve development requests; these remain in `development-v2-failures.json`. No budget guard or citation validator was weakened.

Context **16,384** is now selected for both modes, using the same Q4 weights/batch/temperature/seed. This context had already passed the frozen-prompt benchmark above. The final six real development comparisons completed **12/12 valid predictions**. Observed non-RAG inference: 7.390, 3.529, 3.177, 3.203, 2.033, 2.447 seconds; RAG: 5.139, 4.018, 6.116, 4.263, 2.614, 4.404 seconds. Retrieval: 5.105, 7.604, 10.823, 4.857, 5.644, 13.064 seconds. First generation includes context/model loading; later requests are warm, but inputs differ, so these are usability measurements rather than a controlled latency comparison.

The earlier 8,192/batch-64 benchmark remains the controlled cold/warm baseline; do not relabel those timings as the final prompt. Current GPU runtime observed 100% reported residency, including 5,001,361,489 resident bytes at 16,384 context. A protected HTTPS model probe took 0.913 s; a later browser probe took 0.311 s. These tiny fixed-prompt probes are not pair-classification latency.

Quality remains imperfect. Discovery is now FOLLOW_UP with RAG but UNRELATED without RAG. The original SAME/SAME failure is preserved. Candidate labels remain unreviewed, so strict validity/reliability does not establish classification accuracy or quality preservation over the whole dataset.
