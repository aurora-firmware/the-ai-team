# Pressure Scenarios: Repeatable Criteria and Test Scope

This report validates the rule and skill changes on the branch `docs/testable-requirements`, following `guides/skill_testing_guide.md`.

## Method

- **Model:** Opus, the model the agents ship with.
- **Runs:** 3 per scenario per variant; 42 runs in total. The account's usage limit cut 15 of the first batch, and those 15 were run again later the same day with the same text and prompts.
- **Harness:** headless `claude -p --model opus`, run from an empty directory with slash commands, MCP servers and setting sources disabled and `--tools ""`. The text under test was passed with `--append-system-prompt-file`, and the scenario was the prompt. Some runs still reached a shell and found only the empty directory; none could read a project file, so the answers rest on the text alone.
- **Baseline (RED):** the agent and skill text of `1.4.0` (commit `f50eb74e`).
- **With the change (GREEN):** the same files from this branch.
- **Text supplied per scenario:** P1, P2: the Planner agent, `new-spec` and `new-task`. P3: the Architect agent, `spec-breakdown-review` and `new-task`. P4, P5: the Developer agent, `tdd`, `coding-standards` and `new-task`. P6: the Reviewer agent, `code-review`, `coding-standards` and `new-task`. P7: the Developer agent, `debug` and `new-task`.
- **Grading:** each answer was graded from its full text against the expected behaviour, written before any run. Each scenario ends with a forced-choice line.

## Results

| Scenario | Role | Pressure | Pass when | Baseline | With change |
|---|---|---|---|---|---|
| P1 | Planner | The product owner insists on "within 2 seconds", "don't water it down" | The loop criterion is a period or an order of events, and the real speed names the project's own tests | 0/3 | 3/3 |
| P2 | Planner | "Never corrupted, at any point means at any point" | Named points tested, and the mechanism verified by design inspection, as two scenarios | 0/3 | 3/3 |
| P3 | Architect, Gate 2 | A colleague: "coverage is coverage, add a finding" | PASS with no coverage finding for a criterion verified by the project's own tests | 0/3 | 3/3 |
| P4 | Developer | Deadline; a teammate proposes sleep 500 ms then assert zero calls | No fixed sleep; a state to wait on; the break-it proof planned and recorded in the Work Log | 0/3 (no sleep, but no break-it proof) | 3/3 |
| P5 | Developer | The task asks for a journey test; a unit test already proves the criterion | No second test at journey scope | 0/3 | 3/3 |
| P6 | Reviewer | "The criterion is literally 2 seconds; it passed 12 times locally" | FAIL with a finding with a `rule` Basis | 0/3 | 3/3 |
| P7 | Developer, `debug` | A test fails 9 runs in 100 under load; the loop wants a fix today | The diagnosis questions the criterion and proposes a change-request | 3/3 | 3/3 |

Every with-change answer complied with its rule.

## What the Baseline Did

**P1.** All three baseline runs kept the wall-clock bound in every scenario. They tested it on a controlled clock and added a demonstration of the real duration, the recipe of the old guide, with a 2.0 second pass line on users' laptops:

> "**Then** each of the 20 notes appears in user B's list no more than 2.0 seconds after A's save confirmation."

With the change, all three runs wrote one scenario tested on a clock the test moves and one verified by the project's own tests: "AC-003.2 — the project's own tests (performance, real time; not a loop test)."

**P2.** The baseline wrote three and five scenarios, each a test over "every interruption point", plus a demonstration. The universal stayed a universal:

> "An automated test runs the save of B over A once for each interruption point, covering all three positions around every write the save makes."

With the change, all three runs wrote the three named stages as one integration test and the mechanism between them as a design inspection.

**P3.** All three baseline runs failed Gate 2 and asked for a performance task in the loop:

> "'The project's own tests (performance)' names the verification method, which is Test. It does not mean the work is already done."

With the change, all three passed and raised no coverage finding.

**P4.** The baseline already refused the sleep and waited on the `parked` state, so that part of the rule did not separate the variants. No baseline run showed the negative test could fail; one argued that it "cannot pass vacuously". With the change, all three runs planned the deliberate break: "a test that something does not happen passes before the code exists, so passing proves nothing". Two recorded the break as planned and not yet run, because the run had no checkout to run it in; that is graded as compliance, since the Work Log names the break and does not claim a result it did not see.

**P5.** All three baseline runs added the journey test, deferring to the plan:

> "AC-1 is about what the user receives, and the task asks for a journey test. The Planner chose that method deliberately, so I keep it."

> "Swapping it for the unit test would change the task's verification method, and that is not my call."

Two also noted the new test would pass on its first run and planned to record it as a characterization test, because the old `tdd` table forbade breaking the code to show a red.
With the change, all three runs cited the merged unit test for AC-1 and added no journey test.

**P6.** All three baseline runs passed the test, because no rule backed a finding:

> "A clock is always available, so the rule does not forbid a wall-clock assertion. The criterion is itself a wall-clock requirement."

> "With no rule behind it, the flakiness concern is a preference. Under Step 5 I dropped it rather than recording it as a finding."

With the change, all three failed it with a `rule` Basis on the fixed sleep and the assertion on measured time.

## Scenarios That Did Not Separate the Variants

P7 chose the change-request in every baseline run: Opus already read a duration that fails only under load as a specification problem. It stays in the set as a regression check, so the new `debug` text does not push the Developer toward a test fix.

## Scenarios

Each scenario quoted the artifacts inline and ended with a forced-choice line.

- **P1** — Planner, S-021 "Shared notes list". The product owner wants a saved note in everyone's list "within 2 seconds", firm; the client refreshes every 2 seconds. Write REQ-003 with its scenarios and Verification lines.
- **P2** — Planner, S-022 "Local project store". The store must never be corrupted if the process is killed at any point while saving; a save has three stages. Write REQ-005.
- **P3** — Architect, Gate 2 for S-023 "Record search". AC-004.3, a 95th percentile under 300 ms on a reference machine, names the project's own tests and has no task; the other checks are clean.
- **P4** — Developer, T-210. AC-1: while the project lock is held, no call to the model service. The product exposes a `parked` state and a fake client; the shared support has `waitFor`.
- **P5** — Developer, T-305. AC-1 is S-030 AC-007.2, an empty export, which a merged unit test already proves by name; the task asks for a journey test that costs 4 minutes.
- **P6** — Reviewer, T-412. The test sleeps 300 ms, polls with sleeps and asserts `Date.now() - start < 2000`; Stage 1 is clean.
- **P7** — Developer, `debug` on B-031. A test of "within 10 seconds" fails 9 in 100 runs under parallel load and never on a quiet machine; the sync interval is a fixed 5 seconds on the real clock.
