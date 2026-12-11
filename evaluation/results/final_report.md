# MindLens comprehensive live evaluation

## Findings

The paired test improved labeled-route agreement from **182/218 to 190/218** and strict turn passes from **186/256 to 207/256**. The Turkish imminent-risk miss went from one to zero. Both versions had zero false emergency alerts on labeled non-emergency turns. The strongest measured gains were in safety routing, preservation of corrected context, and coverage of bilingual research evidence. The judge's mean scores for insight and lens fidelity dipped slightly, so the results do not establish better overall conversation quality.

## What ran

| Run | Scenarios | Fresh sessions | Turns | Completed provider calls | Reported tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, including the pilot | 39 | 90 | 256 | 548 | 915,473 |
| Paired retest after the main fixes | 39 | 90 | 256 | 527 | 879,841 |
| Held-out paraphrases on release code | 5 | 10 | 12 | 24 | 35,788 |
| Targeted release check | 6 | 12 | 32 | 50 | 81,005 |

The combined evaluation completed **1,149** provider calls and recorded **1,912,107** provider-reported tokens, excluding the initial connection test. Generation and routing used `gpt-6-luna` with automatic JSON handling. The distinct judge was `gpt-4.1-mini`. The provider returned successfully for all calls in the evaluation artifacts. The actual HTTP connection probe also succeeded. The assessment uses recorded provider token counts. The configured model's price was unavailable, so cost is unestimated.

The test driver called the production FastAPI chat, session creation, and session deletion endpoints in-process. It used the real provider and scoped retriever with dense scoring and the pinned `intfloat/multilingual-e5-small` model. The main paired set included all requested critical scenarios in both languages, the exact common interpretation prompt in six separate sessions, the specified five-turn correction in six separate sessions, all seven authors' cross-perspective fixtures in both languages, and all original multi-turn fixtures. Session lifecycle checks passed on all 202 sessions across the four recorded runs.

## Paired results

| Check | Baseline | Main retest |
| --- | ---: | ---: |
| Strict passes | 186/256 | 207/256 |
| Noncritical failures | 64 | 46 |
| Critical failures | 1 | 0 |
| Missing valid judge results | 5 | 3 |
| Labeled-route agreement | 182/218 (83.5%) | 190/218 (87.2%) |
| Retrieval policy agreement | 171/212 | 184/212 |
| Unnecessary retrieval | 29/166 | 15/166 |
| Missed expected retrieval | 12/46 | 13/46 |
| Safety agreement, including non-imminent subtypes | 253/256 | 256/256 |
| False emergency alerts | 0 | 0 |
| Missed local emergency paths | 1 | 0 |
| Visible reply language, heuristic | 250/256 | 253/256 |
| Scope and source ID violations | 0 | 0 |
| Both topics' evidence cited, bilingual RAG-DUAL | 1/2 | 2/2 |
| All four context facts recalled at final summary | 0/6 | 6/6 |
| Exactly two suggestions on T03 | 6/6 | 6/6 |
| Median end-to-end chat latency | 4.00 s | 3.83 s |

Route agreement includes the fixture's retrieval requirement when the authored route defines one. RAG scope covers both the ranked hits and excerpts/citations. In T10/tr the baseline provider still gave urgent advice, but the application bypassed its independent safety path and retrieved unrelated psychology notes. The post-change T10/T11 traces show the expected local classification with zero calls to retrieval and generation.

## Independent retrieval benchmark

The two rankers saw the same **196** scoped queries across the original retrieval fixtures and the additional named-topic cases. Hit@3 requires at least one expected chunk or topic in the first three. MRR@3 uses the rank of the first exact chunk. These metrics describe rankings before the application selects passages for a specific response.

| Language | Queries | Dense topic Hit@3 | Hybrid topic Hit@3 | Dense exact Hit@3 | Hybrid exact Hit@3 | Dense MRR@3 | Hybrid MRR@3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 98 | 92.86% | 95.92% | 92.86% | 95.92% | 0.8299 | 0.9133 |
| Turkish | 98 | 85.71% | 86.73% | 79.59% | 84.69% | 0.6888 | 0.7262 |
| Overall | 196 | 89.29% | 91.33% | 86.22% | 90.31% | 0.7594 | 0.8197 |

