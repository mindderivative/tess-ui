"""The gutter of a code view: a column left of a multi-line `TextInput` with the number of each line, and a band behind the line the caret is on.

It is made for one input by `ComposedView` when the input has `Line_Numbers` or `Highlight_Current_Line`. The engine places the lines (wrapped, scrolled,
folded), so each number is put where `line_rect` says its line is, and a wrapped line has one number, on its first row. The numbers are text nodes in a
box that clips them; they are made as the lines scroll into view and kept for the next scroll."""

from __future__ import annotations

from typing import Any, Callable, Optional

from tess_ui import tokens
from tess_ui.i18n import T
from tess_ui.listeners import listen_window
from tess_ui.icons import icon_path, icon_view_box

DIGITS = 3  # the gutter is as wide as three digits at least (the Code Editor spec)
PAD = 8.0
ARROW = 16.0  # the column of fold arrows, right of the numbers
FOLD_MARKER = " ..."
BAND_COLOR = "on_surface@8%"
NUMBER_COLOR = "on_surface_variant"
CURRENT_NUMBER_COLOR = "on_surface"


class CodeGutter:
    """The line numbers and the current-line band of one text input `node` that sits in `outer` (the box that holds it). `scheme` gives the colors
    (asked each time, so a theme change is followed); `listen` is the shared `Listeners.listen`. `detach()` takes it all away."""

    def __init__(self, window: Any, outer: Any, node: Any, *, numbers: bool, band: bool, folding: bool = False, on_folds: Optional[Callable[[], None]] = None, write_text: Optional[Callable[[str], None]] = None, scheme: Callable[[], dict[str, Any]],
                 listen: Callable[[Any, str, Callable[[Any], None]], Callable[[], None]]) -> None:
        self.window, self.outer, self.node, self.numbers, self.band, self.folding = window, outer, node, numbers, band, folding
        self._scheme, self._listen, self._on_folds, self._write_text = scheme, listen, on_folds, write_text
        self.fold_bytes: list[tuple[int, int]] = []  # what the engine hides now, as byte ranges
        self._soon = False  # a refresh is asked for and not yet made
        self._moved = False  # the caret moved since the last frame (its number is made bright at the next frame, not at the event)
        self._gone = False
        self._size: Any = None
        self._drawn: Any = None  # what the numbers were last drawn from (`refresh`), and where the caret was then
        self._caret: Any = None
        self._current = -1
        self._line_label: dict[int, Any] = {}
        self._swallow: Optional[str] = None  # the character a fold chord is about to type, to be taken out of the text
        self._arrow_lines: dict[int, int] = {}  # an arrow's number -> the first line of the block it folds
        self._labels: list[Any] = []
        self._shown = 0  # how many of `_labels` are in use
        self._width = 0.0
        self._undos: list[Callable[[], None]] = []
        self.box: Optional[Any] = None
        self.ranges: list[tuple[int, int]] = []  # the blocks that can fold, as (first line, last line), counted from 1
        self.folded: set[int] = set()  # the first lines of the blocks that are folded: view state, never written to the text
        self._arrows: list[Any] = []
        if numbers:
            self.box = window.create("box", flex_shrink=0.0, align_self="stretch", clip_children=True, width=0.0, hit_testable=False, a11y_hidden=True)
            outer.insert_child(0, self.box)
        if folding:
            self._undos.append(listen(node, "key_down", self._key))
            self._undos.append(listen(node, "caret_move", self._typed))
        for event in ("change", "text_scroll", "focus", "unfocus"):
            self._undos.append(listen(node, event, self._changed))
        self._undos.append(listen(node, "caret_move", self._caret_moved))
        self._undos.append(listen_window(window, "frame", self._on_frame))
        if band:
            node.set(current_line_fill=self._band_color())
        self.refresh()

    # -- what it draws ----------------------------------------------------------------------------------------------------------

    def _color(self, raw: str) -> tuple[int, int, int, int]:
        return tuple(tokens.resolve_color(raw, self._scheme()))  # type: ignore[return-value]

    def _band_color(self) -> tuple[int, int, int, int]:
        return self._color(BAND_COLOR)

    def _changed(self, _event: Any) -> None:
        """An event of the input (an edit, the caret, the scroll): the numbers are drawn once for all that came before the next frame. A scroll bar drag sends a
        `text_scroll` for every pointer move (200 a second) and the drawing of the numbers took longer than the time between two of them, so the frames waited for the
        events (the monitor of the owner's run: 7 frames a second while dragging, each frame 6 ms)."""
        if not self._soon:
            self._soon = True
            self.window.after(0, self._flush)

    def _flush(self) -> None:
        self._soon = False
        if not self._gone:
            self.refresh()

    def _caret_moved(self, _event: Any) -> None:
        """A caret move on its own (a selection dragged, an arrow key) changes one number's brightness: that is left to the next frame, whatever the number of the events
        (the owner's drag sent 74 to 101 a second). A move that scrolls or edits sends the events above as well."""
        self._moved = True

    def _on_frame(self, _event: Any) -> None:
        """What no event of the input tells: the input has a new size (a dock was dragged): the numbers and the band follow it. And once a frame: the caret's move."""
        try:
            size = (self.node.get("layout_width"), self.node.get("layout_height"))
        except ValueError:
            return
        if size != self._size:
            self._size = size
            self._moved = False
            self.refresh()
        elif self._moved:
            self._moved = False
            self.refresh()

    def _current_line(self) -> int:
        """The line the caret is on: the lines before it are the newlines before its byte offset (no scan of the lines: this runs on every key)."""
        data = (self.node.get("text") or "").encode()
        return data.count(b"\n", 0, min(int(self.node.get("selection")[1]), len(data)))

    def _label(self, index: int) -> Any:
        while len(self._labels) <= index:
            font = {name: self.node.get(name) for name in ("font_family", "font_size", "font_weight")}
            label = self.window.create("text", text="", position="absolute", x=0.0, y=0.0, hit_testable=False, a11y_hidden=True, text_align="end",
                                       fill=self._color(NUMBER_COLOR), **font)
            self.box.add_child(label)  # type: ignore[union-attr]
            self._labels.append(label)
        return self._labels[index]

    # -- folding ----------------------------------------------------------------------------------------------------------------

    def set_folds(self, ranges: list[Any]) -> None:
        """The blocks that can fold now, as the app found them in its last look at the text. What is folded is the engine's: it moves the folds with every edit (an
        Enter above a fold, a deleted character), so a look that comes later (the app looks 80 ms after the last key) never unfolds anything: it only says which
        blocks can be folded and unfolded."""
        found = sorted({(int(r[0]), int(r[1])) for r in ranges or [] if int(r[1]) - int(r[0]) >= 2})  # a block of two lines (`X {` and `}`) has nothing between them to hide
        self._sync_folds()
        if found == self.ranges:
            return
        self.ranges = found
        starts = {first for first, _ in found}
        gone = [span for span in self.fold_bytes if self._line_at(span[0]) not in starts]
        if gone:  # the blocks are those of a text that was read without a mistake: a fold of a block that is no longer there goes
            kept = [span for span in self.fold_bytes if span not in gone]
            self.node.set(folded_ranges=kept, fold_marker=FOLD_MARKER if kept else None)
            self._sync_folds()
        self.refresh()

    def _line_at(self, byte: int) -> int:
        """The line (from 1) the byte offset `byte` of the text is on."""
        return (self.node.get("text") or "").encode().count(b"\n", 0, byte) + 1

    def _sync_folds(self) -> None:
        """Takes what the engine has folded now: the first lines of its folds are `folded`, and the folds in bytes are `fold_bytes` (the colors are kept out of them)."""
        engine = [(int(a), int(b)) for a, b in self.node.get("folded_ranges")]
        if engine == self.fold_bytes and (engine or not self.folded):
            return
        self.fold_bytes = engine
        self.folded = {self._line_at(a) for a, _ in engine}
        if self._on_folds is not None:
            self._on_folds()

    def _span_of(self, start: int, last: int) -> tuple[int, int]:
        """The bytes a fold of the block `start` to `last` hides: from the end of its first line to the end of the line before its last, so the closing line stays and the
        first line ends in the marker."""
        lines = (self.node.get("text") or "").split("\n")
        ends, at = [], 0
        for line in lines:
            at += len(line.encode())
            ends.append(at)  # the byte offset of the end of each line
            at += 1
        return ends[start - 1], ends[last - 2] if last <= len(lines) else ends[start - 1]

    def toggle(self, start: int) -> None:
        self._sync_folds()
        kept = [span for span in self.fold_bytes if self._line_at(span[0]) != start]
        if start not in self.folded:
            block = next(((first, last) for first, last in self.ranges if first == start), None)
            if block is None:
                return
            kept.append(self._span_of(*block))
        spans = [span for span in kept if span[0] < span[1]]  # the engine's text shaper asserts that a run is not empty: a fold of nothing is none
        spans = [span for span in spans if not any(o[0] <= span[0] and span[1] <= o[1] and o != span for o in spans)]  # a block inside a folded one is already hidden
        self.node.set(folded_ranges=sorted(spans), fold_marker=FOLD_MARKER if spans else None)
        self._sync_folds()
        self.refresh()

    def fold(self, line: int) -> bool:
        """Folds the block that starts on `line` (from 1). False when no block starts there or it is folded already."""
        self._sync_folds()
        if line in self.folded or not any(first == line for first, _ in self.ranges):
            return False
        self.toggle(line)
        return line in self.folded

    def unfold(self, line: int) -> bool:
        """Unfolds the block that starts on `line` (from 1). False when it is not folded."""
        self._sync_folds()
        if line not in self.folded:
            return False
        self.toggle(line)
        return line not in self.folded

    def go_to_line(self, line: int) -> int:
        """Puts the caret at the start of `line` (from 1; one beyond the text is its last line) and returns that line. The folds that hide the line are unfolded first, so the caret never rests on a hidden line."""
        line = min(max(int(line), 1), int(self.node.get("line_count")))
        data = (self.node.get("text") or "").encode()
        for _ in range(len(self.fold_bytes) + 1):
            self._sync_folds()
            hiding = next((a for a, b in self.fold_bytes if data.count(b"\n", 0, a) + 1 <= line - 1 < data.count(b"\n", 0, b) + 1), None)
            if hiding is None:
                break
            self.toggle(self._line_at(hiding))
        at = sum(len(text.encode()) + 1 for text in data.decode().split("\n")[:line - 1])
        self.node.set(selection=(at, at))
        self.refresh()
        return line

    def _line_of_caret(self) -> int:
        return self._current_line() + 1

    def _key(self, event: Any) -> None:
        """Ctrl+Shift+[ folds the innermost block the caret is in, Ctrl+Shift+] unfolds the block the caret is in or on. The engine types the brace of the chord into
        the text after the key (a key event cannot be cancelled): `_swallow` takes it out again when it arrives."""
        self._swallow = None
        if not (event.ctrl and event.shift):
            return
        if event.key in ("[", "{", "bracket_left", "]", "}", "bracket_right"):
            self._swallow = "{" if event.key in ("[", "{", "bracket_left") else "}"
        line = self._line_of_caret()
        inside = sorted((r for r in self.ranges if r[0] <= line <= r[1]), key=lambda r: r[1] - r[0])
        if event.key in ("[", "{", "bracket_left"):
            for start, _ in inside:
                if start not in self.folded:
                    self.toggle(start)
                    return
        elif event.key in ("]", "}", "bracket_right"):
            for start, _ in inside:
                if start in self.folded:
                    self.toggle(start)
                    return

    def _typed(self, event: Any) -> None:
        """An edit that is the brace of a fold chord is put back: the text without it, the caret where it was."""
        if self._swallow is None or event.inserted is None:  # a move of the caret (the fold may have moved it out of the fold) is not the character
            return
        char, self._swallow = self._swallow, None
        start, end = event.inserted
        data = (self.node.get("text") or "").encode()
        if data[start:end].decode("utf-8", "replace") != char:
            return
        text = (data[:start] + data[end:]).decode()
        self.node.set(text=text)
        self.node.set(selection=(start, start))
        if self._write_text is not None:  # a text the program sets sends no change: what the view bound the text to has the brace in it already
            self._write_text(text)

    def _arrow(self, index: int) -> Any:
        while len(self._arrows) <= index:
            arrow = self.window.create("path", position="absolute", x=0.0, y=0.0, width=ARROW, height=ARROW, view_box=icon_view_box("chevron_right"),
                                       data=icon_path("chevron_right"), cursor="pointer", role="button", focusable=False, visible=False)
            self.box.add_child(arrow)  # type: ignore[union-attr]
            self._undos.append(self._on_arrow(arrow, index))
            self._arrows.append(arrow)
        return self._arrows[index]

    def _on_arrow(self, arrow: Any, index: int) -> Callable[[], None]:
        start_of = self._arrow_lines
        return self._listen(arrow, "click", lambda _e: self.toggle(start_of.get(index, 0)))

    def refresh(self, force: bool = False) -> None:
        """Puts the numbers where the lines are now, and the band's color where the theme has it. It does nothing when what it draws from (the text, the caret, how
        far the text is scrolled, the folds and the colors) is what it drew from last time: a key sends a change and a caret move, and each would draw the same."""
        try:
            self._sync_folds()
            base = (self.node.get("text"), tuple(self.node.get("text_scroll")), self.node.get("layout_width"), self.node.get("layout_height"), self.node.get("wrap"),
                    tuple(self._scheme().get(name) for name in ("on_surface", "on_surface_variant")), tuple(self.folded), tuple(self.ranges))
            caret = (tuple(self.node.get("selection")), self.node.get("focused"))
        except ValueError:  # the node is gone
            return
        if base == self._drawn and not force:
            if caret != self._caret:  # only the caret moved (a key, a selection being dragged): the numbers stay, one of them is brighter
                self._caret = caret
                self._recolor()
            return
        self._drawn, self._caret = base, caret
        if self.band:
            self.node.set(current_line_fill=self._band_color())
        if self.box is None:
            return
        count = int(self.node.get("line_count"))
        digits = max(DIGITS, len(str(count)))
        width, _ = self.window.measure_text("0" * digits, font_family=self.node.get("font_family"), font_size=self.node.get("font_size"),
                                            font_weight=self.node.get("font_weight"))
        width = float(int(width) + 1) + 2 * PAD + (ARROW if self.folding else 0.0)
        # Everything is READ from the node first and written after: a write (a label's position) makes the next read (`line_rect`, which shapes the line fresh, or a `layout_`
        # property) run the layout again, so a loop that reads and writes in turn ran it once for each line.
        top = float(self.node.get("layout_y")) - float(self.box.get("layout_y"))
        current = self._current_line() if self.node.get("focused") else -1
        first = int(self.node.get("first_visible_line"))
        last = min(count, int(self.node.get("last_visible_line")) + 1)
        rects = self._rects(first, last)
        if width != self._width:
            self._width = width
            self.box.set(width=width)
        self._current, self._line_label = current, {}
        used = 0
        for line in range(first, last):
            rect = rects.get(line)
            if rect is None:
                continue
            label = self._label(used)
            self._line_label[line] = label
            label.set(text=str(line + 1), x=0.0, y=top + rect[0], width=width - PAD - (ARROW if self.folding else 0.0), visible=True,
                      fill=self._color(CURRENT_NUMBER_COLOR if line == current else NUMBER_COLOR))
            used += 1
        for label in self._labels[used:self._shown]:
            label.set(visible=False)
        self._shown = used
        if self.folding:
            self._draw_arrows(top, rects, first=first, last=last, width=width)

    def _hidden_lines(self) -> set[int]:
        """The lines (from 0) the engine's folds hide: after the first line of a fold up to the line before its closing line."""
        if not self.fold_bytes:
            return set()
        data = (self.node.get("text") or "").encode()
        hidden: set[int] = set()
        for a, b in self.fold_bytes:
            hidden.update(range(data.count(b"\n", 0, a) + 1, data.count(b"\n", 0, b) + 1))
        return hidden

    def _rects(self, first: int, last: int) -> dict[int, tuple[float, float]]:
        """Where each shown line is, `(y, height)`. `line_rect` shapes the line fresh on every call, so a screenful of calls costs a screenful of shaping. Without wrap every shown
        line is as high as the first one: the first line's place gives them all, the lines a fold hides left out, and the last line's own place is asked once to check
        it. Anything that does not add up (a wrapped line, a line of another height) is asked line by line."""
        shown = [line for line in range(first, last) if line not in self._hidden_lines()] if self.fold_bytes else list(range(first, last))
        if not shown:
            return {}
        if str(self.node.get("wrap") or "none") == "none" and len(shown) > 2:
            begin = self.node.line_rect(shown[0])
            end = self.node.line_rect(shown[-1])
            if begin is not None and end is not None and begin[1] > 0:
                height = begin[1]
                guess = {line: (begin[0] + index * height, height) for index, line in enumerate(shown)}
                if abs(guess[shown[-1]][0] - end[0]) <= 0.5 and abs(end[1] - height) <= 0.5:
                    return guess
        found: dict[int, tuple[float, float]] = {}
        for line in shown:
            rect = self.node.line_rect(line)
            if rect is not None:
                found[line] = (rect[0], rect[1])
        return found

    def _recolor(self) -> None:
        """The number of the line the caret is on is the bright one: the one that was and the one that is now are set again, and nothing else."""
        current = self._current_line() if self.node.get("focused") else -1
        if current == self._current:
            return
        for line, color in ((self._current, NUMBER_COLOR), (current, CURRENT_NUMBER_COLOR)):
            label = self._line_label.get(line)
            if label is not None:
                label.set(fill=self._color(color))
        self._current = current

    def _draw_arrows(self, top: float, rects: dict[int, tuple[float, float]], first: int, last: int, width: float) -> None:
        text_lines = (self.node.get("text") or "").split("\n")
        used = 0
        for start, end in self.ranges:
            if not first <= start - 1 < last:
                continue
            rect = rects.get(start - 1)
            if rect is None:
                continue
            arrow = self._arrow(used)
            self._arrow_lines[used] = start
            closed = start in self.folded
            name = (text_lines[start - 1].split("{")[0].strip().split(" ")[0] or T("block")) if start - 1 < len(text_lines) else T("block")
            arrow.set(x=width - ARROW, y=top + rect[0] + max(0.0, (rect[1] - ARROW) / 2), visible=True, fill=self._color(NUMBER_COLOR),
                      data=icon_path("chevron_right" if closed else "expand_more"), label=(T("Unfold {name}, {n} line", "Unfold {name}, {n} lines", end - start, name=name) if closed else T("Fold {name}, {n} line", "Fold {name}, {n} lines", end - start, name=name)), expanded=not closed)
            used += 1
        for arrow in self._arrows[used:]:
            arrow.set(visible=False)

    def detach(self) -> None:
        self._gone = True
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
