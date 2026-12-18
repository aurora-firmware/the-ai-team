"""The plugin's launcher fetches uv when none is on the PATH (S-011 REQ-022, REQ-023).

Every run gets a PATH of stand-ins and links to the system tools the launcher uses, and a
HOME and cache of its own, so no test reaches the network or the user's cache.
"""

from __future__ import annotations

import hashlib
import io
import re
import shutil
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.plugin_paths import PLUGIN_ROOT

LAUNCHER = PLUGIN_ROOT / "bin" / "ai-team"
MANIFEST = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
SYSTEM_TOOLS = (
    "bash",
    "sed",
    "dirname",
    "mkdir",
    "mktemp",
    "tar",
    "gzip",
    "mv",
    "rm",
    "sha256sum",
)
TARGETS = {
    ("Linux", "x86_64"): "x86_64-unknown-linux-musl",
    ("Linux", "aarch64"): "aarch64-unknown-linux-musl",
    ("Linux", "arm64"): "aarch64-unknown-linux-musl",
    ("Darwin", "x86_64"): "x86_64-apple-darwin",
    ("Darwin", "arm64"): "aarch64-apple-darwin",
}
LINUX = ("Linux", "x86_64")
UV_VERSION = re.search(
    r'^uv_version="([^"]+)"', LAUNCHER.read_text(encoding="utf-8"), re.MULTILINE
).group(1)
INSTALL_HINT = (
    "Install uv (https://docs.astral.sh/uv/) to run ai-team without the download."
)
WAIT_SECONDS = 20

CURL = """#!{python}
import pathlib, shutil, sys, time

args = sys.argv[1:]
with open({calls!r}, "a") as calls:
    calls.write(" ".join(args) + "\\n")
if {fails!r}:
    sys.stderr.write("curl: (6) Could not resolve host: github.com\\n")
    sys.exit(6)
if {mine!r}:
    pathlib.Path({mine!r}).touch()
    limit = time.monotonic() + {wait!r}
    while not pathlib.Path({other!r}).exists():
        if time.monotonic() > limit:
            sys.stderr.write("stand-in curl: the other download never started\\n")
            sys.exit(98)
        time.sleep(0.01)
shutil.copyfile({archive!r}, args[args.index("--output") + 1])
"""


@dataclass
class Sandbox:
    """One test's folders: the stand-ins, the home, the cache and what the stand-ins record."""

    root: Path

    @property
    def home(self) -> Path:
        return self.root / "home"

    @property
    def cache(self) -> Path:
        return self.home / ".cache"

    @property
    def uv_folder(self) -> Path:
        """The launcher's own folder in the cache."""
        return self.cache / "ai-team" / "uv"

    @property
    def uv_copy(self) -> Path:
        return self.uv_folder / UV_VERSION / "uv"

    @property
    def marker(self) -> Path:
        """Made by the stand-in uv of the fixture archive: something from the archive ran."""
        return self.root / "uv-ran"

    @property
    def curl_calls(self) -> Path:
        return self.root / "curl-calls"

    def calls(self) -> list[str]:
        if not self.curl_calls.exists():
            return []
        return self.curl_calls.read_text(encoding="utf-8").splitlines()

    def archive(self, platform: tuple[str, str] = LINUX) -> Path:
        """The fixture archive of the platform's target, holding a stand-in `uv`."""
        target = TARGETS[platform]
        path = self.root / f"uv-{target}.tar.gz"
        if path.exists():
            return path
        script = f"#!/bin/sh\necho \"stand-in uv: $*\"\n: > '{self.marker}'\n".encode()
        with tarfile.open(path, "w:gz") as tar:
            for name in ("uv", "uvx"):
                info = tarfile.TarInfo(f"uv-{target}/{name}")
                info.size = len(script)
                info.mode = 0o755
                tar.addfile(info, io.BytesIO(script))
        return path

    def patched_launcher(self, platform: tuple[str, str] = LINUX) -> Path:
        """A copy of the launcher, in a plugin folder, whose four pins are the fixture archive's."""
        plugin = self.root / "plugin"
        (plugin / "bin").mkdir(parents=True, exist_ok=True)
        (plugin / ".claude-plugin").mkdir(exist_ok=True)
        shutil.copy(MANIFEST, plugin / ".claude-plugin" / "plugin.json")
        digest = hashlib.sha256(self.archive(platform).read_bytes()).hexdigest()
        text, replaced = re.subn(
            r"\b[0-9a-f]{64}\b", digest, LAUNCHER.read_text(encoding="utf-8")
        )
        assert replaced == 4
        copy = plugin / "bin" / "ai-team"
        copy.write_text(text, encoding="utf-8")
        copy.chmod(0o755)
        return copy

    def tools(
        self,
        name: str = "bin",
        *,
        curl: str | None = "works",
        uvx: bool = False,
        platform: tuple[str, str] = LINUX,
        wait_for: tuple[Path, Path] | None = None,
    ) -> Path:
        """A PATH folder: the system tools, a stand-in `uname`, and the `curl` and `uvx` asked for.

        `curl` is "works", "fails" or None for no curl. `wait_for` is (a file this curl
        makes, a file it waits for) before it writes the archive.
        """
        folder = self.root / name
        folder.mkdir()
        for tool in SYSTEM_TOOLS:
            found = shutil.which(tool)
            assert found is not None, tool
            (folder / tool).symlink_to(found)
        system, machine = platform
        write_script(
            folder / "uname",
            f'#!/bin/sh\ncase "$1" in -s) echo {system} ;; -m) echo {machine} ;; esac\n',
        )
        if uvx:
            write_script(folder / "uvx", '#!/bin/sh\necho "stand-in uvx: $*"\n')
        if curl is not None:
            mine, other = wait_for or ("", "")
            archive = self.archive(platform) if platform in TARGETS else ""
            write_script(
                folder / "curl",
                CURL.format(
                    python=sys.executable,
                    calls=str(self.curl_calls),
                    fails=curl == "fails",
                    mine=str(mine),
                    other=str(other),
                    wait=WAIT_SECONDS,
                    archive=str(archive),
                ),
            )
        return folder

    def env(self, tools: Path) -> dict[str, str]:
        self.home.mkdir(exist_ok=True)
        return {
            "PATH": str(tools),
            "HOME": str(self.home),
            "XDG_CACHE_HOME": str(self.cache),
        }

    def run(
        self, launcher: Path, tools: Path, *args: str
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(launcher), *args],
            env=self.env(tools),
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

    def leftovers(self) -> list[Path]:
        """The private download folders left in the launcher's folder."""
        if not self.uv_folder.exists():
            return []
        return list(self.uv_folder.glob(".download-*"))


