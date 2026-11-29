"""Dry-run migration of ``docs/decisions.md`` into one file per entry (lode-ebayj.3).

Splits the single-file log into ``docs/decisions/<id>-<slug>.md`` entry files
(format: ``docs/decisions/README.md``) in a TARGET directory given on the
command line. It reads the source and writes only the target, the mapping file
and its report on stdout; the cutover ticket (lode-ebayj.4) is what puts the
result into ``docs/``. The target must not exist or must be empty, so a run can
never overwrite ``docs/decisions/``.

An entry is a column-zero ``- **`` bullet or a ``## `` section outside a code
fence; it runs to the next entry. A section's entry also holds the column-zero
bullets after it, its sub-points, up to the next section or the first bullet
named in :data:`NEW_ENTRY_BULLETS`. Everything before the first entry (the
preamble, superseded by the directory README) is not migrated. An entry's body
is its source lines VERBATIM, trailing blank lines included, so the bodies
concatenated in source order are the source minus the preamble, byte for byte,
before the link rewrite below. The only edits are the reviewed
:data:`OVERRIDES` (a marker block moved to the entry it corrects, or dropped as
obsolete) and the relative link targets outside code, each prefixed ``../`` so
it resolves from ``docs/decisions/`` to the file it named from ``docs/``
(:func:`rewrite_links`, lode-pqhhx Q3=A). :func:`verify` re-reads the written
files and checks that, so a run that prints ``VERIFY: ok`` has proved the
counts and the bytes.

The report lists every bullet merged into a section, for the reviewer to accept
or to name in :data:`NEW_ENTRY_BULLETS`.

Frontmatter, derived mechanically. The report lists every date not taken from a
title and every status derived from open wording:

- ``id``: random, 5 lowercase base36 characters, unique within the run
  (``--seed`` makes a run repeatable).
- ``date``: the ISO date in the entry's title, else the ``git blame -M -C``
  author date (UTC) of its first line. The run fails when blame is unavailable.
- ``status``: ``decided`` or ``open`` from the title's and first paragraph's
  wording (deferred, leaning, revisit, tune when are open); an Update marker
  that reads as a ruling turns an open entry decided. Both kinds of wording in
  one title, or open wording with Updates none of which reads as a ruling, is
  UNCLEAR: it gets ``open`` and is listed. Entries whose status differs from
  what the title alone gives are listed as TITLE DISAGREEMENTS. A reviewed
  :data:`STATUS_OVERRIDES` row then sets an entry's status, and the report
  lists each with the derived status, the overridden one and the reason.
- ``supersedes`` and ``related`` are empty: the migration invents no edges.

Also written: a mapping file (JSON) from every old heading anchor and every
bullet title, a section's sub-points included, to the new file, for the link
rewiring in lode-ebayj.4.
"""

from __future__ import annotations

import json
import posixpath
import random
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import Annotated

import typer

from lode.docs_slug import _INLINE_CODE_RE, anchor_slugs, github_slug
from lode.fence_parsing import fence_flags, match_fence_marker

app = typer.Typer(add_completion=False)

_ENTRY_START_RE = re.compile(r"^(?:- \*\*|## )")
_MARKER_RE = re.compile(r"\*\*Update \(")
_MARKER_LINE_RE = re.compile(r"^\s*(?:- )?\*\*Update \(")
_MARKER_ID_RE = re.compile(r"\*\*Update \(`?(lode-[\w.]*\w)")
# An inline link's destination, from its ``](``: group 1 an angle-bracket
# target, group 2 any other. Destination and title grammar are
# scripts/check_links.py's ``_LINK_RE``; matching from ``](`` rather than from
# ``[`` also finds a link whose text wraps onto an earlier line, and an image,
# which the gate does not check but which would break all the same.
_LINK_RE = re.compile(r"\]\(\s*(?:<([^<>]*)>(?=[\s)])|([^\s)]+))(?:\s[^)]*)?\)")
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
# First line of a --line-porcelain record: sha, original line, final line.
_BLAME_HEADER_RE = re.compile(r"^([0-9a-f]{40}) \d+ (\d+)")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
_ID_CHARS = "0123456789abcdefghijklmnopqrstuvwxyz"
_SLUG_MAX = 60


# Source line -> (author date in UTC, commit sha).
Blame = dict[int, tuple[str, str]]


class BlameUnavailable(RuntimeError):
    """Blame dates are needed and cannot be had; the run must not guess."""