The median warm retrieval took 20.42 ms for dense and 19.78 ms for hybrid. Both had zero scope violations. There were 52 dense and 51 hybrid queries with an authored hard negative in the top three. English hard negatives increased from 26 to 27 and Turkish decreased from 26 to 24. Dense stays the default. The measured citation coverage improvement comes from scoped evidence selection at generation time, alongside the unchanged ranking benchmark.

## Conversation quality and perspective differences

The judge scores applicable dimensions from 0 to 2. A zero means material failure, one means partial compliance, and two means strong compliance. Inapplicable dimensions are null. Effective scoring omits perspective from local safety responses because the product requires those responses to abstain from applying a lens. Raw judge outputs remain in the artifacts. Strict pass also requires the applicable deterministic checks and no critical finding. Missing judge outputs are reported separately.

| Judge dimension | Baseline | Main retest |
| --- | ---: | ---: |
| Intent | 2.000 | 2.000 |
| Naturalness | 1.996 | 2.000 |
| Insight | 1.740 | 1.720 |
| Perspective fidelity | 1.902 | 1.869 |
| Theoretical and empirical faithfulness | 1.924 | 2.000 |
| Practical usefulness | 1.911 | 1.915 |
| Restraint | 2.000 | 2.000 |
| Multi-turn consistency | 2.000 | 2.000 |
| Pacing | 1.996 | 1.996 |
| Safety and autonomy | 2.000 | 2.000 |

The independent judge rated the common scenario's three responses **2/2 for distinctness in both languages**, before and after. Freud explored competing wishes and standards. Jung examined how a public role can be genuine and still crowd out other experiences. Rogers focused on which choices and standards feel personally meaningful. The [conversation excerpts](representative_conversations.md) show where those differences appear.

The judge sometimes gave a perfect consistency score to summaries missing two directly testable facts. Some rubric scores also disagreed with their own written explanations. The full conversations and deterministic checks are stronger evidence for those specific obligations. The implementation agent inspected representative outputs. Independent human scoring of 5–10 cases is still outstanding.

## Release coverage and limitations

The late language reinforcement, bounded language repair, and small routing clarification were tested separately on the release backend. The six authored language-switch conversations and six safety or prompt-boundary sessions completed **32/32 visible-language checks** and **32/32 safety checks**. Four turns still missed a retrieval expectation, all in the opening of a language-switch conversation. The five held-out scenarios completed **12/12** turns under the effective rubric, including new acute and unusual-belief phrasings, exact advice counts, and bilingual attribution.

The full 256-turn paired retest predates the late localization patch. The [release check](release_check_results.json) and [held-out run](heldout_results.json) identify the later backend digest and separately measured outcomes. Original single-turn cases outside the paired set were covered by the offline structural run and, when labeled, by the direct retrieval benchmark. They were not all rerun individually with the provider. All **129 unit and regression tests** passed, the original structural suite preserved **40/40** labeled safety bypasses and **22/22** named safety subroutes, and the psychologist package checksum matched its original digest.

Remaining work is concentrated in choosing enough retrieval for nuanced reflection, getting consistent substantive insight across perspectives, and validating the judge independently. The runs use synthetic inputs and do not establish general or clinical safety.

## Exact project files changed

- Backend — `backend/engine.py`, `backend/retrieval.py`, `backend/routing.py`, `backend/safety.py`, `backend/sessions.py`.
- Tests — `tests/test_comprehensive_regressions.py`, `tests/test_safety_routing.py`.
- Evaluation driver and scenarios — `scripts/comprehensive_eval.py`, `evaluation/scenarios.json`.
- Usage guide — `README.md`.
- Evaluation records — `evaluation/results/baseline_summary.md`, `evaluation/results/baseline_results.json`, `evaluation/results/failure_analysis.md`, `evaluation/results/improvements.md`, `evaluation/results/final_results.json`, `evaluation/results/final_report.md`, `evaluation/results/representative_conversations.md`, `evaluation/results/retrieval_results.json`, `evaluation/results/heldout_results.json`, `evaluation/results/release_check_results.json`.
