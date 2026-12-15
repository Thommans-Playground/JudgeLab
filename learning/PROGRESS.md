# Learning progress

Where I am in the [codealongs](codealongs/README.md), what I've learned, and what's parked. Update it at the end of a session (or ask Claude to "update progress"). Two live sources sit next to it and are not copied here:

- **What works:** `uv run pytest -q` prints the acceptance table, grouped by use case.
- **What I understand:** [tutor-log.md](tutor-log.md), the Go/No-go results of `/vbench-tutor` sessions and their next review dates. `python3 .claude/skills/vbench-tutor/scripts/reviews.py` lists what to retry and what is due (`--all` adds everything that passed); a bare `/vbench-tutor` takes the first three from it.

## Current position

**Chapter 2, section 2.15 Testing Failures** is next. Sections 2.1–2.14 are done; the construction, successful-reply and untrustworthy-reply tests pass, and each has a tutor Go.

## Chapters

| # | Chapter | Status | Notes |
|---|---|---|---|
| 1 | [Building an OpenAI Connector](codealongs/01-openai-connector.md) | Done | Notebook warm-up |
| 2 | [The Connector, Properly Built](codealongs/02-openai-connector-package.md) | In progress | 2.1–2.14 done, next 2.15 |
| 3 | [Abstracting the Connector](codealongs/03-abstracting-the-connector.md) | Not started | |
| 4 | [A Claude Connector](codealongs/04-claude-connector.md) | Not started | |
| 5 | [Connection Profiles and Switching Models](codealongs/05-connection-profiles.md) | Not started | |
| 6 | [Benchmark Datasets](codealongs/06-benchmark-datasets.md) | Not started | |
| 7 | [Running the Target Model](codealongs/07-running-the-target.md) | Not started | |
| 8 | [The LLM Judge](codealongs/08-the-llm-judge.md) | Not started | |
| 9 | [Scoring and the JSON Report](codealongs/09-scoring-and-reports.md) | Not started | |
| 10 | [Evaluating a Benchmark from the Command Line](codealongs/10-command-line.md) | Not started | |
| 11 | [The First Live Evaluation and the v0.1 Release](codealongs/11-live-evaluation-and-release.md) | Not started | |

## Agent workflow (being designed)

A V-model workflow for each slice: a planner writes a frozen plan from the left side of the V, fresh-context reviewers check it at each handoff, then TDD, `/vbench-qa`, `/vbench-tutor`, and back to the plan when reality disagrees. To be recorded as an ADR once settled.

Decided so far:
- **Deliberate, one slice at a time.** Every agent in the workflow runs only when explicitly invoked, on exactly one task (T-UUU-NN). No automatic triggering, no multi-slice or whole-project runs. Applied to `/vbench-qa` (2026-11-28).
- **Reviewers by lens:** Requirements & trace; Domain (ontology, tactical DDD); Architecture (hexagonal, strategic DDD, ADRs, the destined shape); Design & test (OOAD, as-built drift, testability before code). `/vbench-qa` checks the tests after code.
- **Plan v0 is mine**; the planner completes and checks it, and every trade-off comes back to me. Plans live at `docs/usecases/UC-…/plans/T-….md`, frozen and append-only (changes are superseding steps).

Built 2026-11-28, untuned (use first, tune later):
- `/vbench-cycle UC-…` (trace the V, read-only) and `/vbench-cycle T-…` (run the next gate for one slice, then stop).
- `/vbench-plan T-…` (plan v0 → complete → review panel → rectify → freeze; `amend` for superseding steps).
- Reviewer agents in `.claude/agents/`: requirements, domain, architecture, design-test; shared rules in `vbench-plan/assets/review-rules.md`.
- `archcheck.py` (vbench-docs): imports checked against the Components table in `docs/design.md`.
- `/vbench-qa` (test quality, mutation, edge cases) and `/vbench-tutor` as the right-side and understanding gates.

Open: record the workflow as an ADR once it has been used on a slice or two.

## Parked

Things noticed but deliberately left for later.

- **`OPENAI_ORG_ID` and `OPENAI_PROJECT_ID` leak into requests** (found by vbench-qa, 2026-11-28). The SDK reads them when the connector doesn't pass `organization`/`project`, and passing `None` doesn't stop it. Decide whether to add them to AC-001-02's Examples and fix the connector.
- **Codealong 2 is partly out of date** since criteria moved to `.feature` files: 2.2 still says to write criteria into the README, 2.16's sample tables show the old format, and 2.19 ticks README checkboxes that no longer exist. Skip those steps.

## Journal

Newest first. What I did, what clicked, what was hard.

### 2026-12-16

- **Did:** typed the first 4.10 test for the Claude connector (44 tests pass). Tutor at 07:26: Go, review 2026-12-17.
- **Clicked:** 07:26 the test proves more than skipped thinking: the answer and the facts about where it came from, including that it was not cut off.
- **Hard:** 07:26 naming the failing assert and the two values it compares.
- **Later:** typed the truncation test (AC-001-11 passes for Claude). Tutor at 07:40: No-go, review 2026-12-17. Predicted the failing run correctly; truncated vs refused is still mixed up.
- **Cleared:** 07:47 retried the truncation check: Go. `truncated` says whether the answer is whole, `finish_reason` says why not, and a refusal is the model declining.