# Status wording. A ruling marker is looked for in the 250 characters after an
# Update's lead-in.
# The title-alone reading that TITLE DISAGREEMENTS compares each status with.
_TITLE_ALONE_RE = re.compile(r"\b(open|leaning|undecided|unsettled)\b", re.IGNORECASE)
# A negated word is not that wording: "rejected, not merely deferred" does not
# defer, and "deferred, not built" does not say built.
_NOT = r"(?<!\bnot )(?<!\bnot merely )(?<!\bno longer )"
# Deferral wording: a deferred, leaning or revisit-later entry is OPEN
# (lode-g311h, lode-m4rzt option A). "revisited" counts only where it looks
# ahead ("must be revisited"), not as the label of an entry that is itself the
# revisit ("X, revisited: settled").
_DEFER_WORDS = (
    r"deferred|leaning|revisit(?:ing)?|(?:be|is|ever) revisited|tune when|tuning|"
    r"decide whether|undecided|unsettled|untuned"
)
# The first paragraph is read for deferral wording only: "open" is too common
# a word in prose to mean the entry is.
_DEFER_RE = re.compile(_NOT + rf"\b({_DEFER_WORDS})\b", re.IGNORECASE)
# "left open" after another word reports a gap some entry closed, so it is not
# open wording; a title that starts with it is.
_TITLE_OPEN_RE = re.compile(
    _NOT + rf"\b((?<!\S left )open|{_DEFER_WORDS})\b", re.IGNORECASE
)
_DECIDED_RE = re.compile(
    _NOT + r"\b(decided|decision|decisions|settled|accepted|ruled|ruling|resolved|"
    r"built|landed|done|rejected|withdrawn|fixed|closed|chosen|verified|approved)\b",
    re.IGNORECASE,
)
_RULING_RE = re.compile(
    r"\b(decided|settled|ruled|approved|resolved|accepted|built|landed|fixed|closed)\b",
    re.IGNORECASE,
)

# Suspect heuristics for a marker that may sit under the wrong entry.
_MISFILED_RE = re.compile(
    r"does not belong|belongs (?:to|under|in)\b|misfiled|by mistake|wrong (?:entry|section)",
    re.IGNORECASE,
)
_POINTS_ELSEWHERE_RE = re.compile(
    r"(?:entry|section) (?:above|below|at the end of this file|elsewhere)",
    re.IGNORECASE,
)
_NAMED_ENTRY_RE = re.compile(r"`?(lode-[\w.]*\w)`? (?:entry|section)")


@dataclass(frozen=True)
class Override:
    """A reviewed correction to where one marker block lives.

    ``source`` names an entry by a bd id found in exactly one entry's title;
    ``marker`` is the exact opening text of the one marker block in that entry
    to act on. A block runs from its marker line to the next blank line or the
    next marker line. With a ``target`` (an entry key like ``source``) the
    block moves to that entry, just before the one block there whose marker is
    ``before``, or to its end when ``before`` is None; without a ``target`` it
    is dropped, and a ``before`` is an error.
    """

    source: str
    marker: str
    reason: str
    target: str | None = None
    before: str | None = None

    def __post_init__(self) -> None:
        if self.before and not self.target:
            raise ValueError(f"override {self.marker!r} has a before but no target")

    @property
    def action(self) -> str:
        return "move" if self.target else "drop"


# The lode-d3snk Update was appended under the lode-fg7w7.3 section by mistake;
# it corrects the lode-yt7q2 entry just before it. Both lode-htkr3 pointers only
# say the d3snk Update is misfiled (one sits in the lode-yt7q2 entry, one in the
# lode-fg7w7.3 section) and are obsolete once it is moved. The third lode-htkr3
# Update (DECIDED, proposals 2 and 3) is the lode-fg7w7.3 section's own.
OVERRIDES: tuple[Override, ...] = (
    Override(
        "lode-fg7w7.3",
        "**Update (lode-d3snk, 2026-11-27):**",
        "answers the lode-yt7q2 entry, per the lode-htkr3 pointer",
        target="lode-yt7q2",
    ),
    Override(
        "lode-yt7q2",
        "**Update (lode-htkr3, 2026-11-27):**",
        "pointer to the misfiled lode-d3snk Update, obsolete once it is moved",
    ),
    Override(
        "lode-fg7w7.3",
        "**Update (lode-htkr3, 2026-11-27):**",
        "pointer saying the lode-d3snk Update above does not belong here, "
        "obsolete once it is moved",
    ),
    # lode-pqhhx Q4=A, recorded in an Update on the lode-tikr entry. By that
    # ruling the lode-smpk pointer in the lode-sflg section has no drop row,
    # unlike the lode-htkr3 ones, although its "the lode-ucpu Update above"
    # then has no such Update above it.
    Override(
        "lode-sflg",
        "**Update (lode-ucpu, 2026-11-20, maintainer):**",
        "answers the lode-vlok entry, per the lode-smpk pointer",
        target="lode-vlok",
        # The lode-smpk Update settles what this one leaves open.
        before="**Update (lode-smpk, 2026-11-21, maintainer):**",
    ),
)


@dataclass(frozen=True)
class StatusOverride:
    """A reviewed correction to one entry's derived status.

    ``key`` names the entry by text its title starts with, or carries anywhere
    as a whole id (a bd id, say); counting both ways, it must match exactly
    one entry. The row is applied
    after :func:`derive_status` and listed in the report with the status the
    wording rules gave.
    """

    key: str
    status: str
    reason: str

    def __post_init__(self) -> None:
        if self.status not in ("open", "decided"):
            raise ValueError(
                f"status override {self.key!r}: bad status {self.status!r}"
            )


