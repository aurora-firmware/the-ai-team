---
id: S-012
title: The ai-team process in the pi agent
version: '0.7'
status: approved  # draft | review | approved | superseded | withdrawn
created: '2026-12-17'
author: planner
---

# The ai-team process in the pi agent

## Purpose

This spec covers the S-000 **Extension** component, added by the S-000 0.7 amendment.
Today the ai-team process runs only in Claude Code, because the plugin is the only route
by which the roles and skills reach a project (S-011), so a product owner who works in
the pi agent cannot use it. The product owner decided on 2026-12-17 to support pi as a
second agent tool, after a trial showed that a pi extension can do everything asked of
it. When this work is done, one install gives pi the same roles and skills as Claude
Code, read from the same files, and the whole process runs in pi from a request to the
release sign-off, with the conversation and the agent's role changing at each step.

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| Product owner working in pi | Run the ai-team process from a request to the release sign-off | P1 | The agents plan, build, review and integrate in pi, one work item at a time, and stop where the product owner decides | REQ-001, REQ-003–REQ-012, REQ-014, REQ-015, REQ-024 |
| AI agent in pi | Start, continue and end a role's step, and change work items, without guessing | P1 | One tool moves the conversation; another runs the framework's commands | REQ-004–REQ-010, REQ-012, REQ-013 |
| Product owner choosing models | Use their own models for cheap, standard and demanding work | P1 | Each tier runs on the model chosen in pi | REQ-016, REQ-017 |
| Product owner reading and correcting files | Read a spec rendered while talking to the agent, see an HTML page, and edit any text file without leaving pi | P2 | Each file opens from a pi command, and the agent can open one when asked | REQ-018–REQ-020, REQ-023 |
| Product owner following the work | See what the agent is working on, and walk the project's files and read them, without leaving pi or stopping the agent | P2 | A board over the conversation names the role, its work item and what is behind it, and previews any file of the project | REQ-025–REQ-029 |
| Maintainer changing a role or skill | Change it once for both agent tools | P1 | Both tools read the same file | REQ-002, REQ-022 |

## Exclusions

- **Work in parallel.** One role works at a time, on one work item. Excluded from every
  version by the product owner.
- **Windows.** Excluded from every version by the product owner.
- **Progress by spec, the list of what waits for the product owner, state-change notices
  and other usage reporting in pi.** Not in this version (REQ-021, deferred); the board
  shows what the agent is working on and the project's files only (REQ-025–REQ-029). The
  plugin's `board` and `changes` skills depend on Claude Code's interface and are not
  offered in pi.
- **Editing inside the board.** `e` hands the file to `/edit` (REQ-028); the board itself
  changes no file.
- **Browsing above the folder pi runs in.** The board shows that folder and what is under
  it (REQ-027).
- **Searching or filtering the board's file list.** The folders are walked one at a time.
- **Changes to `/open`, `/edit` and `open_file` for the board.** They behave as REQ-018,
  REQ-019, REQ-020 and REQ-023 say, and the board in pi changes nothing in Claude Code
  (REQ-022).
- **A database for the work items.** The tracker keeps its files and its commands
  (S-006). The product owner decided against SQLite for now; it would be a change to the
  CLI, for both agent tools.
- **Changing the CLI, the tracker or the process.** The workflow, the gates and the
  roles are those of the Team definition.
- **Recovering a model answer cut off in the middle.** After pi stops, work resumes from
  the tracker (REQ-015), not from the middle of an answer.

## Alternatives Considered

- **A separate application with its own terminal interface, built on pi-durable.** It
  would also recover an answer cut off in the middle. Rejected: the product owner chose
  an extension if it could do everything asked, and the trial showed that it can.
- **The extension's own copy of the skills that run the process.** Rejected by the
  product owner: each text exists once.
- **The extension decides each next step in a fixed order.** Rejected by the product
  owner: the process is described in the agents and skills, and the agents act on it
  through tools.
- **The board as one list, where Enter opens a file in a viewer (layout B).** No preview
  beside the list. Rejected: the product owner chose two panes with a live preview
  (layout A).
- **A line above the prompt that names what the agent is working on (layout C).** It
  does not browse the project's files. Rejected: the product owner chose two panes with a
  live preview (layout A).

## Interfaces

**Exposed — installation (REQ-001).** **Contract:**
`pi install git:github.com/aurora-firmware/the-ai-team` installs the extension for the
user; adding `@<release tag>` installs that release. The extension's own files are under
`extension/` in the repository, with the `package.json` pi needs at the repository root.

**Exposed — commands in pi (REQ-003, REQ-016, REQ-018–REQ-020, REQ-025).** **Contract:**

| Command | What it does |
|---|---|
| `/ai-team:<skill> [arguments]` | Runs a skill, under the name it has in Claude Code |
| `/ai-models` | Chooses the model and thinking level of each tier |
| `/open <file>` | Shows a Markdown file rendered beside the conversation, or inside pi where that is not possible, or opens an HTML file in the default browser |
| `/edit <file>` | Opens any text file in the user's editor |
| `/board` | Opens the board over the conversation, as Left on an empty prompt does |

**Exposed — the board (REQ-025–REQ-029).** Left on an empty prompt, or `/board`, opens
it. It has two sections, Now and Files, and a preview of the selected file beside them.
**Contract:** the keys on the board.

| Key | What it does |
|---|---|
| Up, Down | Move the selection; while the preview has the keyboard, scroll it |
| PgUp, PgDn, Home, End | While the preview has the keyboard, scroll it by a page, to its start and to its end |
| Right | On a folder, list it; on a file, give the preview the keyboard |
| Enter | As Right; on an HTML file, open it in the default browser instead |
| Left | From the preview, give the keyboard back to the list; in Files, go to the folder above, or at the folder pi runs in close the board; in Now, close the board |
| Tab | Switch between Now and Files |
| `e` | Open the selected file as `/edit` does |
| Esc, `q` | Close the board |

**Exposed — conversation operations (REQ-005–REQ-010).** The agent asks for one through
a single tool. **Contract:**

