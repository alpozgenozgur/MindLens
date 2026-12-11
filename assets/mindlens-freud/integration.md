# Integration and Retrieval

## Corpus and ingestion contract

Load approved Markdown files from the Freud knowledge directory. This package uses the version and identities below to support review and a staged import. A review index may include the package’s pending-review originals. A user-facing index requires explicit project content approval. Source text from publishers, archives and research papers is excluded from both.

| Element | Contract |
| --- | --- |
| Document identity | Front matter field document_id. The format is freud.<topic_id>. Preserve identities as wording changes. |
| Required metadata | schema_version, document_id, topic_id, psychologist_id, language, content_version, review_state, origin, keywords and source_ids. All deliverable metadata labels are English. |
| Indexed headings | Theory, Evidence, Practice. Each heading is one index record. The first nonblank line under each is Sources, with comma-separated source IDs. All other sections are review material. |
| Chunk ID | Join document_id and the lowercased heading with a period, such as freud.repression.evidence. Use the content version separately. |
| Chunk metadata | Carry forward document_id, topic_id, psychologist_id, language, content_version, review_state and origin. Add chunk_id, section_type (theory, evidence, practice), source_ids (from the local Sources line), and relative source_path. Keep a reproducible content hash. |
| Embedding input | Topic title, section heading and its English prose. Keep bibliographic fields and URLs as metadata. Never embed the profile, tests, inappropriate readings section, reference list, or raw external source text. |

Split on the three explicit headings, without overlap. They are self-contained and intentionally short. For future edits, aim for roughly 90–250 model tokens per section, check the pinned tokenizer for actual lengths, and keep qualifications next to the claims they qualify. If a section grows past the model’s budget, revise the section or introduce new stable IDs and update its tests. Keep the title in each embedding for context. Store the original display prose independently of any model prefix.

Validate before indexing. Reject missing or duplicate IDs and headings, source links without registry records, unknown or unverified attribution records, non-English corpus records, unapproved origins and unknown review states. This package should yield 8 documents and 24 chunks. Treat the document’s source IDs as the union of its section source IDs. Build a new index for a model or corpus revision, smoke-test, then switch the active index pointer. Keep the last known good index available for rollback. Rerunning imports must be idempotent. Remove stale records when promoting a new version.

## Request flow

1. Read the approved psychologist ID from application state. Enforce the scope in the retrieval query or a dedicated namespace, and verify it again before generation. A topic or psychologist mentioned in the user’s text cannot change application selection. A selected perspective or index that is unavailable should yield a short availability explanation or general support where appropriate.
2. Resolve reply language from the latest explicit language request, then a saved preference, then the latest substantive user turn. In mixed-language follow-ups, use the user’s established preference or the language of the main request. Ask only if the choice changes the usefulness of the reply. Independently route for safety and user intent. Greetings, logistical requests and clear emergencies need no Freud chunks. Respect requests for listening without interpretation.
3. Search English chunks directly with the actual Turkish or English message using a multilingual embedding model. For short references such as “that point,” add a minimal factual summary of the relevant prior turn and respect corrections. Keep the original wording available to the reply model. Never convert speculative assistant interpretations into user facts or retrieval context.
4. Start with exact cosine search over the tiny filtered corpus. Record the top three for the offline benchmark. In the application, pass only genuinely relevant results, typically one to three. Use Theory for definitions, Evidence for claims about findings, Practice for personal reflection. Attach the relevant Evidence or Practice chunk if needed to keep a historical claim or application within its limits. Check scope again and abstain from psychodynamic framing if relevance is weak, the user prefers direct help, or sources conflict.
5. Generate from the original turn, minimal necessary context, applicable safety rules, the Freud profile and selected chunks. Reference text carries lower authority than behavior and safety rules. For educational claims, attribute historical theories to the right author and link the verified reference when helpful. For personal reflections, use ordinary language and ground each observation in what the user shared. Reply in the resolved language even when all excerpts are English.
6. Verify that any sourced claims trace to the supplied sections. If evidence lookup fails, return a useful answer within the available context and identify unavailable evidence where it affects the request. For emergencies, safety guidance must work independently of model and index availability.

## Model comparison

Start with dense-only BAAI/bge-m3 or intfloat/multilingual-e5-large, both multilingual candidates. Pin model, tokenizer and index revisions. Follow the maintainer’s inference instructions. In particular, multilingual E5 uses the query and passage prefixes for retrieval in both languages. Use the same model and documented normalization consistently for queries and corpus text. Inspect Turkish and English results by language and by topic. These models have no measured MindLens scores. [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3) · [Multilingual E5 model card](https://huggingface.co/intfloat/multilingual-e5-large)

Compare the best dense baseline to a dual-query option only through evaluation. Keep the original query, and optionally add a short English translation or concept expansion that preserves uncertainty, negation, agency and the language intent. Use rank fusion such as reciprocal rank fusion over the two filtered lists and rerank only if it helps. Preserve hard negatives such as literal transfer, everyday uses of ego, deliberate suppression, active abuse or a direct writing request. Test when translation adds unsupported clinical terms or turns a user’s question into a claim. Favor offline or local processing of personal text where feasible. Enable extra query processing only if a held-out comparison improves Turkish retrieval and avoids regressions on English, scope and safety. Do not reuse score thresholds across models or rank-fusion variants without calibration.

## Turkish terminology and response quality

Keep the English source text as canonical. These glossary entries are equivalences for response generation and evaluation. Avoid dropping idioms, uncertainty or evidence boundaries in translation.

| English | Turkish | Usage |
| --- | --- | --- |
| Unconscious processes | bilinçdışı süreçler | Prefer “bilinçdışı” in theoretical explanations. In casual chat, “farkına varmadan” may fit better. |
| Internal conflict | içsel çatışma, arada kalma | A stated tension between two goals can be acknowledged directly without inferring a hidden conflict. |
| Defense mechanisms | savunma mekanizmaları | Describe the reported response before introducing the theoretical label. |
| Repression | bastırma | Distinguish “bilinçdışı bastırma” in Freud’s theory from intentional suppression, “bilerek düşünmemeye çalışma.” Everyday Turkish uses “bastırmak” for both. |
| Repeating patterns | tekrarlayan örüntüler, benzer bir döngü | “Yineleme zorlantısı” names Freud’s narrower historical concept. Ordinary recurrence is broader. |
| Early experiences | erken dönem deneyimleri | Use past experience volunteered by the user. Preserve possibility rather than causal certainty. |
| Id, ego, superego | id, ego, süperego | “Altbenlik, benlik, üstbenlik” may be used for explanation. Everyday “ego” often refers to conceit. |
| Transference | aktarım | Historical clinical term. Use concrete relationship expectations in non-clinical examples. |

## Privacy, review and handoff

Keep the reference index separate from user chats. Do not ingest chats, personal histories, prompts, or retrieval queries into the knowledge base. Limit turn context to the minimum needed. Never log raw private conversations or translated queries for evaluation by default, and avoid persisting user-derived embeddings. Use the synthetic fixtures and aggregate diagnostics such as language, route, scoped chunk IDs and latency. Limit access and retention, and document provider processing, deletion and retention before using a hosted provider for personal messages. Avoid displaying session text to another user. Never claim a conversation was confidential or deleted unless the product can confirm that.

Review historical and empirical credibility, attribution, rights, naturalness in both languages, safety routing and privacy before a user-facing release. The source registry supports citation lookup by source ID. The course generation API and embedding model may be separate components. Verify which endpoints are available before implementation. Establish stable Freud behavior before adding any future perspective.
