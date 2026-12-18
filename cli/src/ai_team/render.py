"""Plain-text and JSON output helpers for the ai-team CLI.

Every write looks ``sys.stdout`` up when it happens, so output can be captured.
"""

import json
import sys


def print_json(obj: object) -> None:
    """Serialise *obj* to JSON and write it to stdout followed by a newline."""
    sys.stdout.write(json.dumps(obj, default=str) + "\n")


def print_table(columns: list[str], rows: list[list[str]]) -> None:
    """Write a header row and one row per item, as aligned columns.

    Each column is padded to its widest cell, with two spaces between columns.
    Nothing is cut or wrapped, in a terminal or a pipe.
    """
    table = [columns, *rows]
    widths = [max(len(row[index]) for row in table) for index in range(len(columns))]
    for row in table:
        cells = (cell.ljust(width) for cell, width in zip(row, widths, strict=True))
        sys.stdout.write("  ".join(cells).rstrip() + "\n")
