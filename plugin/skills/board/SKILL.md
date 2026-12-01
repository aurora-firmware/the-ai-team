---
name: board
description: Show the ai-team work board of this project. Run only when the product owner types /ai-team:board.
disable-model-invocation: true
---

# ai-team board

The plugin's board answers this command itself and opens its pane, so these instructions run only where the board is not loaded.

Run `ai-team status` at the root of the project and show the product owner, briefly:

- what needs them: blocked tasks and bugs, change-requests waiting for approval, specs in review;
- the tasks in progress and the critical and high bugs;
- the task and bug counts.

Change nothing.