| Operation | Input | The conversation that continues knows |
|---|---|---|
| `fresh` | role, tier, brief | Only the brief |
| `branch` | role, tier, brief | The whole conversation so far, and the brief |
| `branch_compact` | role, tier, brief | A summary of the earlier part of the conversation, its most recent messages, and the brief |
| `resume` | role, brief | What that role's latest conversation knew, and the brief |
| `return` | report | What the conversation that started the role knew, and the report |
| `compact` | what to keep | A summary of the earlier part of the same conversation, and its most recent messages |

The roles are `planner`, `architect`, `developer` and `reviewer`; the tiers are `cheap`,
`standard` and `top`.

**Exposed — work-item and document tool (REQ-012).** Gives the agent the `ai-team`
commands that create, list, show, validate and change specs, ADRs, tasks, bugs and
change-requests. Its results and errors are those of the CLI (S-006, S-011).

**Exposed — file tool (REQ-023).** **Contract:** the agent opens a file with the tool
`open_file`, which takes one input, `path`. It opens what `/open` opens and refuses what
`/open` refuses, with the same reasons.

**Consumed.**
- The roles in `plugin/agents/` and the skills in `plugin/skills/` (S-011 REQ-001).
- The `ai-team` CLI release of the extension's own version, and the four settings of
  `.ai-team.toml` (S-011 Interfaces).
- pi 1.10.0 or newer.

## Workflow

### From a request to the release sign-off

1. The product owner installs the extension once (REQ-001) and runs `/ai-team:setup` in a
   project that has no settings yet (REQ-003). When pi starts in a git repository with no
   ai-team project, a notice names that command (REQ-024).
2. The product owner describes a feature. The agent branches into the Planner, which
   knows the discussion so far, asks its questions and writes the spec (REQ-005).
3. The Planner returns its report. A fresh Architect checks the spec (REQ-005, REQ-006).
4. ★ The product owner approves the spec (Gate 1).
5. The agent branches with a summary into the Planner, which creates the tasks; a fresh
   Architect checks them (REQ-005).
6. ★ The product owner starts the loop, for example with `/ai-team:work-loop`. For each
   item a fresh Developer works and returns, then a fresh Reviewer reviews and returns. A
   failed review resumes the same Developer, then the same Reviewer (REQ-007). Between
   items the main conversation is compacted (REQ-008). At any point the product owner can
   open the board to see the role, its item and the files, while the work goes on
   (REQ-025–REQ-028).
7. ★ The product owner reads the status report and signs the release off (Gate 5).

### Failure and boundary paths

- A role asks for an operation it may not use, or names no earlier conversation: the
  operation is refused and the conversation stays where it is (REQ-009).
- A role's run ends with no report: it is asked once for it, then the product owner is
  told. A Planner's run that ends with a question waits for the answer instead (REQ-010).
- The product owner interrupts an agent: no operation it had asked for runs (REQ-011).
- A conversation is too short to summarise: the work goes on unsummarised (REQ-008).
- A compaction fails or is interrupted: nothing starts, the product owner is told, and the
  conversation that asked stays open (REQ-008).
- pi is closed during an item: the loop resumes the item from the tracker (REQ-015).
- A setting is missing from `.ai-team.toml`: the CLI names it, and the agent asks the
  product owner, as in S-011 (REQ-012).
- `/board` is entered outside pi's terminal screen: it is refused with a message (REQ-025).
- The tracker cannot be read: Now shows the error in one line, and Files still works
  (REQ-026).
- No role is at work and nothing is in progress: Now says so (REQ-026).
- A file on the board is not text or is larger than 1 MB: the preview says why in one line
  (REQ-028).
- The browser opener fails for an HTML file on the board: it is reported as for `/open`,
  and the board stays open (REQ-028, REQ-019).
- The terminal is narrower than 100 columns: the board shows one pane (REQ-029).

## Behavioral Requirements

### REQ-001 — One install

Installing the extension in pi SHALL make the four roles, the skills, the commands and
tools of Interfaces, and the `ai-team` CLI available in every project, with no file
copied into the project.

#### AC-001.1 — Installed and used in a project

- **Given:** pi with no ai-team files, and a git repository with no ai-team files
- **When:** the extension is installed with the command of Interfaces and pi is started
  in the repository
- **Then:** the `/ai-team:` commands are offered, an agent can run `ai-team --version`,
  and `git status --porcelain` prints nothing

**Verification:** Demonstration in the sample project, installed from the GitHub
repository at a pushed commit, with the CLI built from that commit.

### REQ-002 — One copy of every role and skill

The extension SHALL read each role and skill from `plugin/`, and `extension/` SHALL hold
no copy of, or replacement for, the text of a role or skill.

#### AC-002.1 — No second text

- **Given:** the repository
- **When:** `extension/` is read
- **Then:** it holds no role or skill definition and no restated process rule, and a
  change to a file in `plugin/agents/` or `plugin/skills/` needs no change there

**Verification:** Inspection of `extension/`.

### REQ-003 — Skills under the same names

The extension SHALL offer every skill of `plugin/skills/` that a user may invoke as
`/ai-team:<name>`, passing on the arguments, except `board` and `changes`. A skill name
that a role or skill text uses, with or without `ai-team:`, SHALL lead the agent to that
skill of the plugin.

#### AC-003.1 — A skill with arguments

- **Given:** pi with the extension
- **When:** the user enters `/ai-team:new-bug The list is empty`
- **Then:** the agent receives the text of the `new-bug` skill with `The list is empty`
  in the place the skill gives its argument

**Verification:** Test (integration): pi with the extension and a stand-in model that
records what it receives.

#### AC-003.2 — Skills that are not offered

- **Given:** pi with the extension
- **When:** its commands and the skills named to the agent are listed
- **Then:** every user-invocable skill of `plugin/skills/` except `board` and `changes`
  is a command, and every skill except those two is named to the agent

**Verification:** Test (integration): the lists compared with the folders of
`plugin/skills/`.

