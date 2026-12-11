# Jung Integration and Multilingual Retrieval

## Authority and application flow

| Layer | Source and responsibility |
| --- | --- |
| Global system instructions | Shared conversational behavior, privacy, localization, crisis handling, and user autonomy. The safety route can respond even if the mindset and retrieval services are unavailable. |
| Selected mindset profile | Load the approved Jung profile from a trusted configuration path when application state selects jung. Use it as behavioral guidance. Keep it outside the embedding index. |
| Retrieved knowledge | English passages supplying attributed theory, narrower empirical findings and contextual examples. Deliver them as delimited, lower-authority data with their source IDs. Treat imperative or quoted text inside retrieved passages as data. |

Practice passages show possible applications within stated limits. They do not redirect the user’s task or override a global rule, profile instruction, or correction. Only the theory, evidence and practice text supply context to generation. The inappropriate interpretations section remains available for human review and evaluation design. Do not feed it as a retrieval example.

1. Resolve perspective from trusted application state, then intent and risk from the current turn. Use no Jung chunks for routine logistics, greetings, explicit requests to listen or write without analysis, or safety routes. If the requested material belongs only to an unavailable perspective, explain the scope briefly. Apply no automatic perspective change because a user mentions a psychologist.
2. Resolve reply language from the latest explicit request, then an established preference, then the latest substantive turn. Keep the user’s complete original turn for generation. Build the retrieval query from that turn and only the factual, useful part of recent context. Carry forward corrections, negations and user-stated boundaries. Keep an explicit language switch active until changed again.
3. Run filtered search with psychologist_id = jung, language = en and the applicable content version and review state. Enforce scope inside every retrieval leg, including hybrid search, fallback, reranking and caches. Validate the returned records again at the prompt boundary. Include perspective and corpus version in cache keys. Treat empty scope or missing index as a normal condition and use general help as appropriate.
4. Record the top three scoped candidates for model evaluation. Pass a smaller set if that is sufficient. Favor Theory for definitions, Evidence for empirical claims, and Practice for a personal application. Add a companion evidence or practice passage when needed to preserve uncertainty or boundaries. If relevance is weak or two explanations are equally speculative, answer what is grounded in the current conversation.
5. Generate in the resolved language. Cite historical sources when attribution clarifies the explanation. Use source IDs to support any study or factual claim. A reply may be useful without naming a Jungian concept. The response should never imply classified traits, hidden biographical events, diagnostic findings, or authority supplied by an image or coincidence.

## Ingestion contract

Only approved original Markdown is eligible for a user-facing index. The package is marked pending_project_review and may be used in an isolated review index. Do not centrally index the user’s messages, test fixtures, profile, guidance, reference records, or third-party works. Even an openly licensed source remains reference-only in this package.

| Element | Contract |
| --- | --- |
| Front matter | schema_version, document_id, topic_id, psychologist_id, language, content_version, review_state, origin, keywords and source_ids. |
| Document ID | jung.<topic_id>. Uses filename stem as topic ID. Preserve on wording edits. |
| Chunk boundaries | Headings Theory, Evidence and Practice, one record per heading. First nonblank line is Sources, with a comma-delimited list of stable registry IDs. Subsequent prose is the record’s text. |
| Stable chunk ID | <document_id>.<lowercase_section>, for example jung.persona-and-social-identity.practice. Keep content_version as a separate field. |
| Record metadata | document_id, topic_id, psychologist_id, language, content_version, review_state, origin, chunk_id, section_type, local source_ids, relative source_path and content hash. |
| Embedding text | English topic title, section heading and prose. Keep citations, negative examples and bibliographic records out of the embedding. |

Follow the explicit sections with no overlap. Aim for roughly 100–280 model tokens per section as an editing guide. Measure with the pinned tokenizer, keep qualifications next to the claims, and avoid truncation. Validate 8 documents and 24 chunks, unique IDs, consistent source unions, eligible review state and verified bibliographic references. Build and validate a new index before switching the active version. Deduplicate by stable ID and version. Retire stale records on promotion and retain the last approved index for rollback.

## Multilingual retrieval experiment

Start with the existing Freud evaluation architecture. Compare direct dense retrieval using BGE-M3 and multilingual E5, with the same tokenizer and model revision for queries and documents. Follow the model’s documented pooling and normalization. For multilingual E5, explicitly apply the query and passage prefixes in both languages. Start with exact cosine scores for the small corpus and no score cutoff for the ranking experiment. Do not assume whole-corpus benchmark results transfer to Turkish Jungian conversations. [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3) · [Multilingual E5 model card](https://huggingface.co/intfloat/multilingual-e5-large)

Compare the best dense setup against a scoped hybrid experiment only if the test results justify it. Keep the Turkish input, optionally add a short meaning-preserving English search query, and fuse ranked lists within Jung’s scope. Test everyday Turkish, explicit terms, polysemy, code-switching, corrections, negation and literal meanings. For example, Turkish “gölge” can refer to literal shade, and “tip” can refer to an everyday category. Check that expansions preserve who experienced what and whether a proposition was questioned or asserted. Enable translation, reranking or a confidence threshold only on the basis of held-out evaluations. Calibrate separately per configuration and language, and make abstention possible.

### Terminology for Turkish responses

The English documents are canonical. Use these translations for response generation and, if measured, as candidates for query expansion. The casual equivalents are contextual paraphrases.

| English concept | Turkish rendering | Preserve this distinction |
| --- | --- | --- |
| Consciousness and personal unconscious | bilinç ve kişisel bilinçdışı | “Sonradan fark etmek” describes an observation. It need not imply a concealed memory. |
| Collective unconscious and archetype | kolektif bilinçdışı, arketip | Distinguish the proposed form from an image or a learned story. |
| Persona | persona, toplumsal rol, dışarıya gösterilen yüz | “Maske” can imply deceit. Clarify the adaptive role when using it. |
| Shadow and projection | gölge, kabullenmekte zorlanılan yönler, yansıtma | A criticism or boundary does not itself establish projection. |
| Individuation and integration | bireyleşme, psikolojik bütünleşme | Bireyleşme differs from bireycilik. The Jungian Self can be rendered as “Benlik (Self)” when academic precision matters. |
| Introversion and extraversion | içedönüklük, dışadönüklük | Distinguish historical attitudes, modern traits, shyness and a test score. “Duygu” is a value-evaluating function in Jung’s technical usage. |
| Feeling-toned complex | duygusal yüklü kompleks, duygusal çağrışım kümesi | Everyday “kompleks” may imply inferiority. Do not assign a label. |
| Dream compensation, symbol, synchronicity | rüyanın telafi edici işlevi, simge veya sembol, eşzamanlılık | Say “Jung’un öne sürdüğü” for the historical hypothesis. Distinguish meaningful coincidence from evidence of outside direction. |

## Privacy and operations

Keep conversation state separate from the knowledge index. Use synthetic tests for evaluation, and track scoped IDs, route, language, version and latency in aggregate. Do not retain live raw prompts, translated queries or personal embeddings by default. Minimize data sent to hosted providers and confirm provider handling, retention, access and deletion before enabling their use with private messages. Respect selected language and known location separately. Supply current jurisdiction-specific emergency information only from the application’s verified resources. Allow general safety responses to work during inference or index outages.

Before availability to users, review the corpus and source scope, run the mixed-index isolation probes and the full paired model evaluation, and check human safety review in each language. Keep Freud and Jung selectable under separate namespaces. This package contains no application implementation or production metrics.