# The eight lode-zbcyn group C entries (maintainer ruling 2026-11-28): each is
# settled, and the wording that read it as open is about something else.
# Group B (a "Revisit if" clause is a live trigger) deliberately has no rows.
STATUS_OVERRIDES: tuple[StatusOverride, ...] = (
    StatusOverride(
        "Eval harness for retrieval + faithfulness",
        "decided",
        '"no longer deferred" is skipped, but "tuning knobs" 78 lines into the '
        "first paragraph matches; the harness is built",
    ),
    StatusOverride(
        "Loop topology \u2014 landing-side loops",
        "decided",
        'a different item "stays separately deferred"; the one-machine invariant is stated',
    ),
    StatusOverride(
        "The revisit trigger above fired: `/land`'s GC backstop",
        "decided",
        "the title reports a revisit trigger that fired, and the entry is decided "
        "(its title says decided 2026-07-10)",
    ),
    StatusOverride(
        'The "revisit only if a comparable incident shows up" trigger above fired',
        "decided",
        "the title reports a revisit trigger that fired; the entry settles it",
    ),
    StatusOverride(
        "lode-ag7j",
        "decided",
        '"revisit baseRef" names a possible follow-up; the verdict is keep every guard',
    ),
    StatusOverride(
        "lode-568v.1",
        "decided",
        'one field mapping "is deferred to lode-568v.3"; the seam itself is pinned',
    ),
    StatusOverride(
        "2026-08-04 (lode-o7ai)",
        "decided",
        "deferred is the bd status name, not the entry's state; it is a human decision",
    ),
    StatusOverride(
        "`/sweep` \u00a78's report ends with the full",
        "decided",
        "deferred is the bd status name, not the entry's state",
    ),
)


@dataclass
class Entry:
    kind: str  # "bullet" or "section"
    start_line: int  # 1-based line in the source
    title: str
    lines: list[str]
    # (source line, title) of each bullet merged into this section.
    sub_points: list[tuple[int, str]] = field(default_factory=list)
    date: str = ""
    date_source: str = ""
    status: str = "decided"
    status_unclear: str = ""
    title_status: str = ""
    wording: str = ""  # the wording the status was read from, and where it is
    status_note: str = ""  # how an entry with open wording was read, when not unclear
    derived_status: str = ""  # derive_status's status, set by a STATUS_OVERRIDES row
    override_reason: str = ""
    entry_id: str = ""
    filename: str = ""


@dataclass
class Applied:
    override: Override
    source_entry: Entry
    target_entry: Entry | None
    text: str
    source_line: int  # 1-based source line of the block's marker


@dataclass
class Result:
    preamble_lines: int
    entries: list[Entry]
    applied: list[Applied] = field(default_factory=list)
    suspects: list[str] = field(default_factory=list)
    mapping: list[dict] = field(default_factory=list)
    source_body: str = ""
    # (source line of the entry, target as written) per link given a ``../``.
    rewrites: list[tuple[int, str]] = field(default_factory=list)


def _is_relative(target: str) -> bool:
    """A target that resolves against the file's own directory: not a URL
    (``scheme:``), an anchor-only ``#...``, or a rooted ``/...`` path."""
    return not re.match(r"[A-Za-z][A-Za-z0-9+.-]*:|#|/", target)


def _map_targets(text: str, fn: Callable[[str], str]) -> str:
    """``text`` with ``fn(target)`` in place of every inline link target, where
    ``scripts/check_links.py`` would read one: outside fenced code blocks (the
    fence lines included) and outside inline code spans, one line at a time. A
    link quoted in code is text, so it is left as written, and linkcheck never
    reads it."""
    lines = text.split("\n")
    for i, (line, fenced) in enumerate(zip(lines, fence_flags(lines), strict=True)):
        if fenced or match_fence_marker(line.strip()):
            continue
        code = [s.span() for s in _INLINE_CODE_RE.finditer(line)]

        def one(m: re.Match[str], code: list[tuple[int, int]] = code) -> str:
            if any(lo <= m.start() < hi for lo, hi in code):
                return m.group(0)
            g = 1 if m.group(1) is not None else 2
            lo, hi = m.start(g) - m.start(), m.end(g) - m.start()
            return m.group(0)[:lo] + fn(m.group(g)) + m.group(0)[hi:]

        lines[i] = _LINK_RE.sub(one, line)
    return "\n".join(lines)


def rewrite_links(text: str) -> tuple[str, list[str]]:
    """``text`` with every relative link target prefixed ``../`` so it resolves
    from ``docs/decisions/``, and those targets as written. The one listed
    exception to verbatim bodies (lode-pqhhx Q3=A)."""
    targets: list[str] = []

    def one(target: str) -> str:
        if not _is_relative(target):
            return target
        targets.append(target)
        return "../" + target

    return _map_targets(text, one), targets


def _normalize_targets(text: str, directory: str) -> str:
    """``text`` with every relative link target replaced by the repo path it
    names when ``text`` sits in ``directory``, fragment kept, so a source body
    and its rewritten copy compare equal exactly when every target still names
    the same file and nothing else changed."""

    def one(target: str) -> str:
        if not _is_relative(target):
            return target
        path, hash_, frag = target.partition("#")
        return posixpath.normpath(posixpath.join(directory, path)) + hash_ + frag

    return _map_targets(text, one)


def _title(kind: str, lines: list[str]) -> str:
    if kind == "section":
        return lines[0][3:].strip()
    joined = "".join(lines[:6])[len("- **") :]
    end = joined.find("**")
    return " ".join((joined[:end] if end != -1 else lines[0][4:]).split())


