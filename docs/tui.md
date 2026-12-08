# lode — TUI layout conventions

One page for layout rules that keep a screen's content inside the space it has — vertically (not
running past the docked Footer) and horizontally (fitting the minimum terminal width). Expected to
grow as more screens land (`lode-l38d`'s UX-polish round and beyond) — kept short on purpose so
later conventions have room. See [keybindings.md](keybindings.md) for the companion keymap doc.

## Every middle panel needs an explicit height (`lode-efn2`)

lode's screens follow one shape: `Header()` / one or more middle panels / `Footer()`. Header and
Footer are docked, so they always hold their rows; the question is only ever what the middle does
when its content outgrows the terminal. If a middle panel ends up unbounded, the overflow runs
**past the docked Footer and becomes unreachable** — not scrolled-away. `Screen.max_scroll_y`
stays `0` throughout and none of the containers in play are scroll containers (`Vertical` defaults
to `overflow: hidden`), so there is no scrollbar to reach for. This bit two DataTables
(`#browse-table`/`lode-juz8.2`, `#config-knobs`/`lode-l38d.2`), each surfacing as its own bug
report because nothing forced the next screen's author to remember the rule.

**A widget's own `max-height: 100%` is not enough, and this is the subtle part.** `DataTable`'s
`DEFAULT_CSS` is `height: auto; max-height: 100%`, but that `100%` resolves against the **parent's
height** — *not* against the space left over after the parent's other children. So it self-bounds
only when the table is its parent's sole space-consuming child. `#config-knobs` shares a `Vertical`
with a 7-row `Static` and still claims the Vertical's full height, overshooting the Footer by
exactly those 7 rows; `#browse-table` is a direct child of its Screen but has a non-docked `Input`
sibling, which the full-height table pushes below the fold.

**The fix is always the same shape:** cap the panel to the space *remaining* after its siblings
(`height: 1fr`) — which is precisely what `max-height: 100%` fails to do — so it scrolls its *own*
content internally instead of running off-screen. `DataTable` is a `ScrollView`, so `1fr` is enough
on its own for a table.

**`DataTable` gets this structurally, for free.** [`lode.tcss`](../src/lode/tui/lode.tcss) carries
a blanket `DataTable { height: 1fr; }` rule — every table in the app is bounded without its
author adding a per-id rule. A screen whose table genuinely needs different sizing (e.g.
`#tags-tag-list`, capped to `30%` so the notes list below it keeps most of the space) still adds
its own per-id override; CSS specificity (`#id` beats element) means the override always wins
regardless of rule order (verified: `#tags-tag-list` still resolves to `30%` even though the
blanket rule appears *later* in the file).

Two tables — `version-history-table` and `external-picker-table` — were covered by that blanket
rule without ever having been broken: each is its Screen's sole non-docked child, so
`max-height: 100%` already bounded it exactly. `lode-efn2` was filed believing otherwise; measuring
it at six terminal sizes showed no overflow with or without a rule. They are bounded explicitly now
for uniformity and to survive a future restructure, not because they were buggy.

**For anything else, check the widget's own `DEFAULT_CSS` height before assuming it needs a rule.**
Most Textual containers already default to `1fr` and self-bound with no help from us — measured
against textual 8.2.8:

| Widget | `DEFAULT_CSS` height | Self-bounds? |
|---|---|---|
| `Vertical`, `VerticalScroll`, `TextArea` | `1fr` | Yes — needs no rule |
| `DataTable` | `auto` + `max-height: 100%` | Only as its parent's sole space-consuming child |
| `ListView` | `auto` (no `max-height` at all) | **No** — more exposed than `DataTable` |
| `Static` | `auto` | No — fine while its content is short, overflows once it isn't |

So the rule is *not* "every middle panel needs an entry in `lode.tcss`" — that would add dead rules
to screens Textual already handles (`AskScreen` and `ReconcileScreen` carry no entries today and
are not bugs). The rule is: **a widget whose `DEFAULT_CSS` height is `auto` is the one to look at**,
and it is exposed once its content can outgrow the space *its siblings leave it*. When adding a new
screen or middle panel, ask: **if this panel's content outgrows the terminal, where does the
overflow go?** If the honest answer is "off the bottom, past the Footer," give it `height: 1fr` (or
an `overflow-y: auto` scroll container, if scrolling rather than a fixed pane is the right shape).

**One documented exception: `RelatedNotesPanel`** — see [its own section
below](#relatednotespanel-reserves-its-maximum-height-at-mount-lode-35nu10). Do *not* reach for
`height: 1fr` there. It is an `auto`-height `Static` sharing a `Vertical` with a `1fr` `TextArea`,
and its content arrives **asynchronously** while the user is typing, so the requirement is stronger
than "stay inside the terminal": its box must never change size *at all*, or it moves the ground
under the edit cursor. `1fr` would also clip rather than scroll — a `Static` is not a `ScrollView`,
which is exactly the distinction the `DataTable` prose above turns on. It gets a fixed reserved
height instead, pinned imperatively because the row count comes from a runtime `Settings` knob.

Guard tests for this shape assert on layout geometry, not selector text — see
`tests/test_tui_config.py::test_knob_table_scrolls_within_its_own_pane_not_the_whole_screen` and
its `tests/test_tui_browse_screen.py` siblings for the pattern: drive the screen with `run_test`,
assert `screen.max_scroll_y == 0` and the panel's own region ends at or above the Footer's row.

## The footer: a 100-column minimum, one shared widget, no bracketed keys (`lode-uczx`)

lode's minimum supported terminal width is **100 columns**. This had never been written down
anywhere before `lode-uczx` — three prior footer tickets (`lode-l38d.3`, `lode-3rvw`, `lode-3aen`)
each independently measured and coded against an **80**-column assumption instead, re-derived from
a test literal because nothing in `docs/` said otherwise. Design facts belong in `docs/`
(`CLAUDE.md`), so it is recorded here: **when sizing a screen's footer (or any other width-
sensitive layout), 100 columns is the bound to design against, not 80.**

**One shared footer widget, not a call site per screen each managing its own flags.** Every
footer-bearing screen composes `lode.tui.widgets.lode_footer.LodeFooter` — a ~4-line `Footer` subclass
that bakes in `compact=True, show_command_palette=False` — instead of calling Textual's stock
`Footer()` directly. Before `lode-uczx`, only two of the ten **footer-bearing** screens
(`BrowseScreen`, `CaptureScreen`) passed those two flags explicitly, because each had independently
hit an overflow bug and fixed it locally; the other eight stayed bare. That is drift-by-default: a
new screen that forgets the flags regresses silently, which is exactly how `CaptureScreen` — the
app's own default/landing screen — clipped past `BrowseScreen`'s fix undetected (`lode-3rvw`).
`LodeFooter` is the one seam for any future footer-wide style change; a screen never repeats the
flags itself.

**That "ten" counts footers, not screens** — `lode-uczx` converted ten `yield Footer()` call sites
that lived in only six modules at the time (`browse.py` alone held five). The module tree has grown
a lot since: **15** screen modules live under `src/lode/tui/screens/` today (excluding `__init__`
and underscore-prefixed leaf modules). Almost all of that growth is the one-Screen-per-module split
(`docs/conventions.md`) unpacking `browse.py` and `capture.py`, not new screens — the screen count
itself went 14 → 15. The footer-bearing count is now **eleven** — `lode-ev5j.3` moved
`SnapshotViewerScreen` from bare to footer-bearing (see the rule just below) — and the other **four**
are modals that stay bare by design.

**Modals are footerless unless they carry standing actions (`lode-ev5j.3`).** A modal that is a
transient glance-and-dismiss popup — a confirm dialog or an inline picker/detail view
(`DiscardConfirmScreen`, `DeleteConfirmScreen`, `EnrichmentModalScreen`, `RelatedNoteModalScreen`) —
stays footerless on purpose: it has no standing, discoverable action worth a permanent on-screen
reminder. A modal earns a footer once it carries real, standing actions with nowhere else to show
them. `SnapshotViewerScreen` is the precedent: it already had two such actions (`Back`, `Toggle raw
HTML`) with no footer to list them in; once a third binding (open-link-under-cursor,
`lode-ev5j.3`) needed the same on-screen discoverability its sibling screens (`edit.py`,
`version_view.py`) already gave it, the gap became a blocker rather than a pre-existing quirk to
leave alone, so it was closed rather than deferred. When adding a new modal, ask the same question:
does it have a standing action worth keeping visible, or is it a glance-and-dismiss popup? The
latter stays bare.

Both of those flags are load-bearing at the 100-column bound, and neither is the same lever as
per-screen footer priority (`show=False` on a `Binding`, below): `compact=True` only trims Textual's
per-entry padding, and `show_command_palette=False` drops only the footer's auto-added "^p palette"
icon — `ctrl+p` still opens the palette (verified), and the palette was never one of lode's declared
`BINDINGS`. Measured costs of dropping either, plus the tests that enforce it, are in
[`lode.tui.widgets.lode_footer`](../src/lode/tui/widgets/lode_footer.py)'s docstring.

### The footer is a hint surface, not the complete binding contract (`lode-2bt3.3`)

**The footer lists a screen's *most-used* bindings, legibly labelled — it does not enumerate every
live binding.** That is a deliberate redefinition, not the original design: every footer-bearing
screen once showed every one of its own bindings, full stop, because the footer was the *only* place
a binding could be discovered — hiding one would have made it invisible, full stop. `lode-l38d.3`
ruled out `Binding(show=False)` on exactly that ground, and every footer ticket since held to it.

**That ground is gone as of `lode-2bt3.2`.** The in-app keybinding help overlay (`Ctrl+_`/`?`,
`src/lode/tui/screens/help.py`) lists every binding on the active screen plus the App-level ones,
`show=False` entries included — its own anti-drift test (`tests/test_tui_help_screen.py`) pins that
the listing is derived from the live `Binding` objects, not a parallel list that can drift. A binding
hidden from the footer is therefore still real, still documented, and one keypress away — the
overlay is the complete binding contract now; the footer is a hint, sized to the terminal's 100-column
floor, of the bindings a screen expects to be reached for most often.

**The abbreviate-an-existing-label pattern is retired.** For three tickets running
(`lode-uczx`/`lode-ev5j.3`/`lode-11io`), the way a screen paid for a new App-level binding's ~7-column
footer-wide cost was shortening one of its own labels — `"View content"` → `"View"`, `"Related"` →
`"Rel"`, `"History"` → `"Hist"`, `"Insp"`/`"Del"`/`"Exp"` before that. It worked, and it was also
strictly a stopgap: each round left the labels a little less legible and the next ticket a little
less room, with no floor except "however short a word can get and still be a word." `lode-2bt3.3`
spends the recovered budget paying those abbreviations *back* (`"Rel"` → `"Related"`, `"Hist"` →
`"History"`, `"S"` → `"Quick"` (relabelled again to `"Search"` once `lode-wdm0` left one search on
the screen), `"View"` → `"View content"` on `BrowseScreen`/`EditScreen`) rather
than shortening further, and the mechanism that pays for new bindings going forward is per-screen
priority, not the next abbreviation: **a screen that needs to make room for a new binding hides its
least-needed existing entry (`Binding(show=False)`) rather than truncating a label.** Do not
reintroduce label-shortening as a width lever — reach for `show=False` instead, and record which
entry was hidden and why (least-needed, not merely smallest) at the `BINDINGS` declaration site.

**Choosing what to hide is a judgment call per screen, not a formula.** `lode-2bt3.3`'s two worked
examples: `BrowseScreen` hides `"Expand"` (`toggle_summary`) — a reversible, non-destructive display
toggle, learned once and rarely revisited, unlike Inspect/Delete/Find/Quick — as those labels read at
the time; `lode-wdm0` has since retired the `"Find"` scan search on `slash` outright and relabelled
the surviving BM25 search `"Search"`, so the live set is Inspect/Delete/Search — which sit on the
primary read/search/delete path every session.
`EditScreen` hides `"View content"` (view externally-retrieved
content) and `"Link"` (open URL under cursor) — both apply only to a subset of notes (an
externally-sourced note; a note whose cursor sits on a URL), not to every note this screen edits, unlike
Save/Back/Related/History/Inspect/Ask. Full reasoning and the measured column counts:
`docs/keybindings.md`'s "Per-screen footer priority" section, and the `BINDINGS` block comments in
`src/lode/tui/screens/browse.py` / `edit.py`.

**An App-level binding is judged against the tightest screen, and which screen that is can change.**
`"Cfg"` stayed abbreviated through `lode-uczx`/`lode-11io` because `EditScreen` was the tightest
footer; `lode-2bt3.3` re-measured it and found `EditScreen` now has slack (its own hides recovered
more than restoring "Related"/"History" spent) while `BrowseScreen` — after paying for its own
un-abbreviation — is the new tightest: swapping in `"Config"` lands `BrowseScreen` at exactly 100/100
with `show_horizontal_scrollbar` flipping `True`. `"Cfg"` stays abbreviated. A future ticket
restoring it must re-measure the *current* tightest screen, not assume it's still `EditScreen`.

**"Judged against the tightest screen" is mechanical, not asserted (`lode-2rv2`).** Before this
ticket, only three of the eleven footer-bearing screens (Capture/Browse/Edit) carried a hand-copied
100-column footer-width test; the other eight could silently overflow the day the next App-level
binding landed, with the next change re-measuring by hand and trusting a comment.
`tests/test_tui_footer_width_corpus.py` closes that gap: it *derives* the footer-bearing screen set
by walking `lode.tui.screens` for the modules that import `LodeFooter`, then parametrizes the
100-column/no-`show_horizontal_scrollbar` assertion over every screen it finds — so "which screen is
tightest" is read off that scan's output, not claimed in prose. A new screen joins the corpus with no
edit to the gate, and a screen the gate cannot yet build fails it loudly rather than being silently
unscanned. The three original per-screen footer tests keep only their `descriptions` pins, which a
generic scan cannot derive; the width half is now the corpus scan's job. Change a footer label and
let that file, not this paragraph, tell you what it cost.

**`LodeFooter` itself needed no change.** Textual's stock `Footer` already honours a `Binding`'s
`show=` flag; per-screen priority is entirely a matter of which `BINDINGS` entries in each screen
module carry it, not anything the shared footer widget does.

**What the 100-column footer tests now assert.** Before this ticket, "every binding visible" was the
only honest assertion a footer test could make, because a hidden binding really would have been
undiscoverable. Now that a hidden binding is guaranteed reachable via the overlay
(`tests/test_tui_help_screen.py`'s anti-drift gate, parametrized over every screen that hides
anything — `BrowseScreen` and `EditScreen` today), `tests/test_tui_browse_screen.py`'s Browse/Edit
footer tests assert instead
that every **shown** binding fits in 100 columns without `show_horizontal_scrollbar` — renamed
`..._with_every_shown_binding_visible` to say so — and rely on the anti-drift gate, not a duplicate
per-screen assertion, to guarantee every hidden one stays reachable. **A screen that starts hiding
a binding must be added to that gate's parametrize list in the same diff** — the delegation above is
only honest for screens the gate actually visits.

Rejected alternatives, so the question isn't reopened:

- **Central CSS in `lode.tcss`** targeting Textual's internal compact/command-palette classes
  (`.-compact`, `.-command-palette`): at the 100-column bound this genuinely fits too, but the
  leading dash marks those classes as Textual-*internal*, not public API — a Textual upgrade could
  silently revert the look. `LodeFooter` uses only `Footer`'s public `__init__` parameters instead.
- **Repeating the two flags at each call site:** works, but is the drift-by-default `LodeFooter`
  exists to close.

**The bracketed-key style (`[d]elete`, `[i]nspect`, `E[x]pand`) is ruled out, permanently.** It
needs the binding's key letter to literally appear inside its own description, which only
single-letter bindings have — counted across the app's real binding set: `BrowseScreen` has 4 of 6
(`i`/`v`/`d`/`x`; not `escape`/`slash` — the progressive summary-scan search formerly on `slash`
(`lode-olmi.4`) is retired (`lode-wdm0`), and `question_mark`/search-backward retired earlier
(`lode-2bt3.1`)),
`ReconcileScreen` has 2 of 2 (`r`/`d`), and every other screen (`CaptureScreen`, `EditScreen`, `ConfigScreen`, `AskScreen`, `TagsScreen`,
`VersionHistoryScreen`, `VersionViewScreen`, `ExternalPickerScreen`) has **zero** — all `ctrl+`
combos or `escape`, per the no-function-key / no-bare-printable-key-on-an-editable-widget policy
`docs/keybindings.md` documents. Styling only the ~7 bindings out of ~40 that qualify would leave
two visual idioms in one footer bar — *more* drift than a plain, uniform description list, which is
the exact bug the shared `LodeFooter` widget exists to eliminate. Do not reopen this a fourth time.

## Capture screen: Ctrl+S is "Save & New," never "Save & Browse" (`lode-bsmc`)

`CaptureScreen`'s consolidated Ctrl+S (`docs/keybindings.md`) saves and resets the buffer for a
fresh note, staying on the capture screen — it deliberately does **not** navigate to Browse.
Considered and rejected: landing on Browse after a save makes the just-saved note feel like an
*incomplete task* (as if it weren't really saved), turning "remember to look at it later" into an
easily-overlooked step. Staying put and clearing the buffer gives clean closure instead — the task
is done, so do the next thing right here. Don't re-litigate this.

## Settling TUI tests under load: predicate wait vs. keystroke drain, one home in conftest (`lode-lcju`)

Two tickets (`lode-64jn`, `lode-9y68`) independently hit the same root cause — a flaky TUI test
under real machine load (several agents gating at once) — and independently invented two different
settle helpers, in two different test files, neither referencing the other. Neither lived in
`tests/conftest.py`, which had no pilot/settle helper at all. That is the exact failure this
section exists to close: the next TUI test author must find one documented rule and one home, not
grep two contradictory docstrings and invent a third dialect.

**The mechanism (verified against Textual 8.2.8's source, not guessed).** Everything below flows
from one fact: `textual._wait.wait_for_idle` decides "idle" by comparing this process's own CPU
time (`time.process_time()`) against wall-clock time (`time.monotonic()`). A process that is
merely *starved of scheduler timeslices* — which this machine legitimately causes, running several
concurrent `nox -s tests` invocations at once — advances its own CPU time slowly regardless of
whether the screen transition or keystroke cascade it's supposed to be waiting for has actually
finished, and the heuristic misreads that starvation as idleness. It is the **only** load-sensitive
element anywhere in the pilot press/pause path:

- `pilot.press(*keys)` is `App._press_keys(keys)` (paces *between* keystrokes using
  `wait_for_idle()` alone — no message-count check) **then one** `_wait_for_screen()` (a real
  message-count drain) at the very end. So a multi-key `press()` can dispatch a later key while an
  earlier key's reactive cascade is still in flight; only the very last key gets a real drain.
- `pilot.pause()` is `_wait_for_screen()` (a message-count drain) **plus** `wait_for_idle(0)` (the
  heuristic).
- `_wait_for_screen()` is a **barrier, not a clock heuristic** — so OS starvation cannot defeat it,
  only make it wait longer. It snapshots `app.screen` and its child list **once, up front**, posts
  one `call_later` sentinel to each child, and awaits a counter reaching zero (30s timeout). It
  reads no pending-message *count*: a sentinel arrives behind everything already queued on that
  child, so draining it proves those messages were processed. What that does *not* cover is a
  message enqueued **after** its child's sentinel already ran (a delayed side effect of processing
  an earlier one), or a child that did not exist when the list was snapshotted. Note this is why
  *repeating* a drain is not a general fix: a second barrier has the same shape as the first.
- **asyncio's ready-queue ordering is *not* perturbed by OS starvation** — starvation slows the
  whole event loop uniformly; it does not reorder callbacks relative to each other. This is the
  fact that separates a real settle fix from a placebo: a drain added to fix a *reordering* race
  reorders nothing, because starvation never disorders anything to begin with. Only a fix that
  targets `wait_for_idle`'s wall-clock-vs-CPU-time comparison addresses the actual mechanism.

**The rule — two sanctioned patterns, chosen by what's being waited for, not by preference:**

1. **A precondition** ("the screen has transitioned," "the new screen has finished composing") →
   `_wait_until(predicate, description, timeout=...)` (`tests/conftest.py`): polls a real condition
   via `asyncio.sleep`, bounded by a wall-clock `timeout`, and fails loudly — a real
   `AssertionError` naming which condition hung — if it's never met. This is **strictly stronger**
   than a fixed drain count for a precondition: it waits exactly as long as needed and reports
   loudly when that's insufficient, where a fixed count of drains neither waits longer under worse
   load nor reports anything when it fails to be enough.

   **Forbidden use:** never write the predicate in terms of the test's own expected value —
   `_wait_until(lambda: table.cursor_row == 2, ...)` bakes the assertion into the wait, which is
   the retry-on-assertion antipattern (masks a real bug as a slow-to-settle one, and a wrong final
   value just times out instead of failing where it happens). `_wait_until` is for **preconditions
   the test needs before it can act or assert**, never for the value the assertion itself checks.

2. **A stateful, read-back keystroke cascade** (a later keystroke's behavior depends on state an
   earlier keystroke's cascade produced — e.g. the BM25 quick search, where each keystroke's
   `_reload_rows` reads the table's current cursor row before rebuilding it against the newly
   narrowed rows) → `_press_and_settle(pilot, *keys)`
   (`tests/conftest.py`): presses one key at a time via `pilot.press(key)` (whose own trailing
   `_wait_for_screen()` is a real drain, not the CPU heuristic), so every keystroke is fully settled
   before the next is dispatched. This is the case `_wait_until` cannot cover: the correct wait
   *is* the assertion's own precondition ("has the previous key's cascade landed"), and expressing
   that as a predicate would mean polling for the exact cursor position the test is about to assert
   on — the forbidden case above. A plain multi-key `pilot.press("down", "down", "down")` remains
   fine and is deliberately left alone elsewhere in the suite: cursor moves like that are
   order-preserving with no read-back dependency between keys, and `press()`'s own trailing drain
   already covers the final read.

**One home: `tests/conftest.py`.** Both helpers now live there — the two rival originals
(`tests/test_tui_reconcile_screen.py`'s `_wait_until` from `lode-64jn`, and
`tests/test_tui_browse_screen.py`'s `_press_and_settle` from `lode-9y68`) were moved verbatim, with
their docstrings updated to point at this section instead of restating the mechanism locally. A
screen-specific predicate like `_reconcile_ready` (checks `isinstance(app.screen, ReconcileScreen)`
before reading a screen-specific widget id) stays local to its own test file — it isn't a generic
settle primitive, just a predicate a test hands to `_wait_until`.

**Out of scope, deliberately:** converting the suite's ~90 remaining bare `pilot.pause()` call
sites to one of these helpers. Most are simple, order-independent waits (a single keystroke, or a
cursor move with no read-back dependency) that `pilot.press()`'s own trailing drain already covers
correctly; forcing every site onto `_wait_until`/`_press_and_settle` would add ceremony with no
mechanism behind it. Reach for one of the two helpers above only when a test hits the actual
load-dependent failure mode this section describes.

**Resize tests (`lode-u54yv`).** `pilot.resize_terminal()` is not settled by its own trailing
`pause()`. Traced in Textual 8.2.8: `App._on_resize` holds the event behind a 1/120 s debounce
timer before posting it to the screen, and `pause()` drains queued messages but not pending timers,
so under load the screen's `on_resize` can run after the test has already read the table
(reproduced by stretching that timer to 0.5 s, and once in 400 unpatched runs at load ~270). The
screen's own `on_resize` also runs *before* that dispatch's layout pass (subclass handlers come
first in the MRO walk), so it reads the old widget sizes. The layout pass then widens the widgets
and queues a second `Resize` on the screen, and a reload that depends on a widget's width (the tags
grid) only builds the new layout on that second one. The precondition to wait for is therefore
"the widget is laid out at the new size" — `_wait_until(lambda: table.size.width > old_width,
..., timeout=30)` (flip the comparison for a shrink) — followed by one `pilot.pause()`, whose
barrier drains the queued second `Resize`. The width is a precondition, not an asserted value. The
30 s budget matches `_wait_for_screen`'s own; the 5 s default is tight on a machine at load ~270,
where the browse resize test's setup alone was measured at 31 s.

## RelatedNotesPanel reserves its maximum height at mount (`lode-35nu.10`)

`RelatedNotesPanel` composes into a `Vertical` alongside the body `TextArea`, whose height is `1fr`.
`Static`'s own `DEFAULT_CSS` height is `auto` and Textual sizes `auto` siblings *before* handing the
remainder to a `1fr` sibling — so every time a passive pass rendered *more* related notes than the
last one, the panel's auto height grew on the next layout pass and took rows away from the
already-laid-out `TextArea`, pushing the line the edit cursor was resting on out of view. The
related-notes list is asynchronous and non-user-initiated: it must never move the ground under an
active edit.

The fix is `RelatedNotesPanel.on_mount` pinning `self.styles.height` to the panel's **maximum
possible** size, before any pass has rendered anything, so content growth is invisible to layout.
Three components, all named in the module (`_HEADER_ROWS`, `_FOCUS_BORDER_ROWS`):

- `settings.related_notes_limit` — the most note lines a pass can ever render.
- **+1** header row (`"Related notes:"`).
- **+2** border rows. `lode.tcss`'s `RelatedNotesPanel:focus` rule draws a `round` border once Ctrl+F
  moves focus onto the panel (`lode-olmi.9`), and Textual's default `box-sizing` is `border-box`, so
  a *fixed* height counts that border inside the box. Reserving only the note lines and the header
  keeps the box stable but silently clips the last two related notes exactly while the panel is
  focused — i.e. exactly while Up/Down can step the selection cursor onto them.

A fixed reservation is only *correct* while the panel's rendered height is predictable, and one note
line is not inherently one row. A rendered line is `"· <age> — <snippet>"` and `related.py` truncates
every snippet to `_SNIPPET_CHARS` (80), so at the default 80-column width a full-length snippet
overruns the panel and **wraps to two rows**. Under wrapping the arithmetic above is optimistic
rather than exact, and because a `Static` does not scroll, the overflow is not merely ugly — the tail
of the list is simply *not on screen*: measured by driving the real app at 80x24 with five
full-length snippets, three of five notes were visible unfocused and two of five focused, while
Ctrl+F Up/Down would still happily step the selection cursor onto an invisible row. That defeats the
panel's entire purpose, so the reservation is paired with a constraint that makes it exact:

```css
RelatedNotesPanel {
    text-wrap: nowrap;
    text-overflow: ellipsis;
}
```

**Every note now occupies exactly one row, at any width**, which is what turns `limit + 1 + 2` from
an estimate into a guarantee. The cost is the snippet's tail, replaced by an ellipsis on a narrow
terminal — accepted deliberately, because the snippet is *already* an arbitrary 80-character
truncation of the passage, so nothing complete was being shown in the first place. (Two alternatives
were rejected: shortening `_SNIPPET_CHARS` gets the same one-row property but perturbs a tuned
display constant with a wider blast radius; reserving the two-rows-per-note worst case is complete
but permanently spends ~13 of a 24-row terminal on the panel, plausibly worse than the original bug;
and making the panel *scroll* its own overflow — the shape §1 above would otherwise point you at,
which would make the reservation merely need to be big enough rather than exact and would cost no
snippet text — requires the panel to stop being a `Static`, since a `Static` is not a `ScrollView`.
That last one is the only rejection that is about cost rather than correctness, and it is the one to
revisit if the ellipsis ever proves too lossy in practice.)

**This couples `related_notes_panel.py` to `lode.tcss` in two directions.** Changing the `:focus`
border, or giving the panel a border/padding in its unfocused state, changes how many rows the box
spends on chrome and requires updating `_FOCUS_BORDER_ROWS` with it; and dropping the `nowrap` rule
silently returns the reservation to being optimistic. With both in place the knowable cost of the
reservation is two blank rows below the notes while the panel is unfocused, plus an ellipsized
snippet tail — that is the accepted price of never displacing the cursor while keeping every note
reachable. The height cannot live in `lode.tcss` instead: it depends on a runtime config knob, and
TCSS cannot read `Settings`.

## RelatedNotesPanel's background pass: the straggler is tolerated, not joined (`lode-du4p`)

`RelatedNotesPanel._search_related` runs its work as `await asyncio.to_thread(find_related_notes,
...)` on the loop's shared default executor. `RelatedNotesPanel.on_unmount` cancels the awaiting
coroutine (`lode-ivu`: `_cancel_related_pass()` stops the debounce timer and calls
`workers.cancel_group(self, "related-notes")`), but `asyncio.to_thread` work is not cancellable —
the OS thread already running `find_related_notes` inside the default `ThreadPoolExecutor` keeps
running to completion regardless, on its own schedule, with nothing in the panel left to wait on
it. `lode-du4p` was filed on the premise that this makes the pass a cross-test contamination
hazard: a pass armed by one test could still be running, touching that test's own torn-down
`tmp_path` (DB + LanceDB paths under `$LODE_HOME`), when a later test starts.

**The premise was refuted by measurement, not accepted at face value.** Every TUI test in this
suite drives the app via a synchronous `def test_...` calling `asyncio.run(_drive())` — there is no
`pytest-asyncio` and no `async def test_` anywhere in `tests/`. `asyncio.run()`'s `Runner.close()`
awaits `loop.shutdown_default_executor()` on the way out, which joins every thread the default
executor is still running (bounded by `asyncio.constants.THREAD_JOIN_TIMEOUT`, 300s on 3.14 — a
thread still running past that is abandoned with a loud `RuntimeWarning`, so the join is never
silently skipped). Measured directly (Python 3.14.5, this repo): an `asyncio.to_thread`
task cancelled mid-flight is still `finished=False` immediately after the cancel, but
`finished=True` once `asyncio.run()` has returned, with zero surviving non-main threads. So a pass
armed by one test's `asyncio.run()` call cannot in fact outlive that call — the straggler class this
ticket was filed to close was already closed, by `Runner.close()`, before this ticket existed.
`tests/conftest.py`'s lode-sx17 straggler-misattribution paragraph is intentionally left as-is by
this decision (see its own text): the general backstop it describes covers any *other*
straggler-producing worker, and stays accurate independent of this specific source.

**A product-side fix was built, measured, and reverted — the numbers are why.** A prior pass at
this ticket gave `RelatedNotesPanel` a private single-worker
`concurrent.futures.ThreadPoolExecutor`, with `on_unmount` doing a synchronous, **unbounded**
`concurrent.futures.wait()` on the in-flight future after cancelling the coroutine side — turning an
escaped thread into a bounded (if slow) teardown. Measured on that branch:

- `_cancel_related_pass` is not reached only from `on_unmount`: `reset()` (Ctrl+S, "Save & New") and
  `update_draft("")` (an emptied draft, e.g. select-all-delete while typing). Both are mid-session,
  event-loop-thread paths, not teardown. Measured: a 600ms stand-in pass blocked the event loop
  514ms via `reset()` and 493ms via `update_draft("")` — the whole TUI freezes for most of a pass's
  remaining duration on an ordinary interactive action.
- `on_unmount` itself fires on every screen pop, not only app exit — `EditScreen` composes the
  panel and is popped on Escape, on the discard-confirm answers, and on reconcile, with the app
  still fully live. Measured: a 1000ms stand-in pass blocked the event loop 980ms on an `EditScreen`
  pop, terminal still in raw mode, un-interruptible (Ctrl+C arrives as a keystroke, not `SIGINT`,
  while the loop is blocked).
- The justification written for making that join unbounded — "`find_related_notes` is local-only
  work, no network call since `lode-7ypf`/`lode-sx17`" — is false in production. `lode-7ypf` and
  `lode-sx17` closed that reach in **tests only** (an autouse offline embedder stub plus an offline
  env var, both in `tests/conftest.py`). Production still reaches HuggingFace: on a cold
  `$LODE_HOME/models/` cache, `find_related_notes → embed_query → FastEmbedEmbedder._load()`
  downloads the pinned `nomic-ai/nomic-embed-text-v1.5` ONNX weights (hundreds of MB). So the
  unbounded join's worst case is minutes, on the quit path and on every `EditScreen` exit, on a
  fresh install — see `lode-06p2`, filed against that branch and dissolved (closed) once the branch
  was reverted, since with no join there is no residual left to bound.

**Decision: tolerate the straggler.** No product-side join. `_search_related` stays exactly as it
is on trunk — `await asyncio.to_thread(find_related_notes, ...)` on the shared default executor —
and `on_unmount` keeps `lode-ivu`'s cancel with no join added. Every join shape considered imposed
the measured costs above to guard against a hazard the refutation above already closes. The
cold-cache download itself is unaffected either way — it happens on the background pass, where it
always has, rather than on a teardown path the user is waiting on.

**What "provable" means here, given the refutation.** The ticket's acceptance bar asked to prove "a
pass armed by one test cannot still be running when a later test starts." The `Runner.close()`
measurement above establishes exactly that, per test, without any code change. A green full suite is
not the evidence (nothing failed before this decision either); the `shutdown_default_executor()`
mechanism is.

## Editor no-egress: a border colour, not a widget (`lode-pky9`)

`CaptureScreen` and `EditScreen` both show whether the note they're editing (or, on Capture, the
*pending* value the next save will seed) is withheld from cloud egress purely as a **red border**
on the body `TextArea` -- the `.no-egress-border` CSS class, defined once in `lode.tcss`
(`border: solid $error`, so it stays theme-aware rather than a hard-coded hex). This is a human
decision (2026-09-08), not a default this project would otherwise reach for: the marker costs zero
vertical space and reuses a widget both screens already render, instead of adding a status line or
badge widget. `EditScreen` additionally keeps its existing `[no-egress]` `sub_title` marker
(`lode-82wt`) -- the border is the at-a-glance cue while the cursor is in the body; the sub_title is
what a screenshot or terminal-scrollback reader without live colour still sees.

Both screens toggle the class themselves (`text_area.set_class(pending, NO_EGRESS_BORDER_CLASS)`)
at the same points they change the underlying value -- `on_mount`, the palette command's callback,
and (Capture only) the post-"Save & new" reset -- rather than the border being computed from a
reactive watcher. On `CaptureScreen` all three go through the one setter
(`_set_no_egress_pending`), so state and border cannot be updated apart. There is exactly one
value to track per screen (`EditScreen._no_egress`,
`CaptureScreen._no_egress_pending`), so a watcher would be one more moving part for no gain; a test
asserting the class matches state after each of those calls is cheaper to write and read than
threading a `reactive[bool]` through both screens for a single boolean's sake.

The **toggle itself is not a keybinding** -- see `docs/keybindings.md`'s "spent no key" note on this
ticket -- it is a `Screen.COMMANDS` entry (`lode.tui.no_egress_command.NoEgressCommandProvider`),
reachable only via the command palette (`ctrl+p`). One `Provider` class serves both screens: each
satisfies `NoEgressCommandTarget` (`no_egress_pending() -> bool`, `no_egress_toggle() -> None`), and
the provider reads/calls through that protocol rather than branching on the screen's concrete type.
The palette re-instantiates the provider fresh every time it opens, so the command's displayed text
("Mark no-egress" / "Clear no-egress") is always read live off the active screen, never stale from
a previous open.

## Ask output: prose with footnotes (`lode-sf7to.1`)

The ask result, the Ctrl+S save-as-note body and (once `lode-sf7to.3` lands) `lode ask` share one text
format, rendered by `lode.ask_render` (no `lode.tui` import):

- One prose paragraph: the surviving claims in claim order joined by a space, each followed
  verbatim by its `[n]` markers (`...format.[2]`, `...mark.[1][3]`); gated claim text is never altered.
- One number per distinct cited target (a note version or external snapshot), in first-cited order.
  `citation_targets` is the same traversal filtered to navigable targets, each entry carrying its
  footnote number. The ask screen selects footnote blocks by that same `navigable` flag, so a highlighted
  `[n]` always means footnote `n`. A target with
  no resolvable identity keeps its number, shows `version <id>` / `snapshot <id>` in place of the
  title, and is skipped by navigation.
- After a blank line, `[n] <title> · <YYYY-MM-DD>` per footnote, the date being the LOCAL date of the
  stored UTC as-of (`date unknown` when absent), then one indented `»...«` context line per distinct
  quoted span (`ask_context_chars`); one phrase cited at two places in the body is two spans. Every
  snippet always renders, so displayed text equals saved text.
- Withheld section and abstention line are unchanged.

`render_ask_blocks` returns the same output as styleable segments (prose segments carrying each
marker's number, one block per footnote); joining them reproduces the plain text exactly.

## Ask results widget: selection and focus (`lode-sf7to.2`)

`AskResults` (`widgets/ask_results.py`) renders those segments as one child widget per block
(prose, each footnote, trailer) from Rich `Text`, never markup. The selected citation is shown in
both places: its `[n]` markers are reverse-styled in the prose and its footnote carries the
`-selected` class. Up/Down move it (wrapping, skipping non-navigable footnotes) and scroll the
footnote into view, or scroll a line when nothing is selectable; Enter and Ctrl+J open it. When an answer with a navigable citation renders,
focus moves to the widget; Tab returns to the question field and PageUp/PageDown/Home/End scroll.
The old one-line "Citation [n]" status is gone, since the highlight is the affordance. Save-as-note
saves `RenderedAsk.text`, the unstyled text.

The question `Input` is disabled from submit until the answer, abstention or error renders, then
re-enabled (maintainer decision, 2026-12-08). Without that, a follow-up typed while an answer is in
flight lost focus to the results widget when the answer landed, so the rest of the typing went to
the pane and an Enter opened a citation instead of submitting. On submit, focus is cleared and the
results widget is unfocusable until the render, so neither Tab, a click, nor Textual's auto-focus on
reopening the screen hands it focus meanwhile; on render focus goes to the results widget
when a citation is navigable, otherwise back to the `Input`.

## Ask worker: any failure is a toast, never an app exit (`lode-bwbo`)

`AskScreen._ask` runs in a Textual thread worker, and an uncaught worker exception takes the whole
TUI down (`exit_on_error`). The worker therefore catches `Exception`, resets the results pane to its
placeholder, shows the message as an error toast (`markup=False`: provider messages embed bracket
groups that Textual's markup parser rejects at toast render), and logs the traceback.

**Decided: catch in the TUI (option A), not at the provider seam (option B).** The seam deliberately
leaves the Anthropic provider's non-status SDK errors raw (`anthropic.APIConnectionError` when
offline, `anthropic.APITimeoutError` when a turn itself times out): "a timeout is not a rejected
request" (`docs/configuration.md`, "`reasoning_effort` wired to `output_config.effort`";
`docs/stack.md` "Error contract" pins that the SDK status errors are the ones wrapped). Wrapping
them into `LLMProviderError` there would reverse that choice and reach past the TUI, because the
`lode ask`, `lode work` and `lode add` handlers name that class (`docs/storage.md` "Transient vs.
permanent job failures"). The job retry taxonomy there is keyed on the two credential errors only,
and stays as it is. A TUI-side catch also covers causes that are not provider errors at all (sqlite,
the vector store, the local embedder, a rendering fault), and a crash could lose unsaved data. The
CLI still prints a traceback for a raw SDK error.

Exhausting `qa_call_timeout_s` surfaces as one of two errors on the Anthropic provider
(`OpenAIProvider` wraps every SDK error, a timeout included), and the worker's `except Exception`
catches both. A turn that itself times out (after the SDK's retries) raises the raw
`anthropic.APITimeoutError`. With the Ask tools on, `run_tool_turns` instead raises
`LLMProviderError` when earlier turns and tool calls have used the budget up before a turn starts
(`docs/stack.md` "7. Multi-turn tool-use", the `timeout_s` bullet).

The toast is guarded by the same submission generation as the pane reset, so a superseded
question that fails slowly cannot toast over a newer question's spinner. The log carries the
exception's traceback, which includes the SDK cause the toast text omits.

The same guard drops every write once the screen has stopped running (`lode-non1`). Escape removes
a note-scoped ask screen, but its worker thread cannot be preempted and runs the pipeline to the
end, so its stage updates and its answer arrive for a screen that is gone and are dropped. A
pipeline failure that arrives after the escape is still logged with its traceback; it raises no
toast. The installed corpus-wide screen is not removed by Escape, so an answer that arrives while
it is popped is kept and shown when the screen is reopened.

Quitting the app mid-ask needs a separate guard (`lode-dgmf`). Textual cannot preempt the worker
thread, so `run_ask` keeps going after the app has shut down, and its next stage hop raises
`RuntimeError("App is not running")` from `call_from_thread`. That raise is deliberately left to
propagate: it is what ends `run_ask` early after a quit. The worker's catch returns without
logging when the app is no longer running (the ticket's option (a)). The final `_finish`/`_fail`
hop raises the same error after a quit and is left unguarded: Textual cancels every worker at
shutdown, before `call_from_thread` can raise, and a cancelled worker's exception is discarded, so
it writes no record. The cost is that a real pipeline failure arriving after the quit is not
logged; the process is exiting. A failure while the app is running is unchanged: logged with its
traceback, and toasted. The test drives a real `run_async`, because the pilot's `run_test` still
delivers the hop after its context exits and does not reproduce this.

### Quitting mid-ask waits for the in-flight call (`lode-zuzj`)

**Decided: the delay is accepted (option (c)).** Textual runs a thread worker on the event loop's
default executor, and `asyncio.run`'s close step joins that executor (`shutdown_default_executor`,
the join the `lode-du4p` section above describes) after the terminal is restored. So after ctrl+q
the shell returns only when the ask worker's thread ends, at `run_ask`'s next stage hop (which
raises, per `lode-dgmf` above). When the quit lands inside a provider call, the thread ends only
after the call returns or times out, and the call is still paid for.

Option (a), raising from `_on_stage` when the worker is cancelled, was rejected. For a quit it
changes nothing: Textual cancels the worker at shutdown, just before the hop starts raising "App is
not running", so `run_ask` would end at the same hop as today and a call in flight is not
interrupted. For an escaped or superseded ask, which Textual also cancels, it would stop the run at
its next stage hop, but that spares the provider call only when the cancel lands during retrieval.
Option (b), making the call cancellable, means a cancel event through `run_ask` and the provider
seam, which is more machinery than this wait warrants.

**Bound:** the wait is the rest of the stage the quit landed in; nothing caps it at quit time.
asyncio gives up on the join after 300 s, but that only prints a `RuntimeWarning`: the worker
thread is not a daemon thread, so the interpreter still waits for it at exit.

- **During the Q&A run** (the usual case): normally seconds. A wedged run can take about 900 s at
  the defaults, the worst case already accepted for the ask itself
  ([configuration.md](configuration.md#qa-call-timeout-split-from-llm_call_timeout_s-decided-lode-wfyx),
  the flagged risk, which also lists the levers).
- **During retrieval:** the local embed and rerank, normally short. The first run's model weights
  download is not bounded by any timeout (`docs/configuration.md`, "Air-gapped run against an
  already-warm cache"); `lode models pull` moves it out of the ask.
