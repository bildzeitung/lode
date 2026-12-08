"""Ask-path wiring + rendering for the TUI's ask screen (lode-mkc.2).

Delegates the answer itself to :func:`lode.ask_pipeline.run_cited_ask`, the
one pipeline ``lode ask`` calls too (retrieve, synthesize + faithfulness gate
**before display**, resolve each citation's as-of provenance and identity), rather
than re-implementing retrieval, the gate or citation resolution. That module
describes the seams it drives. This module adds only the DB open, the TUI's
stage reporting and pinned-note options, and the ask screen's save-as-note.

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

from pathlib import Path

from lode.ask_pipeline import (
    STAGE_GATE,
    STAGE_RETRIEVING,
    STAGE_SYNTHESIZING,
    OnStage,
    run_cited_ask,
)
from lode.ask_render import (
    ABSTAIN_LINE,
    AskResult,
    NumberedTarget,
    citation_targets,
    render_ask_result,
)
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


def run_ask(
    db_path: Path,
    question: str,
    *,
    think_harder: bool = False,
    settings: Settings | None = None,
    on_stage: OnStage | None = None,
    pinned_note_id: str | None = None,
) -> AskResult:
    """Open the DB at ``db_path`` and answer ``question`` via the shared pipeline.

    The pipeline -- its stages, the ``on_stage`` and ``pinned_note_id`` contracts and
    the provider errors it raises -- is :func:`lode.ask_pipeline.run_cited_ask`, the
    same one ``lode ask`` calls; it imports the retrieval/Q&A stack lazily, so
    registering the ask screen at TUI start does not carry it. This wrapper adds the
    DB open/close and a default :class:`Settings`. ``on_stage`` is called on this
    function's own thread; the ask screen supplies one that marshals onto the UI
    thread.
    """
    settings = settings or Settings()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = init_db(db_path)
    try:
        return run_cited_ask(
            conn,
            question,
            lance_dir=lance_dir(db_path),
            settings=settings,
            think_harder=think_harder,
            on_stage=on_stage,
            pinned_note_id=pinned_note_id,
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