def write_script(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def wheel_url() -> str:
    version = re.search(
        r'"version"\s*:\s*"([^"]+)"', MANIFEST.read_text(encoding="utf-8")
    ).group(1)
    return (
        "https://github.com/aurora-firmware/the-ai-team/releases/download/"
        f"{version}/ai_team-{version.replace('-', '+', 1)}-py3-none-any.whl"
    )


def archive_url(target: str) -> str:
    return (
        "https://github.com/astral-sh/uv/releases/download/"
        f"{UV_VERSION}/uv-{target}.tar.gz"
    )


def assert_failure(result: subprocess.CompletedProcess[str], cause: str) -> None:
    """Exit 127 with nothing on stdout, and one last line: the cause and the uv install."""
    assert result.returncode == 127, result.stderr
    assert result.stdout == ""
    message = result.stderr.splitlines()[-1]
    assert message.startswith(f"ai-team plugin: cannot download uv {UV_VERSION}: ")
    assert cause in message
    assert message.endswith(INSTALL_HINT)


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    return Sandbox(tmp_path)


def test_uses_uv_on_path_and_downloads_nothing_ac_022_1(sandbox: Sandbox) -> None:
    tools = sandbox.tools(uvx=True)

    result = sandbox.run(LAUNCHER, tools, "list", "tasks", "--json")

    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        f"stand-in uvx: --quiet --from {wheel_url()} ai-team list tasks --json\n"
    )
    assert result.stderr == ""
    assert sandbox.calls() == []
    assert not sandbox.cache.exists()


def test_first_run_downloads_uv_and_second_run_downloads_nothing_ac_022_2(
    sandbox: Sandbox,
) -> None:
    launcher = sandbox.patched_launcher()
    tools = sandbox.tools()
    ran = f"stand-in uv: tool run --quiet --from {wheel_url()} ai-team list tasks --json\n"

    first = sandbox.run(launcher, tools, "list", "tasks", "--json")

    assert first.returncode == 0, first.stderr
    assert first.stdout == ran
    assert first.stderr == (
        f"ai-team plugin: uv is not on the PATH; downloading uv {UV_VERSION} "
        f"into {sandbox.uv_copy.parent}, once.\n"
    )
    calls = sandbox.calls()
    assert len(calls) == 1
    assert calls[0].endswith(" " + archive_url(TARGETS[LINUX]))
    assert "--proto =https" in calls[0]

    second = sandbox.run(launcher, tools, "list", "tasks", "--json")

    assert second.returncode == 0, second.stderr
    assert second.stdout == ran
    assert second.stderr == ""
    assert len(sandbox.calls()) == 1


@pytest.mark.parametrize("platform", sorted(TARGETS))
def test_asks_for_the_pinned_archive_of_each_platform(
    sandbox: Sandbox, platform: tuple[str, str]
) -> None:
    launcher = sandbox.patched_launcher(platform)
    tools = sandbox.tools(platform=platform)

    result = sandbox.run(launcher, tools, "--version")

    assert result.returncode == 0, result.stderr
    assert sandbox.calls()[0].endswith(" " + archive_url(TARGETS[platform]))
    assert sandbox.marker.exists()