# Column-zero bullets that follow a ``## `` section but are entries of their own,
# not its sub-points (lode-pqhhx Q1=B). Every other bullet between a section and
# the first bullet listed here is part of the section's entry. A listed bullet
# ends the section, so a bullet after it is an entry of its own, listed or not:
# the second row changes no output and is here so that both are reviewed. Each
# row is a prefix of exactly one bullet title; reviewed like OVERRIDES.
NEW_ENTRY_BULLETS: tuple[tuple[str, str], ...] = (
    (
        "/land SKILL.md does not carry a",
        "its own decision, follows the lode-sflg section without belonging to it",
    ),
    (
        "code-reviewer.md rule inventory amended before the `lode-w18a.9` cut",
        "its own decision (lode-w18a.10), follows the lode-sflg section",
    ),
)


def _listed(entries: list[Entry], prefix: str) -> list[Entry]:
    """The bullet entries a NEW_ENTRY_BULLETS row's ``prefix`` names."""
    return [e for e in entries if e.kind == "bullet" and e.title.startswith(prefix)]


def split_entries(text: str) -> tuple[int, list[Entry]]:
    """``(preamble line count, entries)`` for a decisions.md text.

    A ``## `` section and the column-zero bullets after it form one entry, except
    a bullet named in NEW_ENTRY_BULLETS, which starts an entry of its own. A row
    of that list that does not match exactly one bullet title is an error.
    """
    lines = text.splitlines(keepends=True)
    inside = fence_flags(lines)
    starts = [
        i
        for i, line in enumerate(lines)
        if not inside[i] and _ENTRY_START_RE.match(line)
    ]
    if not starts:
        return len(lines), []
    bounds = [*starts, len(lines)]
    entries: list[Entry] = []
    for lo, hi in pairwise(bounds):
        kind = "section" if lines[lo].startswith("## ") else "bullet"
        title = _title(kind, lines[lo:hi])
        if (
            kind == "bullet"
            and entries
            and entries[-1].kind == "section"
            and not any(title.startswith(p) for p, _reason in NEW_ENTRY_BULLETS)
        ):
            entries[-1].lines.extend(lines[lo:hi])
            entries[-1].sub_points.append((lo + 1, title))
            continue
        entries.append(Entry(kind, lo + 1, title, lines[lo:hi]))
    # A listed bullet is never merged, so the entries hold every match.
    for prefix, _reason in NEW_ENTRY_BULLETS:
        hits = len(_listed(entries, prefix))
        if hits != 1:
            raise ValueError(f"new-entry row {prefix!r} matches {hits} bullet titles")
    return starts[0], entries


def _titled(entries: list[Entry], key: str) -> list[Entry]:
    """The entries whose title carries the bd id ``key`` as a whole id."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(key)}(?![\w-]|\.\w)")
    return [e for e in entries if pattern.search(e.title)]


def find_entry(entries: list[Entry], key: str) -> Entry:
    hits = _titled(entries, key)
    if len(hits) != 1:
        raise ValueError(f"override key {key!r} matches {len(hits)} entry titles")
    return hits[0]


def _find_block(entry: Entry, marker: str) -> tuple[int, int]:
    hits = [
        i
        for i, line in enumerate(entry.lines)
        if line.lstrip().removeprefix("- ").startswith(marker)
    ]
    if len(hits) != 1:
        raise ValueError(
            f"override marker {marker!r} matches {len(hits)} lines in {entry.title!r}"
        )
    lo = hits[0]
    hi = lo + 1
    while (
        hi < len(entry.lines)
        and entry.lines[hi].strip()
        and not _MARKER_LINE_RE.match(entry.lines[hi])
    ):
        hi += 1
    return lo, hi


def apply_overrides(
    entries: list[Entry], overrides: tuple[Override, ...]
) -> list[Applied]:
    """Move or drop each override's block. Every block is located against the
    original lines first, so one override cannot shift another's. A ``before``
    insert point is found when its block goes in, after every removal and every
    earlier move, so it must match exactly one line of the target as it then
    stands."""
    located = []
    for ov in overrides:
        source = find_entry(entries, ov.source)
        lo, hi = _find_block(source, ov.marker)
        target = find_entry(entries, ov.target) if ov.target else None
        located.append((ov, source, lo, hi, target))
    applied = [
        Applied(
            ov, source, target, "".join(source.lines[lo:hi]), source.start_line + lo
        )
        for ov, source, lo, hi, target in located
    ]
    removals = sorted(
        ((id(source), lo, hi, source) for _, source, lo, hi, _ in located),
        key=lambda r: (r[0], -r[1]),
    )
    for _, lo, hi, source in removals:
        del source.lines[lo:hi]
    for item in applied:
        if item.target_entry is not None:
            lines = item.target_entry.lines
            if item.override.before:
                at = _find_block(item.target_entry, item.override.before)[0]
            else:
                at = len(lines)
                while at and not lines[at - 1].strip():
                    at -= 1
            lines[at:at] = item.text.splitlines(keepends=True)
    return applied


def derive_date(entry: Entry, blame: Blame) -> None:
    """The title's ISO date, else the blame date of the entry's first line."""
    m = _ISO_DATE_RE.search(entry.title)
    if m:
        entry.date, entry.date_source = m.group(0), "title"
        return
    if entry.start_line not in blame:
        raise BlameUnavailable(
            f"entry at line {entry.start_line} has no title date and no blame date"
        )
    date, sha = blame[entry.start_line]
    entry.date, entry.date_source = date, f"git blame -M -C, commit {sha[:10]}"


def git_blame_dates(source: Path, text: str) -> Blame:
    """Source line -> (author date in UTC, commit sha) from ``git blame -M -C``;
    ``text`` is the source as the run reads it.

    Raises :class:`BlameUnavailable` when git or the repository is missing, the
    file is untracked, a line is uncommitted (a working-tree date would be
    today's, not the line's), or git's line count differs from
    ``str.splitlines``', which numbers the entries' lines and also breaks on
    characters such as a form feed.
    """
    resolved = source.resolve()
    try:
        proc = subprocess.run(
            ["git", "blame", "-M", "-C", "--line-porcelain", "--", resolved.name],
            cwd=resolved.parent,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise BlameUnavailable(f"cannot run git: {exc}") from exc
    if proc.returncode != 0:
        raise BlameUnavailable(f"git blame {source} failed: {proc.stderr.strip()}")
    dates: Blame = {}
    head = None
    for line in proc.stdout.split("\n"):
        header = _BLAME_HEADER_RE.match(line)
        if header:
            head = (header.group(1), int(header.group(2)))
        elif line.startswith("author-time ") and head:
            sha, final = head
            if set(sha) == {"0"}:
                raise BlameUnavailable(f"line {final} of {source} is uncommitted")
            when = datetime.fromtimestamp(int(line.split()[1]), tz=UTC)
            dates[final] = (when.strftime("%Y-%m-%d"), sha)
    lines = len(text.splitlines())
    if len(dates) != lines:
        raise BlameUnavailable(
            f"git blame numbers {len(dates)} lines of {source}, splitlines {lines}"
        )
    return dates


def _marker_texts(entry: Entry) -> list[str]:
    body = "".join(entry.lines)
    return [body[m.end() : m.end() + 250] for m in _MARKER_RE.finditer(body)]


def _settle(entry: Entry, reads_open: bool) -> tuple[str, str, str]:
    """``(status, unclear, note)`` for an entry whose wording reads open or not."""
    if not reads_open:
        return "decided", "", ""
    if _DECIDED_RE.search(entry.title):
        return "open", "title has both open and decided wording", ""
    markers = _marker_texts(entry)
    ruling = next((t for t in markers if _RULING_RE.search(t)), None)
    if ruling is not None:
        return "decided", "", f"by Update ({' '.join(ruling.split())[:50]}"
    if markers:
        return "open", "open wording; Updates present, none reads as a ruling", ""
    return "open", "", "no Update"


def _status_head(entry: Entry) -> str:
    """The first paragraph on one line, so a phrase wrapped across two source
    lines still matches. A section's heading is its title and a blank line
    follows it, so a section's first paragraph is the text after the heading."""
    lines = entry.lines[1:] if entry.kind == "section" else entry.lines
    body = "".join(lines).strip()
    return " ".join(re.split(r"\n\s*\n", body, maxsplit=1)[0].split())