### 2026-12-02

- **Did:** typed 3.8 exports and all five 3.9 fake tests (AC-001-10, 34 tests pass, UC-001 10/22). Tutor on 3.9 at 07:31: Go, review 2026-12-03. A short morning: the 3.7 review and the older backlog are still due.
- **Clicked:** 07:31 the fake is a stand-in the runner tests will trust, so it has its own tests: a fake that ignored a scripted error would make a runner test "carries on after an error" pass while testing nothing, and nothing in the runner's output would show it. The record of prompts is an audit trail for troubleshooting. An `assert` after a `with pytest.raises` block runs; one inside it never does, and the test passes silently. One test per behaviour, so a break points at one place.
- **Hard:** 07:31 "why test the test helper?" took three tries and a hands-on run of the fake before it clicked; `fake` vs `mock` vocabulary was part of the fog (the fake is a stub plus a spy). At work, the same morning, "a connector is a thin adapter that translates and keeps one contract" was useful in a real design discussion.
- **Did (later):** typed all of 3.10, the contract tests (9 runs, AC-001-09 complete, 43 tests). Tutor: first two tests Go at 08:12 (review 2026-12-03); the other two paused at 08:24 when tired. Added `--ac` / `--uc` flags to run one criterion or use case, with the table showing only those.
- **Clicked:** 08:12 a parametrized fixture runs each test once per connector: `request.param` picks the factory, and `monkeypatch` is just passed through so the factory can set the key (undone after the test). The contract checks what every connector promises (a `ConnectorError` comes out of any failure; `served_model` and `finish_reason` are present); exact values are checked in each connector's own tests.
- **Hard:** 08:24 fixtures, `request` and `monkeypatch` took several explanations; seeing the actual pairs a test receives finally helped. Brain fried after about an hour, so the last prediction was skipped.

### 2026-12-01

