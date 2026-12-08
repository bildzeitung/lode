"""The ask screen (lode-mkc.2) -- cited Q&A with provenance, in the TUI.

``docs/retrieval.md`` "Faithfulness: verify citations, don't just require
them": the answer this screen shows is already gated -- every surviving claim
carries a verbatim-verified citation, no_egress matches surface as withheld
rather than silently dropped, and an unsupported question abstains rather
than hallucinating. This screen owns none of that; it only asks a question,
runs the pipeline off the UI thread, and displays what
:func:`lode.tui.services.ask.run_ask` / :func:`lode.ask_render.render_ask_blocks` return.

**Navigate from a cited result to the note it came from (lode-35nu.4, lode-sf7to.2).**
The answer renders as footnoted prose in :class:`~lode.tui.widgets.ask_results.AskResults`
(:data:`RESULTS_ID`), which takes focus once an answer with a navigable
citation renders. The selected citation is highlighted in the prose markers
and its footnote; Up/Down move it (wrapping, skipping unresolvable
footnotes), PageUp/PageDown/Home/End scroll, and Tab returns to the question
field. Enter (or ``Ctrl+J``, the alias that also reaches this screen from the
question field) opens the selected citation's *exact cited version* via
:class:`~lode.tui.screens.version_view.VersionViewScreen`, or the cited
snapshot via :class:`~lode.tui.screens.snapshot_viewer.SnapshotViewerScreen`
for an external. Escape from either of those pops back to this screen, which
was never destroyed, so the answer and selection are as they were.

**"Ask about THIS note" (lode-35nu.11.3).** The constructor's optional
``note_id`` pins that note as primary Q&A context
(:func:`lode.tui.services.ask.run_ask`'s own ``pinned_note_id``), rather than
letting it compete for retrieval rank like every other note. There is no
separate screen for this -- ``docs/conventions.md``'s one-Screen-per-module
fiat governs a *class*, and this is the same class, the same pipeline, the
same gate, and the same footnoted rendering, parameterized; a second
near-identical screen module would just be this one's logic forked in two.
The zero-arg form (the App-level ``ctrl+l`` binding, via the ``SCREENS["ask"]``
name-string push in :mod:`lode.tui.app`) is exactly the prior corpus-wide
behaviour, unaffected. :class:`~lode.tui.screens.edit.EditScreen` and
:class:`~lode.tui.screens.version_view.VersionViewScreen` each add their own
SCREEN-level ``Binding("ctrl+l", ...)`` that pushes ``AskScreen(note_id=...)``
-- Textual resolves a keypress screen-first (``docs/keybindings.md``,
"Screen-level shadows App-level on the same key"), so the same key, and the
same "Ask" footer label, simply opens the note-scoped flow instead while one
of those screens is active, with **no new letter spent** against the
already-exhausted ``ctrl+<letter>`` pool that doc's own ledger tracks.
"""

from __future__ import annotations

import logging
from typing import ClassVar

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Header, Input

from lode.ask_render import RenderedAsk, render_ask_blocks
from lode.tui.screens.save_as_note_confirm import SaveAsNoteConfirmScreen
from lode.tui.screens.snapshot_viewer import SnapshotViewerScreen
from lode.tui.screens.version_view import VersionViewScreen
from lode.tui.services.ask import (
    AskResult,
    run_ask,
    save_ask_answer_as_note,
)
from lode.tui.services.reconcile import Conflict
from lode.tui.widgets.ask_results import AskResults
from lode.tui.widgets.lode_footer import LodeFooter

#: The question input's widget id -- read back in tests.
QUESTION_ID = "ask-question"
#: The results pane's widget id -- read back in tests.
RESULTS_ID = "ask-results"

log = logging.getLogger(__name__)

_PLACEHOLDER = "Ask a question about your notes, then press Enter."

#: Braille spinner frames, animated at :data:`_SPINNER_INTERVAL_S` while a
#: question is in flight -- distinguishes "still working" from "hung"
#: (lode-35nu.5), which a static "Thinking..." string could not.
_SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
_SPINNER_INTERVAL_S = 0.1


