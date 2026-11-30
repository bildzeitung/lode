"""Tests for the decisions.md migration dry run (lode-ebayj.3), on a small fixture."""

import json
import random
import re
from pathlib import Path

import pytest
from _gitrepo import _git
from conftest import load_module_from_path
from typer.testing import CliRunner

REPO_ROOT = Path(__file__).resolve().parent.parent
_mig = load_module_from_path(
    "migrate_decisions", REPO_ROOT / "scripts" / "migrate_decisions.py"
)
_gate = load_module_from_path(
    "check_decisions_entries_for_migration",
    REPO_ROOT / "scripts" / "check_decisions_entries.py",
)
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "decisions_small.md"
DECISIONS = REPO_ROOT / "docs" / "decisions.md"
# Read at import: every test runs with the list swapped (the autouse fixture).
REAL_NEW_ENTRY_BULLETS = _mig.NEW_ENTRY_BULLETS
REAL_STATUS_OVERRIDES = _mig.STATUS_OVERRIDES
runner = CliRunner()

MOVE = _mig.Override(
    "lode-fff1",
    "**Update (lode-aaa3, 2026-03-05):**",
    "misfiled under the second section",
    target="lode-aaa1",
)
DROP = _mig.Override(
    "lode-fff1", "**Update (lode-fff2, 2026-03-06):**", "obsolete pointer"
)


# The fixture file's one listed bullet. A test on an inline text, which has no
# such bullet, empties the list with ``_no_new_entry_bullets``.
@pytest.fixture(autouse=True)
def _fixture_new_entry_bullets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _mig,
        "NEW_ENTRY_BULLETS",
        (("Update (lode-ggg1", "a correction filed as its own entry"),),
    )


# The real table names entries of docs/decisions.md; the tests that build their
# own texts set the rows they need.
@pytest.fixture(autouse=True)
def _no_status_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_mig, "STATUS_OVERRIDES", ())


@pytest.fixture
def _no_new_entry_bullets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_mig, "NEW_ENTRY_BULLETS", ())


def _blame(text: str) -> dict[int, tuple[str, str]]:
    """A blame answer giving every line one date, for tests that need no real git."""
    return {n: ("2026-04-01", "a" * 40) for n in range(1, len(text.splitlines()) + 1)}


def _text() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def _migrate(overrides=(), seed: int = 0, text: str | None = None):
    """The fixture (or ``text``) migrated with a seeded rng and stub blame dates."""
    text = text or _text()
    return _mig.migrate(
        text, _blame(text), overrides=overrides, rng=random.Random(seed)
    )


def _body(path: Path) -> str:
    return _mig._strip_frontmatter(path.read_text(encoding="utf-8"))


def _entry(entry_text: str):
    """The one entry of an inline text; the test empties the new-entry list."""
    text = "# t\n\n" + entry_text
    return _mig.migrate(text, _blame(text), overrides=()).entries[0]


def _by_title(result, fragment: str):
    (hit,) = [e for e in result.entries if fragment in e.title]
    return hit


def _write(result, target: Path) -> None:
    _mig.write_entries(target, result.entries)


def test_splits_on_column_zero_bullets_and_sections_outside_fences() -> None:
    preamble, entries = _mig.split_entries(_text())
    assert preamble == 5
    assert [e.kind for e in entries] == [
        "bullet",
        "bullet",
        "bullet",
        "bullet",
        "section",
        "section",
        "bullet",
        "section",
    ]
    fenced = next(e for e in entries if "Fenced example" in e.title)
    assert "- **not an entry**" in "".join(fenced.lines)
    assert "## not a section either" in "".join(fenced.lines)


def test_a_sub_point_bullet_joins_its_section_and_a_listed_bullet_does_not() -> None:
    _, entries = _mig.split_entries(_text())
    first = next(e for e in entries if "First section" in e.title)
    assert "A bullet inside the section (lode-eee3)" in "".join(first.lines)
    assert not any("lode-eee3" in e.title for e in entries)
    assert any(e.title.startswith("Update (lode-ggg1") for e in entries)
    assert "lode-ggg1" not in "".join(
        next(e for e in entries if "Second section" in e.title).lines
    )
    assert first.sub_points == [(31, "A bullet inside the section (lode-eee3).")]


