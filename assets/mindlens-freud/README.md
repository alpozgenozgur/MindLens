# MindLens Freud Knowledge Base

CEIT 490 · Knowledge content version 1.0.0 · Mindset/evaluation revision 1.1.0 · Review package · 2026-12-06

This package carries forward the original MindLens Freud task and its eight topics. The corpus, profile, reference metadata and handoff instructions are written in English. The paired evaluation set contains equivalent Turkish and English user messages and includes natural reply examples in both languages. Four additional five-turn conversations target naturalness and useful guidance rather than repetitive questioning. The scope is Freud only.

| Deliverable | File |
| --- | --- |
| English retrieval corpus | [Unconscious Processes](knowledge/unconscious-processes.md), [Internal Conflicts](knowledge/internal-conflicts.md), [Defense Mechanisms](knowledge/defense-mechanisms.md), [Repression](knowledge/repression.md), [Repeating Patterns](knowledge/repeating-patterns.md), [Early Experiences](knowledge/early-experiences.md), [Id, Ego and Superego](knowledge/id-ego-superego.md), [Transference](knowledge/transference.md) |
| Conversational policy | [Freud mindset profile](freud-mindset.md) |
| Bibliography, provenance and rights | [Source registry](source-registry.json) |
| Index and application handoff | [Integration and retrieval](integration.md) |
| Evaluation fixtures and scoring | [Paired cases](evaluation/cases.json), [Scoring guide](evaluation/README.md), [Package validator](evaluation/validate_package.py) |

The indexable material consists of 24 short sections across eight original knowledge documents. Each document also has reviewer-only examples of interpretations to avoid and a linked bibliography. The source registry records what was checked and the limits of that check. All third-party text is blocked from ingestion. The corpus's own distribution license is unassigned.

The unchanged eight-topic knowledge corpus is structurally ready for content review and an offline evaluation harness. The mindset and evaluation files have been revised to improve perspective distinctiveness, direct advice, and long-dialogue testing; no live model results are claimed. Retrieval accuracy, answer quality and operational safety require a model run. The model candidates, ranking method and pilot thresholds are defaults for testing. After content review, record approval and validate the Freud pipeline with both languages before treating it as available in MindLens.

## What changed in the 1.1 conversation/evaluation revision

- Added a clear distinction between an authentic Freud-inspired lens and forced psychodynamic jargon.
- Clarified that the assistant should add concrete value (observation, distinction, or practical option), without routinely asking another question.
- Added F27–F30, four five-turn bilingual tests for direct guidance, repeated-question avoidance, topic switching, user corrections, and tentativeness.
- Kept all eight original knowledge documents, section IDs and 24 chunks unchanged. This is **not** a new corpus version; the benchmark's corpus_version remains 1.0.0.

**Approval scope:** This is a design/content revision, not proof of mental-health safety or model performance. Before live use, run the bilingual retrieval and response evaluations, review reference/attribution claims and verify safeguards against harmful inferences.
