"""ai_team.core.git — the one place the CLI runs git."""

from __future__ import annotations

import subprocess
from pathlib import Path

GIT_UNAVAILABLE = 127


def git(repo: Path, *args: str) -> tuple[int, str]:
    """Run ``git -C repo <args>``; return ``(exit code, stdout or stderr)``.

    The output is stdout when git exits 0 and stderr otherwise. When git cannot
    be run at all the exit code is ``GIT_UNAVAILABLE``.
    """
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except OSError as exc:
        return GIT_UNAVAILABLE, str(exc)
    return done.returncode, done.stdout if done.returncode == 0 else done.stderr
