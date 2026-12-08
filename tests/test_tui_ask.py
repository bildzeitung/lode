"""Tests for lode.tui.services.ask -- the TUI ask screen's pipeline wiring (lode-mkc.2).

Pins the ticket's acceptance criterion directly at the logic layer (no Textual
app needed, mirroring ``tests/test_tui_capture.py``'s split): the rendered
ask result shows cited claims with their as-of/version provenance, withheld
markers surface rather than vanish, and an ungrounded question renders the
honest abstention line. :func:`run_ask` is proven to wire the exact same
seams ``lode ask`` drives (``lode.retrieval._retrieve`` + ``lode.cited_answer.ask``,
mocked here the same way ``tests/test_cli.py``'s ``ask`` tests keep the gate
offline) rather than re-implementing retrieval, and to resolve each surviving
citation's as-of timestamp from the store.
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from lode.answer import Claim, Support
from lode.ask_render import (
    ABSTAIN_LINE,
    FootnoteBlock,
    numbered_targets,
    render_ask_blocks,
    render_ask_result,
)
from lode.citations_read import CitationIdentity
from lode.cited_answer import CitedAnswer
from lode.config import Settings
from lode.egress import WithheldCitation
from lode.retrieval import pinned_note_context
from lode.storage import init_db
from lode.tui.services.ask import (
    STAGE_GATE,
    STAGE_RETRIEVING,
    STAGE_SYNTHESIZING,
    AskResult,
    run_ask,
    save_ask_answer_as_note,
)
from lode.tui.services.capture import EmptyCaptureError
from lode.tui.services.reconcile import Conflict
from lode.versions import save


def _navigable_footnotes(result: AskResult) -> list[FootnoteBlock]:
    # The footnotes AskResults selects among (widgets/ask_results.py).
    rendered = render_ask_blocks(result, context_chars=80)
    return [b for b in rendered.footnotes if b.navigable]


def test_render_ask_result_abstains_with_the_honest_line() -> None:
    result = AskResult(answer=CitedAnswer(claims=(), withheld_citations=()))
    assert render_ask_result(result, context_chars=80) == ABSTAIN_LINE


def test_render_ask_result_footnotes_a_cited_claim_with_local_date(
    pin_local_tz: Callable[[str], None],
) -> None:
    pin_local_tz("UTC")
    answer = CitedAnswer(
        claims=(
            Claim(
                text="We chose OAuth for service auth.",
                support=[Support(version_id="v1", quoted_span="use OAuth")],
            ),
        ),
        withheld_citations=(),
    )
    result = AskResult(
        answer=answer,
        as_of={"v1": "2026-06-18T00:00:00.000Z"},
        identities={"v1": CitationIdentity(note_id="n1", title="Auth", is_head=True)},
        bodies={"v1": "we use OAuth here"},
    )

    rendered = render_ask_result(result, context_chars=80)

    assert rendered == (
        "We chose OAuth for service auth.[1]\n\n"
        "[1] Auth · 2026-06-18\n"
        "  we »use OAuth« here"
    )
    assert "v1" not in rendered


def test_footnote_date_is_the_local_date_across_a_utc_day_boundary(
    pin_local_tz: Callable[[str], None],
) -> None:
    answer = CitedAnswer(
        claims=(Claim(text="c", support=[Support(version_id="v1", quoted_span="x")]),),
        withheld_citations=(),
    )
    result = AskResult(
        answer=answer,
        as_of={"v1": "2026-06-18T02:30:00.000Z"},
        identities={"v1": CitationIdentity(note_id="n1", title="T", is_head=True)},
    )
    pin_local_tz("America/Los_Angeles")
    assert "[1] T · 2026-06-17" in render_ask_result(result, context_chars=80)
    pin_local_tz("Pacific/Auckland")
    assert "[1] T · 2026-06-18" in render_ask_result(result, context_chars=80)


def test_render_ask_result_snapshot_citation_with_unresolved_identity() -> None:
    answer = CitedAnswer(
        claims=(
            Claim(
                text="The ticket was open.",
                support=[Support(snapshot_id="s1", quoted_span="status: open")],
            ),
        ),
        withheld_citations=(),
    )
    result = AskResult(answer=answer)

    rendered = render_ask_result(result, context_chars=80)

    assert rendered.startswith("The ticket was open.[1]\n\n")
    assert "[1] snapshot s1 · date unknown" in rendered
    assert '  "status: open"' in rendered


def test_render_ask_result_surfaces_withheld_markers_alongside_abstention() -> None:
    answer = CitedAnswer(
        claims=(),
        withheld_citations=(WithheldCitation(target_id="v9"),),
    )
    result = AskResult(answer=answer)

    rendered = render_ask_result(result, context_chars=80)

    assert ABSTAIN_LINE in rendered
    assert "[withheld] v9" in rendered
    assert "withheld from cloud synthesis" in rendered.lower()


def test_render_ask_result_shares_a_marker_for_a_repeated_target(
    tmp_path: Path,
) -> None:
    """A target cited by N claims gets one number, one footnote, and every
    distinct quoted span listed under it."""
    body = "We chose OAuth for service auth. It scales well."
    answer = CitedAnswer(
        claims=(
            Claim(
                text="We chose OAuth.",
                support=[Support(version_id="v1", quoted_span="OAuth")],
            ),
            Claim(
                text="It scales well.",
                support=[
                    Support(version_id="v1", quoted_span="scales well"),
                    Support(version_id="v1", quoted_span="OAuth"),
                ],
            ),
        ),
        withheld_citations=(),
    )
    identities = {"v1": CitationIdentity(note_id="n1", title="Auth", is_head=True)}
    result = AskResult(answer=answer, identities=identities, bodies={"v1": body})

    rendered = render_ask_result(result, context_chars=80)

    assert rendered.startswith("We chose OAuth.[1] It scales well.[1]\n\n[1] Auth")
    assert rendered.count("[1] Auth") == 1
    assert rendered.count("»OAuth«") == 1
    assert rendered.count("»scales well«") == 1


def test_footnote_numbers_match_navigable_footnotes_with_interleaved_unresolvable() -> (
    None
):
    """Footnote n is navigable citation n: numbering is first-cited order, an
    unresolvable target keeps its number and is flagged non-navigable, and
    versions of one note are not regrouped."""
    answer = CitedAnswer(
        claims=(
            Claim(text="one", support=[Support(version_id="v1", quoted_span="a")]),
            Claim(text="two", support=[Support(version_id="vx", quoted_span="b")]),
            Claim(text="three", support=[Support(version_id="v2", quoted_span="c")]),
            Claim(text="four", support=[Support(snapshot_id="s1", quoted_span="d")]),
            Claim(text="five", support=[Support(version_id="v3", quoted_span="e")]),
        ),
        withheld_citations=(),
    )
    identities = {
        "v1": CitationIdentity(note_id="n1", title="Note One", is_head=False),
        "v2": CitationIdentity(note_id="n2", title="Note Two", is_head=True),
        "s1": CitationIdentity(external_id="e1", title="Ext", is_head=True),
        "v3": CitationIdentity(note_id="n1", title="Note One", is_head=True),
    }
    result = AskResult(answer=answer, identities=identities)

    targets = numbered_targets(result)
    assert [(t.n, t.target_id, t.navigable) for t in targets] == [
        (1, "v1", True),
        (2, "vx", False),
        (3, "v2", True),
        (4, "s1", True),
        (5, "v3", True),
    ]
    assert [(t.n, t.target_id) for t in _navigable_footnotes(result)] == [
        (1, "v1"),
        (3, "v2"),
        (4, "s1"),
        (5, "v3"),
    ]

    rendered = render_ask_result(result, context_chars=80)
    assert "five[5]" in rendered
    headers = [line for line in rendered.splitlines() if line.startswith("[")]
    assert [h.split("]")[0] for h in headers] == [f"[{n}" for n in range(1, 6)]
    assert "[2] version vx" in rendered


def test_rendered_blocks_join_to_plain_text() -> None:
    answer = CitedAnswer(
        claims=(
            Claim(text="one", support=[Support(version_id="v1", quoted_span="a")]),
            Claim(
                text="two",
                support=[
                    Support(version_id="v2", quoted_span="b"),
                    Support(version_id="v1", quoted_span="c"),
                ],
            ),
        ),
        withheld_citations=(WithheldCitation(target_id="w1"),),
    )
    identities = {
        "v1": CitationIdentity(note_id="n1", title="One", is_head=True),
        "v2": CitationIdentity(note_id="n2", title="Two", is_head=True),
    }
    result = AskResult(answer=answer, identities=identities)

    blocks = render_ask_blocks(result, context_chars=80)

    assert blocks.text == render_ask_result(result, context_chars=80)
    assert blocks.prose_text == "one[1] two[2][1]"
    assert [s.target_number for s in blocks.prose if s.target_number] == [1, 2, 1]
    assert [f.n for f in blocks.footnotes] == [1, 2]
    assert blocks.trailer.startswith("Withheld from cloud synthesis")


def test_ask_result_lives_outside_the_tui_package() -> None:
    import lode.ask_render

    assert AskResult is lode.ask_render.AskResult
    assert not lode.ask_render.__file__.endswith("tui/services/ask.py")


def test_render_ask_result_highlights_the_quoted_span_in_context(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    try:
        saved = save(conn, "n1", "before text OAuth after text")
    finally:
        conn.close()

    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim",
                support=[Support(version_id=saved.version_id, quoted_span="OAuth")],
            ),
        ),
        withheld_citations=(),
    )
    identities = {
        saved.version_id: CitationIdentity(note_id="n1", title="title", is_head=True)
    }
    bodies = {saved.version_id: "before text OAuth after text"}
    result = AskResult(answer=answer, identities=identities, bodies=bodies)

    rendered = render_ask_result(result, context_chars=80)

    assert "»OAuth«" in rendered
    assert "before text" in rendered
    assert "after text" in rendered


def test_render_ask_result_context_chars_is_configurable(tmp_path: Path) -> None:
    body = "x" * 200 + "OAuth" + "y" * 200
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim", support=[Support(version_id="v1", quoted_span="OAuth")]
            ),
        ),
        withheld_citations=(),
    )
    identities = {"v1": CitationIdentity(note_id="n1", title="title", is_head=True)}
    result = AskResult(answer=answer, identities=identities, bodies={"v1": body})

    rendered_narrow = render_ask_result(result, context_chars=5)
    rendered_wide = render_ask_result(result, context_chars=50)

    assert "x" * 5 in rendered_narrow
    assert "x" * 6 not in rendered_narrow
    assert "x" * 50 in rendered_wide


def test_render_ask_result_renders_context_for_a_whitespace_reflowed_span() -> None:
    """The faithfulness gate accepts a span matching only after whitespace
    normalization (``span_occurs``), so the renderer must too -- an exact-only
    search would be stricter than the gate and silently drop context for a
    quote reflowed off a multi-line body, which is the common case."""
    body = "lead in\nthe token\nrotates hourly\ntrailing"
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim",
                support=[
                    Support(version_id="v1", quoted_span="the token rotates hourly")
                ],
            ),
        ),
        withheld_citations=(),
    )
    identities = {"v1": CitationIdentity(note_id="n1", title="title", is_head=True)}
    result = AskResult(answer=answer, identities=identities, bodies={"v1": body})

    rendered = render_ask_result(result, context_chars=80)

    # Highlighted, with real context on both sides -- not the bare-span fallback.
    assert "»the token rotates hourly«" in rendered
    assert "lead in" in rendered
    assert "trailing" in rendered
    assert '"the token rotates hourly"' not in rendered


def test_render_ask_result_uses_body_offset_to_pick_the_right_occurrence() -> None:
    """A ``quoted_span`` occurring twice in its body is otherwise ambiguous
    (``locate_span`` alone always finds the leftmost) -- ``Support.body_offset``
    (lode-hruz), when stamped, disambiguates which occurrence the context comes
    from."""
    body = "alpha OAuth beta " + ("x" * 100) + " gamma OAuth delta"
    second_offset = body.index("OAuth", body.index("OAuth") + 1)
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim",
                support=[
                    Support(
                        version_id="v1",
                        quoted_span="OAuth",
                        body_offset=second_offset,
                    )
                ],
            ),
        ),
        withheld_citations=(),
    )
    identities = {"v1": CitationIdentity(note_id="n1", title="title", is_head=True)}
    result = AskResult(answer=answer, identities=identities, bodies={"v1": body})

    rendered = render_ask_result(result, context_chars=10)

    assert "gamma" in rendered
    assert "delta" in rendered
    assert "alpha" not in rendered
    assert "beta" not in rendered


def test_one_phrase_cited_at_two_offsets_renders_both_context_lines() -> None:
    body = "alpha OAuth beta " + ("x" * 100) + " gamma OAuth delta"
    first_offset = body.index("OAuth")
    second_offset = body.index("OAuth", first_offset + 1)
    answer = CitedAnswer(
        claims=(
            Claim(
                text="one",
                support=[
                    Support(version_id="v1", quoted_span="OAuth", body_offset=offset)
                    for offset in (first_offset, second_offset, first_offset)
                ],
            ),
        ),
        withheld_citations=(),
    )
    identities = {"v1": CitationIdentity(note_id="n1", title="title", is_head=True)}
    result = AskResult(answer=answer, identities=identities, bodies={"v1": body})

    rendered = render_ask_result(result, context_chars=10)

    assert rendered.count("»OAuth«") == 2
    assert "alpha »OAuth« beta" in rendered
    assert "gamma »OAuth« delta" in rendered


def test_render_ask_result_without_a_body_renders_the_bare_span() -> None:
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim", support=[Support(version_id="missing", quoted_span="x")]
            ),
        ),
        withheld_citations=(),
    )
    result = AskResult(answer=answer)

    rendered = render_ask_result(result, context_chars=80)

    assert '"x"' in rendered
    assert "»" not in rendered


def test_run_ask_wires_retrieve_and_gate_then_resolves_as_of(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    saved = save(conn, "n1", "We decided to use OAuth for service auth.")
    conn.close()

    canned_answer = CitedAnswer(
        claims=(
            Claim(
                text="use OAuth",
                support=[Support(version_id=saved.version_id, quoted_span="use OAuth")],
            ),
        ),
        withheld_citations=(),
    )
    retrieve_calls: list[str] = []

    def _stub_retrieve(conn, question, *, lance_dir, settings=None):
        retrieve_calls.append(question)
        return []

    def _stub_ask(conn, question, context, *, think_harder=False, settings=None):
        assert context == []
        return canned_answer

    monkeypatch.setattr("lode.retrieval._retrieve", _stub_retrieve)
    monkeypatch.setattr("lode.cited_answer.ask", _stub_ask)

    result = run_ask(db_path, "what did we decide about auth?", settings=Settings())

    assert retrieve_calls == ["what did we decide about auth?"]
    assert result.answer is canned_answer
    assert result.as_of[saved.version_id] is not None
    assert result.identities[saved.version_id] == CitationIdentity(
        note_id="n1",
        title="We decided to use OAuth for service auth.",
        is_head=True,
    )


def test_run_ask_reports_stages_in_order_via_on_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """lode-35nu.5: the in-flight spinner needs a progress callback threaded
    through ``run_ask`` -- proves the callback fires once per stage, in
    pipeline order, without coupling this module to Textual (``on_stage`` is
    a plain callable).
    """
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    saved = save(conn, "n1", "We decided to use OAuth for service auth.")
    conn.close()

    canned_answer = CitedAnswer(
        claims=(
            Claim(
                text="use OAuth",
                support=[Support(version_id=saved.version_id, quoted_span="use OAuth")],
            ),
        ),
        withheld_citations=(),
    )

    monkeypatch.setattr(
        "lode.retrieval._retrieve",
        lambda conn, question, *, lance_dir, settings=None: [],
    )
    monkeypatch.setattr(
        "lode.cited_answer.ask",
        lambda conn, question, context, *, think_harder=False, settings=None: (
            canned_answer
        ),
    )

    stages: list[str] = []
    result = run_ask(
        db_path,
        "what did we decide about auth?",
        settings=Settings(),
        on_stage=stages.append,
    )

    assert stages == [STAGE_RETRIEVING, STAGE_SYNTHESIZING, STAGE_GATE]
    assert result.answer is canned_answer


def test_run_ask_with_no_on_stage_is_unaffected() -> None:
    """The default (``on_stage=None``) is every existing caller/test -- must
    stay a plain, callback-free call.
    """
    import inspect

    assert inspect.signature(run_ask).parameters["on_stage"].default is None


def test_run_ask_pinned_note_id_default_is_none_and_unaffected() -> None:
    """lode-35nu.11.3: the default is every existing caller/test's exact prior
    behaviour -- corpus-wide Ask never passes this.
    """
    import inspect

    assert inspect.signature(run_ask).parameters["pinned_note_id"].default is None


def test_run_ask_with_pinned_note_id_prepends_pinned_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """lode-35nu.11.3: the pinned note's own passages lead the context handed
    to synthesis, ahead of whatever normal corpus retrieval also found --
    "pinned as primary context rather than competing for retrieval rank."
    Normal retrieval still runs underneath (a per-note ask can still cite
    other notes/externals) -- its hit for a *different* note survives.
    """
    from lode.lexical import LexicalCacheBackend
    from lode.repository import CompositeCache, Repository
    from lode.retrieval import ContextItem, TrustTier

    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    repo = Repository(conn, CompositeCache([LexicalCacheBackend(conn)]))
    pinned_version = repo.save("note-pinned", "the pinned note's own body").version_id
    conn.close()

    canned_answer = CitedAnswer(claims=(), withheld_citations=())
    captured: dict[str, object] = {}

    def _stub_retrieve(conn, question, *, lance_dir, settings=None):
        return [
            ContextItem(
                tier=TrustTier.OWNED_NOTE,
                passage_id="other-note-passage",
                target_version="other-note-version",
                char_range="0:5",
                passage_text="other note's text",
                parent_block="other note's text",
                score=1.0,
            )
        ]

    def _stub_ask(conn, question, context, *, think_harder=False, settings=None):
        captured["context"] = context
        return canned_answer

    monkeypatch.setattr("lode.retrieval._retrieve", _stub_retrieve)
    monkeypatch.setattr("lode.cited_answer.ask", _stub_ask)

    run_ask(
        db_path,
        "what does this note say?",
        settings=Settings(),
        pinned_note_id="note-pinned",
    )

    context = captured["context"]
    assert context  # not empty
    # The pinned note's own passage(s) lead, followed by the normal
    # retrieval hit for the other note -- neither dropped, pinned first.
    assert context[0].target_version == pinned_version
    assert context[0].tier is TrustTier.OWNED_NOTE
    assert context[-1].target_version == "other-note-version"


def test_run_ask_with_pinned_note_id_dedupes_against_retrieval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If normal retrieval independently found the same passage the pin would
    add, the pinned copy wins and it is not duplicated in the context.
    """
    from lode.lexical import LexicalCacheBackend
    from lode.repository import CompositeCache, Repository

    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    repo = Repository(conn, CompositeCache([LexicalCacheBackend(conn)]))
    repo.save("note-pinned", "the pinned note's own body")
    pinned = pinned_note_context(conn, "note-pinned")
    assert pinned  # sanity: real chunking produced at least one passage
    conn.close()

    captured: dict[str, object] = {}

    def _stub_retrieve(conn, question, *, lance_dir, settings=None):
        # Normal retrieval also happens to surface the same passage.
        return [pinned[0]]

    def _stub_ask(conn, question, context, *, think_harder=False, settings=None):
        captured["context"] = context
        return CitedAnswer(claims=(), withheld_citations=())

    monkeypatch.setattr("lode.retrieval._retrieve", _stub_retrieve)
    monkeypatch.setattr("lode.cited_answer.ask", _stub_ask)

    run_ask(
        db_path,
        "what does this note say?",
        settings=Settings(),
        pinned_note_id="note-pinned",
    )

    context = captured["context"]
    passage_ids = [item.passage_id for item in context]
    assert passage_ids.count(pinned[0].passage_id) == 1


