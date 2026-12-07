# CS6120 evaluation protocol and evidence

> December 7 update: all 560 reviews are submitted; 497 pairs are approved and 3 rejected, with no unresolved disagreements. The new grading release is implemented but awaits deployment approval; formal evaluation has not started. See [current verification and execution gate](CS6120_GRADING_RELEASE.md). Earlier results below are historical.

## Current evidence boundary

There is no 300–500-pair human-reviewed dataset yet. The newly generated 500 real pairs have provisional suggestions only; annotation progress is persisted separately. Do not compute or present model accuracy against these suggestions as human-grounded performance. A future full run is blocked on completed review/adjudication and sufficient local compute.

The prior actual Qwen3-4B experiment used six **authored fictional** test pairs and nine separate training pairs. These historical results are preserved in `docs/upgrade/evidence`, with complete predictions/configuration. The dashboard labels their provenance and date explicitly. Non-RAG: 5/6 correct, accuracy 0.8333, macro-F1 0.8222. RAG: 4/6 correct, accuracy 0.6667, macro-F1 0.5556. RAG introduced one regression and no correction; both modes confused a satellite launch with its later first-transmission milestone. This is functional smoke evidence, not a meaningful real-news benchmark or proof of improvement.

The dashboard recomputes accuracy, macro-precision/recall/F1, per-class scores, invalid-output rate, confusion matrices and measured inference/retrieval timing from actual records. The existing evaluator now writes the additional metrics too. Failed predictions remain in denominators. Recorded, completed, failed, skipped and (when the manifest supplies an expected size) not-yet-recorded predictions are distinguished. Historical files are never overwritten to retrofit results.

The fresh December 5 browser run used a real unreviewed English/Chinese pair: both local modes completed and returned SAME_EVENT; ID/quote checks passed. It is a functional smoke, not an accuracy measurement. The retrieved report concerns a different event and the answer retains unverified entity/date wording. Earlier memory, context-budget and timeout failures are preserved in the [final report](CS6120_FINAL_REPORT.md). Prompt/resource fixes changed the execution configuration; historical and new timings must not be pooled as a controlled benchmark.

## Human review and frozen splits

1. Review `/annotation` with authenticated reviewer accounts. Open both original article links, correct suggestions, approve only adequately supported labels and reject unusable/ambiguous inputs. FOLLOW_UP_EVENT requires distinct linked developments, not merely topic overlap.
2. Export approved JSON, preserving reviewer/version/timestamps. Use a second reviewer/adjudication step for ambiguous pairs; a single review is not agreement measurement.
3. Convert with `scripts.cs6120_reviewed`; retain its overlap report and original JSON. The loader checks event-group and near-duplicate article overlap across splits. Split membership is preassigned by reserved linked-page groups; manually check broader event-chain overlap before freezing the final test set.
4. Freeze dataset, corpus, encoder identity, model digest, instructions and generation settings. Any change creates a new output directory. Do not tune prompts on the final test set. Validation/test counts can change after rejected examples; report actual counts/class balance.

## Paired experiment commands

Using the `lab` helper in [deployment instructions](CS6120_DEPLOYMENT.md), stop only the lab API while running offline evaluation to avoid loading another BGE model:

```sh
lab stop api
lab run --rm -T --no-deps api python -m scripts.event_lab evaluate \
  --dataset /app/.runs/event-lab/cs6120/reviewed.jsonl \
  --output /app/.runs/event-lab/cs6120/evaluation \
  --model qwen3:4b --split test --top-k 3 \
  --modes LLM_WITHOUT_RAG LLM_WITH_RAG --include-undated
# Exact same command plus --resume resumes unchanged settings and skips saved rows.
lab up -d api
```

No fitted embedding artifact is required when only the two LLM modes are selected. If including EMBEDDING_BASELINE, use a separate training split and run `fit`; never fit thresholds on the reviewed test rows. The synthetic baseline remains separately available for its original purpose.

Both LLM modes receive the same pair, instructions, model digest, output schema and generation limits. RAG adds ranked evidence; native citation schema permits only IDs actually retrieved (or no IDs without evidence), then deterministic post-validation remains strict. Time/Top-K/context settings and code/data/model hashes are frozen. Optional include-undated changes the temporal assumption and must be recorded in the report.

Outputs: append-only `predictions.jsonl`, `evaluation_config.json`, `metrics.json`, `confusion_matrix.csv`, `evaluation_summary.md` and `error_analysis.md`. The dashboard additionally classifies paired outcomes as both correct, both incorrect, RAG correction and RAG regression. Timing is measured wall time; cold model loading and shared-host contention matter. No calibrated confidence or retrieval relevance metrics are invented.

Run a small reviewed validation smoke set first, then the full frozen test set. A 300–500-pair CPU comparison requires 600–1,000 generations and potentially many hours. Do not claim completion from mocked tests. Random-context controls and Top-K=10 are optional and not implemented; the current validated Top-K choices are 1/3/5. Additional ablations require separate frozen runs and sufficient compute.

