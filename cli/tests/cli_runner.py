"""Run the CLI in-process for the tests: ``CliRunner().invoke(main, args)``."""

from __future__ import annotations

import io
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass


class _Tee(io.StringIO):
    """A captured stream that also writes to the stream of both, in order."""

    def __init__(self, both: io.StringIO) -> None:
        super().__init__()
        self._both = both

    def write(self, text: str) -> int:
        self._both.write(text)
        return super().write(text)


@dataclass
class Result:
    exit_code: int
    stdout: str
    stderr: str
    output: str
    """stdout and stderr together, in the order they were written."""
    exception: BaseException | None


class CliRunner:
    def invoke(
        self,
        main: Callable[[Sequence[str]], int | None],
        args: Sequence[str],
        input: str | None = None,
    ) -> Result:
        """Call ``main(args)`` with stdin, stdout and stderr swapped for in-memory ones."""
        both = io.StringIO()
        stdout, stderr = _Tee(both), _Tee(both)
        saved = sys.stdin, sys.stdout, sys.stderr
        sys.stdin, sys.stdout, sys.stderr = io.StringIO(input or ""), stdout, stderr
        exception: BaseException | None = None
        try:
            code = main(list(args))
        except SystemExit as exc:
            exception, code = exc, exc.code
        except Exception as exc:  # reported like a crash: exit code 1
            exception, code = exc, 1
        finally:
            sys.stdin, sys.stdout, sys.stderr = saved
        if code is None:
            code = 0
        elif not isinstance(code, int):
            stderr.write(f"{code}\n")
            code = 1
        return Result(
            code, stdout.getvalue(), stderr.getvalue(), both.getvalue(), exception
        )
