# MindLens v1 — Project decisions

- Project: **MindLens — Conversations Through Different Psychological Perspectives**.
- Individual CEIT 490 project. Intended audience: university learners and curious adults who want an accessible way to explore and compare psychological concepts through grounded everyday scenarios.
- Primary educational goal: reflective *psychology literacy*: distinguishing perspectives, identifying relevant concepts and observing their empirical limits. The conversational assistant is not a therapist, doctor, clinical diagnosis service or historical-person impersonator.
- Perspectives: Freud, Carl G. Jung and Carl Rogers. No other psychologists are in MVP scope.
- Each perspective has 8 original English knowledge notes with Theory/Evidence/Practice (24 retrieval chunks), source registry, mindset, evaluation tests, and integration notes. Freud newest profile/evaluation: v1.1; Freud corpus still v1.0. Jung and Rogers v1.0.
- Language: Turkish and English text chat; user language governs response, with mid-chat switch supported. The original KB remains English. Use multilingual semantic retrieval and measure it.
- Conversation: meaningful natural observations and practical options; no forced labels, extra questions or repeated reflection templates. Preserve choice, avoid unfounded psychological inferences.
- Suggested implementation: FastAPI Python backend; React + TypeScript responsive web client; local ChromaDB vector storage; env-configured OpenAI-compatible backend for the course-supplied LLM; local multilingual embedding as default if API embeddings cannot be used. Keep model/provider settings configurable.
- Evaluation: pytest, retrieval metrics, route/language assertions and reproducible LLM evaluations. Use synthetic cases; do not store personal chat logs by default.
- UI: clean, portfolio-quality cards to choose perspective, text chat, optional sourced explanations, perspective comparison, clear-chat action and visible AI/nonclinical note. Avoid UI-only mock behavior.
- Technical components to **implement and demonstrate**, not just claim: Basic RAG, Advanced RAG (baseline measured comparison), Context Engineering, and LLM Workflow routing. Structured Pydantic models can support components but are not to be counted without substantive validated implementation.
- Critical: source documents currently say `pending_project_review`; the package is suitable for controlled development/test. Do not silently mark it published/approved, assert exhaustive source license verification, or ingest third-party materials. Ask for content approval before any public release; local demo/review is fine with visible caveats.
- Keep the MVP focused. Build an end-to-end working application first; add comparison and advanced benchmark once base conversation works. Practical reliability and evaluation matter more than extra features.
