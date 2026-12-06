"""The gutter of a code view: a column left of a multi-line `TextInput` with the number of each line, and a band behind the line the caret is on.

It is made for one input by `ComposedView` when the input has `Line_Numbers` or `Highlight_Current_Line`. The engine places the lines (wrapped, scrolled,
folded), so each number is put where `line_rect` says its line is, and a wrapped line has one number, on its first row. The numbers are text nodes in a
box that clips them; they are made as the lines scroll into view and kept for the next scroll."""

from __future__ import annotations

from typing import Any, Callable, Optional

from tess_ui import tokens

DIGITS = 3  # the gutter is as wide as three digits at least (the Code Editor spec)
PAD = 8.0
BAND_COLOR = "on_surface@8%"
NUMBER_COLOR = "on_surface_variant"
CURRENT_NUMBER_COLOR = "on_surface"


class CodeGutter:
    """The line numbers and the current-line band of one text input `node` that sits in `outer` (the box that holds it). `scheme` gives the colors
    (asked each time, so a theme change is followed); `listen` is the shared `Listeners.listen`. `detach()` takes it all away."""

    def __init__(self, window: Any, outer: Any, node: Any, *, numbers: bool, band: bool, scheme: Callable[[], dict[str, Any]],
                 listen: Callable[[Any, str, Callable[[Any], None]], Callable[[], None]]) -> None:
        self.window, self.outer, self.node, self.numbers, self.band = window, outer, node, numbers, band
        self._scheme = scheme
        self._labels: list[Any] = []
        self._shown = 0  # how many of `_labels` are in use
        self._width = 0.0
        self._undos: list[Callable[[], None]] = []
        self.box: Optional[Any] = None
        if numbers:
            self.box = window.create("box", flex_shrink=0.0, align_self="stretch", clip_children=True, width=0.0, hit_testable=False, a11y_hidden=True)
            outer.insert_child(0, self.box)
        for event in ("change", "caret_move", "text_scroll", "focus", "unfocus"):
            self._undos.append(listen(node, event, self._changed))
        if band:
            node.set(current_line_fill=self._band_color())
        self.refresh()

    # -- what it draws ----------------------------------------------------------------------------------------------------------

    def _color(self, raw: str) -> tuple[int, int, int, int]:
        return tuple(tokens.resolve_color(raw, self._scheme()))  # type: ignore[return-value]

    def _band_color(self) -> tuple[int, int, int, int]:
        return self._color(BAND_COLOR)

    def _changed(self, _event: Any) -> None:
        self.refresh()

    def _current_line(self) -> int:
        """The line the caret is on: the one whose rows hold the caret's top edge."""
        _x, y, _w, h = self.node.caret_rect()
        middle = y + h / 2
        for line in range(self.node.get("line_count")):
            rect = self.node.line_rect(line)
            if rect is not None and rect[0] <= middle < rect[0] + rect[1]:
                return line
        return -1

    def _label(self, index: int) -> Any:
        while len(self._labels) <= index:
            font = {name: self.node.get(name) for name in ("font_family", "font_size", "font_weight")}
            label = self.window.create("text", text="", position="absolute", x=0.0, y=0.0, hit_testable=False, a11y_hidden=True, text_align="end",
                                       fill=self._color(NUMBER_COLOR), **font)
            self.box.add_child(label)  # type: ignore[union-attr]
            self._labels.append(label)
        return self._labels[index]

    def refresh(self) -> None:
        """Puts the numbers where the lines are now, and the band's color where the theme has it."""
        try:
            self.node.get("line_count")
        except ValueError:  # the node is gone
            return
        if self.band:
            self.node.set(current_line_fill=self._band_color())
        if self.box is None:
            return
        count = int(self.node.get("line_count"))
        digits = max(DIGITS, len(str(count)))
        width, _ = self.window.measure_text("0" * digits, font_family=self.node.get("font_family"), font_size=self.node.get("font_size"),
                                            font_weight=self.node.get("font_weight"))
        width = float(int(width) + 1) + 2 * PAD
        if width != self._width:
            self._width = width
            self.box.set(width=width)
        top = float(self.node.get("layout_y")) - float(self.box.get("layout_y"))
        current = self._current_line() if self.node.get("focused") else -1
        used = 0
        for line in range(int(self.node.get("first_visible_line")), min(count, int(self.node.get("last_visible_line")) + 1)):
            rect = self.node.line_rect(line)
            if rect is None:
                continue
            label = self._label(used)
            label.set(text=str(line + 1), x=0.0, y=top + rect[0], width=width - PAD, visible=True,
                      fill=self._color(CURRENT_NUMBER_COLOR if line == current else NUMBER_COLOR))
            used += 1
        for label in self._labels[used:self._shown]:
            label.set(visible=False)
        self._shown = used

    def detach(self) -> None:
        for undo in self._undos:
            undo()
        self._undos = []
        try:
            if self.band:
                self.node.set(current_line_fill=None)
            if self.box is not None:
                self.box.destroy()
        except ValueError:
            pass