def test_a_bullet_after_a_listed_bullet_is_an_entry_of_its_own(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "# t\n\n## S\n\n- **sub.** a\n- **Listed.** b\n- **After.** c\n"
    monkeypatch.setattr(_mig, "NEW_ENTRY_BULLETS", (("Listed", "its own"),))
    _, entries = _mig.split_entries(text)
    assert [e.title for e in entries] == ["S", "Listed.", "After."]
    assert entries[0].sub_points == [(5, "sub.")]


@pytest.mark.parametrize("prefix", ["No such bullet", "Update (lode-", ""])
def test_a_new_entry_row_that_matches_nothing_or_twice_is_an_error(
    monkeypatch: pytest.MonkeyPatch, prefix: str
) -> None:
    text = _text() + "\n- **Update (lode-hhh1, 2026-03-11).** A second one.\n"
    monkeypatch.setattr(_mig, "NEW_ENTRY_BULLETS", ((prefix, "x"),))
    with pytest.raises(ValueError, match="new-entry row"):
        _mig.split_entries(text)


def test_the_real_new_entry_list_gives_a_reason_per_row() -> None:
    assert REAL_NEW_ENTRY_BULLETS
    assert all(prefix and reason for prefix, reason in REAL_NEW_ENTRY_BULLETS)


# Goes when the cutover (lode-ebayj.4) removes docs/decisions.md. If the
# lode-sflg section stops deriving decided, lode-pqhhx Q4 says to escalate,
# not to add an override.
def test_the_real_tables_move_the_ucpu_update_and_sflg_stays_decided(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_mig, "NEW_ENTRY_BULLETS", REAL_NEW_ENTRY_BULLETS)
    _, entries = _mig.split_entries(DECISIONS.read_text(encoding="utf-8"))
    _mig.apply_overrides(entries, _mig.OVERRIDES)
    sflg = _mig.find_entry(entries, "lode-sflg")
    sflg_body = "".join(sflg.lines)
    vlok_body = "".join(_mig.find_entry(entries, "lode-vlok").lines)
    moved = "  - **Update (lode-ucpu, 2026-11-20, maintainer):**"
    assert vlok_body.count(moved) == 1
    assert moved not in sflg_body
    settled = "  - **Update (lode-smpk, 2026-11-21, maintainer):**"
    assert vlok_body.count(settled) == 1
    assert vlok_body.index("Not decided here") < vlok_body.index(moved)
    assert vlok_body.index(moved) < vlok_body.index(settled)
    dates = re.findall(r"\*\*Update \([^)]*?(\d{4}-\d\d-\d\d)", vlok_body)
    assert dates == sorted(dates)
    assert "  - **Update (lode-smpk, 2026-11-21):** both questions" in sflg_body
    _mig.derive_status(sflg)
    assert sflg.status == "decided"


def test_bodies_concatenate_to_the_source_minus_the_preamble() -> None:
    result = _migrate()
    expected = "".join(_text().splitlines(keepends=True)[result.preamble_lines :])
    assert "".join("".join(e.lines) for e in result.entries) == expected
    assert result.source_body == expected


def test_written_files_hold_each_entry_verbatim(tmp_path: Path) -> None:
    result = _migrate()
    _write(result, tmp_path / "out")
    for entry in result.entries:
        assert _body(tmp_path / "out" / entry.filename) == "".join(entry.lines)
    assert _mig.verify(tmp_path / "out", result) == []


def test_update_marker_counts_are_conserved(tmp_path: Path) -> None:
    result = _migrate()
    _write(result, tmp_path / "out")
    in_text = _mig._MARKER_RE.findall(result.source_body)
    out_text = "".join(_body(p) for p in (tmp_path / "out").glob("*.md"))
    assert len(in_text) == len(_mig._MARKER_RE.findall(out_text)) == 6


def test_override_moves_and_drops_a_block_and_verify_accounts_for_it(
    tmp_path: Path,
) -> None:
    result = _migrate(overrides=(MOVE, DROP))
    _write(result, tmp_path / "out")
    assert _mig.verify(tmp_path / "out", result) == []
    moved = next(a for a in result.applied if a.override is MOVE)
    assert moved.text.splitlines()[0].startswith("  **Update (lode-aaa3")
    assert "Its second line." in moved.text
    assert "lode-fff2" not in moved.text
    home = _by_title(result, "Cache sizing")
    body = "".join(home.lines)
    assert body.count("**Update (lode-aaa3") == 1
    # Appended after the entry's last text, ahead of its trailing blank line.
    assert body.endswith(moved.text + "\n")
    away = "".join(_by_title(result, "Second section").lines)
    assert "lode-aaa3" not in away
    assert "lode-fff2" not in away
    assert "**Update (lode-fff3" in away
    counts = len(_mig._MARKER_RE.findall(result.source_body))
    kept = sum(len(_mig._MARKER_RE.findall("".join(e.lines))) for e in result.entries)
    assert counts - kept == 1


def test_an_override_that_matches_nothing_or_twice_is_an_error() -> None:
    bad_key = _mig.Override("lode-nope", "**Update (x", "x")
    twice = _mig.Override("lode-eee1", "**Update (lode-eee2", "x")
    bad_marker = _mig.Override("lode-fff1", "**Update (lode-zzz", "x")
    for override in (bad_key, twice, bad_marker):
        with pytest.raises(ValueError):
            _migrate(overrides=(override,))


def test_verify_catches_a_body_that_was_edited(tmp_path: Path) -> None:
    result = _migrate()
    _write(result, tmp_path / "out")
    victim = tmp_path / "out" / result.entries[1].filename
    victim.write_text(victim.read_text().replace("Retry twice", "Retry thrice"))
    assert any("differ" in p for p in _mig.verify(tmp_path / "out", result))


def test_verify_catches_a_moved_block_outside_its_target(tmp_path: Path) -> None:
    result = _migrate(overrides=(MOVE, DROP))
    _write(result, tmp_path / "out")
    moved = next(a for a in result.applied if a.override is MOVE)
    home = tmp_path / "out" / _by_title(result, "Cache sizing").filename
    other = tmp_path / "out" / _by_title(result, "Retry policy").filename
    home.write_text(home.read_text().replace(moved.text, ""))
    other.write_text(other.read_text() + moved.text)
    problems = _mig.verify(tmp_path / "out", result)
    assert any("not in its target entry" in p for p in problems)


# Lines 7 and 8 are markers in the B section; the override moves line 7's to A,
# which shortens B by one line and lengthens A by one.
_SHIFTED = (
    "# t\n\n"
    "- **A (lode-a1, 2026-01-01).** x\n\n"
    "## B (lode-b1)\n\n"
    "  **Update (lode-a1, 2026-01-02):** misfiled, it belongs to the lode-a1 entry.\n"
    "  **Update (lode-a1, 2026-01-03):** stays here.\n\n"
    "### Tail heading\n"
)
_SHIFT = _mig.Override(
    "lode-b1", "**Update (lode-a1, 2026-01-02)", "misfiled", target="lode-a1"
)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_an_override_leaves_suspect_lines_and_the_mapping_on_source_lines() -> None:
    result = _migrate(overrides=(_SHIFT,), text=_SHIFTED)
    (moved,) = result.applied
    assert moved.source_line == 7
    # The moved marker is the override table's; the one after it keeps line 8.
    assert [s.split(" (")[0] for s in result.suspects] == ["line 8"]
    section = _by_title(result, "B (lode-b1)")
    tail = next(r for r in result.mapping if r["old_anchor"] == "tail-heading")
    assert (tail["old_line"], tail["new_file"]) == (10, section.filename)


def test_verify_catches_a_missing_file(tmp_path: Path) -> None:
    result = _migrate()
    _write(result, tmp_path / "out")
    (tmp_path / "out" / result.entries[0].filename).unlink()
    assert any("files out" in p for p in _mig.verify(tmp_path / "out", result))


def test_status_and_dates_are_derived_from_the_head() -> None:
    result = _migrate(overrides=(MOVE, DROP))
    by = {e.title.split(" (")[0]: e for e in result.entries}
    cache = _by_title(result, "Cache sizing")
    assert (cache.status, cache.date, cache.date_source) == (
        "decided",
        "2026-01-05",
        "title",
    )
    assert _by_title(result, "Retry policy").date_source.startswith("git blame -M -C")
    assert _by_title(result, "Retry policy").date == "2026-04-01"
    assert cache.status_note.startswith("by Update (lode-aaa2")
    rotation = _by_title(result, "log rotation")
    assert rotation.status == "open"
    assert not rotation.status_unclear
    assert rotation.status_note == "no Update"
    assert rotation.date == "2026-04-01"
    assert _by_title(result, "Fenced example").status == "decided"
    assert by["First section"].status == "decided"


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_unclear_status_defaults_to_open_and_is_flagged() -> None:
    entry = _entry("- **Open and decided (2026-01-01).** body\n")
    assert (entry.status, bool(entry.status_unclear)) == ("open", True)
    entry = _entry(
        "- **Open: sizing (2026-01-01).** body\n"
        "  **Update (lode-x, 2026-01-02):** wording only.\n"
    )
    assert (entry.status, bool(entry.status_unclear)) == ("open", True)


def test_files_pass_the_per_entry_gate(tmp_path: Path) -> None:
    result = _migrate(overrides=(MOVE, DROP))
    _write(result, tmp_path / "out")
    assert _gate.check_edges(tmp_path / "out") == []
    loaded, problems = _gate.load_entries(tmp_path / "out")
    assert problems == []
    assert len(loaded) == len(result.entries)


def test_ids_are_unique_base36_and_a_seed_repeats_them() -> None:
    first = _migrate(seed=7)
    again = _migrate(seed=7)
    ids = [e.entry_id for e in first.entries]
    assert ids == [e.entry_id for e in again.entries]
    assert len(set(ids)) == len(ids)
    assert all(len(i) == 5 and i.isalnum() and i == i.lower() for i in ids)
    assert all(e.filename.startswith(e.entry_id + "-") for e in first.entries)


def test_suspects_list_column_zero_updates_and_misfiled_markers() -> None:
    result = _migrate()
    joined = "\n".join(result.suspects)
    assert "column-zero Update entry" in joined
    misfiled = [s for s in result.suspects if "lode-aaa3" in s]
    assert misfiled
    assert (
        "misfiled" in misfiled[0] or "belongs" in misfiled[0] or "heads" in misfiled[0]
    )


def test_mapping_covers_every_heading_anchor_with_github_numbering() -> None:
    result = _migrate()
    anchors = {r["old_anchor"]: r for r in result.mapping if r["old_anchor"]}
    assert "first-section-decided-lode-eee1" in anchors
    assert "first-section-decided-lode-eee1-1" in anchors
    assert "fixture-decisions-log" in anchors
    assert anchors["fixture-decisions-log"]["new_file"] == "README.md"
    first = next(e for e in result.entries if "First section" in e.title)
    assert anchors["first-section-decided-lode-eee1"]["new_file"] == first.filename
    assert "not-a-section-either" not in anchors
    bullets = [r for r in result.mapping if r["kind"] == "bullet"]
    assert len(bullets) == 6
    # A section's sub-point keeps its row, pointing at the section's file.
    sub_point = next(r for r in bullets if "lode-eee3" in r["old_title"])
    assert (sub_point["old_line"], sub_point["new_file"]) == (31, first.filename)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_an_explicit_anchor_the_mapping_has_no_row_for_is_an_error() -> None:
    text = '# t\n\n- **A (2026-01-01).** x\n  <a id="pin"></a>\n'
    with pytest.raises(ValueError, match="pin"):
        _mig.migrate(text, _blame(text), overrides=())


def test_unmapped_links_finds_a_dangling_anchor(tmp_path: Path) -> None:
    result = _migrate()
    # Joined at run time so the repo-wide link scan does not read these as links.
    page = "decisions.md"
    (tmp_path / "a.md").write_text(
        f"[ok]({page}#first-section-decided-lode-eee1) [bad]({page}#gone-heading)"
    )
    found, missing = _mig.unmapped_links(tmp_path, result.mapping)
    assert found == 2
    assert missing == ["a.md: #gone-heading"]


def test_cli_writes_entries_and_mapping_and_prints_the_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_mig, "OVERRIDES", (MOVE, DROP))
    monkeypatch.setattr(_mig, "git_blame_dates", lambda src, text: _blame(text))
    target = tmp_path / "out"
    mapping = tmp_path / "map.json"
    result = runner.invoke(
        _mig.app,
        [str(FIXTURE), str(target), "--mapping", str(mapping), "--seed", "3"],
    )
    assert result.exit_code == 0, result.output
    assert "VERIFY: ok" in result.output
    assert "OVERRIDE TABLE" in result.output
    assert "(3 lines from line 38)" in result.output
    assert "SECTION SUB-POINTS (1 bullets merged into 1 sections" in result.output
    assert "line 31 (section at line 25): 'A bullet inside the section" in result.output
    assert "NEW-ENTRY BULLETS (1):" in result.output
    assert "line 46: 'Update (lode-ggg1, 2026-03-10)" in result.output
    assert "SUSPECTS" in result.output
    assert "Every entry with open wording and no override (2):" in result.output
    assert "line 13: open (no Update)" in result.output
    # A date not in the title is listed with its blame source.
    assert "line 10: 2026-04-01 (git blame -M -C, commit aaaaaaaaaa)" in result.output
    assert len(list(target.glob("*.md"))) == 8
    assert json.loads(mapping.read_text())