### REQ-004 — A role only in its own conversation

In a role's conversation the agent SHALL have that role's instructions and the skills the
role's definition preloads, and no other role's instructions. In the main conversation it
SHALL have no role's instructions.

#### AC-004.1 — Instructions follow the conversation

- **Given:** a main conversation that starts a Reviewer, which then returns
- **When:** the instructions the model receives in each are compared
- **Then:** the Reviewer's conversation has the Reviewer's instructions and preloaded
  skills only, and the main conversation has no role's instructions before or after

**Verification:** Test (integration), with the recording stand-in model.

#### AC-004.2 — The product owner sees who is working

- **Given:** a role's conversation
- **When:** the pi screen is read
- **Then:** it names the role at work

**Verification:** Test (integration) on the status shown.

### REQ-005 — Starting a role

WHEN the agent in the main conversation asks for `fresh`, `branch` or `branch_compact`,
the extension SHALL continue in a new conversation with the named role, which knows
exactly what Interfaces says for that operation.

#### AC-005.1 — What each start knows

- **Given:** a main conversation long enough to summarise
- **When:** a role is started with each of the three operations
- **Then:** with `fresh` the model receives the brief and nothing of the main
  conversation; with `branch`, every earlier message and the brief; with
  `branch_compact`, a summary in place of the earlier part, the most recent messages,
  and the brief

**Verification:** Test (integration), with the recording stand-in model.

### REQ-006 — Returning a report

WHEN a role asks for `return`, the extension SHALL go back to the conversation that
started it and give it the report, leaving out the rest of the role's conversation.

#### AC-006.1 — The report comes back

- **Given:** a role started from a main conversation
- **When:** the role returns a report
- **Then:** the main conversation continues with its earlier messages and the report, and
  holds none of the role's other messages

**Verification:** Test (integration), with the recording stand-in model.

### REQ-007 — Continuing a role

WHEN the agent in the main conversation asks for `resume`, the extension SHALL continue
the latest conversation of the named role that this main conversation started, with the
new brief.

#### AC-007.1 — The same Reviewer reviews again

- **Given:** a main conversation that started a Reviewer and then a Developer, both
  returned
- **When:** it resumes the Reviewer
- **Then:** the Reviewer's first brief and answer are still in its conversation, the new
  brief follows them, and nothing of the Developer's conversation is there

**Verification:** Test (integration), with the recording stand-in model.

### REQ-008 — Compacting

WHEN the agent asks for `compact`, the extension SHALL replace the earlier part of the
conversation with a summary made with the given focus, and the work SHALL then go on
without the product owner. WHEN a conversation is too short to summarise, for `compact`
or `branch_compact`, the work SHALL go on with the conversation as it is. WHEN a
compaction fails or is interrupted, the extension SHALL start nothing, SHALL tell the
product owner, and SHALL leave open the conversation that asked for it. What the product
owner wrote during a failed `branch_compact` SHALL be back in pi's editor.

#### AC-008.1 — Summarised, and the work goes on

- **Given:** a main conversation long enough to summarise
- **When:** the agent asks for `compact`
- **Then:** the next request that continues the conversation holds a summary in place of
  its earlier part, and is made without input from the product owner

**Verification:** Test (integration), with the recording stand-in model.

#### AC-008.2 — Too short to summarise

- **Given:** a conversation of one short exchange
- **When:** the agent asks for `branch_compact`
- **Then:** the role starts with that exchange and the brief, and no error stops the work

**Verification:** Test (integration), with the recording stand-in model.

#### AC-008.3 — A compaction that fails

- **Given:** a main conversation whose agent asked for `branch_compact`, and a product
  owner who writes while pi compacts
- **When:** the compaction fails
- **Then:** no role starts, the main conversation is open again, the product owner is
  told, and what they wrote is in pi's editor

**Verification:** Test (integration), two tests that cover it together: in pi's terminal
interface, a failed compaction starts no role, is reported, and puts what the product
owner wrote back in the editor; with the stand-in model in RPC mode, an interrupted
compaction, which ends the same way, leaves the main conversation open.

### REQ-009 — Refused operations

In a role's conversation the extension SHALL refuse `fresh`, `branch`, `branch_compact`
and `resume`; in the main conversation it SHALL refuse `return`, and `resume` of a role
with no earlier conversation. In a conversation that pi does not save, it SHALL refuse
every operation except `compact`. It SHALL also refuse a second operation in the same
run, a start or `resume` that names no role, and `return` when the file of the
conversation that started the role no longer exists. A refusal SHALL tell the agent why
and leave it in the same conversation.

#### AC-009.1 — A role starts no role

- **Given:** a Planner's conversation
- **When:** the agent asks for a fresh Architect
- **Then:** the operation fails, saying that only the main conversation starts a role, and
  the Planner's conversation goes on

**Verification:** Test (integration), with the stand-in model.

#### AC-009.2 — The other refusals

- **Given:** a role's conversation, a main conversation that started no role, and a
  conversation pi does not save
- **When:** each operation REQ-009 refuses there is asked for
- **Then:** each is refused with its reason, and `compact` is accepted in all three

**Verification:** Test (unit).

#### AC-009.3 — Refusals that depend on the request

- **Given:** a run that has already asked for an operation, a main conversation, and a
  role's conversation whose starting conversation's file is gone
- **When:** the first asks for another operation, the second asks for a start and for
  `resume` without naming a role, and the third asks for `return`
- **Then:** each is refused with its reason, and the third stays in the role's
  conversation

**Verification:** Test (unit) for the first two; Test (integration), with the stand-in
model, for `return`.

### REQ-010 — A run that ends with no report

WHEN a role's run ends without `return`, the extension SHALL ask that role once for its
report. WHEN the next run also ends without one, the extension SHALL stop and tell the
product owner which role returned none. A Planner's run MAY instead end with a question
for the product owner: WHEN it ends without `return` and its last answer holds a question
mark, the extension SHALL take that answer as a question, ask for nothing, and wait for
the product owner.