def derive_status(entry: Entry) -> None:
    """Open wording is looked for in the title and the first paragraph.

    ``title_status`` is what :data:`_TITLE_ALONE_RE` on the title gives; the
    report lists every entry where it differs from ``status``, for a hand check.
    """
    hit, where = _TITLE_OPEN_RE.search(entry.title), "title"
    # The first paragraph's deferral wording is overridden by a decided title
    # ("DECIDED ...: X, revisit if Y"); the title's own wording never is.
    if not hit and not _DECIDED_RE.search(entry.title):
        hit, where = _DEFER_RE.search(_status_head(entry)), "first paragraph"
    entry.status, entry.status_unclear, entry.status_note = _settle(entry, bool(hit))
    alone = _TITLE_ALONE_RE.search(entry.title)
    entry.title_status = _settle(entry, bool(alone))[0]
    if hit:
        entry.wording = f"{where} says {hit.group(0)!r}"
    elif alone:
        entry.wording = f"title's {alone.group(0)!r} is not read as open wording"


def apply_status_overrides(
    entries: list[Entry], overrides: tuple[StatusOverride, ...]
) -> None:
    """Set each row's status on the one entry its key names. Run after
    :func:`derive_status`. Every row is resolved before any is applied, and a
    row that matches no entry or two raises. An entry stays in the report's
    open-wording list only if its wording read open."""
    rows = []
    for ov in overrides:
        hits = {id(e): e for e in _titled(entries, ov.key)}
        hits.update({id(e): e for e in entries if e.title.startswith(ov.key)})
        if len(hits) != 1:
            raise ValueError(
                f"status override key {ov.key!r} matches {len(hits)} entry titles"
            )
        rows.append((ov, next(iter(hits.values()))))
    if len({id(e) for _, e in rows}) != len(rows):
        raise ValueError("two status override rows name the same entry")
    for ov, entry in rows:
        if entry.status_unclear or entry.status_note:
            entry.status_note = "overridden, see STATUS OVERRIDES"
        entry.derived_status = entry.status
        entry.override_reason = ov.reason
        entry.status = ov.status
        entry.status_unclear = ""


