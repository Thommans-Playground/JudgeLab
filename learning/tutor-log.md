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