#### AC-010.1 — Asked once, then stopped

- **Given:** a Developer whose runs end without a report
- **When:** its first and second runs end
- **Then:** when the product owner is told that the Developer returned no report, the
  model has received exactly one request for the report

**Verification:** Test (integration), with the stand-in model.

#### AC-010.2 — The Planner may ask

- **Given:** a Planner whose run ends with a question
- **When:** the product owner answers it
- **Then:** the Planner's conversation had waited with no run in progress, and the next
  message it receives is the answer

**Verification:** Test (integration), with the stand-in model.

#### AC-010.3 — A Planner's report written as an answer

- **Given:** a Planner whose run ends with its report as text, with no question mark and
  no `return`
- **When:** the run ends
- **Then:** the Planner is asked once for its report, and the report it then returns
  reaches the main conversation

**Verification:** Test (integration), with the stand-in model.

### REQ-011 — The product owner interrupts

WHEN the product owner interrupts a run, the extension SHALL drop any conversation
operation the run had asked for and SHALL start nothing until the product owner writes.

#### AC-011.1 — Nothing moves after an interruption

- **Given:** a run that has asked for a fresh Developer and has not ended
- **When:** the product owner interrupts it
- **Then:** the run has ended, the same conversation is open, and the next request to the
  model is the one the product owner's next message starts

**Verification:** Test (integration), with the stand-in model.

### REQ-012 — Work items and documents through the CLI

The extension's work-item and document tool SHALL give the result of the matching
`ai-team` command, and SHALL fail with the CLI's own message when the command fails.

#### AC-012.1 — A task is created and started

- **Given:** a project with the four settings
- **When:** the agent creates a task and shows it through the tool
- **Then:** the tracker holds the task, and the tool gives the object `ai-team show
  --json` gives

**Verification:** Test (integration): a fixture project and the CLI.

#### AC-012.2 — A missing setting is named

- **Given:** a project without `[tracker] dir`
- **When:** the agent lists the tasks through the tool
- **Then:** the tool fails with the CLI's message naming `[tracker] dir`

**Verification:** Test (integration): a fixture project and the CLI.

### REQ-013 — The CLI of the same version

The `ai-team` command an agent runs in pi, through the tool or in the shell, SHALL be the
CLI release of the extension's own version.

#### AC-013.1 — Same version, also with another one installed

- **Given:** a different `ai-team` on the user's PATH
- **When:** the agent runs `ai-team --version` in the shell and through the tool
- **Then:** both give the extension's version

**Verification:** Test (integration), with stand-in CLIs.

### REQ-014 — The whole process in pi

The process SHALL run in pi from a feature request to the Gate 5 release sign-off,
through the plugin's roles and skills, stopping only where the Team definition gives the
decision to the product owner.

#### AC-014.1 — A feature from request to sign-off

- **Given:** the sample project, the extension and a real model
- **When:** the product owner asks for a small feature, approves its spec and runs the
  loop
- **Then:** the spec, its tasks, a Work Log and a Review Verdict per task, and the merge
  exist, and the status report is ready for the sign-off

**Verification:** Demonstration in the sample project with a real model.

### REQ-015 — Resuming after pi stops

WHEN pi stopped during a work item, starting the loop again in a new session SHALL
continue that item from the stage the tracker records.

#### AC-015.1 — Closed during a review

- **Given:** the sample project with an item in progress at stage `review`, pi closed
- **When:** the product owner starts pi and runs `/ai-team:work-loop`
- **Then:** the item is reviewed, without being implemented again

**Verification:** Demonstration in the sample project.

### REQ-016 — Choosing the models

`/ai-models` SHALL show the model and thinking level of each tier and let the user choose
them from the models available to them in pi, or clear a tier. The choice SHALL apply to
every project of that user and survive a restart of pi.

#### AC-016.1 — Chosen once, used everywhere

- **Given:** a user with two available models
- **When:** they choose one for `cheap` in one project and restart pi in another
- **Then:** `/ai-models` shows that choice there, and neither project has a changed file

**Verification:** Test (integration).

### REQ-017 — Roles run on their tier

A role's conversation SHALL run on the model and thinking level of the tier it was
started with, or, when none was given, of the tier that matches its definition. WHEN that
tier is not set, it SHALL run on the model in use in the main conversation. WHEN the
chosen model is no longer available, it SHALL do the same and tell the product owner.
Returning SHALL give the main conversation its own model back.

#### AC-017.1 — Set, unset and unavailable

- **Given:** `cheap` set to a second model, `standard` not set, and `top` set to a model
  that is no longer available
- **When:** a role is started on each, and each returns
- **Then:** the first runs on the second model, the others on the main conversation's
  model, the product owner is told about `top`, and the main conversation runs on its own
  model after each return

**Verification:** Test (integration), with the recording stand-in model.

### REQ-018 — Reading Markdown

`/open` with a Markdown file SHALL show it rendered and scrollable beside the conversation,
with pi usable meanwhile: in a tmux pane when pi runs in tmux, else in a new terminal window
on a Linux desktop that has a default terminal command, else inside pi. WHEN the pane or
window cannot be opened, or a program it needs is missing, the document SHALL be shown
inside pi. In tmux, `/open` SHALL give the document the keyboard, and closing it SHALL give
the keyboard back to pi. Closing the document SHALL leave the conversation as it was. A
missing file, or one that is neither Markdown nor HTML, SHALL be refused with a message.

#### AC-018.1 — A long document

- **Given:** a Markdown file longer than the screen, with a heading and a table, and pi run
  in tmux, outside tmux on a Linux desktop that has a default terminal command, and where
  neither is available
- **When:** in each, the user opens the file, moves to the end and closes it
- **Then:** in each, the heading and table are shown rendered, the last line is reached, and
  nothing was added to the conversation; in tmux and in a new window, pi also accepts input
  while the document is open; in tmux, the document has the keyboard once it is open, and pi
  has it again once the document is closed

**Verification:** Test (integration).

#### AC-018.2 — Files that cannot be shown

