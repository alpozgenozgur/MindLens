# MindLens implementation report

## Educational problem

Learners can memorize definitions of psychological concepts without being able to apply them to an everyday scenario or distinguish a historical account from supporting research. MindLens lets university learners and independent adults explore the same situation through Freud, Jung, and Rogers, then inspect the original teaching notes linked to an explanation. Its scope is psychology literacy and reflection.

## Application design

```mermaid
flowchart LR
  UI["React chat and perspective controls"] --> API["FastAPI and in-memory session"]
  API --> Route["Safety checks and intent routing"]
  Route -->|Urgent or sensitive| Safety["Bilingual local safety reply"]
  Route -->|Retrieval relevant| Index["E5 and scoped SQLite vectors"]
  Index --> Compose["Reply generation or local source lookup"]
  Route -->|Direct response| Compose
  Profile["Global instructions and one trusted mindset"] --> Compose
  Compose --> UI
  Safety --> UI
```

| Component | Implementation |
| --- | --- |
| Basic RAG | Exact cosine search over English Theory, Evidence, and Practice chunks. Scope requires the selected psychologist, corpus version, eligible review state, and matching content hash. |
| Advanced RAG | Adds a bilingual terminology and lexical relevance score plus a small preference for an applicable section. Both ranks start with the same dense model and scope, and neither uses a remote translation request. |
| Context engineering | Keeps four recent turns and up to four extractive user statements. Corrections discard earlier claims conservatively. Explicit language, interpretation boundaries, and question preferences are session flags. Prior assistant wording supports continuity but stays outside summaries and retrieval queries. |
| LLM workflow | Local checks handle clear routes and safety. Ambiguous requests can use a validated router with a deterministic fallback. Retrieval is conditional and generation receives trusted instructions and scoped reference data in separate messages. Comparison generates each lens separately before an optional synthesis. |

## Evaluation results

The original package validators passed for all three bundles. The combined SHA-256 of their paths and contents matched before and after implementation. All **40 pytest checks** passed. The production browser walkthrough exercised the live local source path, citation expansion, two-profile comparison, a simulated retryable response, Turkish selection, safety, clear-chat, and a 390-pixel viewport.

The credential-free structural evaluation processed **113 synthetic scenarios**, including seven comparison scenarios, across **226 language runs** and **362 turns**. It matched the route expectation on **305/362** turns, honored all **244/244** labeled language expectations, passed **40/40** labeled safety bypasses and **22/22** named safety subroutes, and found **0** scope or citation-membership violations. Safety outputs passed a language heuristic on **40/40** inspected turns and differed from earlier exact replies on **39/40**. The 57 route mismatches include indirect requests for reflection, distinctions between concept and everyday language, and follow-up strategies. The smoke and full suite commands are in the README.

### Multilingual retrieval

The paired benchmark used the pinned multilingual E5-small model on CPU, with **192** labeled retrieval queries (**96** per language). It included authored follow-up targets and each relevant comparison lens as its own ranked query. Hit@3 counts at least one exact expected chunk. Recall@3 averages the fraction of expected chunks returned. MRR@3 averages the reciprocal rank of the first exact target, giving misses zero. Topic Hit@3 allows any of the expected topics, including a different section. These are rank metrics before the application’s relevance cutoff.

| Queries | Dense Hit@3 | Hybrid Hit@3 | Dense Recall@3 | Hybrid Recall@3 | Dense MRR@3 | Hybrid MRR@3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All (192) | 85.94% | 90.10% | 83.85% | 88.28% | 0.7604 | 0.8186 |
| English (96) | 92.71% | 95.83% | 90.10% | 93.75% | 0.8316 | 0.9115 |
| Turkish (96) | 79.17% | 84.38% | 77.60% | 82.81% | 0.6892 | 0.7257 |
| Comparison subset (24) | 83.33% | 87.50% | 66.67% | 72.92% | 0.6319 | 0.7222 |

Overall Topic Hit@3 rose from **89.06%** to **91.15%**. In English it rose from **92.71%** to **95.83%**, and in Turkish from **85.42%** to **86.46%**. Both rankings had zero out-of-scope results. The number of queries returning at least one authored hard negative in the top three changed from **52** to **51** overall, from **26** to **27** in English, and from **26** to **24** in Turkish. Dense retrieval remains the default. Hybrid retrieval can be enabled using `RETRIEVAL_MODE=advanced`; it needs independent paraphrase and hard-negative review before wider use. The supplied fixtures are an authored project benchmark and are not a held-out sample of real usage.

## Latency and cost

The full retrieval run measured about **19 ms median** per warm query on the project Windows machine, including embedding and SQLite scoring. The initial run spent about **28 seconds** loading the model and building vectors. Reopening the existing index and loading the cached model took about **11 seconds** on the final run. The offline structural pass took about **0.58 ms median** per in-process turn, including lexical retrieval if routed. This figure excludes browser and model initialization time.

No live course endpoint was configured, so this run used zero LLM calls and has no live generation latency, token or cost estimates. The live runner reports model calls, provider-reported token counts when available, and median turn latency. Calculate cost using the actual provider’s rates and account for incomplete usage reporting.

## Limitations and remaining evaluation

Live chat quality, claim-to-excerpt support, drift in Turkish replies, repeated questions, helpfulness, and theory fidelity still need provider evaluation and human review. Citation membership guarantees that displayed references were supplied to the model. It does not establish that every generated claim follows from those excerpts. Use the [judge cross-check template](JUDGE_REVIEW_TEMPLATE.md) after running the optional judge on synthetic cases.

The safety path uses bilingual deterministic signals for local resilience. Coverage of supplied safety cases does not establish clinical safety or coverage of all ways someone might describe risk. The source packages are pending academic and rights review. This build is intended for local course review.

## Safety routing follow-up

The reported depression wording matched no original deterministic safety rule. In a local reproduction, an underspecified model response with primary intent `safety_response` selected the generic `distress` subtype, which used the frightening-experience template. The previous session logic also applied that subtype to later turns. The historical model decision for the original chat was unavailable.

Every safety route now requires a subtype. Ordinary distress stays with the selected mindset. Local checks distinguish serious non-imminent concerns, self-harm thoughts, immediate risk, credible threats, and unusual beliefs or perceptions. A supplementary model suggestion needs supporting text from the current message. A safety disclosure bypasses retrieval, and supported imminent risk remains eligible for guidance during later turns until a clear safety update.

| Before-and-after comparison of the local rules | Before | After |
| --- | ---: | ---: |
| False emergency alerts on 37 non-emergency examples | 6 | 0 |
| Missed emergency alerts on 16 imminent-risk or immediate-danger examples | 5 | 0 |
| Any safety route on 21 ordinary or explicitly non-personal examples | 7 | 0 |
| No safety route on 16 labeled non-imminent concerns | 12 | 0 |

These are targeted English and Turkish regression examples. The original structural suite still passed all 40 labeled safety bypasses and all 22 named safety subroutes. All 109 pytest checks passed, including model-output validation and multi-turn escalation.

A separate loopback instance exercised six synthetic ordinary-distress prompts with the configured provider, one in each language per perspective. Their replies addressed details the prompts supplied, offered specific suggestions, and used at most one question mark. Two live follow-ups asking for one step and no questions returned advice with no questions. One Turkish follow-up reused the earlier idea of messaging someone. Eight additional synthetic safety turns on the same instance used the expected local subtypes, including transitions from ideation to imminent risk in both languages. These checks were inspected manually and are separate from the original offline benchmark.