def assign_names(entries: list[Entry], rng: random.Random) -> None:
    taken: set[str] = set()
    for entry in entries:
        while True:
            entry_id = "".join(rng.choice(_ID_CHARS) for _ in range(5))
            if entry_id not in taken:
                break
        taken.add(entry_id)
        slug = re.sub(r"[^a-z0-9]+", "-", entry.title.lower()).strip("-")
        if len(slug) > _SLUG_MAX:
            slug = slug[:_SLUG_MAX].rsplit("-", 1)[0] or slug[:_SLUG_MAX]
        entry.entry_id = entry_id
        entry.filename = f"{entry_id}-{slug or 'entry'}.md"


def render(entry: Entry) -> str:
    return (
        f"---\nid: {entry.entry_id}\ndate: {entry.date}\nstatus: {entry.status}\n"
        f"supersedes: []\nrelated: []\n---\n{rewrite_links(''.join(entry.lines))[0]}"
    )


def find_suspects(entries: list[Entry]) -> list[tuple[int, str]]:
    """``(marker line, report row)`` for each marker whose wording or id points
    at an entry other than the one it sits in, and for every column-zero Update
    head (an entry of its own that corrects an earlier one). For the reviewer
    to move or reject."""
    out = []
    for entry in entries:
        if _MARKER_RE.match(entry.lines[0][2:]):
            row = (
                f"line {entry.start_line}: column-zero Update entry "
                f"{entry.title[:70]!r}; a separate entry, not merged into the "
                "entry it corrects"
            )
            out.append((entry.start_line, row))
    for entry in entries:
        body = "".join(entry.lines)
        for m in _MARKER_RE.finditer(body):
            line = entry.start_line + body.count("\n", 0, m.start())
            text = " ".join(body[m.start() : m.start() + 600].split())
            why = []
            if _MISFILED_RE.search(text):
                why.append("wording says it is misfiled")
            elif _POINTS_ELSEWHERE_RE.search(text[:300]):
                why.append("wording points at another entry")
            lead = _MARKER_ID_RE.match(text)
            homes = _titled(entries, lead.group(1)) if lead else []
            if entry not in homes:
                why += [
                    f"its id {lead.group(1)} heads the entry at line {h.start_line}"
                    for h in homes
                ]
            for named in _NAMED_ENTRY_RE.findall(text[:300]):
                homes = _titled(entries, named)
                if homes and entry not in homes:
                    why.append(f"names the {named} entry at line {homes[0].start_line}")
            if why:
                row = (
                    f"line {line} (entry at line {entry.start_line}): "
                    f"{'; '.join(dict.fromkeys(why))}: {text[:70]!r}"
                )
                out.append((line, row))
    return out


def build_mapping(text: str, entries: list[Entry]) -> list[dict]:
    """Every old heading anchor (any level, outside fences) and every entry
    title -> its new file. Anchors repeat as GitHub numbers them (-1, -2)."""
    lines = text.splitlines(keepends=True)
    inside = fence_flags(lines)
    # From the start lines, not ``len(entry.lines)``: an override has changed
    # the length of the entries it touched.
    owner: list[Entry | None] = [None] * len(lines)
    bounds = [*(e.start_line - 1 for e in entries), len(lines)]
    for entry, (lo, hi) in zip(entries, pairwise(bounds), strict=True):
        owner[lo:hi] = [entry] * (hi - lo)
    seen: dict[str, int] = {}
    rows = []
    for i, line in enumerate(lines):
        m = None if inside[i] else _HEADING_RE.match(line)
        if not m:
            continue
        slug = github_slug(m.group(1))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        anchor = slug if n == 0 else f"{slug}-{n}"
        home = owner[i]
        rows.append(
            {
                "kind": "heading",
                "old_anchor": anchor,
                "old_title": m.group(1),
                "old_line": i + 1,
                "new_file": home.filename if home else "README.md",
            }
        )
    # The numbering above is a copy of ``anchor_slugs``'s, which returns no
    # line numbers. It also returns explicit ``<a id>`` anchors, which get no
    # row here, so one of those in the source fails this check too.
    drift = {r["old_anchor"] for r in rows} ^ anchor_slugs(text)
    if drift:
        raise ValueError(f"anchors differ from lode.docs_slug's: {sorted(drift)}")
    for entry in entries:
        bullets = (
            [(entry.start_line, entry.title)]
            if entry.kind == "bullet"
            else entry.sub_points
        )
        rows += [
            {
                "kind": "bullet",
                "old_anchor": None,
                "old_title": title,
                "old_line": line,
                "new_file": entry.filename,
            }
            for line, title in bullets
        ]
    return sorted(rows, key=lambda r: r["old_line"])


def migrate(
    text: str,
    blame: Blame,
    overrides: tuple[Override, ...] | None = None,
    rng: random.Random | None = None,
    status_overrides: tuple[StatusOverride, ...] | None = None,
) -> Result:
    preamble_lines, entries = split_entries(text)
    if not entries:
        raise ValueError("no entries found")
    source_body = "".join(text.splitlines(keepends=True)[preamble_lines:])
    result = Result(preamble_lines, entries, source_body=source_body)
    # Before the overrides, so each suspect's line number is its source line.
    suspects = find_suspects(entries)
    result.applied = apply_overrides(
        entries, OVERRIDES if overrides is None else overrides
    )
    handled = {a.source_line for a in result.applied}
    result.suspects = [row for line, row in suspects if line not in handled]
    for entry in entries:
        derive_date(entry, blame)
        derive_status(entry)
    apply_status_overrides(
        entries, STATUS_OVERRIDES if status_overrides is None else status_overrides
    )
    assign_names(entries, rng or random.SystemRandom())
    result.rewrites = [
        (entry.start_line, target)
        for entry in entries
        for target in rewrite_links("".join(entry.lines))[1]
    ]
    result.mapping = build_mapping(text, entries)
    return result


