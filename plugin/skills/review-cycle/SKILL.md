---
name: review-cycle
description: Developer → Reviewer → Architect → integrate cycle of the work loop, including the review-cycle cap and the resume of an in-progress work item. Use when work-loop has claimed or resumed a task or bug and drives it through review and integration.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(integrate), Skill(new-bug), Skill(git-conventions)
user-invocable: false
---

# Review Cycle

`work-loop` runs this cycle in process, for one work item at a time.
It ends with one of the outcomes in Step 9, and the loop continues from there.

## Input Requirements

The calling loop provides:

- **Work item:** its ID, its kind (task or bug), and its file `path` from `ai-team show <id> --json`.
- **Branch:** the `branch` field of the work item's frontmatter: its plan's `feature/<plan-id>-<slug>`, or `task/T-NNN-<slug>` or `bug/B-NNN-<slug>`.
- **BASE:** the `base-commit` field of the work item's frontmatter (`ai-team show <id> --json`).
- **Entry point:** Step 1 (resume), Step 2 (after a claim or a diagnosis), or Step 7 (a diagnosis escalation).
- **Loop name:** the Next Owner value the roles return to: `Development Loop` for a task, `Bug-Fix Loop` for a bug, whichever loop skill started the run.

Work item files live in the local tracker, outside version control.
The loop appends its entries with `ai-team log <id> <entry>`, passing the text on stdin or with `--file`:

| Entry | Heading it writes | Stage it records |
|---|---|---|
| `session` | `### Session N` under `## Work Log` | `review` |
| `diagnosis` | `### Diagnosis` under `## Diagnosis Log` | `implement` |
| `guidance` | `### Architect guidance`; with `--re-review`, ` (re-review)` is added | `review` with `--re-review`, otherwise unchanged |
| `spec-amendment` | `### Spec amendment` | `implement` |
| `amendment`, `deviation`, `escalation`, `note` | `### Task amendment`, `### Recorded deviation`, `### Product owner escalation`, `### Note` | unchanged |

The command creates a missing section and keeps headings inside the text below the entry's own, so no entry can break the file for the next reader.
Rulings and resolutions that belong under a Review Verdict are the only edits the loop makes with Edit.
None of this needs a commit or a branch switch.

The **stage** is a frontmatter field that says where the cycle re-enters when the item is resumed: `diagnose`, `implement`, `review`, `verdict` or `integrate`.
The commands above record it; where a step below says "record stage `<name>`", run `ai-team stage <id> <name>`.

## Run-wide Rules

These rules hold for the whole loop run, from its startup to its run summary.

### Workspace Hygiene

Apply the Workspace Hygiene check of the `git-conventions` skill:

- **At startup**, on the branch the loop starts from.
- **Before leaving a work item that was not integrated** (an `ESCALATED` or `STOPPED` outcome), on its branch.
- **Before the loop ends**, including before reporting any stop.

Between these points the tree is clean by construction: `integrate` runs its own check before the merge and before it returns, whether it succeeded or stopped, and the loop does not repeat it.
A checkout refused because of a dirty tree is not a stop: run the check, then retry the checkout once.

Changes parked by this run are restored when the loop ends, on the branch where they were parked.
A run never ends with untracked files or uncommitted changes that the run itself created.

### Dispatch Discipline

Each role starts cold, and the loop's context is the scarce resource. `using-ai-team` (Roles and Conversations) says how your agent tool starts, continues and ends a role:

- **Name the model tier at every start**, from the table below; it overrides the role definition's default.
- **Keep the work item's roles across rounds.** A later round of the same work item continues the Developer or Reviewer that ran the earlier one, which keeps its session, instead of starting a new one: the Reviewer from the second review on (Step 3), the Developer on the first retry (Step 5).
- **Never paste history into a dispatch.** Pass the work item file path; the role reads what it needs from the file.
- **Pass the diff as a review package**, never through the loop's context (Step 3).

