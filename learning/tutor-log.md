# Tutor log

Results of vbench-tutor sessions. One row per test per session; the latest row for a test is its current state.

| Date | Test | Criterion | Purpose | Mapping | Prediction | Result | Gap or note | Next review |
|---|---|---|---|---|---|---|---|---|
| 2026-11-28 | test_returns_answer_and_metadata | AC-001-03 | got it | partly → got it | got it | Go | requested vs served model: where each comes from, and why they differ | 2026-11-29 |
| 2026-11-28 | test_sends_one_user_message | AC-001-03 | got it | missed → missed → got it (revisited same day) | got it | Go | whole-dict == rejects extra and missing keys; cleared after a REPL check | 2026-11-29 |
| 2026-11-28 | test_missing_usage_gives_unknown_token_counts | AC-001-03 | missed → got it | got it | got it | Go | why usage can be missing (OpenAI-compatible servers) and None = unknown, not 0 | 2026-11-29 |
| 2026-11-28 10:52 | test_truncated_answer_keeps_its_finish_reason | AC-001-03 | missed → got it | partly → got it | got it | Go | why truncation matters: "Par" + length = cut off, not wrong; the partial text must be kept | 2026-11-29 |
| 2026-11-28 11:19 | test_refusal_is_a_response | AC-001-04 | partly → got it | got it | got it | Go | refusal is an answer for the judge to grade (can be PASS in a safety benchmark), not an error | 2026-11-29 |
| 2026-11-29 08:03 | test_untrustworthy_replies_raise | AC-001-05 | partly → missed | partly → got it | missed → missed | No-go | didn't yet know what choices/content are (explained); how match= ties each row to its own guard's message | 2026-11-30 |
| 2026-11-29 08:12 | test_untrustworthy_replies_raise | AC-001-05 | partly → got it | got it | got it | Go | retried same day: match= checks the words, so the row whose guard message changed fails | 2026-11-30 |
| 2026-11-29 08:29 | test_http_errors_are_translated | AC-001-06 | got it | got it | partly → got it | Go | anti-corruption layer; matches the code, not the message; a sibling error class escapes pytest.raises | 2026-11-30 |
| 2026-11-29 08:41 | test_network_failures_are_unavailable | AC-001-06 | partly → got it | got it | partly → got it | Go | still translation (SDK connection errors), but no status, so the words are checked; an uncaught error falls to the catch-all ConnectorResponseError | 2026-11-30 |
| 2026-11-29 08:55 | test_no_hidden_retries | AC-001-07 | got it | partly → got it | partly → missed | No-go | why the test uses a 500: only a retryable error can expose a hidden retry; a 400 would pass even with retries on | 2026-11-30 |
| 2026-11-29 09:01 | test_no_hidden_retries | AC-001-07 | got it | partly → got it | got it | Go | retried same day: a 500 is retryable, so only it can expose a hidden retry; dropping max_retries= falls back to the SDK default of 2 (3 requests) | 2026-11-30 |
| 2026-11-29 09:19 | test_errors_never_contain_the_key | AC-001-08 | partly (paused) | — | — | Paused | stopped for a break, not a verdict; taught today; open: assert 1 = no leak, assert 2 = message still useful | 2026-11-30 |
| 2026-11-30 07:36 | 3.4 ModelConnector port (base.py, no test) | AC-001-09 | partly → got it | got it | partly → got it | Go | the core names only the port, so connectors swap (fake in tests); repr reads only model and base_url; .strip() fails fast with ValueError (caller's bad value, not a connector failure) | 2026-12-01 |
| 2026-12-01 07:25 | 3.7 FakeConnector (fake.py, no test yet) | AC-001-10 | missed → missed | got it | partly → missed | No-go | (1) fake the server to test a connector, FakeConnector to test code that uses one; (2) ConnectorError is the whole family, so a KeyError escapes except ConnectorError and crashes the run | 2026-12-02 |
| 2026-12-01 07:47 | 3.7 FakeConnector (fake.py, no test yet) | AC-001-10 | partly → got it | got it | partly → got it | Go | retried after teaching: fake the server to test a connector, FakeConnector to test code that uses one; isinstance asks which kind of reply; is None vs falsy (an empty answer is still an answer) | 2026-12-02 |