# ---------------------------------------------------------------------------
# navigable footnotes (lode-35nu.4) -- the ask screen's navigation order.
# ---------------------------------------------------------------------------


def test_navigable_footnotes_lists_distinct_targets_in_first_cited_order() -> None:
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim one",
                support=[
                    Support(version_id="v2", quoted_span="a"),
                    Support(version_id="v1", quoted_span="b"),
                ],
            ),
            Claim(
                text="claim two",
                # v1 cited again -- must not appear twice.
                support=[Support(version_id="v1", quoted_span="c")],
            ),
        ),
        withheld_citations=(),
    )
    identities = {
        "v1": CitationIdentity(note_id="n1", title="Note One", is_head=True),
        "v2": CitationIdentity(note_id="n2", title="Note Two", is_head=True),
    }
    result = AskResult(answer=answer, identities=identities)

    assert [t.target_id for t in _navigable_footnotes(result)] == ["v2", "v1"]


def test_navigable_footnotes_excludes_a_target_with_no_resolved_identity() -> None:
    answer = CitedAnswer(
        claims=(
            Claim(
                text="claim",
                support=[Support(version_id="v1", quoted_span="a")],
            ),
        ),
        withheld_citations=(),
    )
    # No identities at all -- store had nothing to resolve (AskResult's own
    # documented "practically unreachable but handled" case).
    result = AskResult(answer=answer, identities={})

    assert _navigable_footnotes(result) == []


