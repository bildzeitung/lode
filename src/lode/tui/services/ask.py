"""Ask-path wiring + rendering for the TUI's ask screen (lode-mkc.2).

Wires the exact same seams ``lode ask`` drives -- the read pipeline
(:func:`lode.retrieval._retrieve`) to build a trust-ranked context, then the
cited Q&A loop (:func:`lode.cited_answer.ask`, which synthesizes structured
claims and runs the faithfulness gate **before display**) -- rather than
re-implementing retrieval or the gate. It reuses ``retrieval._retrieve``
verbatim (the same seam ``tests/test_cli.py`` reaches into directly) instead
of duplicating the read pipeline's composition a third time
(``lode.eval.harness`` already keeps its own deliberately-narrower copy for
deterministic scoring).

Each surviving citation's **as-of** provenance and note/external identity are
resolved by :func:`lode.citations_read.resolve_citations`, which owns that SQL
and the ``versions.created`` / ``snapshots.fetched_at`` rule behind it --
shared verbatim with the terminal's ``lode ask``, which used to keep a
hand-copied as-of mirror of its own (lode-kuc7). This module only wires that
call and renders its output.

:func:`run_ask` is the screen's only entry point -- pure I/O (DB + the Q&A
send), no widget/App state, so it is unit-testable without spinning up a
Textual app, exactly like :mod:`lode.tui.services.capture`. :func:`render_ask_result`
turns its output into the display text: cited claims each followed by its
citation markers and footnotes, withheld markers, and the abstention line. The
screen renders the same text as styleable blocks via
:func:`lode.ask_render.render_ask_blocks`. The renderer and :class:`AskResult` live in :mod:`lode.ask_render`
(shared with ``lode ask``) and are re-exported here.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from lode.ask_render import (
    ABSTAIN_LINE,
    AskResult,
    NumberedTarget,
    citation_targets,
    render_ask_result,
)
from lode.citations_read import resolve_citations
from lode.config import Settings, lance_dir
from lode.storage import init_db
from lode.tui.services.capture import save_capture
from lode.tui.services.reconcile import Conflict
from lode.versions import SaveResult

__all__ = [
    "ABSTAIN_LINE",
    "STAGE_GATE",
    "STAGE_RETRIEVING",
    "STAGE_SYNTHESIZING",
    "AskResult",
    "NumberedTarget",
    "citation_targets",
    "render_ask_result",
    "run_ask",
    "save_ask_answer_as_note",
]

#: Pipeline stage names, in the order :func:`run_ask` reaches them -- passed
#: verbatim to an ``on_stage`` callback (lode-35nu.5). ``gate`` covers both
#: the faithfulness gate and its immediate predecessor, synthesis
#: (:func:`lode.cited_answer.ask` runs synthesize-then-gate as one call, so
#: there is no seam between them to report a stage change at) -- it fires
#: once that call returns, i.e. "gate complete".
STAGE_RETRIEVING = "retrieving"
STAGE_SYNTHESIZING = "synthesizing"
STAGE_GATE = "gate complete"

#: A callback taking the current stage name -- ``None`` (the default) means
#: no caller wants progress reporting. Kept Textual-free, per the module
#: docstring's own constraint: the caller (the TUI screen) supplies whatever
#: it needs to marshal this onto its own thread; this module never imports
#: Textual.
OnStage = Callable[[str], None]


def _no_stage(stage: str) -> None:
    """Stand in for an omitted ``on_stage`` so :func:`run_ask` reports
    unconditionally, instead of repeating a ``None`` check per stage."""


def run_ask(
    db_path: Path,
    question: str,
    *,
    think_harder: bool = False,
    settings: Settings | None = None,
    on_stage: OnStage | None = None,
    pinned_note_id: str | None = None,
) -> AskResult:
    """Run the cited Q&A loop for ``question`` and resolve citation provenance.

    Drives ``lode ask``'s own pipeline start to finish: retrieve
    (:func:`lode.retrieval._retrieve`) -> synthesize + gate
    (:func:`lode.cited_answer.ask`) -> resolve as-of provenance for each
    surviving citation. Raises :class:`lode.auth.AuthError` on unresolved
    Anthropic credentials and :class:`lode.llm_provider.LLMProviderError` on
    a provider failure the seam reports, same as the CLI; a raw SDK timeout or
    connection error passes through unwrapped.

    ``on_stage``, when given, is called synchronously (on this function's own
    calling thread -- this module does no threading of its own) once per
    stage transition, in order: :data:`STAGE_RETRIEVING` before retrieval
    starts, :data:`STAGE_SYNTHESIZING` before the synthesize+gate call, and
    :data:`STAGE_GATE` once that call returns. Optional so this stays a plain
    function call for every existing caller/test; a caller wanting
    in-flight UI feedback (the TUI's ask screen) supplies one that marshals
    onto whatever thread it needs.

    ``pinned_note_id`` (lode-35nu.11.3, "Ask about THIS note") pins one note's
    live-head passages into the context ahead of the normal retrieval result,
    via :func:`lode.retrieval.pinned_note_context` -- "the note is pinned as
    primary context rather than competing for retrieval rank" (the ticket's
    own words). Normal corpus-wide retrieval still runs unchanged underneath
    it (so a per-note ask can still cite *other* related notes/externals);
    the pinned passages are just guaranteed present and ordered first,
    deduplicated against anything retrieval also found by ``passage_id``.
    ``None`` (the default) is the exact previous behaviour -- corpus-wide Ask
    is unaffected.

    Imports the retrieval/Q&A stack here, not at module scope:
    ``cited_answer`` (and the ``lode.retrieval`` it imports in turn) is needed
    only to answer, and merely importing this module to register the ask
    screen in ``LodeApp.SCREENS`` -- as every TUI start does -- should not
    carry it.
    """
    from lode import cited_answer
    from lode.retrieval import _retrieve, pinned_note_context

    settings = settings or Settings()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = init_db(db_path)
    try:
        report = on_stage or _no_stage
        report(STAGE_RETRIEVING)
        context = _retrieve(
            conn, question, lance_dir=lance_dir(db_path), settings=settings
        )
        if pinned_note_id is not None:
            pinned = pinned_note_context(conn, pinned_note_id)
            pinned_ids = {item.passage_id for item in pinned}
            context = pinned + [
                item for item in context if item.passage_id not in pinned_ids
            ]
        report(STAGE_SYNTHESIZING)
        answer = cited_answer.ask(
            conn, question, context, think_harder=think_harder, settings=settings
        )
        report(STAGE_GATE)
        supports = [support for claim in answer.claims for support in claim.support]
        as_of, identities, bodies = resolve_citations(conn, supports)
        return AskResult(
            answer=answer, as_of=as_of, identities=identities, bodies=bodies
        )
    finally:
        conn.close()


def save_ask_answer_as_note(
    db_path: Path,
    *,
    source_note_id: str,
    body: str,
    settings: Settings | None = None,
) -> SaveResult | Conflict:
    """Save a user-confirmed ask answer as a brand-new note (lode-35nu.11.4).

    The source note the question was pinned to is never touched. The note
    itself is written by :func:`~lode.tui.services.capture.save_capture` --
    CALLED, not re-implemented, so the capture write path (fresh ``uuid4``
    note id, :meth:`~lode.repository.Repository.save` behind the capture-path
    cache composite, "no AI call anywhere in this path", the empty-body
    refusal and the CAS-reject routing) has exactly one body and cannot drift
    between the two screens that reach it. This function adds only what
    capture has no notion of: exactly ONE ``source='user'`` note->note edge
    from the new note back to ``source_note_id``. That is the only edge it
    ever inserts -- the new note's own citations/URLs, if any, become
    ordinary note->external edges strictly through
    :meth:`~lode.repository.Repository.save`'s own
    :func:`lode.drawdown.detect_and_enqueue_drawdown` call, exactly as for
    any other captured note; this function introduces no second edge-minting
    path and no citation handling of its own (the ticket's own acceptance
    wording).

    **The edge is a second transaction, after the note's own save has
    committed** -- ``Repository.save`` owns its ``with conn:`` boundary and
    this reaches past it rather than widening it. The residue if the process
    dies between the two commits is therefore an ordinary note with no link
    back to its source: visible in Browse, editable, deletable, and never a
    dangling edge pointing at a note that does not exist (which is why the
    save goes first). Accepted rather than fixed here -- making it atomic
    means changing ``Repository.save``'s signature, well outside this
    feature.

    Raises :class:`~lode.tui.services.capture.EmptyCaptureError` (from
    ``save_capture``) on an empty/whitespace-only body -- unreachable from
    the confirm flow in practice, since there is always rendered answer text
    to confirm. A CAS reject (practically unreachable -- a ``uuid4`` has
    nothing to collide with) returns the
    :class:`~lode.tui.services.reconcile.Conflict` ``save_capture`` produces,
    and no edge is written either: there is no new note to link.
    """
    result = save_capture(db_path, body, settings=settings)
    if isinstance(result, Conflict):
        return result

    conn = init_db(db_path)
    try:
        with conn:
            conn.execute(
                "INSERT INTO edges "
                "(from_id, to_id, source, reason, confidence, source_version, "
                "quoted_text, status) "
                "VALUES (?, ?, 'user', ?, 1.0, ?, NULL, 'fresh')",
                (result.note_id, source_note_id, "ask answer", result.version_id),
            )
        return result
    finally:
        conn.close()