def test_cli_refuses_a_target_that_already_holds_files(tmp_path: Path) -> None:
    target = tmp_path / "out"
    target.mkdir()
    (target / "README.md").write_text("keep")
    result = runner.invoke(_mig.app, [str(FIXTURE), str(target)])
    assert result.exit_code == 2
    assert (target / "README.md").read_text() == "keep"


# Heads of the lode-m4rzt examples (decisions.md lines 59, 144, 151, 159, 173, 183,
# 270) and of the question-titled bullet with a leaning that the ticket quotes.
@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    "text",
    [
        (
            "- **External refresh: on-access revalidation vs. scheduled background refresh.** "
            "Leaning\n  **on-access with a short TTL cache** (2026-01-01).\n"
        ),
        (
            "- **History compaction / squash policy.** Not needed for years; revisit if "
            "storage matters. (2026-01-01)\n"
        ),
        (
            "- **Cache rebuild cost is non-uniform** (2026-01-01). Embeddings rebuild "
            "cheaply.\n  Decide whether to snapshot them.\n"
        ),
        (
            "- **Span-annotation fuzzy re-anchor threshold** — tune when span annotations "
            "are actually built. (2026-01-01)\n"
        ),
        (
            "- **Faithfulness entailment threshold (ships untuned, must be revisited).** "
            "v1 verifies (2026-01-01).\n"
        ),
        (
            "- **Chunk size + overlap.** The fallback threshold and the overlap are tuning "
            "knobs; tuning waits. (2026-01-01)\n"
        ),
        (
            "- **Rerank model + threshold tuning.** Choosing/tuning the model waits until "
            "there is a corpus. (2026-01-01)\n"
        ),
        (
            "- **A repo-wide shared factory, or file-local helpers?** Leaning toward "
            "file-local. (2026-01-01)\n"
        ),
    ],
)
def test_deferred_leaning_revisit_entries_derive_open(text: str) -> None:
    entry = _entry(text)
    assert entry.status == "open"
    assert entry.title_status == "decided"


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    "text",
    [
        (
            "- **lode-3v1p (2026-07-20) closes the dirt-axis residual left open above: "
            "git clean runs.** body\n"
        ),
        (
            "- **2026-08-08 (`lode-oca9`) — re-cut the seam left open by `lode-r9z0`; both "
            "candidates adopted.** body\n"
        ),
    ],
)
def test_left_open_phrase_in_a_title_is_not_open_wording(text: str) -> None:
    entry = _entry(text)
    assert (entry.status, entry.title_status) == ("decided", "open")


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_title_that_starts_with_left_open_is_open() -> None:
    entry = _entry("- **Left open: the web-fetch seam (2026-01-01).** body\n")
    assert entry.status == "open"


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_decided_title_beats_deferral_wording_in_the_first_paragraph() -> None:
    entry = _entry("- **DECIDED (2026-01-01): X.** Revisit only if Y shows up.\n")
    assert entry.status == "decided"


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    ("head", "status", "unclear"),
    [
        # decisions.md line 366: the title says the item was NOT deferred.
        ("**Epic auto-close — rejected, not merely deferred.** Text", "decided", False),
        ("**Eval harness.** It is **no longer deferred**", "decided", False),
        # Lines 350 and 2601: deferred, and the decided word is the negated one.
        ("**Bounce-lineage cap — deferred, not built.** Text", "open", False),
        ("**Revision pinning — deferred, not rejected.** Text", "open", False),
        ("**Debug flag (accepted tradeoff, split deferred).** Text", "open", True),
        # Line 5908: the entry is the revisit, and it settled the question.
        ("**Colour, revisited: theming settled.** Text", "decided", False),
        ("**Colour.** Stays unless the position is ever revisited", "open", False),
        ("**Colour knob: no longer open.** Text", "decided", False),
    ],
)
def test_negated_and_backward_looking_wording(
    head: str, status: str, unclear: bool
) -> None:
    entry = _entry(f"- {head} (2026-01-01).\n")
    assert (entry.status, bool(entry.status_unclear)) == (status, unclear)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_phrase_wrapped_across_two_source_lines_is_read() -> None:
    entry = _entry(
        "- **Re-anchor threshold (2026-01-01).** A knob to tune\n  when built.\n"
    )
    assert entry.status == "open"


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    ("section", "status"),
    [
        ("## Rerank model (2026-01-01)\n\nLeaning toward X.\n\nMore.\n", "open"),
        ("## Rerank model (2026-01-01)\n\nX it is.\n\nLeaning was Y.\n", "decided"),
        ("## Rerank model (decided, 2026-01-01)\n\nThe leaning was X.\n", "decided"),
    ],
)
def test_a_section_is_read_past_its_heading_to_its_first_paragraph_only(
    section: str, status: str
) -> None:
    assert _entry(section).status == status


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    ("entry", "row"),
    [
        (
            "- **Chunk size (2026-01-01).** Tuning waits.\n",
            "line 3: decided -> open (first paragraph says 'Tuning'): 'Chunk",
        ),
        (
            "- **2026-01-01 closes the gap left open above.** body\n",
            "line 3: open -> decided (title's 'open' is not read as open wording): ",
        ),
    ],
)
def test_report_lists_a_title_disagreement_with_the_wording(
    entry: str, row: str
) -> None:
    text = "# t\n\n" + entry
    result = _mig.migrate(text, _blame(text), overrides=())
    report = _mig.render_report(result, [], None, [])
    assert "TITLE DISAGREEMENTS (1" in report
    assert row in report


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_title_date_wins_and_an_undated_entry_takes_its_blame_date() -> None:
    text = "# t\n\n- **Dated (2026-01-05).** body\n\n- **Undated.** body\n"
    blame = {3: ("2030-01-01", "b" * 40), 5: ("2026-07-28", "c" * 40)}
    dated, undated = _mig.migrate(text, blame, overrides=()).entries
    assert (dated.date, dated.date_source) == ("2026-01-05", "title")
    assert (undated.date, undated.date_source) == (
        "2026-07-28",
        "git blame -M -C, commit cccccccccc",
    )


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_an_undated_entry_without_its_blame_date_is_an_error_not_a_guess() -> None:
    blame = {1: ("2026-07-28", "c" * 40)}
    with pytest.raises(_mig.BlameUnavailable, match="line 3"):
        _mig.migrate("# t\n\n- **Undated.** body\n", blame, overrides=())