def test_navigable_footnotes_empty_for_an_abstained_answer() -> None:
    result = AskResult(answer=CitedAnswer(claims=(), withheld_citations=()))

    assert _navigable_footnotes(result) == []


def test_navigable_footnotes_follow_first_cited_order_not_note_grouping() -> None:
    """Two versions of one note are separate footnotes numbered where first
    cited -- no regrouping by note."""
    answer = CitedAnswer(
        claims=(
            Claim(text="one", support=[Support(version_id="v1", quoted_span="a")]),
            Claim(text="two", support=[Support(version_id="v2", quoted_span="b")]),
            Claim(text="three", support=[Support(version_id="v3", quoted_span="c")]),
        ),
        withheld_citations=(),
    )
    identities = {
        "v1": CitationIdentity(note_id="n1", title="Note One", is_head=False),
        "v2": CitationIdentity(note_id="n2", title="Note Two", is_head=True),
        "v3": CitationIdentity(note_id="n1", title="Note One", is_head=True),
    }
    result = AskResult(answer=answer, identities=identities)

    assert [t.target_id for t in _navigable_footnotes(result)] == ["v1", "v2", "v3"]


def test_navigable_footnotes_excludes_an_identity_with_neither_note_nor_external() -> None:
    """The "exactly one of note_id/external_id" invariant violated.

    Such a citation keeps a footnote number but has nothing to open;
    ``numbered_targets`` must mark it ``navigable=False``, or ``Ctrl+J`` would
    push a ``SnapshotViewerScreen`` at a target that is not an external
    snapshot at all.
    """
    answer = CitedAnswer(
        claims=(
            Claim(text="claim", support=[Support(version_id="v1", quoted_span="a")]),
        ),
        withheld_citations=(),
    )
    result = AskResult(
        answer=answer,
        identities={"v1": CitationIdentity(title="Neither", is_head=True)},
    )

    assert _navigable_footnotes(result) == []


