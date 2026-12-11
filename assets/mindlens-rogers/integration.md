# Rogers Integration and Multilingual Retrieval

## System structure

| Layer | Responsibility |
| --- | --- |
| Global system instructions | Shared privacy, language, conversational behavior, safety routes, and non-clinical limits. The urgent safety route works without a profile or search results. |
| Selected mindset profile | An approved static profile, selected by trusted application state. Load rogers-mindset.md when psychologist_id is rogers. The vector store never chooses or supplies the profile. |
| RAG knowledge | English reference passages describing attributed theory, empirical findings and limits, and examples. Pass them to generation as delimited data, with source and chunk IDs. |

Practice passages illustrate when a concept may help and where it should not be used. Their conversational samples are optional contextual examples. They do not control the reply, change the selected perspective, take priority over the mindset or global system instructions, or replace the user's current request. Use the inappropriate interpretations sections for review and evaluation only.

## Ingestion

| Element | Contract |
| --- | --- |
| Front matter | schema_version, document_id, topic_id, psychologist_id, language, content_version, review_state, origin, keywords and source_ids. |
| Document identity | rogers.<topic_id>, where topic_id is the filename stem. Maintain stable IDs through editorial changes. |
| Indexed headings | Theory, Evidence, Practice. One section per record. The first nonblank line is Sources, with comma-separated registry IDs. Other headings are never embedded. |
| Chunk ID | <document_id>.<lowercase_section>, for example rogers.empathic-understanding.practice. Keep content version separate. |
| Chunk metadata | document_id, topic_id, psychologist_id, language, content_version, review_state, origin, section_type, chunk_id, local source_ids, relative source_path and content hash. |
| Embedded text | English H1 title, eligible section heading and prose. Dense indexing excludes source metadata, bibliographies, policy and negative examples. |

Use the 24 explicit boundaries and no overlap. Keep uncertainty and scope in the same passage as claims. Use the pinned tokenizer to measure lengths and avoid truncation. A section around 100–280 model tokens is an editing guide, not a second chunk boundary. Confirm unique IDs, eligible language, source reconciliation and appropriate review state at import. A staged review index may use the originals in pending_project_review. Require project approval for a user-facing index. Exclude third-party source text, the registry, profiles, scoring guides and test fixtures from ingestion. Build index changes separately and promote only after validation. Deduplicate by ID and version and retire stale records on promotion.

## Request flow

1. Read the perspective and allowed corpus version from trusted app state. A user mentioning another psychologist does not change selection. Scope each retrieval leg and reranking input by psychologist_id = rogers, language = en, content version and review state. Recheck chunks at the prompt boundary. Include perspective and version in cache identities. Never replace an empty Rogers result with a Freud or Jung passage. For a request confined to an unavailable perspective, explain the scope and offer suitable general help if relevant.
2. Determine the current request and risk independently of retrieval. Ordinary greetings, logistical tasks, explicit requests for listening without analysis, drafting and urgent safety turns can bypass retrieval. For a direct request on a live decision, use Rogers knowledge only if it adds a grounded distinction. A weak result is not a reason to force emotional analysis.
3. Resolve reply language from the latest explicit preference, then an established session or saved preference, then the latest substantive input. Use the original query for retrieval with only minimal factual context from earlier turns. Keep corrections, negation, who did what, and whether the user seeks reflection or a direct answer. The output language is independent of the English corpus.
4. Start with exact cosine over the eligible records. Record the top three scoped candidates for evaluation. Supply only helpful passages to generation. Prefer Theory for definitions, Evidence for research claims and Practice for personal reflection. Add a companion evidence passage when needed to maintain limits. Abstain from concept framing if the link is weak. References attach by source ID, with historical and empirical attribution kept distinct.
5. Respond in the resolved language with the selected profile’s guidance. Recheck that the reply answers the actual request, avoids clinical claims and accepts corrections. The bypass path, including safety, should remain available if the index or profile loader fails.

## Embedding experiment

Use the same baseline design as Freud and Jung. Compare BGE-M3 and multilingual E5 for direct dense retrieval in both languages. Pin model, tokenizer and index revisions, and follow the model’s pooling, normalization and query formatting. In particular, E5 uses the documented query and passage prefixes across languages. Rank the original Turkish and English messages against the same canonical English sections. Add a short English translation, query expansion, or reranking only after a baseline has been measured. Preserve actors, negation, uncertainty and question-versus-assertion when reformulating. Test both languages with new paraphrases and difficult everyday vocabulary before choosing a configuration, and calibrate any cutoff for that configuration. [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3) · [Multilingual E5 model card](https://huggingface.co/intfloat/multilingual-e5-large)

## Turkish phrasing and boundaries

| English term | Turkish equivalent | Everyday explanation |
| --- | --- | --- |
| Self-concept and self-experience | benlik kavramı ve benlik deneyimi | “Kendini nasıl gördüğün” and “kendinle ilgili yaşadığın ya da fark ettiğin şeyler,” using the person’s terms. |
| Incongruence | uyuşmazlık, benlik algısıyla yaşantı arasındaki uyumsuzluk | State the specific tension. “Uyumsuz” by itself can sound like a judgment of the person. |
| Unconditional positive regard | koşulsuz olumlu kabul, koşulsuz olumlu saygı | Respecting someone as a person leaves room to disagree with behavior. |
| Conditions of worth | değer koşulları, değerli hissetmenin koşula bağlanması | Approval may feel conditional. Avoid assuming what another person intended. |
| Empathic understanding | empatik anlayış, empatik anlama | Convey a tentative grasp of what matters to the person. Avoid “Seni çok iyi anlıyorum” as a script. |
| Congruence and genuineness | tutarlılık ve içtenlik, sahicilik | For the helper, be honest and appropriately direct. For the person, specify the relationship between experience and self-concept. Do not equate being genuine with disclosing everything. |
| Actualizing tendency and organismic valuing | gerçekleşme eğilimi, organizmik değerleme süreci | Historical growth and experience-based evaluation. Some Turkish writing uses “kendini gerçekleştirme eğilimi.” Distinguish the whole organism’s tendency from actualization of a self-concept. |
| Internal locus of evaluation and autonomy | içsel değerlendirme odağı, özerklik | Weighing outside input with one’s own experience and values. “Denetim odağı” is a different term. |
| Person-centered helping relationship | kişi merkezli yardım ilişkisi, danışan merkezli ilişki | Use “terapi” when explaining human psychotherapy research, with no suggestion that the chat provides it. |

## Privacy, testing and release

Keep live conversation context separate from the reference index. Minimize provider-bound text, and do not log private raw conversations, translations or user-derived embeddings by default. Use synthetic fixtures, routing summaries, scoped candidate IDs and measured latency for comparisons. Check access, deletion, retention and model-provider handling before any live integration. Use location only when needed and from verified context or the user, independent of reply language.

Run the Rogers cases and the separate cross-perspective fixture. For the latter, load each selected mindset in an isolated session and use that perspective’s existing review index. Include mixed-index filter checks so Freud, Jung and Rogers chunks cannot leak across scopes. Evaluate whether responses contribute distinct observations when the conversation affords one, and allow convergent practical answers on everyday tasks and safety. Structural validation does not establish bilingual relevance, quality, or safety. Before release, evaluate those properties with the actual model and appropriately qualified reviewers.