def _dated_git(repo: Path, *args: str, when: str = "2026-05-01T12:00:00+00:00") -> None:
    """``git`` in a scratch repo with a fixed date and identity, and no global config."""
    _git(
        repo,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@t",
        *args,
        extra_env={
            "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_DATE": when,
            "HOME": str(repo),
        },
    )


def test_git_blame_dates_reads_each_lines_commit_date_in_utc(tmp_path: Path) -> None:
    _dated_git(tmp_path, "init", "-q")
    f = tmp_path / "d.md"
    f.write_text("one\ntwo\n")
    _dated_git(tmp_path, "add", "d.md")
    _dated_git(tmp_path, "commit", "-q", "-m", "a", when="2026-05-01T23:30:00-05:00")
    f.write_text("one\ntwo\nthree\n")
    _dated_git(tmp_path, "commit", "-q", "-am", "b", when="2026-06-02T01:00:00+00:00")
    dates = _mig.git_blame_dates(f, f.read_text())
    assert [dates[n][0] for n in (1, 2, 3)] == [
        "2026-05-02",
        "2026-05-02",
        "2026-06-02",
    ]
    f.write_text("one\ntwo\nthree\nfour\n")
    with pytest.raises(_mig.BlameUnavailable, match="uncommitted"):
        _mig.git_blame_dates(f, f.read_text())


