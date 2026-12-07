# Cross-lingual News Event Relationship Classification Using Retrieval-Augmented Generation

> December 7 update: all 560 reviews are submitted; 497 pairs are approved and 3 rejected, with no unresolved disagreements. The new grading release is implemented but awaits deployment approval; formal evaluation has not started. See [current verification and execution gate](CS6120_GRADING_RELEASE.md). Earlier results below are historical.

CS6120 final engineering and academic report. Verified December 5, 2026 (some evidence timestamps are December 6 UTC). **Ready for team review; formal professor acceptance remains blocked by human annotation, formal evaluation and a separate-device check.** The previous engineering report and unsuccessful runs are preserved under `cs6120-evidence/history/` and the evidence files linked below.

## 1. Abstract

GIIM's course extension classifies pairs of multilingual news reports as the same occurrence, a directly linked follow-up, or unrelated events. BGE-M3 encodes text, Qdrant retrieves attributed multilingual context, and a self-hosted Qwen3-4B model generates a structured classification. Non-RAG and RAG use identical weights and generation settings. A full scan verifies 14,887 unique real indexed articles across 33 languages and 15,317 valid vectors. A protected web interface supports real inference and independent annotation of 500 candidate pairs. Twelve final development predictions completed with strict citation-ID/quote validation; semantic errors remain. No human-reviewed formal accuracy is claimed: independent labels and the paired held-out experiment are still pending.

## 2. Introduction

News reports can refer to one occurrence in different languages, describe later developments in an event chain, or merely share a topic. These distinctions matter for aggregation, event continuity and avoiding false merges. GIIM already provided ingestion, semantic retrieval, event matching and an Agent/MCP analyst. This extension isolates a reproducible pair-classification study and its data, model, review and deployment interfaces without replacing those existing systems.

## 3. Research question

**How does semantically retrieved multilingual news context influence the performance of a self-hosted large language model in cross-lingual event relationship classification?** The null possibility is no benefit or a degradation. Success of an API call or a correct source identifier is not equivalent to semantic correctness.

## 4. Background and related work

Chen et al.'s M3-Embedding supports multilingual text representation and several retrieval modes; this implementation uses its dense embeddings [1]. Lewis et al. combine parametric generation with retrieved non-parametric information [2]; this project uses text-context augmentation, not their joint training procedure. The Qwen3 report describes a multilingual model family with thinking/non-thinking modes [3]. Here, a fixed local non-thinking configuration supports controlled experiments. Qdrant stores/searches vectors [4], while Ollama serves the local quantized weights. Applying these established components does not establish novel model architecture or state-of-the-art results.

## 5. Event relationship definitions

- **SAME_EVENT:** the same bounded occurrence and main action, with compatible participants, location and event time. Different wording, language or publication time is insufficient to make a new occurrence.
- **FOLLOW_UP_EVENT:** distinct directly linked developments, consequences, responses or resolutions within an event chain. The pair relation is symmetric; order of the input articles is irrelevant.
- **UNRELATED_EVENTS:** no established direct event relationship. Shared people, organizations, locations or topics alone are insufficient. The API's canonical spelling is `UNRELATED_EVENT`; it accepts the plural alias.

Reviewers may select **UNSURE**; this is an annotation state, not a fourth model class or approved evaluation label.

## 6. Dataset and corpus

The isolated course corpus uses the attributed Fumika/Wikinews-multilingual snapshot [5], not private publisher feeds from the original GIIM database. Import checks original edition URLs, minimum usable content, duplicate URLs and normalized content hashes. The declared snapshot license is CC BY 2.5; edition-specific terms and source histories remain relevant. No media/paywalled HTML is redistributed in this delivery.

The [full scan](cs6120-evidence/corpus-final-indexed.json), at `2026-12-06T05:35:32.041671+00:00`, verifies:

| Quantity | Actual value |
|---|---:|
| Unique stored / unique indexed articles | 14,887 / 14,887 |
| Total / valid dense vectors | 15,317 / 15,317 |
| Indexed languages / Wikinews editions | 33 / 33 |
| Coverage / missing article IDs | 100% / 0 |
| Duplicate indexed leads / unsafe or missing original URLs | 0 / 0 |
| Unknown or unparsed publication dates | 9,663 |
| Candidate pairs / cross-lingual pairs | 500 / 484 |
| Actual human-approved pairs at delivery | 0 |

