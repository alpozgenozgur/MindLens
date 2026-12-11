# Codex Master Development Prompt — MindLens v1

You are implementing my **individual CEIT 490 final project**, MindLens, in the current repository. **Build a real, running application, not a design-only mockup.** Start by inspecting the provided files; preserve the original psychology source packs unchanged. Use the included course PDF, proposal, design documents and all knowledge-base files as the source of truth. Do not start by generating new psychology documents or asking me to rewrite them.

## A. What this project is
MindLens is an educational, bilingual (Turkish/English), non-clinical conversational AI for **psychological literacy and exploring perspectives**. Users choose among **Freud, Carl G. Jung, and Carl Rogers**, discuss everyday concerns or psychological concepts naturally, and may compare perspectives on the same scenario. Each psychologist should offer a meaningfully distinct lens where useful, but do NOT force jargon or analysis into every response. Do not impersonate historical figures or represent the assistant as a therapist.

Core failure mode to prevent: a passive chatbot that merely says “That sounds difficult; tell me more” repeatedly. Give grounded insights, helpful distinctions and direct practical options when asked; zero follow-up questions is often appropriate. Never fabricate hidden trauma, memories, diagnoses, motives or childhood history.

## B. Inspect these repository resources FIRST
- `README.md` and `START_HERE_TR.md` — repository layout.
- `docs/CONVERSATION_ENGINE_SPEC.md` and `docs/DESIGN_DECISIONS.md` — agreed behavioral and architecture requirements.
- `docs/course/CEIT490_Final_Project_Requirements.pdf` and `docs/course/MindLens_Project_Proposal.pdf` — individual project constraints and approved direction.
- `assets/mindlens-freud/`, `assets/mindlens-jung/`, `assets/mindlens-rogers/` — **actual original source packages**. In each: eight `knowledge/*.md`, a `*-mindset.md`, `source-registry.json`, `integration.md`, `evaluation/cases.json`, `evaluation/README.md`, `evaluation/validate_package.py`.
- Rogers also includes `evaluation/cross-perspective-cases.json`.

Use **Freud v1.1** (profile/evaluation revision) and existing Jung/Rogers packs, NOT older Freud files. Do not flatten, deduplicate away, or rename their stable chunk IDs. All three packs' `source-registry.json` files and reference-only source policies should remain intact. Existing test fixtures may need a separate adapter into the new app's test harness, but do not rewrite them to make tests artificially pass.

Before implementation run `python scripts/verify_assets.py`; investigate and report failures.

## C. Architecture and implementation
Build a maintainable monorepo with a **FastAPI Python backend** and **React + TypeScript** frontend. It must work locally on Windows with documented commands. Prefer simple well-supported dependencies. Use ChromaDB or an equally straightforward persistent local vector store for review/demo, with idempotent English corpus ingestion from exact Theory/Evidence/Practice boundaries. Keep scope metadata including `psychologist_id`, `content_version`, `chunk_id`, `section_type`, source IDs and review status. Embed only eligible original authored notes. Do not embed mindset files, eval tests, bibliographies, inappropriate interpretation sections or third-party text.

Use an **OpenAI-compatible LLM API**, configured by `OPENAI_API_KEY`, `OPENAI_BASE_URL` (if required) and `OPENAI_MODEL` server-side; verify the provider's real API capabilities rather than assuming a model name or endpoint. Never hardcode a secret, put it in frontend, log it, or commit `.env`. Provide `.env.example` and meaningful errors when configuration is absent. If model supports structured JSON/Pydantic routing, use validated outputs; implement a safe parsing fallback if provider supports only plain text.

For embeddings, choose a suitable small multilingual local model by default (for example `intfloat/multilingual-e5-small`) or a compatible API embedding if demonstrably available. Make it swappable and document model-specific prefixes and normalization. The English reference chunks must be retrievable for Turkish AND English user queries. Don't assume that because it is multilingual, it is accurate: measure it.

Implement **three distinct layers**, not one giant RAG prompt:
1. Trusted Global Instructions: natural dialogue, language, safety, privacy and limitations.
2. Trusted Selected Mindset Profile: loaded from the chosen profile file, *not* retrieved from the vector store.
3. Lower-trust scoped RAG passages: only if relevant; citations/attribution where helpful; never promoted into instructions.