def test_git_blame_dates_refuses_a_line_break_git_does_not_count(
    tmp_path: Path,
) -> None:
    """A form feed is a line break to splitlines, which numbers the entries, and
    not to git: every later entry would take the date of the line above it."""
    _dated_git(tmp_path, "init", "-q")
    f = tmp_path / "d.md"
    f.write_text("one\x0ctwo\nthree\n")
    _dated_git(tmp_path, "add", "d.md")
    _dated_git(tmp_path, "commit", "-q", "-m", "a")
    with pytest.raises(_mig.BlameUnavailable, match="numbers 2 lines"):
        _mig.git_blame_dates(f, f.read_text())


def test_git_blame_dates_fails_loudly_outside_a_repository(tmp_path: Path) -> None:
    f = tmp_path / "d.md"
    f.write_text("one\n")
    with pytest.raises(_mig.BlameUnavailable):
        _mig.git_blame_dates(f, "one\n")


def test_cli_exits_2_when_blame_is_unavailable(tmp_path: Path) -> None:
    src = tmp_path / "d.md"
    src.write_text("# t\n\n- **Undated.** body\n")
    result = runner.invoke(_mig.app, [str(src), str(tmp_path / "out")])
    assert result.exit_code == 2
    assert not (tmp_path / "out").exists()


