"""Footnote rendering of a gated ask result (lode-sf7to.1).

The single text format shared by the TUI ask screen, ``lode ask`` and
Ctrl+S save-as-note: the surviving claims as one prose paragraph, each claim
followed by ``[n]`` markers, then a footnote list (``[n] <title> · <date>``)
with one indented context line per distinct quoted span cited against that
footnote. Plain text is the canonical form; :class:`RenderedAsk` also exposes
the same output as per-block segments so a widget can style it.

Kept free of ``lode.tui`` imports so the CLI can build an :class:`AskResult`
and render it without loading Textual; ``lode.tui.services.ask`` re-exports
the public names.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from lode.citations_read import CitationIdentity
from lode.faithfulness import locate_span, normalize_whitespace

if TYPE_CHECKING:
    from lode.answer import Support
    from lode.cited_answer import CitedAnswer

#: The honest failure mode's display line -- the abstention wording from
#: ``docs/retrieval.md`` ("the system says 'your notes don't answer this'").
#: The CLI's own abstention line (``lode.cli._ABSTAIN_LINE``) reads differently
#: and is command-private; each surface owns its phrasing rather than sharing
#: one literal.
ABSTAIN_LINE = "Your notes don't answer this."

#: Wraps a citation's matched body text inside its surrounding-context
#: line so it stands out in plain text -- ``LodeStatic`` renders with
#: ``markup=False``, so this can't lean on Rich markup for emphasis.
_HIGHLIGHT_OPEN = "»"
_HIGHLIGHT_CLOSE = "«"

#: Prefix/suffix marking that a context window was truncated against the
#: full body (i.e. the window doesn't start/end at the body's own edge).
_ELLIPSIS = "…"


@dataclass(frozen=True)
class AskResult:
    """A gated cited answer plus each citation's as-of provenance and identity.

    ``as_of`` maps a cited ``target_id`` (a note ``version_id`` or external
    ``snapshot_id``) to its resolved as-of timestamp, or ``None`` when the
    store had nothing to resolve (practically unreachable -- the faithfulness
    gate already verified the span against the stored body -- but handled
    rather than assumed away). ``identities`` maps the same ``target_id`` to
    its resolved :class:`CitationIdentity` (lode-35nu.1) -- absent, not
    ``None``, for a target the store had nothing to resolve, so a caller's
    ``.get(target_id)`` returning ``None`` means exactly "unresolvable",
    same convention as ``as_of``. ``bodies`` maps the same ``target_id`` to
    the cited version/snapshot's full body text, used only to render
    surrounding context around a citation's ``quoted_span`` (lode-35nu.3);
    same absent-means-unresolvable convention as ``identities``. All three
    come from one batched pass (:func:`lode.citations_read.resolve_citations`).
    """

    answer: CitedAnswer
    as_of: dict[str, str | None] = field(default_factory=dict)
    identities: dict[str, CitationIdentity] = field(default_factory=dict)
    bodies: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class NumberedTarget:
    """One cited target with its footnote number.

    ``navigable`` is False for a target with no resolvable note/external
    identity -- it still has a number and footnote, but there is nothing to
    open.
    """

    n: int
    target_id: str
    navigable: bool


@dataclass(frozen=True)
class ProseSegment:
    """A run of the prose paragraph: claim text (``target_number`` None) or one marker."""

    text: str
    target_number: int | None = None


@dataclass(frozen=True)
class FootnoteBlock:
    """One footnote: its number and its lines (header, then one per quoted span)."""

    n: int
    target_id: str
    navigable: bool
    lines: tuple[str, ...]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass(frozen=True)
class RenderedAsk:
    """The rendered answer as styleable segments; :attr:`text` is canonical.

    ``prose`` is empty when the answer abstained or ``footnotes`` is empty;
    ``trailer`` is the abstention line and/or the withheld section.
    """

    prose: tuple[ProseSegment, ...]
    footnotes: tuple[FootnoteBlock, ...]
    trailer: str

    @property
    def prose_text(self) -> str:
        return "".join(segment.text for segment in self.prose)

    @property
    def text(self) -> str:
        sections = [
            self.prose_text,
            "\n".join(block.text for block in self.footnotes),
            self.trailer,
        ]
        return "\n\n".join(section for section in sections if section)


def _is_navigable(identity: CitationIdentity | None) -> bool:
    return identity is not None and (
        identity.note_id is not None or identity.external_id is not None
    )


def numbered_targets(result: AskResult) -> list[NumberedTarget]:
    """Every cited target, numbered 1.. in first-cited order.

    The one traversal both the footnote numbering and :func:`citation_targets`
    derive from, so footnote ``n`` is always navigable citation ``n``.
    """
    seen: set[str] = set()
    targets: list[NumberedTarget] = []
    for claim in result.answer.claims:
        for support in claim.support:
            if support.target_id in seen:
                continue
            seen.add(support.target_id)
            targets.append(
                NumberedTarget(
                    n=len(targets) + 1,
                    target_id=support.target_id,
                    navigable=_is_navigable(result.identities.get(support.target_id)),
                )
            )
    return targets


def citation_targets(result: AskResult) -> list[str]:
    """Distinct navigable citation ``target_id``s, in footnote-number order (lode-35nu.4).

    Keyed by ``target_id`` (a specific ``version_id``/``snapshot_id``), so two
    versions of one note are two entries and opening one shows the exact
    version cited. Non-navigable targets are omitted; their footnote numbers
    are skipped, not renumbered.
    """
    return [t.target_id for t in numbered_targets(result) if t.navigable]


def render_ask_blocks(result: AskResult, *, context_chars: int) -> RenderedAsk:
    """Render a gated ask result as prose + footnote blocks + trailer."""
    answer = result.answer
    prose: list[ProseSegment] = []
    footnotes: list[FootnoteBlock] = []

    if not answer.abstained:
        targets = numbered_targets(result)
        number_of = {t.target_id: t.n for t in targets}
        for claim_idx, claim in enumerate(answer.claims):
            if claim_idx:
                prose.append(ProseSegment(" "))
            prose.append(ProseSegment(claim.text))
            marked: set[int] = set()
            for support in claim.support:
                n = number_of[support.target_id]
                if n not in marked:
                    marked.add(n)
                    prose.append(ProseSegment(f"[{n}]", n))

        spans: dict[str, list[Support]] = {t.target_id: [] for t in targets}
        for claim in answer.claims:
            for support in claim.support:
                bucket = spans[support.target_id]
                if all(s.quoted_span != support.quoted_span for s in bucket):
                    bucket.append(support)
        for target in targets:
            lines = [_footnote_header(result, target)]
            lines.extend(
                "  "
                + _render_context(
                    result.bodies.get(target.target_id),
                    support.quoted_span,
                    context_chars,
                    hint=support.body_offset,
                )
                for support in spans[target.target_id]
            )
            footnotes.append(
                FootnoteBlock(
                    n=target.n,
                    target_id=target.target_id,
                    navigable=target.navigable,
                    lines=tuple(lines),
                )
            )

    trailer: list[str] = []
    if answer.abstained:
        trailer.append(ABSTAIN_LINE)
    if answer.withheld_citations:
        if trailer:
            trailer.append("")
        trailer.append("Withheld from cloud synthesis (present locally):")
        for withheld in answer.withheld_citations:
            trailer.append(f"  [withheld] {withheld.target_id}: {withheld.note}")
    return RenderedAsk(tuple(prose), tuple(footnotes), "\n".join(trailer))


def render_ask_result(result: AskResult, *, context_chars: int) -> str:
    """Render a gated ask result as its canonical plain text."""
    return render_ask_blocks(result, context_chars=context_chars).text


def _footnote_header(result: AskResult, target: NumberedTarget) -> str:
    identity = result.identities.get(target.target_id)
    date = _local_date(result.as_of.get(target.target_id))
    if identity is not None:
        label = identity.title
    else:
        label = _raw_target_label(result, target.target_id)
    return f"[{target.n}] {label} · {date}"


def _raw_target_label(result: AskResult, target_id: str) -> str:
    """``version <id>`` / ``snapshot <id>`` for a target with no resolved title."""
    for claim in result.answer.claims:
        for support in claim.support:
            if support.target_id == target_id:
                kind = "version" if support.version_id is not None else "snapshot"
                return f"{kind} {target_id}"
    return target_id


def _local_date(as_of: str | None) -> str:
    """``YYYY-MM-DD`` of ``as_of`` in the local timezone, or ``date unknown``.

    ``as_of`` is stored UTC (``...Z``); the first ten characters would date a
    note written on a local evening as the next day.
    """
    if not as_of:
        return "date unknown"
    try:
        return datetime.fromisoformat(as_of).astimezone().strftime("%Y-%m-%d")
    except ValueError:
        return "date unknown"


def _render_context(
    body: str | None, span: str, context_chars: int, *, hint: int | None = None
) -> str:
    """Surrounding text around ``span`` inside ``body``, with ``span`` highlighted.

    ``context_chars`` characters of ``body`` on either side of the span,
    all collapsed to single-line whitespace (a note body is often multi-line;
    the citation is one display line). The highlighted text is the body's own
    matched region -- not the span string as the model wrote it -- wrapped in
    :data:`_HIGHLIGHT_OPEN`/:data:`_HIGHLIGHT_CLOSE`, so the highlight is
    always contiguous with the context around it. An ellipsis marks a side
    truncated against the body's own edge.

    The span is located with :func:`~lode.faithfulness.locate_span` -- the same
    primitive the faithfulness gate's own ``span_occurs`` is derived from, so
    this renderer can never be stricter than the gate that let the citation
    through. (An exact-substring-only search here would be: the gate accepts a
    span matching only after whitespace normalization, and a quote reflowed off
    a multi-line body is the common case, so context would silently vanish for
    a whole class of gate-passing citation.) When ``span`` occurs more than once
    in ``body``, ``hint`` -- ``Support.body_offset``, stamped app-side against
    the retrieved passage the span actually came from (lode-hruz) -- picks the
    occurrence nearest it; ``hint=None`` (unresolved) falls back to the first
    occurrence. Falls back to the bare quoted span (no context) only when
    there's no body to draw from or the span doesn't locate at all.
    """
    if body is None:
        return f'"{span}"'
    located = locate_span(span, body, hint=hint)
    if located is None:
        return f'"{span}"'
    start, end = located
    before = normalize_whitespace(body[max(0, start - context_chars) : start])
    after = normalize_whitespace(body[end : end + context_chars])
    highlighted = normalize_whitespace(body[start:end])
    prefix = _ELLIPSIS if start - context_chars > 0 else ""
    suffix = _ELLIPSIS if end + context_chars < len(body) else ""
    parts = [
        f"{prefix}{before}" if before else "",
        f"{_HIGHLIGHT_OPEN}{highlighted}{_HIGHLIGHT_CLOSE}",
        f"{after}{suffix}" if after else "",
    ]
    return " ".join(p for p in parts if p)
