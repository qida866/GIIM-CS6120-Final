# CS6120 demonstration (5–10 minutes)

The current native Metal configuration completes generation in seconds; full browser per-mode timings were 2.27–14.17 seconds on three real pairs. See the [benchmark](CS6120_LATENCY_BENCHMARK.md). Preserve and explain incorrect predictions: the Discovery follow-up example is a known semantic failure, not a successful three-class demonstration. Historical CPU timings (82.5/129.7 s) and earlier failures remain recorded.

## Preparation

1. Read the current final report and corpus scan. Confirm maintenance is off, only one inference worker is active, and indexing is stopped. Keep the Mac awake and Docker running.
2. For external use, activate and verify the approved [protected temporary tunnel](CS6120_TEMPORARY_HTTPS.md), or complete the stable-domain Access/Tunnel procedure and verify it from another laptop. A localhost test does not establish external access.
3. Create a viewer account privately with `scripts.cs6120_access`; use a separate reviewer account for annotation. Do not share administrator credentials. Temporary automated-test credentials are not demo accounts.
4. Visit `/system-status`. Inspect actual availability and click **Test Model Inference**. A model listed in Ollama is not proof that inference succeeds.

## Suggested sequence

- **Minute 0–1 — `/cs6120`:** State the research question and definitions: SAME_EVENT is one occurrence; FOLLOW_UP_EVENT is a distinct directly connected development; UNRELATED_EVENTS is not established by shared topic alone. Explain what pre-existed in GIIM and what the course extension adds.
- **Minute 1–2 — `/corpus`:** Show the timestamped exact scan. Distinguish stored rows, distinct indexed articles and chunk/vector counts. Explain 33-language Wikinews provenance, lead-text indexing and missing dates. Refreshing the page reads the selected report; re-run the verification CLI to refresh the scan itself.
- **Minute 2–5 — `/event-lab`:** Choose a real multilingual Wikinews candidate, inspect both original URLs and read its “unreviewed” provenance. Press **Compare both**. Both requests use local Qwen3-4B with the same digest/settings. Explain encoding, Qdrant retrieval, input/near-duplicate exclusion and bounded text context. Show timings, agreement/disagreement and uncertainty. Never equate the provisional candidate name with ground truth.
- **Minute 5–6 — citations:** Expand retrieved evidence. Show rank, score, language, title, available date, excerpt and original URL. Open one source in a new tab. A safe URL does not guarantee the publisher is currently reachable; a missing or blocked original must be reported honestly. Exact quote/ID validation is not a semantic truth guarantee.
- **Minute 6–8 — `/evaluation`:** Explain the selected report's dataset and date before quoting metrics. The historical six-pair authored smoke test is not a real-news benchmark; its RAG result was worse. The 500 candidate set cannot establish research accuracy until humans approve/adjudicate it and the frozen evaluation is executed.
- **Minute 8–10 — annotation and limits:** With a reviewer account, open `/annotation`, correct a candidate or save it for further review, then reload to demonstrate persistence. Export only approved rows. Explain single-reviewer limits, potential broader event-chain overlap and the full evaluation procedure.

## Failure handling

- 401/login: configure an authorized account; do not disable authentication.
- 429: another analysis is active or a quota/capacity limit was reached; wait rather than opening concurrent sessions.
- Maintenance 503: finish indexing, then intentionally disable maintenance in private configuration.
- Model/retrieval unavailable: show the actual error and consult private logs; there is no commercial-provider fallback.
- Expired job: process restart or ten-minute expiry removed the result; repeat only after checking resource availability.
- Incorrect prediction: preserve it and discuss evidence. Do not change expected labels to match the model.

A successful local demonstration does not satisfy the external-access or full human-reviewed research requirements by itself.


## Real example walkthrough and observed outcomes

The configured `examples-v3.json` supplies licensed source text and URLs; the original versions and annotation ledger remain preserved. Select these exact dropdown options with **Compare both LLM modes**, qwen3:4b, top-k 3 and context budget 2048. Unknown-date evidence is explicitly enabled by these examples; do not claim temporal eligibility was verified.