LINKED = """# t

- **A linked entry (2026-03-01).** See [the design](design.md#why), [up](../CLAUDE.md),
  [web](https://example.com/x.md), [here](#local), [titled](stack.md "T").
  A bare mention of design.md and `code` stay.
"""


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_relative_link_targets_gain_a_prefix_and_nothing_else_changes(
    tmp_path: Path,
) -> None:
    result = _migrate(text=LINKED)
    _write(result, tmp_path / "out")
    body = _body(tmp_path / "out" / result.entries[0].filename)
    assert "[the design](../design.md#why)" in body
    assert "[up](../../CLAUDE.md)" in body
    assert '[titled](../stack.md "T")' in body
    assert "(https://example.com/x.md)" in body
    assert "[here](#local)" in body
    assert "A bare mention of design.md and `code` stay." in body
    assert _mig.verify(tmp_path / "out", result) == []
    assert [t for _, t in result.rewrites] == [
        "design.md#why",
        "../CLAUDE.md",
        "stack.md",
    ]


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize(
    ("old", "new"),
    [
        pytest.param("](../stack.md", "](../storage.md", id="another-file"),
        pytest.param("](../stack.md", "](stack.md", id="unprefixed"),
        pytest.param("example.com", "example.org", id="url"),
        pytest.param("#why)", "#how)", id="fragment"),
        pytest.param('"T"', '"U"', id="title"),
        pytest.param("A bare mention", "A bare remark", id="prose"),
    ],
)
def test_verify_fails_on_a_changed_link_target(
    tmp_path: Path, old: str, new: str
) -> None:
    result = _migrate(text=LINKED)
    _write(result, tmp_path / "out")
    victim = tmp_path / "out" / result.entries[0].filename
    victim.write_text(victim.read_text().replace(old, new))
    assert any("differ" in p for p in _mig.verify(tmp_path / "out", result))


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_verify_fails_on_swapped_targets(tmp_path: Path) -> None:
    """Each target still names a file the source names, the same number of
    times, but not at the same link."""
    result = _migrate(text=LINKED)
    _write(result, tmp_path / "out")
    victim = tmp_path / "out" / result.entries[0].filename
    text = victim.read_text()
    text = text.replace("](../design.md#why)", "](SWAP)").replace(
        '](../stack.md "T")', '](../design.md#why "T")'
    )
    victim.write_text(text.replace("](SWAP)", "](../stack.md)"))
    assert any("differ" in p for p in _mig.verify(tmp_path / "out", result))