| Tier | Use for |
|---|---|
| cheap | Mechanical, fully specified tasks: a rename, a config change, a transcription from the spec |
| standard | The default for the Developer and the Reviewer |
| top | The Architect, the Planner, and the fresh Developer of the retry ladder |

A task's Developer runs on the task's `tier`, a field of `ai-team show <id> --json`: whoever created the task sized it for that tier. Take `standard` when the task has no `tier` or a value outside the table, and for every bug.

### Green Base

A Developer must know that the full suite is green on its base before its first change, so it can tell a failure it introduced from one already there.
Inside a loop run the integration branch is always known green: whoever started the loop stated it or the baseline guard passed on it, and after that only `integrate` changes it, with a tree that passed.
On a plan branch a later task starts from the head left by the items before it. Each of them was reviewed and passed its own verification there, and the full suite runs once, when the plan's branch is integrated.
The loop tells the Developer so, and the Developer does not run the suite before starting.
In a project with no baseline test command there is no suite to run, and the loop says that instead.

### Reading a Role's Result

Every role returns the report `role-report` defines.
Read its `Result` and `Next Owner`:

- `Result: ESCALATE` or `BLOCKED`, or `Next Owner: Architect` or `Product Owner`: go to Step 7, passing on the escalation block the role appended. For a `BLOCKED` result without one, write the four fields yourself, naming the missing input.
- Exception: a Developer `BLOCKED` because a bug's fix contract is missing or incomplete goes back to diagnosis: return `DIAGNOSE`.
- `Next Owner:` the loop name: continue with the current step.

## Procedure

### Step 1: Resume an In-Progress Item

The loop resumes an `in-progress` item without asking the product owner.

1. Read `branch`, `base-commit` and `stage` from `ai-team show <id> --json`. An item claimed by an older version has none of them: find its branch with `git branch --list '<kind>/<ID>-*'` and BASE in the last `Base commit:` line of its Work Log. If the branch or BASE cannot be found, return `STOPPED`, naming what is missing.
2. Check out the branch.
3. Stage `diagnose`: return `DIAGNOSE`.
4. When a commit on `AI_TEAM_INTEGRATION_BRANCH` after BASE added an Amendment Log row to the item's approved spec that lists a REQ or AC identifier the item cites (any such row, for an item that cites none), and the work item file does not cite the row yet (a product owner's "Revise the spec" decision), run `ai-team log <id> spec-amendment`, citing the row, and re-enter at Step 2.
5. Otherwise re-enter by the stage:

   | Stage | Re-enter at |
   |---|---|
   | `implement` | Step 2. The Developer answers the open findings and applies any guidance or amendment recorded since the latest verdict |
   | `review` | Step 3 |
   | `verdict` | Step 4 |
   | `integrate` | Step 6 |
   | none (an item claimed by an older version) | Step 2. The Developer reads the file and continues from what it records |

### Step 2: Implementation