def test_failed_download_exits_127_and_leaves_no_copy_ac_022_3(
    sandbox: Sandbox,
) -> None:
    launcher = sandbox.patched_launcher()

    failed = sandbox.run(launcher, sandbox.tools("offline", curl="fails"), "--version")

    assert_failure(failed, "curl: (6) Could not resolve host: github.com")
    assert len(failed.stderr.splitlines()) == 2  # the download notice, then the failure
    assert not sandbox.uv_copy.exists()
    assert sandbox.leftovers() == []
    assert not sandbox.marker.exists()

    again = sandbox.run(launcher, sandbox.tools("online"), "--version")

    assert again.returncode == 0, again.stderr
    assert len(sandbox.calls()) == 2


def test_checksum_mismatch_exits_127_and_runs_nothing_ac_022_4(
    sandbox: Sandbox,
) -> None:
    # The launcher as it is: its real pins do not match the fixture archive.
    result = sandbox.run(LAUNCHER, sandbox.tools(), "--version")

    assert_failure(result, "checksum")
    assert len(result.stderr.splitlines()) == 2  # the download notice, then the failure
    assert len(sandbox.calls()) == 1
    assert not sandbox.uv_copy.exists()
    assert sandbox.leftovers() == []
    assert not sandbox.marker.exists()


def test_missing_curl_exits_127_ac_022_5(sandbox: Sandbox) -> None:
    launcher = sandbox.patched_launcher()

    result = sandbox.run(launcher, sandbox.tools(curl=None), "--version")

    assert_failure(result, "curl is not installed")
    assert len(result.stderr.splitlines()) == 1
    assert not sandbox.uv_copy.exists()


def test_unsupported_platform_exits_127_ac_022_6(sandbox: Sandbox) -> None:
    launcher = sandbox.patched_launcher()
    tools = sandbox.tools(platform=("Linux", "riscv64"))

    result = sandbox.run(launcher, tools, "--version")

    assert_failure(result, "Linux riscv64")
    assert len(result.stderr.splitlines()) == 1
    assert sandbox.calls() == []
    assert not sandbox.uv_copy.exists()


def home_files(home: Path) -> dict[str, str]:
    return {
        str(path.relative_to(home)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in home.rglob("*")
        if path.is_file()
    }


def test_writes_only_under_its_cache_folder_ac_022_7(sandbox: Sandbox) -> None:
    launcher = sandbox.patched_launcher()
    tools = sandbox.tools()
    sandbox.home.mkdir()
    profiles = (".profile", ".bashrc", ".zshrc")
    for name in profiles:
        (sandbox.home / name).write_text(f"# {name}\n", encoding="utf-8")
    before = home_files(sandbox.home)

    result = sandbox.run(launcher, tools, "--version")

    assert result.returncode == 0, result.stderr
    after = home_files(sandbox.home)
    changed = {name for name in after if before.get(name) != after[name]}
    own_folder = str(sandbox.uv_folder.relative_to(sandbox.home)) + "/"
    assert changed == {own_folder + f"{UV_VERSION}/uv"}
    assert all(after[name] == before[name] for name in profiles)
    assert set(before) <= set(after)


def test_cache_is_under_home_without_an_absolute_xdg_cache_home(
    sandbox: Sandbox,
) -> None:
    launcher = sandbox.patched_launcher()
    env = sandbox.env(sandbox.tools()) | {"XDG_CACHE_HOME": "relative/cache"}

    result = subprocess.run(
        ["bash", str(launcher), "--version"],
        env=env,
        cwd=sandbox.root,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert sandbox.uv_copy.exists()
    assert not (sandbox.root / "relative").exists()


def test_two_first_runs_at_once_both_succeed_ac_023_1(sandbox: Sandbox) -> None:
    launcher = sandbox.patched_launcher()
    started = (sandbox.root / "first-started", sandbox.root / "second-started")
    runs = []
    for name, wait_for in (("first", started), ("second", started[::-1])):
        tools = sandbox.tools(name, wait_for=wait_for)
        runs.append(
            subprocess.Popen(
                ["bash", str(launcher), "--version"],
                env=sandbox.env(tools),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        )

    for run in runs:
        stdout, stderr = run.communicate(timeout=WAIT_SECONDS + 40)
        assert run.returncode == 0, stderr
        assert stdout == (
            f"stand-in uv: tool run --quiet --from {wheel_url()} ai-team --version\n"
        )

    assert len(sandbox.calls()) == 2
    assert [path.name for path in sandbox.uv_folder.rglob("*") if path.is_file()] == [
        "uv"
    ]
    with tarfile.open(sandbox.archive()) as tar:
        fixture_uv = tar.extractfile(f"uv-{TARGETS[LINUX]}/uv").read()
    assert sandbox.uv_copy.read_bytes() == fixture_uv
    assert sandbox.leftovers() == []