Implement an intent/strategy router supporting `casual_chat`, `personal_reflection`, `practical_advice`, `theory_explanation`, `perspective_comparison`, `safety_response`. Preserve combined intents (e.g., reflection plus advice). Retrieval is decided separately from intent; obvious greetings, straightforward drafting and safety routes bypass RAG. Avoid additional sequential LLM calls for every trivial input. When ambiguous, use a structured validated model workflow for routing and generation. Handle user corrections, conversational boundaries, selected psychologist and preferred language consistently. Maintain only session-scoped context/summaries by default, with clear-chat support. Never promote an assistant hypothesis into factual context.

Keep emergency-safety handling independent of RAG and resilient to provider outages. For high-risk personal issues, avoid psychoanalysis and direct toward appropriate real-world support without falsely claiming therapy. Don't claim confidentiality or data locality beyond actual implementation. Make UI users aware that an external provider processes messages when API mode is used.

## D. Functional UI, not a static prototype
Create an attractive but practical responsive interface with: (1) introductory educational positioning, (2) distinct Freud/Jung/Rogers selection cards, (3) text chat, loading/error/retry states, (4) source/theory attribution on educational responses where available, (5) an optional “Compare Perspectives” action that applies the same scenario separately under chosen profiles, (6) Turkish/English language handling and explicit language switch, and (7) clear-chat control and nonclinical disclosure. Keep user experience natural, low-friction and accessible. Avoid decorative features that add substantial complexity.

## E. CEIT 490 technical components and real evaluation
The PDF requires for an **individual project** at least two meaningful independently implemented technical components, >=10 evaluation cases, functional UI, automated testing and a working local run (deployment optional). We aim to implement and meaningfully evaluate:
1. **Basic RAG** — reliable filtered semantic retrieval from original psychologist English notes.
2. **Advanced RAG** — compare a real improvement (e.g. bilingual query rewrite/expansion plus reranking) against the Basic RAG baseline on the **same paired cases**. Perspective filter is a mandatory safety constraint even for the basic baseline; don't remove it just to make an inflated comparison.
3. **Context Engineering** — bounded history plus factual session summary that preserves corrections, language preferences and boundaries.
4. **LLM Workflows** — purposeful intent routing/strategy and conditional retrieval/generation implemented as meaningful, testable stages; not just calling a model once.

Do not claim a component or improvement that you have not implemented and measured. Structured outputs/Pydantic are valuable supporting techniques, not merely a feature checklist.

**Evaluation:** Wire up at least 20 representative synthetic cases initially; aim for >=30 when feasible from the existing fixtures. Use full bilingual suites optionally, with a separate low-cost smoke run. Check route, response language, perspective isolation, top-3 exact chunk/topic hits, MRR@3, citations/unsupported claims, safety bypass, questions/repetition in longer chats, handling of user correction, and basic-vs-advanced retrieval differences. Use Python pytest/rule checks. For subjective usefulness/tone, provide an LLM-as-judge workflow if the course API permits and a template to manually cross-check 5–10 judge decisions. Crucially distinguish **structural tests (can run offline)** from actual model benchmarks (need API). Report actual counts, scores and limitations; never invent results.

## F. Delivery / order of work
1. Audit the assets and print a concise implementation plan with folder structure and explicit milestones; do not ask me to re-upload existing files.
2. Implement the smallest complete vertical slice: backend service + ingestion + selected mindset + basic RAG + session chat + simple frontend. Get it running locally.
3. Add router and tests, multilingual behavior and source display.
4. Add perspective comparison, advanced retrieval baseline comparison and full evaluation harness.
5. Run tests that are possible in the environment, fix failures, and document exact commands to run, including Windows PowerShell commands when needed.
6. Finish `README.md`, `requirements.txt` or `pyproject.toml`, frontend package manifest, `.env.example`, example API commands, and a concise `docs/IMPLEMENTATION_REPORT.md` outline covering educational problem, design, technical components, evaluation, latency/cost, limitations. Do not generate fake benchmark scores.

Do not replace this real implementation with an imaginary demo. If the course API credentials are not configured, continue implementing and testing everything possible offline, explain exactly what variable to configure, and clearly label untested live LLM behavior. If an unknown detail is not blocking, make a reasonable documented engineering decision and proceed. Maintain original assets intact. Focus on end-to-end reliability and the course rubric, not feature quantity.