The 430 extra vectors are chunks, not independent articles. Parsed dates span the historical snapshot; it is not a live/global coverage claim. Counts/distributions come from PostgreSQL and Qdrant, not fabricated UI fixtures. Candidate suggestions are 167 SAME, 167 FOLLOW_UP and 166 UNRELATED, with heuristic bias and ambiguous cases; these are not final class counts. See [dataset documentation](CS6120_DATASET.md).

## 7. Annotation methodology

Qida Wang, Junnan Ye and Dongbi Jin are confirmed reviewers. Their workloads are 187, 187 and 186 assignments, with 60 pairs independently reviewed twice (20 per reviewer pair). The UI hides automatic suggestions and other votes, supports UNSURE, drafts, keyboard shortcuts, resume and optimistic version checks. Only after every assigned review is submitted does a pair enter owner adjudication. Explicit decisions and rationales create approved/rejected states; no automatic approval occurs.

The SQLite ledger retains identities, timestamps, revisions, independent votes and adjudications. Approved-only CSV/JSON exports preserve provenance. Pairwise Cohen kappa and percent agreement exclude UNSURE from the three-class calculation and remain null when not estimable. At delivery there are no human votes or agreement estimates. The 20-pair overlaps are small and do not guarantee representative label quality. Language competence, inaccessible originals and disagreements require actual human judgment.

## 8. System architecture

```mermaid
flowchart LR
  W[Licensed Wikinews snapshot] --> P[PostgreSQL course corpus]
  P --> E[BGE-M3 chunk encoding]
  E --> Q[Versioned Qdrant collection]
  U[Authenticated web user: article A + B] --> A[FastAPI bounded analysis job]
  A --> B[BGE-M3 pair representations]
  B --> Q
  Q --> R[Temporal / input / duplicate filtering]
  R --> T[Bounded attributed text]
  A --> N[Non-RAG: input articles only]
  T --> M[Same local Qwen3-4B via Ollama]
  N --> M
  M --> V[Strict output + ID / quote validation]
  V --> F[Results, uncertainty, citations and timing]
  H[Independent reviewers + owner adjudication] --> D[Frozen approved dataset]
  D --> X[Resumable paired evaluator]
```

The course stack is isolated from existing GIIM stores. Only loopback FastAPI is forwarded by the temporary tunnel. Native Ollama, PostgreSQL and Qdrant administration are not public. Details: [architecture](CS6120_ARCHITECTURE.md).

## 9. BGE-M3 natural language encoding

The existing `BAAI/bge-m3` model is preserved. Revision `5617a9f61b028005a4858fdac845db406aefb181` produces 1,024-dimensional vectors. The course encoder normalizes NFKC/whitespace, uses 384-token chunks with stride 320, pools and unit-normalizes representations, and fingerprints the procedure. The UI exposes actual token/chunk counts and pair cosine similarity. Real indexing and query inference verify the encoder; scalar similarity alone is not a reliable three-class classifier.

## 10. Dense retrieval and Qdrant

The collection is tied to corpus and encoder fingerprints. Both input representations retrieve candidates; filters exclude the input IDs and near-duplicate excerpts, honor known publication cutoffs, and bound context. Top-K 1/3/5 is available; the main protocol uses 3. Unknown-date inclusion is explicit and warns that temporal eligibility is unverified. The LLM receives selected text and attribution, never raw embedding vectors, annotation suggestions or labels. Related translations may remain in the corpus, so broader event-chain overlap is a limitation.

## 11. Self-hosted Qwen and hardware

