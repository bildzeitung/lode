"""``lode ask`` -- retrieve, synthesize, gate, then cite an answer from your notes."""

from typing import Annotated

import typer

from lode import cli
from lode.auth import AuthError
from lode.citations_read import resolve_citations
from lode.cli import _abort_on_provider_error, _DbOption, _open_db, app
from lode.config import default_db_path, lance_dir
from lode.llm_provider import LLMProviderError


@app.command()
def ask(
    question: Annotated[
        str,
        typer.Argument(
            help="Your question, answered from your own notes with citations."
        ),
    ],
    think_harder: Annotated[
        bool,
        typer.Option(
            "--think-harder",
            help="Use the higher-quality 'think harder' Q&A model (Claude Opus).",
        ),
    ] = False,
    db: _DbOption = None,
) -> None:
    """Answer a question from your notes -- retrieve, synthesize, gate, then cite.

    Runs the read pipeline (lexical + dense search, fused and re-ranked) to
    build a cited context, synthesizes structured claims from it, and checks
    each one against your notes before showing anything. Prints either the
    surviving cited claims -- each with its source and the verbatim span it
    rests on -- or an honest abstention when nothing is grounded. Any
    no_egress material that matched is surfaced as "present, withheld from
    cloud synthesis" rather than silently dropped.
    """
    # Imported here, not at module scope: the retrieval/Q&A stack (cited_answer and
    # the lode.retrieval it imports) and the answer renderer are needed only by ask,
    # and lode.cli imports this module to register the command -- so at module scope
    # every command, the instant capture path (``add``) included, would pay for them
    # at startup.
    from lode import cited_answer
    from lode.ask_render import AskResult, render_ask_result
    from lode.retrieval import _retrieve

    db_path = db or default_db_path()
    # Resolve settings once so gate-tuning knobs (entailment_threshold, etc.) come
    # from a single configured object, not from per-call Settings() defaults buried
    # inside _retrieve and cited_answer.ask. _resolve_settings() (not bare
    # Settings()) so a config-file override actually reaches the pipeline.
    settings = cli._resolve_settings()
    conn = _open_db(db_path)
    try:
        context = _retrieve(
            conn, question, lance_dir=lance_dir(db_path), settings=settings
        )
        answer = cited_answer.ask(
            conn, question, context, think_harder=think_harder, settings=settings
        )
        # Resolve each surviving citation's as-of provenance, identity and body
        # while conn is still open (docs/externals.md "Every AI claim from an
        # external must cite 'as of fetched_at'"); the same
        # :func:`lode.citations_read.resolve_citations` pass the TUI's ask screen
        # uses (lode-kuc7), rendered by the shared lode.ask_render.
        supports = [support for claim in answer.claims for support in claim.support]
        as_of, identities, bodies = resolve_citations(conn, supports)
        result = AskResult(
            answer=answer, as_of=as_of, identities=identities, bodies=bodies
        )
    except (AuthError, LLMProviderError) as err:
        # `ask` is one-shot with no retry machinery, so every provider failure
        # ends the command -- both the credential case and any other
        # LLMProviderError. AuthError must be named alongside it: they are
        # sibling RuntimeError subclasses, neither an ancestor of the other, so
        # naming only one silently misses the other (lode-yx1c).
        _abort_on_provider_error("ask", err)
    finally:
        conn.close()
    typer.echo(render_ask_result(result, context_chars=settings.ask_context_chars))
