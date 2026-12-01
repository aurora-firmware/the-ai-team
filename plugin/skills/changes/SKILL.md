---
name: changes
description: List the ai-team items this session changed. Run only when the product owner types /ai-team:changes.
disable-model-invocation: true
---

# ai-team changes

The plugin's board answers this command itself from the statuses it saw when the session started, so these instructions run only where the board is not loaded.

List the tracker changes this session made, from the `ai-team` commands run in this conversation: the item, its old status and its new one.
If none ran, say that nothing changed. Change nothing.