## Human-review-gated automatic evaluation (December 5 preparation)

The active ledger remains **500 pending / zero approved**. `scripts.cs6120_acceptance check` was executed on that ledger and returned BLOCKED with explicit missing review/class/split requirements. No candidate was auto-approved and no human-reviewed score was generated.

The ready-to-run watcher is:

```sh
bash scripts/cs6120_evaluate_when_ready.sh professor-final-v1
```

Start it from a normal Terminal in the project directory when ready to leave the machine running. It is not installed as a background service or silently running now. It polls every 30 seconds until all 500 rows are terminal (approved/rejected), at least 300 are approved, all three classes and validation/test splits are present, and every approved row has reviewer/timestamp attribution. More balanced per-class review and adjudication remain a human research responsibility; the gate does not establish annotation quality or agreement.

Once ready, it takes a consistent SQLite backup, converts **approved-only** rows through the existing reviewed-data converter, validates the dataset, freezes dataset/corpus SHA-256 provenance, stops only the course API, and runs both LLM modes on the test split using the existing resumable evaluator. It restores the API on normal exit/error. Temperature/model/output/context remain identical between modes and keep-alive is forced to zero for both to avoid model warm-up ordering bias. The selected model is the existing qwen3:4b; current private configuration routes it to verified native Metal. No paid provider is invoked.

Outputs live privately under `.runs/cs6120/acceptance-professor-final-v1/`. Reuse the same run name to resume the **same frozen dataset/configuration**, not newly edited labels. Changed corpus/dataset hashes are rejected; a different adjudicated dataset requires a new run name. The duplicate-watcher lock fails closed; after a crash, verify no evaluator is active and restore the course API before manually clearing a stale `.watching` directory. Do not run this watcher during a public demo/tunnel or concurrent indexing. Save transient browser analysis results before the API stops.

Freeze/resume, incomplete-review gates and mutation rejection have automated regression coverage. Running the gate against the real pending ledger is verified; automatic transition and full model evaluation on a completed human ledger remain unexecuted because that data does not yet exist. The frozen snapshot includes private reviewer attribution and must not be committed.

Before interpreting final scores, inspect broader event-chain leakage across splits, adjudicate disagreements and document annotator expertise/language support. Report actual failed predictions, per-class precision/recall/F1, confusion matrices, RAG improvements/regressions, latency and uncertainty with the dataset provenance. The existing authored baseline is not a substitute for a fitted/reviewed real-data baseline.

See [the native benchmark](CS6120_LATENCY_BENCHMARK.md) for limited latency experiments. A faster model does not resolve the observed Discovery follow-up failure or establish that RAG improves accuracy.

## Final-delivery protocol update

The final developer configuration is `action-before-label-v3`, Qwen3-4B Q4, context **16,384**, batch 64, seed 42, temperature 0, maximum output 1,024, Top-K 3 and context byte upper bound 2,048. Both modes use identical settings. The selected formal protocol is saved privately as `.runs/cs6120/frozen-protocol.json`, with a shareable copy in `docs/cs6120-evidence/frozen-protocol.json`. Formal keep-alive is **0 for both modes**; interactive keep-alive is 300. Prompt, model, encoder, corpus and all compared generation settings are checked before formal evaluation. A mismatch aborts instead of silently changing the experiment.

The runner requires that protocol file. Do not overwrite it after inspecting held-out outcomes. A future change needs a separately declared experiment/version. Code/dataset/model/configuration hashes also prevent incompatible resume. The candidate ledger remains unchanged; `scripts.cs6120_development` transitively quarantines previously exposed articles and linked event chains to validation when creating the approved snapshot. The loader still checks cross-split article/near-duplicate leakage. Human reviewers must identify broader chains that heuristic links miss.

The six development examples were explicitly exposed before this protocol was frozen. Final v3 real local execution completed twelve predictions with valid structured outputs/ID/quote checks. Discovery was UNRELATED without RAG and FOLLOW_UP with RAG; the earlier SAME/SAME failure and the v2 context rejections are retained. These are unreviewed development observations, **not final accuracy or evidence of general RAG improvement**. Do not combine their labels with authored smoke truth to manufacture scores.

Independent annotations now use the three-person workflow and explicit owner adjudication described in the team guide. JSON/CSV approval exports are not a substitute for the private independent vote/adjudication ledger. The frozen snapshot retains that ledger. Per-reviewer overlap kappa stays unavailable until real reviews exist.

The evaluator also writes `paired_comparison.json` with both-correct, both-incorrect, RAG-corrects and RAG-regresses counts, retaining errors as incorrect. It does not make significance claims from small samples. Optional random-context and learned embedding-only controls remain outside the completed primary-study infrastructure; do not describe them as completed experiments.