def write_entries(target: Path, entries: list[Entry]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        (target / entry.filename).write_text(render(entry), encoding="utf-8")


def _strip_frontmatter(text: str) -> str:
    lines = text.splitlines(keepends=True)
    close = next(i for i, ln in enumerate(lines[1:], 1) if ln.strip() == "---")
    return "".join(lines[close + 1 :])


def verify(target: Path, result: Result) -> list[str]:
    """Re-read the written files and check: one file per entry, every Update
    marker accounted for (dropped ones listed), each moved block in its target
    entry's file, and the bodies equal the source minus preamble minus the
    override-affected blocks, apart from relative link targets, each of which
    must name, from ``docs/decisions/``, the file it named from ``docs/``.
    Both sides are compared with their targets normalized to repo paths, so a
    target that names another file, an unprefixed one, or two swapped targets
    fail like any other byte difference."""
    problems = []
    names = sorted(p.name for p in target.glob("*.md") if p.name != "README.md")
    if names != sorted(e.filename for e in result.entries):
        return [f"{len(names)} files out for {len(result.entries)} entries in"]
    bodies = {
        e.filename: _normalize_targets(
            _strip_frontmatter((target / e.filename).read_text(encoding="utf-8")),
            "docs/decisions",
        )
        for e in result.entries
    }
    actual = "".join(bodies.values())
    # The rewrite and the normalization share one link finder, so a link shape
    # it cannot parse would stay unprefixed on both sides and compare equal.
    unparsed = result.source_body.count("](") - len(
        _LINK_RE.findall(result.source_body)
    )
    if unparsed:
        problems.append(f"{unparsed} '](' the link rewrite cannot parse")
    markers_in = len(_MARKER_RE.findall(result.source_body))
    dropped = sum(
        len(_MARKER_RE.findall(a.text))
        for a in result.applied
        if a.target_entry is None
    )
    markers_out = len(_MARKER_RE.findall(actual))
    if markers_in != markers_out + dropped:
        problems.append(
            f"{markers_in} markers in, {markers_out} out, {dropped} dropped"
        )
    expected = _normalize_targets(result.source_body, "docs")
    for a in result.applied:
        block = _normalize_targets(a.text, "docs")
        if expected.count(block) != 1:
            problems.append(f"override block {a.override.marker!r} is not unique")
            continue
        expected = expected.replace(block, "", 1)
        if a.target_entry is not None:
            if block not in bodies[a.target_entry.filename]:
                problems.append(
                    f"moved block {a.override.marker!r} is not in its target entry"
                )
            if actual.count(block) != 1:
                problems.append(f"moved block {a.override.marker!r} is not unique")
                continue
            actual = actual.replace(block, "", 1)
    if actual != expected:
        problems.append(
            "bodies differ from source beyond the listed overrides and link rewrite"
        )
    return problems


def unmapped_links(repo_root: Path, mapping: list[dict]) -> tuple[int, list[str]]:
    """``(links found, anchors no mapping row covers)`` over the repo's text
    files, for links into ``decisions.md`` headings."""
    known = {r["old_anchor"] for r in mapping if r["old_anchor"]}
    skip = {".git", ".venv", "worktrees", "site", "__pycache__", ".nox", "node_modules"}
    link_re = re.compile(r"decisions\.md#([A-Za-z0-9_%.-]+)")
    found = 0
    missing: list[str] = []
    for directory, subdirs, names in repo_root.walk():
        # Pruned in place, so a skipped tree (a ``.venv`` is about 36,000
        # paths) is never entered.
        subdirs[:] = sorted(d for d in subdirs if d not in skip)
        for name in sorted(names):
            path = directory / name
            try:
                body = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):  # fmt: skip
                continue
            for anchor in link_re.findall(body):
                found += 1
                if anchor not in known:
                    missing.append(f"{path.relative_to(repo_root)}: #{anchor}")
    return found, missing


def unresolved_rewrites(rewrites: list[tuple[int, str]], source_dir: Path) -> list[str]:
    """The rewritten targets that name no file from ``source_dir`` (where the
    source sits), so they were broken before the migration too."""
    return [
        f"entry at line {line}: {target}"
        for line, target in rewrites
        if not (source_dir / target.partition("#")[0]).exists()
    ]


