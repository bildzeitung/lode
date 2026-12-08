"""``AskResults`` -- the ask screen's focusable, footnote-aware results pane (lode-sf7to.2).

Renders a :class:`~lode.ask_render.RenderedAsk` as one child widget per
block (prose, each footnote, trailer) so moving the selection can
``scroll_to_widget`` the footnote. The selected citation is highlighted in
both places it appears: every ``[n]`` marker in the prose, and its footnote
block (the ``-selected`` class).

Children are built from ``rich.text.Text``, never markup strings: verbatim
note text contains bracket groups a markup parse would eat. The selection
owner is this widget; the screen reads :attr:`selected` to open it.
"""

from __future__ import annotations

from typing import ClassVar

from rich.text import Text
from textual.binding import Binding
from textual.containers import VerticalScroll

from lode.ask_render import FootnoteBlock, ProseSegment, RenderedAsk
from lode.tui.widgets.lode_static import LodeStatic

_MARKER_STYLE = "bold"
_SELECTED_MARKER_STYLE = "bold reverse"


class AskResults(VerticalScroll):
    """Scrollable pane showing a placeholder/spinner message or a footnoted answer.

    Up/Down move the selection (wrapping, skipping non-navigable footnotes),
    and scroll a line as the base does when nothing is selectable;
    PageUp/PageDown/Home/End keep scrolling, inherited from the base.
    Enter and Ctrl+J open the selection via the screen's ``open_citation``.
    """

    DEFAULT_CSS = """
    AskResults > .ask-footnote.-selected {
        background: $primary;
        color: $text;
    }
    """

    BINDINGS: ClassVar = [
        Binding("up", "prev_citation", "Prev citation", show=False),
        Binding("down", "next_citation", "Next citation", show=False),
        Binding("enter", "screen.open_citation", "Open citation", show=False),
    ]

    def __init__(self, *, id: str | None = None) -> None:
        super().__init__(id=id)
        #: Plain text of what the pane shows: the message, or the canonical answer text.
        self.plain_text = ""
        self._message: LodeStatic | None = None
        self._rendered: RenderedAsk | None = None
        self._prose: LodeStatic | None = None
        self._footnotes: dict[int, LodeStatic] = {}
        self._navigable: tuple[FootnoteBlock, ...] = ()
        self._selected: FootnoteBlock | None = None

    @property
    def selected(self) -> FootnoteBlock | None:
        """The selected citation's footnote, or ``None`` when nothing is navigable."""
        return self._selected

    def show_message(self, text: str) -> None:
        """Replace the contents with one plain message (placeholder, spinner frame)."""
        self.plain_text = text
        if self._message is not None:
            self._message.update(text)
            return
        self._reset()
        self._message = LodeStatic(text)
        self.mount(self._message)

    def show_answer(self, rendered: RenderedAsk) -> None:
        """Replace the contents with the answer; the first navigable citation is selected."""
        self._reset()
        self._rendered = rendered
        self.plain_text = rendered.text
        widgets: list[LodeStatic] = []
        if rendered.prose:
            self._prose = LodeStatic(classes="ask-prose")
            widgets.append(self._prose)
        for block in rendered.footnotes:
            footnote = LodeStatic(block.text, classes="ask-footnote")
            self._footnotes[block.n] = footnote
            widgets.append(footnote)
        if rendered.trailer:
            widgets.append(LodeStatic(rendered.trailer, classes="ask-trailer"))
        self._navigable = tuple(b for b in rendered.footnotes if b.navigable)
        self._selected = self._navigable[0] if self._navigable else None
        self._restyle()
        self.mount(*widgets)

    def step(self, delta: int) -> bool:
        """Move the selection by ``delta`` navigable citations, wrapping.

        Returns False, changing nothing, when there is no selection to move.
        """
        if self._selected is None:
            return False
        idx = (self._navigable.index(self._selected) + delta) % len(self._navigable)
        self._selected = self._navigable[idx]
        self._restyle()
        footnote = self._footnotes[self._selected.n]
        self.call_after_refresh(self.scroll_to_widget, footnote)
        return True

    def action_prev_citation(self) -> None:
        if not self.step(-1):
            self.action_scroll_up()

    def action_next_citation(self) -> None:
        if not self.step(1):
            self.action_scroll_down()

    def _reset(self) -> None:
        self.remove_children()
        self._message = None
        self._rendered = None
        self._prose = None
        self._footnotes = {}
        self._navigable = ()
        self._selected = None

    def _restyle(self) -> None:
        selected_n = self._selected.n if self._selected is not None else None
        for n, footnote in self._footnotes.items():
            footnote.set_class(n == selected_n, "-selected")
        if self._prose is not None and self._rendered is not None:
            self._prose.update(_prose_text(self._rendered.prose, selected_n))


def _prose_text(segments: tuple[ProseSegment, ...], selected_n: int | None) -> Text:
    text = Text()
    for segment in segments:
        if segment.target_number is None:
            text.append(segment.text)
        else:
            selected = segment.target_number == selected_n
            text.append(
                segment.text,
                style=_SELECTED_MARKER_STYLE if selected else _MARKER_STYLE,
            )
    return text