| Intended concept / menu option | Inspect | Actual December 5 output | Teaching point |
|---|---|---|---|
| `Wikinews SAME_EVENT candidate 1 (unreviewed)` | English/Chinese 2008 Taipei Game Show awards reports | SAME / SAME | Same occurrence across languages; retrieved product-awards context is a different event. |
| `Wikinews FOLLOW_UP_EVENT candidate: Discovery launch and landing (unreviewed)` | English final-mission launch vs French landing after the mission | SAME / SAME, incorrect milestone reasoning | Same spacecraft/mission does not make launch and landing one occurrence. Present this as a model failure requiring improvement. |
| `Wikinews UNRELATED_EVENT candidate 1 (unreviewed)` | Liu Xiaobo sentence vs Taiwan memorial-hall incident | UNRELATED / UNRELATED | Different participants/actions/locations; retrieved German/Turkish reports concern the first event. RAG explanation infers an unsupported date for the second report. |

Do not approve these rows merely for the demonstration. The examples illustrate all three relationship definitions, but **a successful real FOLLOW_UP classification has not been established by this final smoke**. The archived Travel Fair candidate is another ambiguous/failing example and must not be silently erased. Original source links for Discovery are [launch](https://en.wikinews.org/wiki/Space_Shuttle_Discovery_launches_on_final_mission) and [landing](https://fr.wikinews.org/wiki/Espace_:_dernier_atterrissage_de_la_navette_Discovery).

For a saved demonstration, open [actual measured responses](cs6120-evidence/browser-metal-comparisons.json) and explicitly say they are recorded. A new live run can vary. At Annotation, show pending state and empty approved export; demonstrate real approval only after a human has actually reviewed the pair.

## Final-delivery walkthrough (supersedes earlier current-state descriptions)

1. Double-click **Start GIIM CS6120 External.command**. Copy its actual HTTPS URL; sign in as `Karl` for the professor demonstration. Do not show passwords on the projector.
2. **Overview:** read the research question and three definitions. Explain that existing GIIM predates this course extension.
3. **Corpus:** show **14,887** unique indexed articles, **15,317** vectors, **100%** coverage, **33** languages and the scan timestamp. Explain unknown dates and why articles differ from vectors.
4. **Event Lab:** select `Wikinews SAME_EVENT candidate 1 (unreviewed)`, keep Compare both, qwen3:4b, Top-K 3 and budget 2048, then **Analyze pair**. Read actual outputs; candidate names are not ground truth.
5. Select `Wikinews FOLLOW_UP_EVENT candidate: Discovery launch and landing (unreviewed)` and analyze. The final recorded v3 run gives UNRELATED without RAG and FOLLOW_UP with RAG. Explain the remaining non-RAG failure and the original preserved SAME/SAME failure. New runs can vary; never promise a label before generation.
6. In retrieved evidence, click **Open original article** for `Space Shuttle Discovery lands for final time`. It opens the actual dated Wikinews article in a new tab. Inspect exact quote/source association; a second retrieved report may concern a different mission and remains a retrieval-error example.
7. Select `Wikinews UNRELATED_EVENT candidate 1 (unreviewed)` for the third relationship concept. Final v3 recorded outputs were UNRELATED/UNRELATED. Again this is a developer-inspected example, not a formal label claim.
8. **System status → Test Model Inference:** show the real bilingual response, token usage, latency, model digest and GPU residency. The professor never receives raw Ollama access.
9. **Evaluation:** point to **FORMAL HUMAN-REVIEWED STUDY NOT COMPLETE** before showing historical six-pair smoke metrics. Non-RAG outperformed RAG there; report that honestly. No current held-out scores exist.
10. For annotation, sign out and use your reviewer account privately. Show blind assignments, UNSURE, drafts, progress and owner-only adjudication. Do not submit a demonstration vote as if it were an actual human review.

The backup package contains screenshots and full recorded real responses. State that they are **recorded** and identify configuration/date. Use `CS6120_PRESENTATION.md` for the 5–10 minute outline, notes and Q&A. Human annotation, formal evaluation and a separate laptop test remain manual requirements; the external browser test from the hosting Mac does not replace the latter.