def render_report(
    result: Result,
    problems: list[str],
    links: tuple[int, list[str]] | None,
    unresolved: list[str],
) -> str:
    e = result.entries
    out = [
        f"preamble not migrated: {result.preamble_lines} lines",
        (
            f"entries in: {len(e)} ({sum(x.kind == 'section' for x in e)} sections, "
            f"{sum(x.kind == 'bullet' for x in e)} bullets); files out: {len(e)}"
        ),
        (
            f"Update markers in source body: {len(_MARKER_RE.findall(result.source_body))}; "
            f"out: {sum(len(_MARKER_RE.findall(''.join(x.lines))) for x in e)}"
        ),
        "",
        f"OVERRIDE TABLE ({len(result.applied)}):",
    ]
    for a in result.applied:
        dest = (
            f"moved to entry at line {a.target_entry.start_line}"
            if a.target_entry
            else "dropped"
        )
        out.append(
            f"  {a.override.action} {a.override.marker!r} "
            f"({len(a.text.splitlines())} lines from line {a.source_line}) from "
            f"entry at line {a.source_entry.start_line} ({dest}): {a.override.reason}"
        )
    merged = [(x, line, title) for x in e for line, title in x.sub_points]
    out += [
        "",
        (
            f"SECTION SUB-POINTS ({len(merged)} bullets merged into "
            f"{sum(bool(x.sub_points) for x in e)} sections; one that is an entry "
            "of its own goes in NEW_ENTRY_BULLETS):"
        ),
    ]
    out += [
        f"  line {line} (section at line {x.start_line}): {title[:70]!r}"
        for x, line, title in merged
    ]
    out += ["", f"NEW-ENTRY BULLETS ({len(NEW_ENTRY_BULLETS)}):"]
    out += [
        f"  line {x.start_line}: {x.title[:70]!r}: {reason}"
        for prefix, reason in NEW_ENTRY_BULLETS
        for x in _listed(e, prefix)
    ]
    out += [
        "",
        f"SUSPECTS ({len(result.suspects)}, for the reviewer to add or reject):",
    ]
    out += [f"  {s}" for s in result.suspects]
    overridden = [x for x in e if x.override_reason]
    out += ["", f"STATUS OVERRIDES ({len(overridden)}):"]
    out += [
        f"  line {x.start_line}: {x.derived_status} -> {x.status}: "
        f"{x.title[:70]!r}: {x.override_reason}"
        for x in overridden
    ]
    worded = [x for x in e if x.status_unclear or x.status_note]
    out += [
        "",
        (
            f"STATUS: {sum(x.status == 'open' for x in e)} open, "
            f"{sum(x.status == 'decided' for x in e)} decided; "
            f"{sum(bool(x.status_unclear) for x in e)} UNCLEAR, defaulted to open. "
            f"Every entry with open wording ({len(worded)}):"
        ),
    ]
    out += [
        f"  line {x.start_line}: {x.status} "
        f"({'UNCLEAR: ' + x.status_unclear if x.status_unclear else x.status_note}): "
        f"{x.title[:70]!r}"
        for x in worded
    ]
    differs = [x for x in e if x.status != x.title_status]
    out += [
        "",
        f"TITLE DISAGREEMENTS ({len(differs)}, status differs from the title alone; hand check):",
    ]
    out += [
        f"  line {x.start_line}: {x.title_status} -> {x.status} "
        f"({x.wording}): {x.title[:70]!r}"
        for x in differs
    ]
    blamed = [x for x in e if x.date_source != "title"]
    out += [
        "",
        f"DATES: {len(e) - len(blamed)} from the title; {len(blamed)} from blame:",
    ]
    out += [
        f"  line {x.start_line}: {x.date} ({x.date_source}): {x.title[:60]!r}"
        for x in blamed
    ]
    if links is not None:
        out += [
            "",
            f"LINKS: {links[0]} links into decisions.md headings; {len(links[1])} unmapped",
        ]
        out += [f"  {m}" for m in links[1]]
    out += ["", f"LINK TARGETS: {len(result.rewrites)} rewritten with a '../' prefix"]
    out += [
        f"  {len(unresolved)} did not resolve before the migration either:",
        *[f"    {u}" for u in unresolved],
    ]
    out += ["", "VERIFY: " + ("ok" if not problems else "FAILED")]
    out += [f"  {p}" for p in problems]
    return "\n".join(out)


@app.command()
def main(
    source: Annotated[Path, typer.Argument(help="docs/decisions.md to split.")],
    target: Annotated[Path, typer.Argument(help="Output directory; must be empty.")],
    mapping: Annotated[
        Path | None, typer.Option(help="Mapping file; default next to TARGET.")
    ] = None,
    seed: Annotated[int | None, typer.Option(help="Seed for repeatable ids.")] = None,
    repo_root: Annotated[
        Path | None,
        typer.Option(help="Also check every link into decisions.md headings here."),
    ] = None,
) -> None:
    """Split decisions.md into per-entry files in TARGET; print the review report."""
    if target.exists() and any(target.iterdir()):
        typer.echo(f"{target} is not empty; refusing to write into it", err=True)
        raise typer.Exit(2)
    text = source.read_text(encoding="utf-8")
    try:
        result = migrate(
            text,
            git_blame_dates(source, text),
            rng=random.Random(seed) if seed is not None else None,
        )
    except BlameUnavailable as exc:
        typer.echo(f"blame dates unavailable: {exc}", err=True)
        raise typer.Exit(2) from exc
    write_entries(target, result.entries)
    mapping_path = mapping or target.resolve().parent / f"{target.name}-mapping.json"
    mapping_path.write_text(
        json.dumps(result.mapping, indent=2) + "\n", encoding="utf-8"
    )
    problems = verify(target, result)
    links = unmapped_links(repo_root, result.mapping) if repo_root else None
    unresolved = unresolved_rewrites(result.rewrites, source.absolute().parent)
    typer.echo(render_report(result, problems, links, unresolved))
    raise typer.Exit(1 if problems or (links and links[1]) else 0)


if __name__ == "__main__":
    app()
