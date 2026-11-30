---
id: 1nltb
date: 2026-07-20
status: decided
supersedes: []
related: []
---
- **Markdown editing — open items parked in [editing.md](../editing.md).** `docs/editing.md`
  (`lode-ev5j`) records the shipped markdown-editing surface but leaves the following unresolved,
  pointered here so a decisions.md sweep surfaces them. Ownership differs per item — only the first
  has a ticket:
  1. **Lint linter choice** — hand-rolled rules vs. `pymarkdownlnt` vs. something else, plus the
     range-granularity question it forces. **Owned by `lode-o7pf`**, which makes this call before
     building anything. See
     [editing.md — Inline lint squiggles, deferred](../editing.md#inline-lint-squiggles--deferred-not-built-see-lode-o7pf).

     **Update (lode-o7pf.1, 2026-11-27):** both halves of item 1 are decided — hand-rolled rules, and
     each rule returns explicit `[start, end)` character ranges on its line, which settles range
     granularity. They are rendered by a `TextArea.get_line` override; the design is recorded, not
     yet built. Four questions about how individual rules behave were raised at review and are open,
     owned by `lode-kgg0h`. See
     [editing.md — Inline lint squiggles](../editing.md#inline-lint-squiggles--get_line-underlines-see-lode-o7pf).
  2. **Whether a custom `.scm` injection query ever ships** to reach inline colouring (emphasis,
     strong, inline code, inline links) — currently block-level only. **Unowned; leaning no** — it
     means hand-building an injection subsystem against Textual's private highlight path, the same
     fragility class this epic already refused. See
     [editing.md — Live syntax colouring](../editing.md#live-syntax-colouring--block-level-only-on-four-screens).
  3. **Re-open condition for mouse-clickable links** — not a live question: the concession
     *stands*, and only the grounds for revisiting it are open. Unowned. Any reconsideration must
     start from a real-terminal OSC-8/click test rather than the original "provably inert" framing.
     See [editing.md — Mouse-clickable links: conceded](../editing.md#mouse-clickable-links-conceded-in-favour-of-a-keyboard-binding).

