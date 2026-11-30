"""The single-file decisions log must not exist: it lives in ``docs/decisions/`` (lode-ebayj.4).

A branch cut before the cutover that appends to the old file hits modify/delete
at merge, and a rebase pickup could resolve that by restoring it. This gate
turns such a resurrection red instead of landing it.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def resurrected(root: Path) -> bool:
    return (root / "docs" / "decisions.md").exists(follow_symlinks=False)


def test_docs_decisions_md_does_not_exist() -> None:
    assert not resurrected(REPO_ROOT), (
        "the single-file decisions log was recreated; decisions are one file per entry "
        "under docs/decisions/ (see docs/decisions/README.md). Move the text there."
    )


def test_the_gate_fails_when_the_file_is_recreated(tmp_path: Path) -> None:
    assert not resurrected(tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decisions.md").write_text("- **entry**\n")
    assert resurrected(tmp_path)


def test_the_gate_counts_a_dangling_symlink(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decisions.md").symlink_to(tmp_path / "gone.md")
    assert resurrected(tmp_path)
