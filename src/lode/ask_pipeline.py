"""The one non-TUI ask pipeline shared by ``lode ask`` and the TUI's ``run_ask``.

Retrieve -> (optionally pin one note's passages) -> synthesize + gate -> resolve
each surviving citation's provenance, identity and body into an
:class:`lode.ask_render.AskResult`. Kept free of ``lode.tui`` imports so the CLI
can call it; the TUI service wraps it with its own DB open and thread wiring.

The retrieval/Q&A stack is imported inside :func:`run_cited_ask`, not at module
scope: only answering needs it, and neither ``lode add`` nor a TUI start should
carry it.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

from lode.ask_render import AskResult
from lode.citations_read import resolve_citations
from lode.config import Settings

#: Pipeline stage names, in the order :func:`run_cited_ask` reaches them --
#: passed verbatim to an ``on_stage`` callback (lode-35nu.5). ``gate`` covers both
#: the faithfulness gate and its immediate predecessor, synthesis
#: (:func:`lode.cited_answer.ask` runs synthesize-then-gate as one call, so
#: there is no seam between them to report a stage change at) -- it fires
#: once that call returns, i.e. "gate complete".
STAGE_RETRIEVING = "retrieving"
STAGE_SYNTHESIZING = "synthesizing"
STAGE_GATE = "gate complete"

#: A callback taking the current stage name; ``None`` means no progress reporting.
OnStage = Callable[[str], None]


def _no_stage(stage: str) -> None:
    """Stand in for an omitted ``on_stage`` so the pipeline reports
    unconditionally, instead of repeating a ``None`` check per stage."""


def run_cited_ask(
    conn: sqlite3.Connection,
    question: str,
    *,
    lance_dir: Path,
    settings: Settings,
    think_harder: bool = False,
    on_stage: OnStage | None = None,
    pinned_note_id: str | None = None,
) -> AskResult:
    """Run the cited Q&A loop for ``question`` on an open ``conn``.

    ``settings`` is resolved once by the caller so gate-tuning knobs
    (``entailment_threshold`` etc.) reach retrieval and the gate from one object.
    Raises :class:`lode.auth.AuthError` / :class:`lode.llm_provider.LLMProviderError`
    on a provider failure; a raw SDK timeout or connection error passes through.

    ``on_stage``, when given, is called synchronously on the calling thread once
    per stage transition, in order: :data:`STAGE_RETRIEVING` before retrieval,
    :data:`STAGE_SYNTHESIZING` before the synthesize+gate call, and
    :data:`STAGE_GATE` once it returns.

    ``pinned_note_id`` (lode-35nu.11.3, "Ask about THIS note") pins one note's
    live-head passages into the context ahead of the retrieval result via
    :func:`lode.retrieval.pinned_note_context`, deduplicated by ``passage_id``.
    Corpus-wide retrieval still runs underneath it, so a per-note ask can still cite
    other related notes and externals. ``None`` is corpus-wide Ask.
    """
    from lode import cited_answer
    from lode.retrieval import _retrieve, pinned_note_context

    report = on_stage or _no_stage
    report(STAGE_RETRIEVING)
    context = _retrieve(conn, question, lance_dir=lance_dir, settings=settings)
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
    # Resolve while conn is open (docs/externals.md "Every AI claim from an
    # external must cite 'as of fetched_at'").
    supports = [support for claim in answer.claims for support in claim.support]
    as_of, identities, bodies = resolve_citations(conn, supports)
    return AskResult(answer=answer, as_of=as_of, identities=identities, bodies=bodies)