**Start a fresh Developer** (tier: the task's `tier`, or standard for a bug; top on the fresh-Developer rung of Step 5) with this prompt:

> "Implement the <task | bug> in the <task | bug> file `<path>` with the tdd skill. For a bug, the latest Diagnosis Log entry is the fix contract.
> You are on branch `<branch>`; commit there.
> The <task | bug> file is in the local tracker, outside version control: do not edit it, and never add it to a commit.
> If its latest Review Verdict lists Open findings, first answer every one with the receive-code-review skill. Apply any Architect or product owner guidance, and any spec or task amendment, recorded in the file since that verdict.
> <base line>
> Return the Work Log handoff entry tdd Step 9 defines; the loop appends it to the file.
> Populate every field of the Output Format block, including `Obstacles Encountered`."

The `<base line>` (Green Base), only for the first Step 2 of a task claimed in this run; omit it otherwise:

> "The base `<BASE>` is green: <the caller's statement | the baseline run | the integration of <ID>>. Do not run the full suite before your first change."

For a task that is not the first on its plan branch: "The base `<BASE>` is the head of the plan branch after <ID>, which was reviewed and passed its own verification. Do not run the full suite before your first change: it runs when the plan's branch is integrated."

In a project with no baseline test command: "The project documents no baseline test command: there is no suite to run before your first change."

A bug's fix session gets no base line: its Diagnosis Log records the base state.

Read the result (Reading a Role's Result).
If it has no Work Log handoff entry, return `STOPPED` and report the missing handoff.
Append the entry with `ai-team log <id> session`, which records stage `review`.

**An entry with a `Remaining:` list** says the task is not done. Record stage `implement` and continue the same Developer, which keeps its session, with the prompt below; when its session is no longer available or its report says its context ran short, start a fresh Developer on the same tier with the Step 2 prompt. No review runs in between, and this is not a failed attempt (Step 5).
Every continuation must advance the task: when a session returns a `Remaining:` list and the branch has no commit since the previous entry, or the list is not shorter than the previous one, go to Step 7 with an escalation block written by the loop (Attempted: the sessions run and what each left).

> "Continue the task in `<path>` on branch `<branch>` with the tdd skill, from the `Remaining:` list of its latest Work Log entry.
> Return the Work Log handoff entry tdd Step 9 defines.
> Populate every field of the Output Format block, including `Obstacles Encountered`."

Otherwise go to Step 3.

### Step 3: Review

**Write the review package** with `ai-team review-package <id>`, on the work item branch; it prints the package path.
The package holds the commits, the changed files and the diff of the work item's own change. On a plan branch it starts at the item's base commit, so the earlier tasks of the plan are left out. On a branch of its own it starts where the branch left `AI_TEAM_INTEGRATION_BRANCH`, and includes the conflict resolution of a sync.
From the second review on it also holds the diff since the previous package. When the Developer synced the branch since then, that diff also carries the merged-in changes; the Reviewer reviews only the work item's own change and the conflict resolutions (`code-review`).
Run the command before every review so the package covers the whole range. It lives in the tracker and is never committed.

**First review of the work item in this run: start a fresh Reviewer** (tier: standard; top for a task whose `tier` is `top`) with this prompt:

> "Review the <task | bug> in the <task | bug> file `<path>` with the code-review skill.
> The Developer's work is on branch `<branch>`. The review range and its diff are in the review package `<package-path>`; read that file instead of deriving the diff.
> Append your verdict to the file's `## Review` section under `### Review Verdict — YYYY-MM-DD`. The file is outside version control: do not commit it.
> Verdict: PASS, FAIL, or ESCALATE.
> Populate every field of the Output Format block, including `Obstacles Encountered`."

**Every later review of the work item in this run**, whether after a Developer's answers, a fresh Developer or Architect guidance: continue the same Reviewer, which keeps its session and its earlier findings, with this prompt:

> "Review the <task | bug> in `<path>` again with the code-review skill: branch `<branch>` or the file's guidance changed since your last verdict.
> The review package `<package-path>` now covers the whole range and the diff since your last verdict.
> Append a new verdict under `### Review Verdict — YYYY-MM-DD`.
> Populate every field of the Output Format block, including `Obstacles Encountered`."

When that Reviewer's session is no longer available, for example after the loop was restarted, start a fresh Reviewer with the first-review prompt; it reads the earlier verdicts from the work item file.

Keep both prompts neutral: they name the work item, the branch, the package and the skill, nothing about what to conclude.
If it contains "do not flag", "don't treat X as a defect", "at most Minor" or "the plan chose", you are pre-judging the review: delete it, and put the context the Reviewer needs in the work item file.

### Step 4: Read the Verdict

Record stage `verdict`, then read the most recent `### Review Verdict` in the work item file.

- **ESCALATE:** go to Step 7 with the Reviewer's escalation block.
- **FAIL:** go to Step 5.
- **PASS:** resolve each `⚠️ Cannot verify from diff` item from what the loop knows (other work items' Work Logs, the approved spec, the repository), and append the resolution under the verdict. If an item cannot be confirmed, add it under the verdict as a new finding in the code-review format, with the next unused finding ID and `**Status:** Open`, and go to Step 5. Otherwise go to Step 6.

### Step 5: Retry Ladder

The review-cycle cap is three review attempts per work item.
Count each failed attempt (a FAIL verdict, or a PASS turned into a failure in Step 4 or Step 6), and record stage `implement` before going back to Step 2:

- **First failure:** Step 2 with the same Developer, continued, which keeps its session.
- **Second failure:** Step 2 with a fresh Developer on the top tier and the Step 2 prompt unchanged. It reads the work item file and inherits nothing from the failed session.

The Reviewer is the same on every rung (Step 3).
- **Third failure:** the cap is reached. Go to Step 7 with an escalation block written by the loop (Attempted: three review attempts and what each Developer changed).

### Step 6: Integration

Record stage `integrate`.
Confirm that the work item file holds the Developer's Work Log entry, a latest `### Review Verdict` of PASS, and for a bug its Diagnosis Log entry.

**An item on a branch of its own** (`task/…` or `bug/…`): invoke the `integrate` skill with `<branch> AI_TEAM_INTEGRATION_BRANCH`, naming this loop as the caller; it does not re-check the verdict, so this confirmation is the only one.
Act on its `Result`:

| Result | Action |
|---|---|
| `PASS` | A task is already `completed`. For a bug, run `ai-team bug resolve <id>`. Return `DONE` |
| `FAIL` (the branch no longer contains `AI_TEAM_INTEGRATION_BRANCH`, a gap in the diff, lifecycle files in the diff, or a failing test) | Nothing was merged. Add integrate's failure under the latest verdict as a new `Open` finding, as in Step 4, and go to Step 5 |
| `BLOCKED` | Go to Step 7 with four fields naming what is missing |

**An item on a plan branch** (`feature/…`): the review is what completes it, and the branch is merged once, when the plan is done.

1. Confirm that the Work Log shows the item's own Verification or Fix Verification commands passing on the branch. Then run `ai-team task complete <id>`, or `ai-team bug resolve <id>` for a bug. Nothing is merged yet.
2. **Plan-done test.** The plan is the leading `S-NNN` or `CR-NNN` of the branch name after `feature/`. Run `ai-team list tasks --plan <plan> --json` and `ai-team list bugs --json`. The plan is done when every task is `completed` or `cancelled` and every bug whose `task` names one of them is `resolved`. This is the test `ai-team next` applies before it lets a task of another plan rely on this one.
3. When the plan is not done, return `DONE`: its next task continues on the branch.
4. When the plan is done, invoke the `integrate` skill with `<branch> AI_TEAM_INTEGRATION_BRANCH`, naming this loop as the caller, before anything else is selected.

   | Result | Action |
   |---|---|
   | `PASS` | The plan's branch is merged and deleted. Return `DONE` |
   | `FAIL` | Nothing was merged, and no single item owns the failure. File it with the `new-bug` skill: pass as `task` a task of this plan, and put integrate's failure (the failing tests and their output, the gap, or that the branch no longer contains `AI_TEAM_INTEGRATION_BRANCH`) in the Summary. The bug keeps the plan open, is claimed on the plan branch, and its resolution runs this step again. Return `DONE` |
   | `BLOCKED` | Return `STOPPED` with what is missing |

### Step 7: Architect Consultation

A work item gets one Architect consultation per loop run.
When it already had one, the Architect is started only to hand the item to the product owner: add to the prompt "This item already had an Architect consultation in this run and is still blocked: escalate to the product owner."

**Start a fresh Architect** (tier: top) with this prompt:

> "Use the escalation-review skill for the <task | bug> in `<path>`.
> Approved spec: `<the spec the task's Source Requirements cite, or the bug's Related section names; or none>`.
> <the escalation block, unchanged>
> Rule on every finding still Open in the latest Review Verdict: <finding IDs, or none>.
> Populate every field of the Output Format block, including `Obstacles Encountered`."

The escalation block is the one the Developer or the Reviewer returned, or the one the loop wrote, in the format `role-report` defines.

**On `Result: PASS`** (Next Owner: the loop):

1. Append the Architect's directive with `ai-team log <id> guidance`, adding `--re-review` when step 5 continues at Step 3.
2. Record each entry of its `Finding rulings` under the latest Review Verdict. An upheld finding stays `Open`.
3. Make each **parked** finding durable before going on, never just a line in the chat: file it with the `new-bug` skill, naming this work item and the finding (pass `task` only when the work item is a task; for a bug, name the bug in the new bug's Summary and Related section and pass no `task`), or record it with `ai-team log <id> deviation`, with the Architect's rationale. Parked findings never count toward the cap.
4. When the Classification is `work-item`, the Architect has blocked the item. **Start a fresh Planner** (tier: top) with this prompt:

   > "The Architect blocked the <task | bug> in `<path>` with a `work-item` ruling: its latest `### Architect guidance` entry names the amendment. Amend the file as it requires, and anything else the item needs to continue, and note the change under `## Work Log` as `### Task amendment — YYYY-MM-DD`.
   > If the item can continue, run `ai-team <task | bug> unblock <id>` and return Next Owner: <loop name>. Otherwise leave it blocked and return `Result: ESCALATE`, Next Owner: Product Owner, with the escalation block.
   > Populate every field of the Output Format block, including `Obstacles Encountered`."

   When the Planner unblocked the item, return `DIAGNOSE` from a diagnosis escalation, otherwise go to Step 2. When it did not, append the Planner's escalation block with `ai-team log <id> escalation` and return `ESCALATED`; the item stays `blocked`.
5. Continue:
   - from a diagnosis escalation: return `DIAGNOSE`;
   - when a finding is upheld or the directive asks for changes on the branch: record stage `implement`, then Step 2;
   - when the directive only settles an integration question: Step 6;
   - otherwise (findings only parked or dismissed): Step 3.

**On `Result: ESCALATE`:** go to Step 8.

**On `Result: BLOCKED`** (the request or the work item is missing): supply what it names and start it once more; if it is still `BLOCKED`, return `STOPPED`.

### Step 8: Product Owner Escalation

1. Block the item: `ai-team task block <id> --reason "<one-line reason>"`, or `ai-team bug block <id> --reason "<one-line reason>"`. The reason lands in the Work Log; there is nothing to commit.
2. Append the Phase 2 Product Owner Escalation Report the Architect wrote, unchanged, with `ai-team log <id> escalation`.
3. Return `ESCALATED`.

The item stays `blocked` until the product owner has decided and runs `ai-team task unblock` or `ai-team bug unblock`; the next loop run then resumes it (Step 1).
An item the product owner defers stays `blocked`.

### Step 9: Return to the Loop

Delete the review package unless the outcome is `DIAGNOSE`. For `ESCALATED` and `STOPPED`, run the Workspace Hygiene check on the work item branch. Hand the loop one outcome:

| Outcome | Work item | Loop |
|---|---|---|
| `DONE` | Task `completed` or bug `resolved`. Its own branch is merged and deleted; a plan branch is merged and deleted once its plan is done | Picks the next item |
| `DIAGNOSE` | Bug, `in-progress` | Runs its diagnosis step, then Step 2 |
| `ESCALATED` | `blocked`; its file holds the Phase 2 report or the Planner's escalation block | Notes it for the run summary and picks the next item |
| `STOPPED` | Unchanged | Stops and reports the cause |

Return `STOPPED` also when a git operation fails, other than a checkout refused on a dirty tree (Workspace Hygiene): report the git error before attempting anything else.

## Cycle Counter Reset

The failure count of Step 5, the Architect consultation of Step 7, and the Developer and Reviewer sessions belong to one work item in one loop run.
They start afresh when the loop claims or resumes the item, and never carry over to the next item.
