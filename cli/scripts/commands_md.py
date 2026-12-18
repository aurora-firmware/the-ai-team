"""Write the command reference of ``ai-team`` to stdout, as Markdown.

For the program, and then each command group and command in the order the
parser defines them: a heading with the full command and the parser's help in
a ``text`` block. Run by ``cli/scripts/gen_docs.sh``.
"""

from __future__ import annotations

import argparse
import os

# The help is wrapped at the terminal width; fix it so the output is the same anywhere.
os.environ["COLUMNS"] = "100"

from ai_team.cli import build_parser  # noqa: E402


def sections(parser: argparse.ArgumentParser, level: str = "#"):
    yield f"{level} `{parser.prog}`\n\n```text\n{parser.format_help()}```\n"
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for child in action.choices.values():
                yield from sections(child, "##")


if __name__ == "__main__":
    print("\n".join(sections(build_parser())), end="")