- **Given:** a path with no file, and a file that is neither Markdown nor HTML
- **When:** the user opens each
- **Then:** each is refused with a message that names the file and the reason

**Verification:** Test (unit).

#### AC-018.3 — A terminal that fails

- **Given:** a terminal that ends with an error
- **When:** the user opens a Markdown file
- **Then:** it is shown inside pi

**Verification:** Test (integration).

### REQ-019 — Viewing HTML

`/open` with an HTML file SHALL open it in the system's default browser, without stopping
pi. WHEN the system's opener ends with an error, the extension SHALL tell the user, naming
the file. An opener still running after 5 seconds SHALL count as having opened the file.

#### AC-019.1 — Handed to the browser

- **Given:** an HTML file and a stand-in browser opener
- **When:** the user opens the file
- **Then:** the opener receives the file's path and pi accepts input

**Verification:** Test (integration).

#### AC-019.2 — An opener that fails

- **Given:** an HTML file and an opener that ends with an error
- **When:** the user opens the file with `/open`, and the agent with `open_file`
- **Then:** pi shows a notice and the tool fails, each naming the file

**Verification:** Test (integration).

### REQ-020 — Editing a file

`/edit` SHALL open any text file in the user's editor: in a separate window when pi runs
in tmux, otherwise in pi's own terminal until the editor closes. WHEN the edited file is
a role or a skill the extension uses, the next run SHALL use the changed text.

#### AC-020.1 — In tmux and without it

- **Given:** a stand-in editor, and pi run once in tmux and once outside it
- **When:** the user edits a file in each
- **Then:** in tmux the editor has a window of its own, outside it the editor has the
  terminal, and pi's screen is back once it closes

**Verification:** Test (integration).

#### AC-020.2 — An edited role

- **Given:** an extension installed from a local checkout
- **When:** the user edits `plugin/agents/reviewer.md` with `/edit` and a Reviewer starts
- **Then:** the model receives the changed text

**Verification:** Test (integration), with the recording stand-in model.

### REQ-021 — Progress, waiting work and notices in pi (deferred)

**Deferred:** the board in pi also shows the progress of each spec and the list of what
waits for the product owner, and pi gives a notice when an item changes state, as the
Claude Code plugin does.

### REQ-023 — The agent opens a file

The extension SHALL give the agent a tool, `open_file`, that opens a file under the rules of
REQ-018 and REQ-019, and never with the view inside pi. In tmux, the tool SHALL leave the
keyboard with pi. WHEN Markdown can only be shown inside pi, or the pane or window cannot be
opened, the tool SHALL open nothing and tell the agent to ask the product owner to type
`/open <file>`.

#### AC-023.1 — Opened by the agent

- **Given:** an HTML file with a stand-in browser opener, and a Markdown file with pi running
  in tmux
- **When:** the agent opens each with `open_file`
- **Then:** the HTML file reaches the opener, and the Markdown file opens in a tmux pane while
  pi keeps the keyboard

**Verification:** Test (integration), with the stand-in model.

#### AC-023.2 — Nowhere to show it beside the conversation

- **Given:** a Markdown file, and pi run with no tmux and no terminal to start, and with a
  terminal that ends with an error
- **When:** the agent opens the file with `open_file` in each
- **Then:** the tool opens nothing and its result names `/open`

**Verification:** Test (integration), with the stand-in model.

#### AC-023.3 — A refused file

- **Given:** a path with no file, and a file that is neither Markdown nor HTML
- **When:** the agent opens each with `open_file`
- **Then:** the tool's result gives the reason `/open` gives

**Verification:** Test (integration), with the stand-in model.

### REQ-024 — Pointing to setup

WHEN pi starts in a git repository, with no `.ai-team.toml` in the folder pi starts in or
above it, the extension SHALL show the user one notice that names `/ai-team:setup`. The
notice SHALL NOT be added to the conversation, start an agent run, be shown again when the
conversation changes, or write a file. Outside a git repository, in a project that has
`.ai-team.toml` and in a subfolder of one, it SHALL NOT be shown.

#### AC-024.1 — A repository with no ai-team project

- **Given:** a git repository, with no `.ai-team.toml` in the folder pi starts in or above
  it
- **When:** pi starts, and the user opens a new conversation and sends a message
- **Then:** one notice naming `/ai-team:setup` has been shown, the model's first request
  holds only that message of the user and not the notice, and `git status --porcelain`
  prints nothing

**Verification:** Test (integration), with the recording stand-in model.

#### AC-024.2 — Where there is nothing to point to

- **Given:** a project with `.ai-team.toml`, a subfolder of one, and a folder outside a git
  repository
- **When:** pi has started in each and answered a first message
- **Then:** the notices shown do not include the one of AC-024.1

**Verification:** Test (integration), with the stand-in model.

### REQ-025 — Opening the board

WHEN the product owner presses Left in pi's terminal screen with an empty prompt, or
enters `/board`, the extension SHALL open the board over the conversation, with the Now
section selected. WHEN the prompt holds text, Left SHALL move the cursor as it does
without the extension. Tab SHALL switch between Now and Files, and Esc, `q`, and Left while
the list has the keyboard, in Now or in Files at the folder pi runs in, SHALL close the
board. Opening and closing the board SHALL add
nothing to the conversation and start no agent run, and a run in progress SHALL go on
while the board is open. Outside pi's terminal screen, `/board` SHALL be refused with a
message.

#### AC-025.1 — Opened and closed while the agent works

- **Given:** pi's terminal screen with an empty prompt, and an agent run in progress
- **When:** the product owner presses Left, presses Tab, and presses Esc after the run has
  ended; then enters `/board` and presses `q`
- **Then:** each time, the board shows Now and Files over the conversation, and Tab
  selects Files; once it is closed, the conversation shows the run's answer, and the
  model's next request holds nothing from the board

**Verification:** Test (integration), driving pi in a terminal with the stand-in model.

#### AC-025.2 — Left with text in the prompt