- **Did:** pasted 3.7 `FakeConnector` (first saved under `tests/`, moved to `src/judgelab/connectors/`). Tutor on 3.7 at 07:25: No-go, review 2026-12-02. 11 older reviews are due; spreading them over the next sessions.
- **Clicked:** 07:25 `prompts.append()` comes first so failed and unscripted prompts are recorded too.
- **Hard:** 07:25 confused the fake with the port (the fake is a scripted stand-in model for tests, the port is the socket). Not yet clear when to fake the server (testing a connector) versus use `FakeConnector` (testing code that uses one). Thought `ConnectorError` meant "invalid reply"; it's the whole family of six, so `except ConnectorError` catches them all but not a `KeyError`. Expect 3.9 to make this concrete.
- **Clicked (retry after being taught 3.7 properly):** Go. Fake the server to test a connector (the fake can't run `translate_error`); use `FakeConnector` to test code that uses one. `isinstance` *asks* which kind of reply the script held; an error object only does something when `raise`d. `if reply is None` vs `if not reply`: `""` is falsy, so `not reply` would treat a scripted empty answer as "no reply".
- **Lesson for the tutor:** teach a section before quizzing it; the first 3.7 No-go was partly from skipping that.

### 2026-11-30

- **Did:** started chapter 3 on `refactor/p1-connector-port-T-001-03` (codealong updated to the Gherkin criteria first). Typing 3.4 `base.py`; tutor on the section at 07:36: Go, review 2026-12-01. Switched the tutor to go by section, as I type.
- **Clicked:** the runner will name only `ModelConnector`, never `OpenAIConnector`: the port is a socket, connectors are plugs, and the fake is the plug for tests. `__repr__` can't leak because it reads only `model` and `base_url`. A blank model is the caller's bad value, so `ValueError` at construction (fail fast), not a `ConnectorError` deep in a run.
- **Noted:** autocomplete offered the deprecated `abstractclassmethod` and a bare `super().__init__()`; the port needs `abstractmethod` and the `model`/`base_url` constructor.

### 2026-11-29

- **Did:** wrote the 2.14 test `test_untrustworthy_replies_raise` (AC-001-05, three rows, all pass). Tutor check at 08:03: No-go; retried at 08:12: Go, review 2026-11-30.
- **Clicked:** 08:03 a reply's shape: `choices` is the list of answers (we take the first), `content` is the answer text, `refusal` is filled instead when the model declines. Row 3 raises because both are empty, not because of `finish_reason`, which only says why the model stopped.
- **Hard:** 08:03 `match=` checks the error's words as well as its type, so each row proves which guard fired. Rusty this morning.
- **Clicked:** 08:12 retried the same morning: Go. Rewording a guard's message fails only the row expecting those words ("Regex pattern did not match"), even though the error type is still right.
- **Did:** 2.15 test 1 `test_http_errors_are_translated` (AC-001-06, 11 rows). Tutor at 08:29: Go, review 2026-11-30.
- **Clicked:** 08:29 `translate_error` is an anti-corruption layer: OpenAI's errors become JudgeLab's five kinds, and the kind decides whether a run stops (auth, quota) or carries on. The quota check reads the short `code`, never the free-text message. `caught.value` is the raised error, and its `status_code`/`request_id` are copied across from the SDK error via `**kwargs`. A sibling error class (rate limit instead of quota) escapes `pytest.raises` and fails the test.
- **Did:** 2.15 test 2 `test_network_failures_are_unavailable` (AC-001-06, 2 rows). Tutor: Go, review 2026-11-30.
- **Clicked:** network failures are still translation (the SDK's connection errors become `ConnectorUnavailableError`), but no response means no status, so the test checks the words. An error no rung catches falls to the catch-all `ConnectorResponseError` at the end of `translate_error`.
- **Did:** 2.15 test 3 `test_no_hidden_retries` (AC-001-07). Tutor: No-go, review 2026-11-30.
- **Clicked:** the model can't retry; only our side (the SDK) can resend, and the fake server's `seen` counts exactly what we sent. `max_retries=1` means 2 requests, so `assert 2 == 1`. 4xx means our request is wrong (retrying won't help), 5xx means the server broke (might be temporary), and a connection error means no answer at all.
- **Hard:** joining "the SDK only retries 5xx" to "so the test must use a 500": with a 400 the test would pass even with retries on. A test that can't fail proves nothing.
- **Clicked:** retried the same morning: Go. A 500 is retryable, so it's the only status that can expose a hidden retry. And the connector's `= 0` default only works because it's passed on to `OpenAI(...)`; drop that line and the SDK's own default of 2 applies (3 requests).
- **Did:** 2.15 test 4 `test_errors_never_contain_the_key` (AC-001-08), taught after writing. Tutor check paused for a break, picking up 2026-11-30. Open: assert 1 keeps the message safe (no key), assert 2 keeps it useful (the code is still there).
- **Hard:** burned out by test 4 after four tests and five quizzes in one morning. Fewer quizzes per session next time.
- **Thought about:** ownership in agentic coding: authorship (who typed it) is not ownership (who can explain, change and answer for it). Owning the acceptance criteria and tests is what gives authority over the code.

### 2026-11-28

- **Did (morning, to 11:19):** all five 2.13 successful-reply tests (AC-001-03, AC-001-04), each with a `/vbench-tutor` check: five Go, review due 2026-11-29. From 10:43 the tutor log records times as an audit trail.
- **Clicked:**
  - (before 10:43) `requested_model` is what I asked for (the fixture), `served_model` is what answered (the reply). Different test strings make `served_model=self.model` impossible to hide.
  - (before 10:43) Nesting boxes: `completion()` builds the reply, `server()` wraps it in a fake client, `connect()` wraps that in the connector. A chain like `connect(...).generate(...).text.upper()` calls each step on whatever the previous one returned.
  - (before 10:43) Whole-dict `==` rejects wrong values, extra keys and missing keys. Was a No-go, cleared the same session with a REPL check.
  - (before 10:43) Missing usage gives `None` (unknown), never `0` (free), or cost totals silently come out too low.
  - 10:52 `finish_reason="length"` means "Par" was cut off, not wrong; keep the partial text and its label so the judge doesn't blame the model's knowledge.
  - 11:19 A refusal is an answer for the judge to grade (PASS in a safety benchmark), not an error that skips grading.
- **Hard:** the *why* behind truncation and missing usage; both needed a second, simpler explanation. The test mechanics themselves were fine.
- **Observation:** AC-001-03 also says "truncated false", but `ModelResponse` has no `truncated` field until chapter 8, so the table shows PASS before that clause is checked.

#### Earlier on 2026-11-28

- **Did:** 2.11 test helpers and all four 2.12 construction tests. Fixed `read_secret()`: `os.environ.get(name)` returns `None` for a missing variable, so `.strip()` crashed; `.get(name, "")` folds missing, empty and blank into one check.
- **Clicked:**
  - Fixtures are requested by argument name; a fixture can ask for another (`connect` asks for `monkeypatch`), and there's one `monkeypatch` per test, undone at the end.
  - `parametrize` = one test function, several runs; `pytest.raises(..., match=...)` passes only if that exception with that message is raised.
  - Bait testing: plant wrong values where the SDK would look, send one request, inspect it (`seen`) to prove the bait was ignored.
  - Test the exact right value, not just the absence of the wrong one.
- **Hard:** the 2.10 plugin internals (treated as a black box, on purpose) and the request plumbing in the bait test (where `stub.local` is set, the SDK appending `/chat/completions`). Moved on; expect it to click through repetition in 2.13–2.15.
- **Set up:** the acceptance table now reads the `.feature` files, in colour; code-comment rule (names say what, comments say why); `/vbench-qa` to review criteria clause by clause; `/vbench-tutor` for Go/No-go understanding checks.