# ---------------------------------------------------------------------------
# save_ask_answer_as_note (lode-35nu.11.4) -- accepting an ask answer creates
# a FRESH note through the standard capture path, linked back to the source
# note by a note->note edge; the source note itself is never touched.
# ---------------------------------------------------------------------------


def test_save_ask_answer_as_note_creates_a_new_note_via_the_capture_path(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    try:
        save(conn, "source-note", "the source note's original body")
    finally:
        conn.close()

    result = save_ask_answer_as_note(
        db_path,
        source_note_id="source-note",
        body="We chose OAuth for service auth.",
        settings=Settings(),
    )

    assert not isinstance(result, Conflict)
    assert result.op == "create"
    assert result.note_id != "source-note"

    conn = init_db(db_path)
    try:
        (body,) = conn.execute(
            "SELECT body FROM versions WHERE version_id = ?", (result.version_id,)
        ).fetchone()
        assert body == "We chose OAuth for service auth."
    finally:
        conn.close()


def test_save_ask_answer_as_note_never_mutates_the_source_note(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    try:
        source_result = save(conn, "source-note", "the source note's original body")
    finally:
        conn.close()

    save_ask_answer_as_note(
        db_path,
        source_note_id="source-note",
        body="a fresh proposed answer",
        settings=Settings(),
    )

    conn = init_db(db_path)
    try:
        version_id, body = conn.execute(
            "SELECT version_id, body FROM notes JOIN versions "
            "ON notes.head_version_id = versions.version_id "
            "WHERE notes.note_id = ?",
            ("source-note",),
        ).fetchone()
    finally:
        conn.close()

    # Source note's head is unmoved and byte-for-byte unchanged.
    assert version_id == source_result.version_id
    assert body == "the source note's original body"


def test_save_ask_answer_as_note_links_a_note_to_note_edge_back_to_the_source(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    try:
        save(conn, "source-note", "the source note's original body")
    finally:
        conn.close()

    result = save_ask_answer_as_note(
        db_path,
        source_note_id="source-note",
        body="a fresh proposed answer",
        settings=Settings(),
    )
    assert not isinstance(result, Conflict)

    conn = init_db(db_path)
    try:
        edges = conn.execute(
            "SELECT from_id, to_id, source, status FROM edges "
            "WHERE from_id = ? AND to_id = ?",
            (result.note_id, "source-note"),
        ).fetchall()
    finally:
        conn.close()

    assert len(edges) == 1
    (from_id, to_id, source, status) = edges[0]
    assert from_id == result.note_id
    assert to_id == "source-note"
    assert source == "user"
    assert status == "fresh"


def test_save_ask_answer_as_note_refuses_an_empty_body(tmp_path: Path) -> None:
    db_path = tmp_path / "lode.db"
    conn = init_db(db_path)
    try:
        save(conn, "source-note", "body")
    finally:
        conn.close()

    with pytest.raises(EmptyCaptureError):
        save_ask_answer_as_note(
            db_path, source_note_id="source-note", body="   ", settings=Settings()
        )