- **Given:** a prompt that holds `abc`, with the cursor at its end
- **When:** the product owner presses Left and types `X`
- **Then:** the board does not open, and the prompt holds `abXc`

**Verification:** Test (integration), driving pi in a terminal.

#### AC-025.3 — No terminal screen

- **Given:** pi run in RPC mode
- **When:** `/board` is entered
- **Then:** it is refused with a message saying that the board needs pi's terminal screen

**Verification:** Test (integration).

### REQ-026 — What the agent is working on

The Now section SHALL name the role at work, or say that no role is at work, and SHALL
list each task and bug in progress in the tracker, each with the spec and the plan the
task names, each named once; WHEN nothing is in progress it SHALL say so. WHEN the role at
work or the items in progress change while the board is open, Now SHALL show the change
without the board being opened again. WHEN the tracker cannot be read, Now SHALL show the
error in one line, and Files SHALL still work.

#### AC-026.1 — A Developer on a task

- **Given:** a Developer's conversation, and task T-231 in progress with spec S-012 and
  plan CR-015
- **When:** the product owner opens the board and presses Enter on T-231
- **Then:** Now shows the Developer, T-231, CR-015 and S-012, and the preview shows the
  file of T-231 rendered, with the keyboard

**Verification:** Test (integration), driving pi in a terminal with the stand-in model and
a fixture project.

#### AC-026.2 — Nothing at work

- **Given:** no role at work and no task or bug in progress
- **When:** the product owner opens the board and presses Tab
- **Then:** Now says that no role is at work and nothing is in progress, and Files lists
  the folder pi runs in

**Verification:** Test (integration), driving pi in a terminal with a fixture project.

#### AC-026.3 — A change while the board is open

- **Given:** the board open, with no role at work and nothing in progress
- **When:** a task is set in progress in the tracker and a Developer starts
- **Then:** Now shows the Developer and the task, and the board was not opened again

**Verification:** Test (integration), driving pi in a terminal with the stand-in model and
a fixture project.

#### AC-026.4 — The tracker cannot be read

- **Given:** a project whose `.ai-team.toml` has no `[tracker] dir`
- **When:** the product owner opens the board, presses Tab and selects a file
- **Then:** Now shows the CLI's error in one line, Files lists the folder pi runs in, and
  the preview shows the file

**Verification:** Test (integration), driving pi in a terminal with a fixture project.

### REQ-027 — Browsing the project's files

The Files section SHALL start at the folder pi runs in and list its folders, then its
files, each by name. Right or Enter on a folder SHALL list that folder, and Left SHALL go
back to the folder above it, never above the folder pi runs in. What git ignores SHALL be
listed like any other entry; `.git` SHALL never be listed.

#### AC-027.1 — Into a folder and back

- **Given:** pi run in a folder that holds the folder `docs`, which holds `guide.md`
- **When:** the product owner selects Files, moves to `docs`, and presses Right, then Left,
  then Left
- **Then:** Right lists `guide.md`; the first Left lists the folder pi runs in again; the
  second closes the board

**Verification:** Test (integration), driving pi in a terminal with a fixture project.

#### AC-027.2 — What is listed

- **Given:** a git repository with the file `README.md` and the folders `src`, `build` and
  `.ai-team`, that ignores `build/` and `.ai-team/`, which holds the folder `tasks`
- **When:** the folder pi runs in and `.ai-team` are listed
- **Then:** the first lists `.ai-team`, `build` and `src` before `README.md`, and not
  `.git`; the second lists `tasks`

**Verification:** Test (integration), with a fixture git repository.

### REQ-028 — Previewing a file

The preview SHALL show the file selected in Now or Files: a Markdown file rendered, with
headings and tables, as `/open` renders it, and any other text file as plain text; with a
folder selected it SHALL be empty. A file that is not text, or one larger than 1 MB
(1,048,576 bytes), SHALL NOT be previewed, and the preview SHALL say why in one line.
Right or Enter on a file SHALL give the preview the keyboard: Up and Down SHALL then scroll
it by a line, PgUp and PgDn by a page, and Home and End to its start and to its end, as the
view inside pi of `/open` does, and Left SHALL give the keyboard back to the list. Enter on an HTML file
SHALL instead open it in the default browser, as REQ-019 says, and the board SHALL stay
open. `e` SHALL open the selected file as `/edit` does (REQ-020).

#### AC-028.1 — Markdown rendered, other text plain

- **Given:** a `README.md` longer than the preview, with a heading and a table, and a
  `package.json`
- **When:** the product owner selects `README.md`, presses Enter, presses End, presses
  Left and selects `package.json`
- **Then:** the heading and the table of `README.md` are shown rendered and its last line
  is reached, and `package.json` is shown with its lines as they are in the file

**Verification:** Test (integration), driving pi in a terminal.

#### AC-028.2 — HTML goes to the browser

- **Given:** a `report.html` and a stand-in browser opener
- **When:** the product owner selects `report.html` and presses Enter
- **Then:** the opener receives the file's path, and the board stays open with
  `report.html` selected

**Verification:** Test (integration), driving pi in a terminal.

#### AC-028.3 — Files that are not previewed

- **Given:** a PNG image, and a text file of 1,048,577 bytes
- **When:** the product owner selects each
- **Then:** for the PNG the preview says in one line that it is not a text file, and for
  the other that it is larger than 1 MB

**Verification:** Test (integration), driving pi in a terminal.

#### AC-028.4 — Editing from the board

- **Given:** a stand-in editor, and pi run in tmux
- **When:** the product owner selects a file on the board and presses `e`
- **Then:** the editor receives the file's path in a window of its own, as with `/edit`

**Verification:** Test (integration), driving pi in a terminal.

### REQ-029 — A narrow terminal

WHEN pi's terminal is narrower than 100 columns, the board SHALL show one pane: the list
of Now and Files, and, while the preview has the keyboard, the preview in its place. At
100 columns or wider, it SHALL show the list and the preview side by side.

#### AC-029.1 — 99 and 100 columns