Selected model: `qwen3:4b`, Q4_K_M, digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`. Official native Ollama 0.40.19 uses Apple Metal on this ARM64 Mac. The protected external probe observed **100% reported GPU residency** and actual inference in **0.913 seconds**. Runtime residency does not claim every operation executes on GPU.

Historical native benchmarks compared context lengths, prefill batches, a separately tagged Q8 variant and an 8B model. Four-B Q4 passed 48/48 strict-valid frozen-prompt runs; 4,096-token contexts were rejected by budget preflight. Eight-B failed citation checks in 4/12 runs and was not selected. The Q8 variant differs in more than quantization, so it is not a pure quantization ablation. See [benchmark evidence](CS6120_LATENCY_BENCHMARK.md).

The final context is **16,384**, batch 64, temperature 0, seed 42, maximum output 1,024, one active request, interactive keep-alive 300 seconds. Larger context accommodates the final instructions and multilingual text without relaxing conservative preflight. CPU rollback configuration and prior failures remain private; there is no silent commercial fallback.

## 12. RAG and non-RAG methodology

Non-RAG receives only the two inputs; RAG adds retrieved reports to the same prompt/schema/model configuration. The final prompt `action-before-label-v3` asks for a short factual description of each main action before selecting a label. This avoids committing a label before describing evidence; it does not request or display hidden chain-of-thought. Citation IDs are constrained to actual retrieved IDs and exact quoted substrings are checked after generation. Invalid output is rejected; semantic truth is explicitly `NOT_PERFORMED`, not falsely certified.

## 13. Experimental design

The required study is paired non-RAG versus semantic RAG on the same human-reviewed held-out pairs. The final [frozen protocol](cs6120-evidence/frozen-protocol.json) records prompt, model, encoder/corpus identity and generation settings. Previously exposed demo articles and transitively connected event chains become development-only. Loader checks reject known cross-split chains/near duplicates. Broader chain identity still requires human audit.

The watcher waits for all 500 candidates to be adjudicated, at least 300 usable approvals, all classes and valid development/test splits. It creates a consistent ledger snapshot, approved dataset and hashes, then runs test pairs serially. Both modes use keep-alive 0 in the formal experiment. Records append durably and resume rejects changed code/configuration/data/model or duplicate work. Failures remain in denominators. Required metrics, per-class confusion matrices, language-pair breakdowns, timing and paired outcome counts are implemented. Random-context and additional Top-K ablations are optional and not claimed completed. Formal evaluation has **not run**.

## 14. Actual results

### Historical authored smoke experiment (not the formal study)

| Metric | Non-RAG | RAG |
|---|---:|---:|
| Authored test pairs | 6 | 6 |
| Accuracy | 5/6 = 0.8333 | 4/6 = 0.6667 |
| Macro-F1 | 0.8222 | 0.5556 |
| Macro-precision | 0.8889 | 0.5000 |
| Macro-recall | 0.8333 | 0.6667 |

This historical result used different prompts/corpus/runtime settings. It cannot be combined with the current development runs or presented as real-news held-out accuracy. The dashboard preserves its actual matrix and provenance. RAG introduced one regression and corrected none in that six-pair experiment.

### Final real-news development execution

[All six comparisons](cs6120-evidence/development-v3-comparisons.json) contain **12/12 completed structured predictions**, all with passing identifier/quote validation. Non-RAG inference was **2.03–7.39 seconds** (first request included loading); RAG inference **2.61–6.12 seconds**. Retrieval was **4.86–13.06 seconds**. These timings are measured on different inputs with shared encoding; they are not a controlled paired warm/cold performance estimate.

| Development example | Non-RAG | RAG |
|---|---|---|
| Taipei Game Show English/Chinese | SAME | SAME |
| Istanbul reports | SAME | SAME |
| Discovery launch/landing English/French | UNRELATED | FOLLOW_UP |
| Second heuristic follow-up candidate | UNRELATED | UNRELATED |
| Two unrelated-candidate examples | UNRELATED | UNRELATED |

Candidate names are not adjudicated labels. The Discovery RAG result is a useful qualitative development example, not evidence of broad accuracy gains. External HTTPS also executed a real paired comparison and fixed model probe; see [network verification](cs6120-evidence/final-external-verification.json).

### Formal human-reviewed results

**BLOCKED.** Accuracy, macro-F1, confusion matrices and agreement for the reviewed study are not available. No values are substituted from automatic suggestions.

## 15. Error analysis

The original Discovery demonstration predicted SAME in both modes, conflating a launch with a later landing. That output remains in `browser-metal-comparisons.json`. A verbose v2 prompt still produced erroneous SAME labels and two conservative context-limit rejections; `development-v2-failures.json` preserves the full run. The final action-first schema/prompt plus larger shared context completed all requests. Non-RAG still calls Discovery unrelated despite describing the two connected mission milestones; RAG identifies follow-up using retrieved reports. This remains a non-RAG semantic failure, not a resolved general reasoning capability.

Earlier RAG text inferred an unsupported date; retrieved reports can be irrelevant or temporally unverified. Exact quote checks cannot validate every generated claim, identify all mistranslations or establish causal relationships. The formal error analysis must distinguish both-correct, both-wrong, RAG corrections and regressions using actual reviewed labels. No post-hoc label correction is used to improve scores.

## 16. Limitations

Human labels, formal evaluation, uncertainty intervals and independent-device verification are unfinished. Candidate sampling is heuristic; languages and sources are imbalanced. Many publication dates are unknown, input text is truncated, related translations remain retrievable, and broad event-chain leakage is not fully known. Development examples are exposed and cannot demonstrate generalization. Native timings depend on load/warm-up and were measured on one Mac. A temporary tunnel has no durable uptime promise. Global quotas can reject concurrent users. Existing regression tests do not certify every ingestion/source failure or production workload.

## 17. Ethics, security and licensing

The report preserves failures and distinguishes authored smoke data, automatic candidate suggestions and human approvals. Publisher restrictions and source attribution remain enforced. Raw corpus, models, private notes, credentials and databases are excluded from the delivery. News excerpts/screenshots retain original-source context and belong to the cited licensed Wikinews snapshot; review edition-specific terms before further redistribution [5,6]. No new project license was added and no implied blanket license is granted.

Individual hashed credentials, role checks, expiring secure sessions, CSRF/origin checks, safe URLs, size/quota limits and isolated internal services protect the preview. Actual HTTPS tests verified anonymous denial, professor annotation denial, cross-origin rejection and unavailable internal routes. Known-active credential matching and high-confidence pattern scans found no active values in candidate source/history; pattern hits were historical placeholders/Markdown anchors. This scoped scan is not a guarantee that all possible secrets have been discovered. The old public remote is unchanged; private destination is pending.

## 18. Conclusion

The system demonstrates real multilingual encoding, semantic retrieval, self-hosted generation, strict reference validation, independent annotation infrastructure and protected end-to-end access. It is ready for team annotation and a supervised technical demonstration. The academic research question remains open until the human-reviewed paired experiment is completed; the project does not claim that RAG improves accuracy.

## 19. References

1. Chen, J. et al. **M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation**. arXiv:2402.03216. https://arxiv.org/abs/2402.03216
2. Lewis, P. et al. **Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks**. NeurIPS 2020; arXiv:2005.11401. https://arxiv.org/abs/2005.11401
3. Yang, A. et al. **Qwen3 Technical Report**. 2025; arXiv:2505.09388. https://arxiv.org/abs/2505.09388
4. Qdrant. **Documentation**. https://qdrant.tech/documentation/
5. Fumika Isono / Primer AI; Wikinews contributors. **Wikinews-multilingual dataset card**. https://huggingface.co/datasets/Fumika/Wikinews-multilingual
6. Wikinews. **Copyright policy**. https://en.wikinews.org/wiki/Wikinews:Copyright
7. Cloudflare. **Quick Tunnels**. https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/

Primary paper metadata and Quick Tunnel documentation were verified during final preparation. Dataset provenance/license observations are documented with the imported snapshot in the dataset guide. These references support component descriptions, not unmeasured GIIM performance.

## 20. Actual team contributions

Qida Wang is the project owner and authorized implementation/deployment preparation. Qida, Junnan Ye and Dongbi Jin are confirmed reviewers, but no human annotation or individual writing/presentation contribution has been verified at delivery. The current engineering changes were implemented and tested with the coding assistant in Qida's existing project; earlier GIIM functionality predates this course extension. The team must replace this pending contribution statement with truthful completed human contributions before submission. Suggested future work division is explicitly prospective in the [team guide](CS6120_TEAM_GUIDE.md).
