---
id: co5by
date: 2026-11-21
status: decided
supersedes: []
related: []
---
## A detached `lode-ucpu` Update stays where the union merge put it (decided, lode-tikr)

Maintainer ruling 2026-11-21. `lode-ucpu`'s Update sits under the `lode-sflg` `##` section, the
second of two that `lode-1pnt` appended at EOF, instead of on the `lode-vlok` entry it answers:
`/land`'s union merge placed it after them (incident: `MISTAKES.md`, 2026-11-21). Three rulings.
**The detached Update:** leave it; `lode-smpk`'s pointer Update on the `lode-vlok` entry is the
repair. No verbatim move past `check-decisions-no-silent-rewrite.sh`, which exits 1 on a move.
**A repeat:** the detachment is recorded as a third union-driver failure mode in an Update on the
`lode-4jtc.1` entry, and the merging stages get a by-hand check (`lode-l8b7`); no post-merge gate.
**The `##` headings:** fix the attribution in the docs index's chunker, so that entries after a
`##` heading in this file are not all attributed to that heading (`lode-skv8`); the log stays
append-only. The ruling names `scripts/docs_index_query.py`; the chunker it loads is
`scripts/docs_index_chunker.py`. Decision only; the builds are `lode-l8b7` and `lode-skv8`.
  - **Update (lode-pqhhx, 2026-11-27, maintainer):** "leave it" is superseded for one case only,
    the migration of this file to one file per entry (epic `lode-ebayj`). The migration moves
    `lode-ucpu`'s Update to the entry it answers (`lode-vlok`), through a row in the override
    table of `scripts/migrate_decisions.py` (`lode-ebayj.8`). The reason recorded with the
    ruling: the guard that "leave it" rested on does not apply to a one-time migration. Read in
    the guard at review: `check-decisions-no-silent-rewrite.sh` diffs `docs/decisions.md` and
    nothing else, and the cutover (`lode-ebayj.4`) is to remove that file. By the same ruling
    `lode-smpk`'s pointer Update under the `lode-sflg` heading is kept word for word, so in the
    migrated files its "the `lode-ucpu` Update above" has no such Update above it. Wording by
    the `lode-ebayj.8` reviewer, 2026-11-28.