CODE = """# t

- **Code (2026-03-01).** Real [d](design.md), quoted `[q](storage.md#x)`.

  ```
  [f](stack.md)
  ```
"""


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_links_quoted_in_code_are_left_as_written(tmp_path: Path) -> None:
    """A link in an inline code span or a fence is text, and linkcheck never
    reads it (scripts/check_links.py skips both)."""
    result = _migrate(text=CODE)
    _write(result, tmp_path / "out")
    body = _body(tmp_path / "out" / result.entries[0].filename)
    assert "[d](../design.md)" in body
    assert "`[q](storage.md#x)`" in body
    assert "  [f](stack.md)\n" in body
    assert [t for _, t in result.rewrites] == ["design.md"]
    assert _mig.verify(tmp_path / "out", result) == []


LINKED_OVERRIDES = (
    "# t\n\n"
    "- **A (lode-a1, 2026-01-01).** x\n\n"
    "## B (lode-b1)\n\n"
    "  **Update (lode-a1, 2026-01-02):** misfiled, see [d](design.md).\n"
    "  **Update (lode-x1, 2026-01-03):** obsolete, see [s](stack.md).\n\n"
)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_verify_passes_moved_and_dropped_blocks_that_hold_links(
    tmp_path: Path,
) -> None:
    move = _mig.Override("lode-b1", "**Update (lode-a1", "misfiled", target="lode-a1")
    drop = _mig.Override("lode-b1", "**Update (lode-x1", "obsolete")
    result = _migrate(overrides=(move, drop), text=LINKED_OVERRIDES)
    _write(result, tmp_path / "out")
    assert "[d](../design.md)" in _body(tmp_path / "out" / result.entries[0].filename)
    assert _mig.verify(tmp_path / "out", result) == []


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_unresolved_rewrites_lists_a_target_that_never_resolved(tmp_path: Path) -> None:
    (tmp_path / "design.md").write_text("x")
    (tmp_path / "stack.md").write_text("x")
    result = _migrate(text=LINKED)
    assert _mig.unresolved_rewrites(result.rewrites, tmp_path) == [
        "entry at line 3: ../CLAUDE.md"
    ]


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_cli_reports_the_rewrite_count_and_unresolved_targets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_mig, "OVERRIDES", ())
    monkeypatch.setattr(_mig, "git_blame_dates", lambda src, text: _blame(text))
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "decisions.md").write_text(LINKED)
    (docs / "design.md").write_text("x")
    result = runner.invoke(
        _mig.app, [str(docs / "decisions.md"), str(tmp_path / "out"), "--seed", "1"]
    )
    assert result.exit_code == 0, result.output
    assert "LINK TARGETS: 3 rewritten" in result.output
    assert "2 did not resolve before the migration either" in result.output


SHAPES = """# t

- **Shapes (2026-03-01).** A [link whose text
  wraps](design.md), [angle](<sp ace.md>), [quoted](stack.md 'T').
"""


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_wrapped_angle_and_quoted_title_links_are_rewritten(tmp_path: Path) -> None:
    result = _migrate(text=SHAPES)
    _write(result, tmp_path / "out")
    body = _body(tmp_path / "out" / result.entries[0].filename)
    assert "  wraps](../design.md)" in body
    assert "[angle](<../sp ace.md>)" in body
    assert "[quoted](../stack.md 'T')" in body
    assert _mig.verify(tmp_path / "out", result) == []


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_verify_fails_on_a_link_the_rewrite_cannot_parse(tmp_path: Path) -> None:
    result = _migrate(text="# t\n\n- **Odd (2026-03-01).** [x]( ) and [y](a.md).\n")
    _write(result, tmp_path / "out")
    assert _mig.verify(tmp_path / "out", result) == [
        "1 '](' the link rewrite cannot parse"
    ]


_INSERT = (
    "# t\n\n"
    "- **A (lode-a1, 2026-01-01).** x\n"
    "  - **Update (lode-a1, 2026-01-02):** first.\n"
    "  - **Update (lode-a1, 2026-01-04):** last.\n"
    "  - **Update (lode-a1, 2026-01-05):** last twin.\n\n"
    "## B (lode-b1)\n\n"
    "  **Update (lode-a1, 2026-01-03):** misfiled.\n"
)


def _moved(before: str | None) -> str:
    ov = _mig.Override(
        "lode-b1",
        "**Update (lode-a1, 2026-01-03)",
        "misfiled",
        target="lode-a1",
        before=before,
    )
    return "".join(_by_title(_migrate((ov,), text=_INSERT), "A (lode-a1").lines)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_an_override_with_an_insert_point_goes_before_it_else_at_the_end() -> None:
    body = _moved("**Update (lode-a1, 2026-01-04)")
    assert (
        body.index("2026-01-02") < body.index("2026-01-03") < body.index("2026-01-04")
    )
    default = _moved(None)
    assert default.index("2026-01-05") < default.index("2026-01-03")