class AskScreen(Screen[None]):
    """One question input, one results pane. Enter asks; Escape pops back.

    Pushed on top of another screen via the App-level ``ctrl+l`` binding
    (Textual's builtin ``push_screen('ask')`` action string,
    :mod:`lode.tui.app`'s ``LodeApp.BINDINGS`` -- lode-11io, lode-pijc).
    Escape pops back to whatever screen was showing, via the builtin
    APP-NAMESPACED ``app.pop_screen`` action string (bare ``pop_screen``
    silently fails on a Screen -- see ``docs/keybindings.md``).
    """

    BINDINGS: ClassVar = [
        Binding("escape", "app.pop_screen", "Back"),
        # Up/Down step the selected citation -- hidden from the footer, like a
        # DataTable's own arrow-key row navigation elsewhere in this TUI. The
        # results widget binds the same keys itself while it has focus; these
        # screen-level ones cover the question field, whose ``Input`` has no
        # up/down binding. Ctrl+J reaches this screen from both.
        Binding("up", "focus_prev_citation", "Prev citation", show=False),
        Binding("down", "focus_next_citation", "Next citation", show=False),
        # ctrl+j: the one formally-safe letter docs/keybindings.md's letter
        # ledger had left unclaimed -- confirmed free against Input.BINDINGS,
        # textual.keys.KEY_ALIASES, and every other screen's own BINDINGS.
        Binding("ctrl+j", "open_citation", "Open citation"),
        # ctrl+s: "Save as note" (lode-35nu.11.4). Free here despite being
        # spent on EditScreen/CaptureScreen -- this screen bears no TextArea,
        # only an Input, whose builtins exclude it. The full clearance (all
        # three traps, and why reusing the "Ctrl+S = Save" mnemonic is
        # deliberate) is recorded once in docs/keybindings.md's ledger.
        Binding("ctrl+s", "save_as_note", "Save as note"),
    ]

    def __init__(self, note_id: str | None = None) -> None:
        super().__init__()
        # The pin (lode-35nu.11.3) -- see this module's docstring. ``None`` is
        # the unchanged corpus-wide behaviour.
        self._note_id = note_id
        # The late-write guard (lode-35nu.5's noted hazard).
        # ``@work(exclusive=True)`` cancels a stale worker's *task* but cannot
        # preempt a blocking call already in flight inside it, so a superseded
        # ask can still come back with an answer to an old question. Every
        # write to the results pane therefore carries the generation live when
        # its question was submitted, and is dropped once a newer question has
        # bumped the counter. The question field is disabled while an ask is in
        # flight, so this is a backstop rather than a path a user normally reaches.
        #
        # ``on_input_submitted`` is the counter's ONLY writer -- main thread,
        # never the worker's. That keeps the ``+= 1`` single-threaded (it is a
        # non-atomic read-modify-write) and orders generations by *submission*
        # rather than by the thread pool's arbitrary worker-start order; the
        # inverted order would hand the older question the higher generation
        # and let its answer win, which is the very bug being guarded.
        self._ask_generation = 0
        self._spinner_timer: Timer | None = None
        self._spinner_frame = 0
        self._stage = ""
        # Citation navigation (lode-35nu.4). ``_result`` is the last rendered
        # answer: it resolves the selected target's identity on open and gates
        # save-as-note. What is navigable, and the selection, live in the
        # results widget's ``RenderedAsk`` footnotes.
        # Save-as-note (lode-35nu.11.4) reads the widget's ``plain_text`` rather
        # than re-rendering, so the confirm-preview and the saved body are
        # byte-for-byte the text on screen, without the selection styling.
        self._result: AskResult | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield Vertical(
            Input(id=QUESTION_ID, placeholder=_PLACEHOLDER),
            AskResults(id=RESULTS_ID),
        )
        yield LodeFooter()

    def on_mount(self) -> None:
        if self._note_id is not None:
            # Full 36-char id, same as EditScreen/VersionViewScreen's own
            # sub_title -- selectable/copyable, no width budget to protect
            # here the way Browse's abbreviated Id column has.
            self.sub_title = f"about this note ({self._note_id})"
        self.query_one(f"#{RESULTS_ID}", AskResults).show_message(_PLACEHOLDER)
        self.query_one(f"#{QUESTION_ID}", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        question = event.value.strip()
        if not question:
            return
        # Bumped here, on the main thread, never inside the worker -- see
        # ``_ask_generation``'s comment in ``__init__`` for why. Starting the
        # spinner here too means the indicator appears on submit, even if the
        # worker's thread is slow to start.
        self._ask_generation += 1
        self._start_spinner()
        # A new question invalidates the previous answer, so Ctrl+S must refuse
        # while the spinner runs. The selection needs no clearing here: the
        # spinner's first ``show_message`` resets the results widget.
        self._result = None
        # Disabled until the answer, abstention, or error renders (see
        # ``_finish``): otherwise a follow-up typed while the answer is in
        # flight loses focus to the results pane when it lands, and the rest of
        # the typing, including Enter, goes to the pane. The pane is made
        # unfocusable too, or Tab, a click, or Textual's auto-focus on screen
        # resume would hand it focus while nothing else on the screen can take it.
        event.input.disabled = True
        self.query_one(f"#{RESULTS_ID}", AskResults).can_focus = False
        self.set_focus(None)
        self._ask(question, self._ask_generation)

    @work(thread=True, exclusive=True)
    def _ask(self, question: str, generation: int) -> None:
        """Run the ask pipeline off the UI thread -- it does DB + network I/O.

        Every ``Exception`` is caught because an uncaught worker exception
        takes the whole app down (``exit_on_error``), and the provider seam
        leaves raw SDK timeout/connection errors unwrapped (lode-bwbo,
        ``docs/tui.md``).

        ``generation`` is the counter's value at the moment *this* question
        was submitted, passed in by :meth:`on_input_submitted`; every write it
        makes to the results pane carries it and is dropped if superseded.
        See ``_ask_generation``'s comment in :meth:`__init__` for the hazard
        that guard exists for.
        """
        app = self.app

        def _on_stage(stage: str) -> None:
            # ``app``, not ``self.app``: a detached screen has no app to resolve.
            app.call_from_thread(self._set_stage, generation, stage)

        try:
            result = run_ask(
                app.db_path,
                question,
                settings=app.settings,
                on_stage=_on_stage,
                pinned_note_id=self._note_id,
            )
            rendered = render_ask_blocks(
                result, context_chars=app.settings.ask_context_chars
            )
        except Exception as err:
            if not app.is_running:
                # Quit mid-flight: ``_on_stage``'s hop raising "App is not
                # running" is what ends ``run_ask``, and it is not a failure.
                # A real failure caught after the quit cannot be told apart
                # by app state and goes unlogged with it (``docs/tui.md``).
                return
            log.exception("ask failed")
            app.call_from_thread(self._fail, generation, str(err) or type(err).__name__)
            return
        # After a quit this hop raises too. Textual cancelled the worker at
        # shutdown, so the raise is discarded: no log record, no app error.
        app.call_from_thread(self._finish, generation, rendered, result)

    def _is_stale(self, generation: int) -> bool:
        """Whether a worker's write for ``generation`` must be dropped. Main thread only.

        Stale once a newer question has bumped the counter, or once this
        screen has stopped running. An instance pushed for a note-scoped ask
        is removed by Escape (the installed ``"ask"`` screen is not), and its
        worker's thread cannot be preempted, so it still makes every hop.
        ``is_running`` turns False before the children are pruned, so no write
        reaches a screen that is part-way through teardown.
        """
        return generation != self._ask_generation or not self.is_running

    def _start_spinner(self) -> None:
        """Begin the animated in-flight indicator. Main thread only.

        Needs no generation check of its own: its sole caller runs on the main
        thread immediately after bumping the counter, so it is always current.
        """
        self._spinner_frame = 0
        self._stage = ""
        if self._spinner_timer is not None:
            self._spinner_timer.stop()
        self._spinner_timer = self.set_interval(_SPINNER_INTERVAL_S, self._tick_spinner)
        self._render_spinner()

    def _set_stage(self, generation: int, stage: str) -> None:
        """Update the in-flight stage text for ``generation``. Main thread only."""
        if self._is_stale(generation):
            return
        self._stage = stage
        self._render_spinner()

    def _tick_spinner(self) -> None:
        """Advance the spinner animation by one frame. Main thread only (timer callback)."""
        self._spinner_frame = (self._spinner_frame + 1) % len(_SPINNER_FRAMES)
        self._render_spinner()

    def _render_spinner(self) -> None:
        frame = _SPINNER_FRAMES[self._spinner_frame]
        results = self.query_one(f"#{RESULTS_ID}", AskResults)
        results.show_message(f"{frame} {self._stage}" if self._stage else frame)

    def _fail(self, generation: int, message: str) -> None:
        """Reset the pane and toast ``message`` for ``generation``. Main thread only.

        Guarded like :meth:`_finish`, so a superseded question's failure is
        dropped whole. ``markup=False``: a provider message embeds SDK and
        pydantic text verbatim ("Field required [type=missing, ...]"), and
        Textual's default markup parse raises on those bracket groups when
        the toast renders -- which exits the app.
        """
        if self._is_stale(generation):
            return
        self._finish(generation, None, None)
        self.notify(message, severity="error", markup=False)

    def _finish(
        self, generation: int, rendered: RenderedAsk | None, result: AskResult | None
    ) -> None:
        """Stop the spinner and show the final result for ``generation``. Main thread only.

        Dropped (spinner left running for whichever worker *is* current) if
        a newer question has since superseded this one -- the late-write
        guard. ``rendered`` and ``result`` are ``None`` on the error path
        (placeholder, nothing to navigate). The question field is re-enabled
        here, the one place every outcome passes through. Focus moves to the
        results widget only when the answer has something to select; otherwise
        it returns to the question field, ready for the next question.
        """
        if self._is_stale(generation):
            return
        if self._spinner_timer is not None:
            self._spinner_timer.stop()
            self._spinner_timer = None
        results = self.query_one(f"#{RESULTS_ID}", AskResults)
        question_input = self.query_one(f"#{QUESTION_ID}", Input)
        question_input.disabled = False
        results.can_focus = True
        self._result = result
        if rendered is None:
            results.show_message(_PLACEHOLDER)
        else:
            results.show_answer(rendered)
        if results.selected is not None:
            results.focus()
        else:
            question_input.focus()

    def action_focus_prev_citation(self) -> None:
        """Up: select the previous navigable citation, wrapping."""
        self.query_one(f"#{RESULTS_ID}", AskResults).step(-1)

    def action_focus_next_citation(self) -> None:
        """Down: select the next navigable citation, wrapping."""
        self.query_one(f"#{RESULTS_ID}", AskResults).step(1)

    def action_open_citation(self) -> None:
        """Enter / Ctrl+J: open the selected citation's exact cited version/snapshot.

        Pushes :class:`~lode.tui.screens.version_view.VersionViewScreen` keyed to the
        cited ``version_id`` (not the note's current head) for a note citation, or
        :class:`~lode.tui.screens.snapshot_viewer.SnapshotViewerScreen` keyed to the
        cited ``snapshot_id`` for an external. Escape from either pops straight back to
        this screen, which was never destroyed -- the answer is exactly as it was, not
        re-queried. A no-op (with a notification) when there is nothing navigable, e.g.
        no question has been asked yet or the answer abstained.
        """
        selected = self.query_one(f"#{RESULTS_ID}", AskResults).selected
        if selected is None or self._result is None:
            self.notify("no citation to open", severity="warning")
            return
        target_id = selected.target_id
        identity = self._result.identities[target_id]
        if identity.note_id is not None:
            self.app.push_screen(VersionViewScreen(identity.note_id, target_id))
        else:
            self.app.push_screen(SnapshotViewerScreen(target_id))

    def action_save_as_note(self) -> None:
        """Ctrl+S: preview-and-confirm saving the current answer as a new note (lode-35nu.11.4).

        Only reachable for a per-note ask (:attr:`_note_id` set -- see the
        module docstring's "Ask about THIS note" section): the new note's
        note->note edge needs a source note to link back to, and corpus-wide
        Ask has none. A no-op (with a notification) when there is no
        confirmable answer yet -- no question asked, still in flight, an
        abstention (nothing was actually answered), or a corpus-wide ask.
        Pushes :class:`~lode.tui.screens.save_as_note_confirm.SaveAsNoteConfirmScreen`
        with the exact text currently on screen; the LLM never writes on its
        own, this only ever fires from the user's own explicit Yes.
        """
        if self._note_id is None:
            self.notify(
                "save as note needs a source note -- ask about a note first",
                severity="warning",
            )
            return
        if self._result is None or self._result.answer.abstained:
            self.notify("no answer to save yet", severity="warning")
            return
        self.app.push_screen(
            SaveAsNoteConfirmScreen(self._answer_text()), self._on_save_as_note_confirm
        )

    def _answer_text(self) -> str:
        return self.query_one(f"#{RESULTS_ID}", AskResults).plain_text

    def _on_save_as_note_confirm(self, confirmed: bool | None) -> None:
        """Act on the confirm modal's answer: save-through-capture, or leave untouched.

        Rejecting (``False``/``None``, e.g. Escape) writes nothing at all --
        no new note, no edge, no version. A CAS reject on the fresh note id
        (:class:`~lode.tui.services.reconcile.Conflict`, practically
        unreachable -- a fresh ``uuid4`` has nothing to collide with) is
        notified rather than routed to the reconcile screen: there is no
        user-typed buffer to preserve here, just the same already-on-screen
        answer, safe to let the user retry.

        The ``_note_id`` re-check is a type narrow, not a second guard --
        :meth:`action_save_as_note` already refused a corpus-wide ask, and
        the field is fixed at construction. ``_result`` is deliberately NOT
        re-checked: a modal blocks input, so no new question can have landed
        while this callback was pending.
        """
        if not confirmed or self._note_id is None:
            return
        result = save_ask_answer_as_note(
            self.app.db_path,
            source_note_id=self._note_id,
            body=self._answer_text(),
            settings=self.app.settings,
        )
        if isinstance(result, Conflict):
            self.notify("could not save -- please try again", severity="error")
            return
        self.notify("saved as a new note")