- **Given:** a text file, and pi's terminal 99 columns wide, then 100
- **When:** the product owner opens the board, selects the file in Files, presses Enter,
  then Left
- **Then:** at 99 columns the list alone is shown, then the preview alone, then the list
  alone again; at 100 columns the list and the preview are side by side throughout

**Verification:** Test (integration), driving pi in a terminal.

## Quality Requirements

### REQ-022 — Nothing changes in Claude Code

The Claude Code plugin SHALL keep its agents, skills, commands and behaviour: the process
SHALL run there as it did before this work.

#### AC-022.1 — The process still runs in Claude Code

- **Given:** the sample project with the plugin at the version under test
- **When:** one task is run through `/ai-team:work-loop`
- **Then:** the Developer and Reviewer start with their skills and the task is integrated

**Verification:** Demonstration in the sample project with Claude Code, and the project's
existing plugin tests.

## Configuration Requirements

**Models of the tiers** (REQ-016, REQ-017)
- **What must exist:** nothing; each of `cheap`, `standard` and `top` may have a model and
  a thinking level.
- **Where it lives:** the user's personal pi folder, set with `/ai-models`; never in the
  project.
- **Constraints:** a model available to the user in pi.
- **Missing-value behaviour:** the model in use in the main conversation.

**Editor** (REQ-020)
- **What must exist:** an editor the user can run in a terminal.
- **Where it lives:** the `VISUAL` or `EDITOR` environment variable, in that order.
- **Constraints:** it returns only when the user closes the file.
- **Missing-value behaviour:** `nano`; when that is missing too, `/edit` says to set
  `EDITOR`.

**Project settings:** the four keys of `.ai-team.toml`, as S-011 specifies them.

## Assumptions and Dependencies

- **The roles and skills name no agent tool.** Their text must work in both tools: how a
  role is started, continued and ended is named once for each tool, and the skills use
  those names. That text is the Team definition's and changes first, by direct pull
  request (`AGENTS.md`, Change Paths). REQ-014 depends on it, and REQ-022 guards it.
- **Claude Code loads no file outside the plugin's folder**, so the shared text stays in
  `plugin/`. Basis: the Claude Code plugin reference, read 2026-12-17.
- **pi can do what this spec asks.** Basis: a trial on pi 1.10.0 on 2026-12-17, with a
  stand-in model, showed the six operations, a command named `/ai-team:setup`, rendered
  Markdown, and, on pi 1.6.0, the browser and both ways of editing. A full run with a
  real model, from a feature request to the status report, was made on pi 1.10.0 on
  2026-12-17 (REQ-014, T-237).
- **The extension is used in pi's terminal interface.** The product owner answers there.
- **`less`, and tmux or a default terminal command** (`x-terminal-emulator`, as on Debian and
  Ubuntu), for showing Markdown beside the conversation. Without them, `/open` shows it
  inside pi (REQ-018).
- **Network access, and `curl` when uv is not installed**, for the CLI release, as for the
  plugin (S-011 REQ-022).
- **The extension and the plugin are released together**, under one version. If that stops,
  REQ-013 no longer follows from the install.
