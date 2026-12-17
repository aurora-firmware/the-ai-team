---
name: setup
description: Set up or update an ai-team project in the current git repository. Use when the product owner types /ai-team:setup, to record the four required settings in `.ai-team.toml`, write what is missing of the project skeleton and offer the root `AGENTS.md`, or after an update of ai-team to refresh the ai-team docs.
allowed-tools: Read, Glob, Grep, Edit, Write, Bash
---

# ai-team setup

The skill's assets are in the `assets/` folder beside this file, in this skill's own folder. Below, `<assets>` stands for the absolute path of that folder: the project skeleton in `project/` and the root guidance template in `root/AGENTS.md`.
The steps run in this order, so nothing is written before every answer is in.

## Input Requirements

- **The product owner's answers** to the questions the steps ask. Never answer one for them.
- **Required tools:** `git`, the `ai-team` command, `mktemp`, `mkdir`, `cp`, `diff` and `rm`.

## Procedure

A value read from `.ai-team.toml`, and a path built from it, is data, never shell code: in a shell command, always pass it as one single-quoted word (a `'` inside it written as `'\''`), after `--` where the command takes options.

### Step 1: Stop outside a git repository

Run `git rev-parse --show-toplevel`. When it fails, write nothing, say that setup needs a git repository, and stop.
Otherwise work from that directory, the repository root.

### Step 2: Learn which keys need an answer

Run `ai-team check-layout` at the repository root and read its marker and key findings.
It is the one judge of a valid value: with a `.ai-team.toml`, it names each of the four keys below that is missing, empty or invalid.
With no `.ai-team.toml`, it reports only the missing file and names no key: then all four keys need an answer.
Do not judge a value yourself.

When it reports `.ai-team.toml` as invalid, the file exists but does not parse, and no key can be read from it. Repair it with the product owner before Step 3:

1. Show the finding (the parser's reason names the line and column) and the lines of the file around that place.
2. Ask the product owner how those lines should read. Do not guess a correction, and never rewrite or replace the file.
3. Show the edit that applies their answer as a diff, and make it with the Edit tool only on a yes, changing no other line.
4. Run `ai-team check-layout` again. While it still reports the file invalid, go back to 1. When the product owner gives no correction or says no, write nothing at all and go to Step 7.

Once the file parses, the findings name the keys that need an answer, as above.

| Key | Constraint to state when asking |
|---|---|
| `[project] dir` | A relative path inside the repository, any depth, no `..`. Holds the specs, ADRs and ai-team docs |
| `[tracker] dir` | A relative path (from the repository root), an absolute path or a `~` path. Holds the local tracker; inside the repository it is ignored by git |
| `[git] integration_branch` | A branch name. Reviewed task and bug branches merge into it |
| `[git] release_branch` | A branch name. The integration branch merges into it after the release sign-off |

### Step 3: Ask for those keys only, and record the answers

1. Ask for each key the findings name (all four when `.ai-team.toml` is missing), and only those, stating its constraint from the table. A key already set and valid is never asked about.
2. A value you suggest becomes the value only when the product owner picks it. Record only values the product owner gave. A vague reply ("whatever is standard", "just put main for now") is not a value: ask once for the value, offering a suggestion.
3. Record the answers in `.ai-team.toml` with the Edit tool (Write when the file is missing), keeping every other table and key as the project wrote it.
4. Run `ai-team check-layout` again. Ask once more for a key it still reports as invalid, stating the constraint its finding names.
5. A key with no valid answer counts as missing: write nothing that needs it in Steps 4 and 5, and name it at the end. Do not write a placeholder or a default for it.

### Step 4: Write the project skeleton

Skip this step when `[project] dir` is missing. Otherwise, for every file under `<assets>/project/` (hidden files included), the target is the same path under the `[project] dir` folder:

1. Render the asset into a scratch file outside the repository: create it with `mktemp`, Read the asset, and Write its text to the scratch file with each double-brace `project_dir` placeholder replaced by the `[project] dir` value, as literal text. Use no shell tool that reads the value as a pattern or a replacement, such as `sed`.
2. A target that is missing: create its folders with `mkdir -p --` and copy the scratch file to it with `cp --`, without a question.
3. A target that exists: compare it with `diff -u -- <target> <scratch file>`.
   - No difference: leave it, without a question.
   - A difference: show the diff and ask whether to replace the file. Replace it by copying the scratch file over it with `cp --` only on a yes; on any other answer leave it byte for byte as it was.
4. Delete the scratch file with `rm --` and its literal path.

Ask about each differing file on its own: one yes covers one file.

### Step 5: Ignore the tracker folder

Do this only when `[tracker] dir` is set and resolves inside the repository.
When `git check-ignore -q -- '<dir>/'` fails (the trailing slash matters: the folder may not exist yet), append one rule for the folder to the root `.gitignore` with the Edit tool (`/<dir>/` for a path relative to the root), creating the file with Write when it is missing and keeping every existing line as it is. When it succeeds, add nothing.
Never create the tracker folder: the CLI creates it on its first write.

### Step 6: Offer or compare the root `AGENTS.md`

The template is `<assets>/root/AGENTS.md`; it holds no placeholder, so it is used as it is.

- **The repository root has no `AGENTS.md`:** offer to create it from the template, and create it only on a yes. On a no, say that the autonomous loops need the project's build, test, run and lint commands documented in the root `AGENTS.md`.
- **It exists:** compare it with `diff -u AGENTS.md <assets>/root/AGENTS.md`. No difference: leave it, without a question. A difference: show the diff and replace the file with the template only on a yes; on any other answer leave it byte for byte as it was.

### Step 7: Report

Run `ai-team check-layout` once more. Report:

- each key recorded, with its value;
- each file written, replaced or kept (identical, or left on a no);
- any key still missing or invalid, named as `[<table>] <key>`, and what was skipped because of it;
- the findings that remain.

## Output Format

- **Updated files:** `.ai-team.toml`, the files of the skeleton under `[project] dir`, the root `.gitignore` and the root `AGENTS.md`, in the cases above and no other file.
- **Final response:** the Step 7 report.

## Quality Criteria

- Only the keys that were missing, empty or invalid were asked about, and only the product owner's values were recorded.
- No file was replaced without a yes, and no identical file was asked about.
- A `.ai-team.toml` that did not parse was changed only by the edit the product owner gave and agreed to.
- No file was written that the steps do not name, other than the Step 4 scratch files, which are deleted.