@pytest.mark.usefixtures("_no_new_entry_bullets")
@pytest.mark.parametrize("before", ["**Update (lode-a1, 2026-01-0", "**Update (zzz"])
def test_an_insert_point_missing_or_not_unique_is_an_error(before: str) -> None:
    with pytest.raises(ValueError):
        _moved(before)


def test_an_insert_point_on_a_drop_row_is_an_error() -> None:
    with pytest.raises(ValueError, match="no target"):
        _mig.Override("lode-b1", "**Update (lode-a1", "x", before="**Update (")


_DEFERRED = (
    "# t\n\n- **A thing (lode-aaa1).** Deferred to later.\n\n"
    "- **Other thing (lode-bbb1).** Deferred to later.\n"
)


def _status_migrate(monkeypatch: pytest.MonkeyPatch, rows, text: str = _DEFERRED):
    monkeypatch.setattr(_mig, "STATUS_OVERRIDES", rows)
    return _migrate(text=text)


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_status_override_sets_one_entry_and_the_report_lists_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = _mig.StatusOverride("lode-aaa1", "decided", "built, deferred is a bd name")
    result = _status_migrate(monkeypatch, (row,))
    first, second = result.entries
    assert (first.status, first.derived_status) == ("decided", "open")
    assert second.status == "open"
    assert "status: decided" in _mig.render(first)
    report = _mig.render_report(result, [], None, [])
    assert "STATUS OVERRIDES (1):" in report
    assert (
        "line 3: open -> decided (first paragraph says 'Deferred'): "
        "'A thing (lode-aaa1).': built, deferred"
    ) in report
    # Only the entry no row overrode is left in the open-wording list.
    assert "Every entry with open wording and no override (1):" in report
    assert "line 5: open (no Update): 'Other thing" in report


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_status_override_drops_unclear_and_can_open_a_decided_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = (
        "# t\n\n- **C thing (lode-ccc1).** Deferred to later.\n"
        "  **Update (lode-x1, 2026-01-01):** more notes.\n\n"
        "- **D thing (lode-ddd1).** Done.\n"
    )
    plain = _status_migrate(monkeypatch, (), text)
    assert "1 UNCLEAR" in _mig.render_report(plain, [], None, [])
    rows = (
        _mig.StatusOverride("lode-ccc1", "decided", "x"),
        _mig.StatusOverride("lode-ddd1", "open", "y"),
    )
    result = _status_migrate(monkeypatch, rows, text)
    c, d = result.entries
    assert (c.derived_status, c.status) == ("open", "decided")
    assert (d.derived_status, d.status) == ("decided", "open")
    report = _mig.render_report(result, [], None, [])
    assert "0 UNCLEAR, defaulted to open." in report
    assert "Every entry with open wording and no override (0):" in report
    assert "line 6: decided -> open (no open wording): 'D thing" in report


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_status_override_key_may_be_title_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = _mig.StatusOverride("Other thing", "decided", "x")
    assert _status_migrate(monkeypatch, (row,)).entries[1].status == "decided"


@pytest.mark.usefixtures("_no_new_entry_bullets")
def test_a_status_override_that_matches_nothing_or_twice_is_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in ("lode-nope", "thing"):
        with pytest.raises(ValueError, match="matches"):
            _status_migrate(monkeypatch, (_mig.StatusOverride(key, "decided", "x"),))
    same = (
        _mig.StatusOverride("lode-aaa1", "decided", "x"),
        _mig.StatusOverride("A thing", "decided", "y"),
    )
    with pytest.raises(ValueError, match="two status override rows"):
        _status_migrate(monkeypatch, same)
    with pytest.raises(ValueError, match="bad status"):
        _mig.StatusOverride("lode-aaa1", "closed", "x")


def test_the_real_status_table_sets_the_group_c_entries_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_mig, "STATUS_OVERRIDES", REAL_STATUS_OVERRIDES)
    monkeypatch.setattr(_mig, "NEW_ENTRY_BULLETS", REAL_NEW_ENTRY_BULLETS)
    result = _migrate(overrides=None, text=DECISIONS.read_text(encoding="utf-8"))
    changed = [e for e in result.entries if e.override_reason]
    assert len(changed) == len(REAL_STATUS_OVERRIDES) == 8
    for entry in changed:
        assert (entry.derived_status, entry.status) == ("open", "decided")
    # Group B keeps its "Revisit if" entries open, and group D stays decided.
    for fragment, status in (
        ("`bd dolt push` retry-on-reject", "open"),
        ("`/code` invocation topology", "open"),
        ("Enrichment LLM: does its default", "open"),
        ("read of a `$SWEEP_T", "open"),
        ('the "qualifies by construc', "decided"),
        ("(`lode-oca9`)", "decided"),
    ):
        assert _by_title(result, fragment).status == status
