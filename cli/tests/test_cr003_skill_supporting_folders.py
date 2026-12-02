"""`init` exports a skill's supporting folders with its SKILL.md (CR-003 §7)."""

from __future__ import annotations

from pathlib import Path

from ai_team.commands.init import _plan_copies, _write_all

SKILL_TEXT = "---\nname: demo\ndescription: claude skill\n---\n\n# Body\n"

TEXT_ASSET = "project: {{project_dir}}\nbranch: {{integration_branch}}\n"
BINARY_ASSET = b"\xff\xfe\x00\x80binary\xc3\x28"

SETTINGS = {
    "project_dir": "custom-dir",
    "integration_branch": "develop",
    "release_branch": "stable",
}


def _make_skill(source_root: Path, name: str = "demo") -> Path:
    skill_dir = source_root / name
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(SKILL_TEXT, encoding="utf-8")
    return skill_dir


def _add_supporting_folders(skill_dir: Path) -> None:
    (skill_dir / "assets").mkdir()
    (skill_dir / "assets" / "template.txt").write_text(TEXT_ASSET, encoding="utf-8")
    (skill_dir / "assets" / "logo.bin").write_bytes(BINARY_ASSET)
    (skill_dir / "references").mkdir()
    (skill_dir / "references" / "guide.md").write_text("ref\n", encoding="utf-8")
    (skill_dir / "scripts").mkdir()
    (skill_dir / "scripts" / "run.sh").write_text("echo hi\n", encoding="utf-8")


def _export(source_root: Path, destination_root: Path) -> None:
    _write_all(_plan_copies(source_root, destination_root), SETTINGS)


def test_exports_supporting_folders_next_to_skill_md(tmp_path: Path) -> None:
    source_root = tmp_path / "sources"
    _add_supporting_folders(_make_skill(source_root))
    destination_root = tmp_path / "skills"

    _export(source_root, destination_root)

    exported = destination_root / "demo"
    assert (exported / "SKILL.md").read_text(encoding="utf-8") == SKILL_TEXT
    assert (exported / "assets" / "logo.bin").read_bytes() == BINARY_ASSET
    assert (exported / "references" / "guide.md").read_text(encoding="utf-8") == "ref\n"
    assert (exported / "scripts" / "run.sh").read_text(encoding="utf-8") == (
        "echo hi\n"
    )


def test_fills_placeholders_in_exported_supporting_text_files(tmp_path: Path) -> None:
    source_root = tmp_path / "sources"
    _add_supporting_folders(_make_skill(source_root))
    destination_root = tmp_path / "skills"

    _export(source_root, destination_root)

    exported = destination_root / "demo" / "assets" / "template.txt"
    assert exported.read_text(encoding="utf-8") == (
        "project: custom-dir\nbranch: develop\n"
    )


def test_ignores_pycache_and_ds_store_in_supporting_folders(tmp_path: Path) -> None:
    source_root = tmp_path / "sources"
    skill_dir = _make_skill(source_root)
    _add_supporting_folders(skill_dir)
    (skill_dir / "scripts" / "__pycache__").mkdir()
    (skill_dir / "scripts" / "__pycache__" / "run.pyc").write_bytes(b"\x00")
    (skill_dir / "assets" / ".DS_Store").write_bytes(b"\x00")
    destination_root = tmp_path / "skills"

    _export(source_root, destination_root)

    exported = destination_root / "demo"
    assert not (exported / "scripts" / "__pycache__").exists()
    assert not (exported / "assets" / ".DS_Store").exists()


def test_exports_only_skill_md_when_skill_has_no_supporting_folders(
    tmp_path: Path,
) -> None:
    source_root = tmp_path / "sources"
    _make_skill(source_root)
    destination_root = tmp_path / "skills"

    _export(source_root, destination_root)

    assert [path.name for path in (destination_root / "demo").iterdir()] == ["SKILL.md"]
