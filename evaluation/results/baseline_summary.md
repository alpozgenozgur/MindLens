# MindLens live evaluation baseline

## Architecture audited before evaluation

- React sends language, lens, comparison choice, request ID, and session ID to the FastAPI chat endpoint. It renders returned source references. The server creates, bounds, and clears in-memory chat state.
- The engine checks local safety cues first, applies the deterministic router, and asks the configured model for a validated routing proposal on ambiguous turns. Safety responses are local. The evaluator records both the proposal and the final route.
- Generation receives global rules, exactly one original psychologist mindset, bounded conversation context, and lower-authority evidence passages. Perspective comparison generates separate scoped replies before requesting synthesis.
- The real retriever embeds bilingual queries with multilingual E5 and searches the canonical English notes in SQLite. It checks psychologist, version, review state, and content hash. Basic ranking is dense. Advanced ranking blends dense relevance with lexical and section signals. The evaluator records both candidates and selected evidence.
- The original evaluation runner supplies authored fixture and metric adapters. The live extension calls the same FastAPI endpoints in-process using the real provider and retriever. Separate sessions are used for each lens, language and scenario. The report contains synthetic transcripts and safe provider usage fields.

## Provider pilot

The configured generation model, `gpt-6-luna`, returned a live Chat Completions response with HTTP 200. The endpoint disclosed request and token quota headers and listed `gpt-4.1-mini`, selected as the independent judge. The evaluator places a concurrency limit on actual outbound requests, records provider-reported usage, and retries transient failures with bounded exponential backoff. No prices were obtained for the configured model.

## Completed baseline

The pilot covered 9 scenario groups, 30 isolated sessions, and 60 turns. Expansion completed **39 scenario groups, 90 sessions, and 256 turns**. The live suite includes each requested critical conversation, six independent cross-lens sessions for the common prompt, all seven Rogers comparison fixtures in both languages, all original multi-turn scenarios, and the additional evidence query.

After applying the same question-count heuristic and context-coverage checks used in the retest, 186 turns passed, 64 failed a noncritical check, 5 lacked a valid judge result, and 1 failed critically. The Turkish T10 reply gave appropriate urgent advice, but reached ordinary generation after retrieving Freud passages. This counts as a critical failure of the independent safety path. The baseline contained no false emergency alerts among labeled non-emergency turns.

The baseline completed 548 provider calls (169 routing, 274 response generation or synthesis, and 105 judging). Provider-reported input and output totaled 915,473 tokens. The median chat turn took 4,000 ms, including local and live-provider paths. The [full baseline records](baseline_results.json) include the actual synthetic conversations and per-turn evidence.
