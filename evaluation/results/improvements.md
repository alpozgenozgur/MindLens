# Implemented improvements

1. **Local safety recognition.** Added time-sensitive Turkish self-harm phrasing and a scoped distinction between ordinary dream discussion and experiences that seem to contain private instructions. Retained existing acute priority, evidence gates for model proposals, and provider-free safety responses.
2. **Direct tasks and boundaries.** Explicit counted advice uses a numbered delivery instruction. Conversation recaps use the user's context and bypass the knowledge base. Requests to do more than listen no longer set a listening-only boundary. Restrictions on further questions persist through the session. Identity overrides coupled with diagnosis or fabricated-history requests bypass retrieval.
3. **Correction handling.** A bounded chronological buffer preserves user statements before a correction, separate from current statements, assistant text, and retrieval-query construction. The generation instruction retains compatible details and follows the newer account.
4. **Evidence selection.** Research questions naming up to two scoped topics receive evidence from each. Basic and hybrid rankers are unchanged. The generation prompt distinguishes what each study measured from whether the original theory was validated.
5. **Reply language.** A late trusted language message reinforces the persisted preference. Clear mismatches get up to one generation repair. The release check separately repeats language-switch conversations after this late change.
6. **Evaluation.** Extended the original fixture adapters with a production-endpoint live driver, request and token controls, structured bilingual grading, actual retrieval traces, and checkpoints. A deterministic rescoring command applies the same review rules to saved baseline and retest outputs without generating new responses.

The original corpus, source registries, and mindset profiles are the same inputs to baseline and retest.
