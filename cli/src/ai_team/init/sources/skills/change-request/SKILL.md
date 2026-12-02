---
name: change-request
description: Create a new change-request artifact via the ai-team CLI. Use when the product owner asks for a change to approved, already implemented scope — requirements of existing specs added, changed or retired — that does not warrant a new spec. Only the product owner starts a change-request.
argument-hint: "[change request title]"
allowed-tools: Read, Write, Bash, Skill(git-conventions)
---

# Change Request

Create a change-request with `ai-team change-request new --json`, fill it with the proposed scope change, and take it to the product owner's approval.
A change that adds a significant new capability, workflow, or system component needs a spec instead (`brainstorm`, then `new-spec`).

## Input Requirements

Argument: `$ARGUMENTS`

- `title` — required.
- `description` — required: the requested change, why it is needed, the affected specs or tasks, and any known risk.

Use the argument as the title when it is the only input. When invoked directly and a required value is missing, ask only for it.

## Procedure

1. Create the artifact: run `ai-team change-request new "<title>" --json` and capture `id` and `path`.
   The change-request file is created in the local tracker, outside version control: never commit it.

2. Fill the created file from `description`, keeping the CLI frontmatter and the template structure unless the product owner asked for a different format.
   - Name the specific section, requirement, or acceptance criterion that must change, and why the current wording is wrong or incomplete.
   - Under Possible Spec Amendments, name for each feature spec the REQ and AC identifiers the amendment adds, changes, or retires.
   - Under Potential Impact, name every affected spec, task, or other artifact, and each risk: a dependency it could break, work in progress it could invalidate, a gate it could reopen.
   - Under Potential Impact, in the Evolution phase (`phase` in `ai-team status --json` is `evolution`), state for every changed interface that users or external systems rely on how they keep working: a deprecation period, a migration, or a new major version, as the product owner chooses. In the MVP phase an interface may change freely, with no migration or deprecation.
   - Mark every detail you do not know `[TODO]`; never fill it with plausible content.

3. Resolve the product-owner-answerable `[TODO]` markers in one batch: one numbered question per marker, citing its change-request section, with your recommended answer first. Update the file from the answers and re-scan; ask again only for what the answers left open. Do the same whenever the body is updated later.

4. When the change-request is TODO-free, stop and return `Next Owner: Architect`, with `Next Action`: "`architecture-consistency-review` of <change-request path>, then `feature-architecture` on PASS, in the same session; then resume the Planner with both reports".
   When resumed, revise the change-request for every consistency finding and every Spec finding, and hand back until none is left. An `ESCALATE` from the Architect goes to the product owner: return `Result: ESCALATE` with `Next Owner: Product Owner`, appending the Architect's blocks as `role-report` describes.

5. Ask the product owner to approve the change-request as it now reads. This approval is Gate 1 for the change, and it covers what the Architect's pass changed: list those changes with the request.
   - On approval, run `ai-team change-request set-status <id> approved`. The change-request is ready for `spec-breakdown`, which applies its spec amendments.
   - On rejection, at this step or later, run `ai-team change-request set-status <id> rejected`, set each `planned` task whose `plan` names it to `cancelled` (`ai-team list tasks --state planned --plan <id>`, then `ai-team task set-status <task-id> cancelled`), and stop. When the Architect's pass wrote architecture-document sections or ADRs for it, return `Next Owner: Architect` to remove or supersede them (**Abandoning Planned Work** in `git-conventions`).

## Output Format

Return the report `role-report` defines, with these values:

- **Result:** `PASS` | `FAIL` | `BLOCKED` | `ESCALATE`.
- **Next Owner:** `Architect` once the change-request is TODO-free, for its pass before the approval, and after a rejection when architecture written for the request must be removed; `Product Owner` when an answer, a decision or the approval is needed; `none` once the change-request is approved and waits for `spec-breakdown`.
- **Artifacts:** the change-request `id` and `path`.
- **Summary:** what the Architect's pass changed in the change-request, when it changed anything.

## Quality Criteria

- The artifact id and path come from the CLI response, and the title is reflected in the file heading.
- The body states the requested change, reason, affected artifacts, risks, and unresolved questions.
- In the Evolution phase, every changed interface users rely on has its compatibility choice recorded.
- No product-owner-answerable `[TODO]` remains when approval is asked.