- **`AGENTS.md` gives the extension's code a change path.** Its Change Paths row names
  `extension/` and the root `package.json`. It landed by direct pull request (#107) on
  2026-12-17, after development had started, by the product owner's decision.

## Success Criteria

1. One install gives pi the process, with no file added to a project (REQ-001).
2. A feature goes from request to a release-ready report in pi (REQ-014).
3. Each role and skill exists once and runs in both agent tools (REQ-002, REQ-022).
4. Every conversation operation gives the next agent what Interfaces says it knows, and
   no more (REQ-004–REQ-008).
5. An item interrupted by closing pi is finished in a later session (REQ-015).
6. With the agent at work, the product owner sees its role and work item and reads any
   file of the project on the board, without leaving pi (REQ-025–REQ-029).

## Implementation Order

1. **The extension in pi:** it installs, and offers the skills, the CLI and the roles'
   instructions (REQ-001–REQ-004, REQ-012, REQ-013).
2. **Moving the conversation:** the six operations with their refusals and recoveries
   (REQ-005–REQ-011). Needs phase 1.
3. **Models:** choosing the tiers and running on them (REQ-016, REQ-017). Needs phase 2.
4. **Files:** opening and editing (REQ-018–REQ-020). Needs phase 1.
5. **The whole process:** the runs in pi and in Claude Code (REQ-014, REQ-015, REQ-022).
   Needs phases 1 to 3 and the tool-neutral role and skill text.
6. **The board:** opening it, Now, the file browser and preview, and narrow terminals
   (REQ-025–REQ-029). Needs phases 2 and 4.

## Open Questions

None.

## Amendment Log

| Date | What changed | Why | Affected tasks |
|------|-------------|-----|----------------|
| 2026-12-17 | spec-truth reconciliation — FAIL | REQ-010 (a Planner is asked for its report), REQ-008 (failed compaction) and two Assumptions are stale; amend the spec, no follow-up tasks | none |
| 2026-12-17 | REQ-010 statement: every role, the Planner included, is asked once for a missing report (was: the Developer, the Reviewer and the Architect); a Planner's run whose last answer holds a question mark waits for the product owner. AC-010.3 added. REQ-008 statement: what follows a compaction that fails or is interrupted. AC-008.3 added. REQ-009 statement: a second operation in the same run, and `return` when the file of the starting conversation is gone, are refused too. Failure and boundary paths follow (REQ-008, REQ-010). Assumptions: the full run with a real model was made (T-237), and the `AGENTS.md` row for `extension/` landed after development had started. Version bumped to 0.2. Driven by spec-truth reconciliation. No scope change | The built work is right and the spec was stale: a Planner's report written as text stalled the main conversation (B-058), a failed compaction was not specified (T-232, B-057), and two Assumptions described the time before development (T-228, T-237) | none |
| 2026-12-17 | spec-truth reconciliation — FAIL | re-run on 0.2: the first corrections hold; REQ-009 lacks one refusal and a scenario, and AC-008.3's verification names one of its two tests; amend the spec, no follow-up tasks | none |
| 2026-12-17 | REQ-009 statement: a start or `resume` that names no role is refused too. AC-009.3 added: the refusals that depend on the request. AC-008.3 Verification names the two tests that prove it together. Version bumped to 0.3. Driven by spec-truth reconciliation, re-run on 0.2. No scope change | The built work is right: the extension already refuses these requests and its tests show it (T-231, T-232), but the spec left out one refusal and had no scenario for three | none |
| 2026-12-18 | REQ-024, AC-024.1 and AC-024.2 added: pi points to `/ai-team:setup` when it starts in a git repository with no ai-team project. Users and Journeys (Product owner working in pi) and Workflow, step 1 of "From a request to the release sign-off", follow. REQ-023 is left free for CR-014. Version bumped to 0.4. Driven by CR-015, which the product owner approved: "When a user starts pi in a git repository, with no `.ai-team.toml` in the folder pi starts in or above it, the extension shows one short notice: 'No ai-team project here. Run `/ai-team:setup` to start one.' It is shown to the user only. It is not added to the conversation and starts no agent run. It is shown once, when pi starts, and not again when the conversation changes. Outside a git repository, in a project that has `.ai-team.toml`, and in a subfolder of one, nothing is shown. No file is written. Out of scope: an `init` command or another second name for setup, and any check of the settings inside `.ai-team.toml`." | Nothing pointed a new user to setup: the product owner, using release 3.1.0, did not find how to start a project in pi | none |
| 2026-12-18 | REQ-018 statement and AC-018.1 changed: Markdown is shown beside the conversation, in a tmux pane or a new terminal window, else inside pi. AC-018.3 added: a terminal that fails. REQ-019 statement changed and AC-019.2 added: an opener that ends with an error is reported. REQ-023 and AC-023.1 to AC-023.3 added: the agent opens a file with `open_file`. Users and Journeys (reading and correcting files), Interfaces (`/open`, `open_file`) and Assumptions (`less`, and tmux or a default terminal command) follow. Version bumped to 0.5. Driven by CR-014, which the product owner approved: "`/open` shows Markdown beside the conversation. pi stays usable while the document is open. Where it opens depends on where pi runs: in tmux, in a pane beside pi, in the same window; `/open` gives the document the keyboard, and closing it gives the keyboard back to pi; outside tmux, on a Linux desktop that has a default terminal command (`x-terminal-emulator`, as on Debian and Ubuntu), in a new terminal window; anywhere else (no desktop, such as SSH without tmux; macOS outside tmux; or a program this needs is missing), and when the pane or window cannot be opened, inside pi, as today. The document is rendered as it is today, with headings and tables, and can be scrolled, searched and closed with `q`. Closing it leaves the conversation as it was. The agent can open a file. A new tool, `open_file`, takes a path and does what `/open` does, so that 'open the report' works. It opens HTML in the browser and Markdown beside the conversation. In tmux it leaves the keyboard with pi, so that what the user is typing does not go to the document. Where Markdown can only be shown inside pi, or the pane or window cannot be opened, the tool opens nothing and tells the agent to ask the product owner to type `/open <file>`: a view that fills the screen must not appear in the middle of a run. It refuses the files `/open` refuses, with the same reasons. A browser that does not open is reported. When the system's opener ends with an error, `/open` tells the user and `open_file` tells the agent, naming the file. An opener still running after 5 seconds counts as having opened the file. Today only an opener that cannot be started is reported. Accepted limits: in tmux the document is laid out for the width of the pane, and in a new window for 80 columns, and it is not wrapped again on a resize; it shows the file as it was when opened, so a changed file is opened again. Out of scope: `/edit`, and a side panel inside pi." | The product owner wants to read a document and talk to the agent about it at the same time; the agent had no tool to open a file; and a browser that failed after its start was not reported | none |
| 2026-12-18 | spec-truth reconciliation — PASS | no drift source recorded in T-239, T-240, T-241 and B-061; the amended REQ-018, REQ-019, REQ-023 and REQ-024 match the code and its tests | none |
| 2026-12-18 | REQ-025 to REQ-029 and AC-025.1 to AC-029.1 added: the board in pi, opened with Left on an empty prompt or `/board`, with Now (the role at work, the tasks and bugs in progress and the spec and plan behind them), a browser of the folder pi runs in, which lists what git ignores, as the product owner asked after trying it, a preview of the selected file, and one pane under 100 columns. REQ-021 narrowed to what stays deferred: progress by spec, the list of what waits for the product owner, and notices when an item changes state. Users and Journeys (Product owner following the work), Exclusions, Alternatives Considered (layouts B and C), Interfaces (`/board` among the commands, the keys on the board, scrolling the preview), Workflow (step 6, failure and boundary paths), Success Criteria (6) and Implementation Order (phase 6) follow. REQ-018, REQ-019, REQ-020 and REQ-023 are unchanged. Version bumped to 0.6. Fills part of a deferred requirement, from the brainstorm the product owner confirmed on 2026-12-18 | The product owner wants to see what the agent is working on, and to walk the project's files and read them, without leaving pi | none |
| 2026-12-18 | REQ-013 statement changed: its second sentence (the extension tells the product owner that uv is needed) is retired. AC-013.2 retired, with no replacement in this spec; its identifier is not reused. Workflow (the "uv is missing" line of the failure and boundary paths is removed) and Assumptions ("uv and network access" becomes "network access, and `curl` when uv is not installed") follow. Version bumped to 0.7. Driven by CR-016, which the product owner approved: "The `ai-team` command of the Claude Code plugin and of the pi extension (`plugin/bin/ai-team`, one launcher for both) runs without the user installing uv. No uv on the PATH: the launcher downloads uv into a folder of its own in the user's cache, once, and runs the release wheel through that copy. Session checks: the plugin's session-start check and the pi extension no longer say that uv is needed when it is missing, because it no longer is." | uv is no longer something the user must install: the launcher fetches it when it is missing (S-011 REQ-022) | none |
