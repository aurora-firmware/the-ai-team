import assert from "node:assert/strict";
import { test } from "node:test";
import { decideOpen, editorCommand } from "../files.ts";

test("a Markdown file is shown, whatever the case of its extension (AC-018.1)", () => {
  for (const file of ["/work/spec.md", "/work/SPEC.MD", "/work/my notes.markdown"]) {
    assert.deepEqual(decideOpen(file, true), { kind: "markdown" }, file);
  }
});

test("an HTML file is handed to the opener (AC-019.1)", () => {
  for (const file of ["/work/page.html", "/work/PAGE.HTM"]) {
    assert.deepEqual(decideOpen(file, true), { kind: "html" }, file);
  }
});

test("a path with no file is refused with a message that names it (AC-018.2)", () => {
  const decision = decideOpen("/work/missing.md", false);

  assert.equal(decision.kind, "refusal");
  assert.match(decision.kind === "refusal" ? decision.message : "", /\/work\/missing\.md.*no file/i);
});

test("a file that is neither Markdown nor HTML is refused with the reason (AC-018.2)", () => {
  for (const file of ["/work/data.json", "/work/README"]) {
    const decision = decideOpen(file, true);

    assert.equal(decision.kind, "refusal", file);
    const message = decision.kind === "refusal" ? decision.message : "";
    assert.ok(message.includes(file), message);
    assert.match(message, /neither Markdown nor HTML/);
  }
});

test("the editor is VISUAL, else EDITOR, else nano (AC-020.1)", () => {
  assert.equal(editorCommand({ VISUAL: "vis", EDITOR: "ed" }), "vis");
  assert.equal(editorCommand({ EDITOR: "ed" }), "ed");
  assert.equal(editorCommand({ VISUAL: "", EDITOR: "" }), "nano");
  assert.equal(editorCommand({}), "nano");
});
