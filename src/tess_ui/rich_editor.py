"""The rich-text editor's behavior on one `TextInput`: a `RichDoc` kept in step with what is typed, its marks shown as the input's `style_spans`, and the format commands (Bold, Italic, Underline, Strikethrough, a link, a color).

`RichBinding` is made by `ComposedView` for an input that has `Rich_Doc` (the `RichEditor` view puts one there). It listens to the input: an edit is read from the input's new text (`RichDoc.edit_from`, with
the caret to settle a doubled letter), so the marks stay with their words; a caret move or a selection is read to say what the format is there (`state`: what the toolbar shows pressed). A format command
with a selection changes the marks of the range; with none it sets a pending format that the next typed text takes (and that goes when the caret moves). A change the program makes to the doc
(`doc.toggle(...)`, `doc.replace(...)`) is followed: the input's text and spans are set from it. While an IME composes the doc is left alone until the composition ends.

There are no clocks in it: everything runs from the input's events and the doc's `version`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from tess_ui import tokens
from tess_ui.i18n import T
from tess_ui.reactive import Effect, untrack
from tess_ui.richtext_model import Marks, RichDoc
from tess_ui.spec import richtext

__all__ = ["FLAGS", "RichBinding"]

#: The flags the toolbar and the keys toggle: Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X.
FLAGS = ("bold", "italic", "underline", "strike")
_KEYS = {("b", False): "bold", ("i", False): "italic", ("u", False): "underline", ("x", True): "strike"}
_ALL = ("bold", "italic", "underline", "strike", "color", "link", "size", "family")


def _names() -> dict[str, str]:
    return {"bold": T("Bold"), "italic": T("Italic"), "underline": T("Underline"), "strike": T("Strikethrough")}


class RichBinding:
    """One input's doc. `scheme` gives the theme's colors (a function, asked each time); `listen` is `Listeners.listen`; `write_text(text)` and `write_state(dict)` put the text and the state in the names the view bound
    (either may be `None`); `write_typed(text)` is `write_text` for the person's own typing (it may be `None`); `on_change()` is called after the person's edit has reached the doc; `stack` is an optional `UndoStack` the format commands go through."""

    def __init__(self, window: Any, node: Any, doc: RichDoc, *, scheme: Callable[[], Any], listen: Callable[[Any, str, Callable[[Any], None]], Callable[[], None]],
                 write_text: Callable[[str], None] | None = None, write_state: Callable[[dict[str, Any]], None] | None = None,
                 on_change: Callable[[], None] | None = None, stack: Any = None, read_only: bool = False,
                 write_typed: Callable[[str], None] | None = None) -> None:
        self.window = window
        self.node = node
        self.doc = doc
        self.read_only = read_only
        self.stack = stack
        self.state: dict[str, Any] = {}
        self._scheme = scheme
        self._write_text = write_text
        self._write_state = write_state
        self._write_typed = write_typed
        self._on_change = on_change
        self._pending: Marks | None = None  # the format the next typed text takes, set by a command with no selection
        self._composing = False
        self._own = False  # the doc is being changed by this binding's own edit: its `version` is not news
        self._spans: list[Any] | None = None
        self._gone = False
        self._cursor = "text"  # the pointer shape the input has now: a hand over a link that a click follows
        self._undos: list[Callable[[], None]] = []
        for event, fn in (("change", self._edited), ("caret_move", self._caret), ("focus", self._focused), ("key_down", self._key),
                          ("compose_start", self._compose_start), ("compose_end", self._compose_end), ("pointer_move", self._hover),
                          ("pointer_leave", self._hover)):
            self._undos.append(listen(node, event, fn))
        self._effect = Effect(self._follow_doc)
        self._show_text()
        self._apply()
        self._engine_read_only()
        self._publish()

    def detach(self) -> None:
        """Stops listening; the input keeps what it shows."""
        self._gone = True
        self._effect.dispose()
        for undo in self._undos:
            undo()
        self._undos = []

    def use(self, doc: RichDoc, *, read_only: bool, stack: Any) -> None:
        """The view's `Rich_Doc`, `Read_Only` and `Undo_Stack` as they are now: another doc is followed from here on."""
        self.read_only, self.stack = read_only, stack
        self._engine_read_only()
        if doc is not self.doc:
            self.doc = doc
            self._pending = None
            self._effect.dispose()
            self._effect = Effect(self._follow_doc)
            self._show_text()
            self._apply()
        self._publish()

    def _engine_read_only(self) -> None:
        """A read-only editor is also the engine's own read-only input when its spans take links: a plain click on a link then fires `link` (in an editable input it takes Ctrl+click). The view
        still puts right any edit that gets through, so an engine that has no links in its spans keeps the editable input it always had."""
        if "link" in richtext.engine_keys(self.window):
            self.node.set(read_only=self.read_only)

    # -- the text and the caret ---------------------------------------------------------------------------------------------------

    def _text(self) -> str:
        return str(self.node.get("text") or "")

    @staticmethod
    def _chars(text: str, byte: int) -> int:
        """The character position of the byte offset `byte` of `text`."""
        if text.isascii():
            return min(byte, len(text))
        return len(text.encode()[:byte].decode(errors="ignore"))

    def selection(self) -> tuple[int, int]:
        """The selection as characters of the input's text, `(start, end)` with `start <= end` (equal for a caret)."""
        text = self._text()
        first, last = self.node.get("selection")
        a, b = self._chars(text, int(first)), self._chars(text, int(last))
        return min(a, b), max(a, b)

    def _show_text(self) -> None:
        """Puts the doc's text in the input, when the input has another."""
        if self._text() != self.doc.text:
            if self._write_text is not None:
                self._write_text(self.doc.text)
            self.node.set(text=self.doc.text)

    # -- what the person does ------------------------------------------------------------------------------------------------------

    def _edited(self, _event: Any) -> None:
        """An edit of the input's text: the doc takes it, the marks staying with their words."""
        if self._composing or self._gone or self.read_only:  # in a read-only field the view puts the text right: the doc does not take the edit
            return
        text = self._text()
        if text == self.doc.text:
            return
        _, caret = self.selection()
        marks = self._pending if self._pending is not None and len(text) > len(self.doc.text) else None
        self._own = True
        try:
            self.doc.edit_from(text, caret=min(caret, len(text)), marks=marks)
        finally:
            self._own = False
        self._pending = None
        if self._write_typed is not None:
            # The view's own listener writes the typed text to the bound `Text` after this one. `_publish` below can sync the view (the state it writes is read by it), and a sync that finds
            # the bound text still the old one puts the old text back in the input: the doc and the input part, and the caret goes to the end. Write it first.
            self._write_typed(text)
        self._apply()
        self._publish()
        if self._on_change is not None:
            self._on_change()

    def _caret(self, event: Any) -> None:
        """The caret moved: a move on its own (no text inserted) ends a pending format."""
        if self._gone:
            return
        if getattr(event, "inserted", None) is None:
            self._pending = None
        self._publish()

    def _focused(self, _event: Any) -> None:
        if not self._gone:
            self._publish()

    def _compose_start(self, _event: Any) -> None:
        self._composing = True

    def _compose_end(self, _event: Any) -> None:
        self._composing = False
        self._edited(None)

    def _key(self, event: Any) -> None:
        """Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X."""
        if not getattr(event, "ctrl", False) or getattr(event, "alt", False):
            return
        name = _KEYS.get((str(getattr(event, "key", "")).lower(), bool(getattr(event, "shift", False))))
        if name is not None:
            self.toggle(name)

    # -- the point under the pointer ---------------------------------------------------------------------------------------------------

    def offset_at(self, x: float, y: float) -> int | None:
        """The character position in the doc nearest the point `(x, y)` (the input's own coordinates, as a pointer event gives them): where a click there would put the caret. The engine finds it
        (`offset_at` of its text input: wrapped rows, scrolling, sizes and right-to-left text agree with the caret). `None` when the engine's input cannot say (there is no such call) or the point is not a number."""
        find = getattr(self.node, "offset_at", None)
        if not callable(find):
            return None
        try:
            return self._chars(self._text(), int(find(float(x), float(y))))
        except (ValueError, TypeError, OverflowError):
            return None

    def link_at(self, x: float, y: float) -> str | None:
        """The name of the link under the point `(x, y)`, or `None` (no link there, or the engine's input cannot say where the point is). The caret position found for the point can be at either side of
        the letter it is nearest, so the letter before it and the one after it are tried, and the point must lie in the letter's box."""
        at = self.offset_at(x, y)
        text = self._text()
        if at is None or not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            return None
        for index in (at - 1, at):
            if not 0 <= index < len(text):
                continue
            link = self.doc.marks_at(index + 1).link
            if link is None:
                continue
            start = len(text[:index].encode())
            try:
                rects = self.node.text_rects(start, start + len(text[index].encode()))
            except (ValueError, TypeError, AttributeError):
                continue
            if any(left <= x < left + width and top <= y < top + height for left, top, width, height in rects):
                return link
        return None

    def _hover(self, event: Any) -> None:
        """The pointer over a link is a hand when a click would follow it (a Ctrl+click, or any click in a read-only editor), the input's text cursor elsewhere."""
        if self._gone or not callable(getattr(self.node, "offset_at", None)) or "link" not in richtext.engine_keys(self.window):
            return
        x, y = getattr(event, "x", None), getattr(event, "y", None)
        over = x is not None and y is not None and (self.read_only or bool(getattr(event, "ctrl", False))) and self.link_at(x, y) is not None
        shape = "pointer" if over else "text"
        if shape != self._cursor:
            self._cursor = shape
            self.node.set(cursor=shape)

    # -- the format commands --------------------------------------------------------------------------------------------------------

    def format_at(self) -> Marks:
        """The format the toolbar shows: the pending one, the selection's shared marks, or the character before the caret's."""
        start, end = self.selection()
        if start == end:
            return self._pending if self._pending is not None else self.doc.marks_at(start)
        return self.doc.marks_in(start, end)

    def toggle(self, name: str) -> bool:
        """Toggles a flag (`bold`, `italic`, `underline`, `strike`) on the selection, or for the text to be typed when there is none. Returns whether anything changed (nothing in a read-only editor)."""
        if name not in FLAGS:
            raise ValueError(f"rich_toggle: {name!r} is not a format, expected {', '.join(FLAGS)}")
        if self.read_only:
            return False
        start, end = self.selection()
        if start == end:
            base = self._pending if self._pending is not None else self.doc.marks_at(start)
            self._pending = base.with_(**{name: not getattr(base, name)})
            self._publish()
            return True
        return self._change(start, end, {name: not self.doc.has(start, end, name)}, _names()[name])

    def set_link(self, href: str | None) -> bool:
        """Makes the selection a link to `href` (`None` takes the link off). No selection: nothing changes."""
        if href is not None and (not isinstance(href, str) or not href):
            raise ValueError(f"rich_set_link: the link is a non-empty text or None, got {href!r}")
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"link": href}, T("Link"))

    def set_color(self, color: str | None) -> bool:
        """Colors the selection (a theme role or a CSS color; `None` takes the color off). No selection: nothing changes."""
        if color is not None and (not isinstance(color, str) or not color):
            raise ValueError(f"rich_set_color: the color is a non-empty text or None, got {color!r}")
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"color": color}, T("Color"))

    def set_size(self, size: float | None) -> bool:
        """Sets the font size (pixels, above 0) of the selection (`None` takes it off). No selection: nothing changes. An engine whose text input takes no size in its spans keeps it in the doc and does not draw it."""
        if size is not None and (isinstance(size, bool) or not isinstance(size, (int, float)) or not 0 < size < float("inf")):
            raise ValueError(f"rich_set_size: the size is a number of pixels above 0 or None, got {size!r}")
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"size": None if size is None else float(size)}, T("Font size"))

    def set_family(self, family: str | None) -> bool:
        """Sets the font family of the selection (`None` takes it off). No selection: nothing changes. An engine whose text input takes no family in its spans keeps it in the doc and does not draw it."""
        if family is not None and (not isinstance(family, str) or not family):
            raise ValueError(f"rich_set_family: the family is a non-empty text or None, got {family!r}")
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"family": family}, T("Font"))

    def _change(self, start: int, end: int, changes: dict[str, Any], label: str) -> bool:
        """Sets marks on a range, as a step of the undo stack when there is one (it does and undoes only while the text is still the one it was made on)."""
        before = list(self.doc.slice(start, end)._ranges())
        text = self.doc.text

        def do() -> None:
            if self.doc.text == text:
                self.doc.set_marks(start, end, **changes)

        def undo() -> None:
            if self.doc.text != text:
                return
            self.doc.clear_marks(start, end)
            for a, b, m in before:
                if m:
                    self.doc.set_marks(start + a, start + b, **{name: getattr(m, name) for name in _ALL})

        if self.stack is not None:
            self.stack.run(label, do, undo)
        else:
            do()
        return True

    # -- the doc's changes -----------------------------------------------------------------------------------------------------------

    def _follow_doc(self) -> None:
        """Run by the doc's `version`: a change the program made. The input's text and spans follow it."""
        self.doc.version.get()
        if self._own or self._gone:
            return
        untrack(self._after_doc_change)

    def _after_doc_change(self) -> None:
        self._show_text()
        self._apply()
        self._publish()

    def _apply(self) -> None:
        """The doc's marks as the input's `style_spans`, when they are not what it has. A link is drawn as one, and its name goes to the engine when its text input keeps it (then a Ctrl+click on it,
        a click in a read-only field, is a `link` event); a size and a family go to the engine when its spans take them, and are left out when they do not."""
        scheme = self._scheme() or tokens.baseline_scheme()
        def color(name: str) -> tuple[int, int, int, int]:
            r, g, b, a = tokens.resolve_color(name, scheme)
            return (r, g, b, a)

        taken = richtext.engine_keys(self.window)
        spans = [(start, end, {key: value for key, value in style.items() if key not in richtext.ENGINE_KEYS or key in taken})
                 for start, end, style in self.doc.style_spans(color, color("primary"))]
        spans = [span for span in spans if span[2]]
        if spans != self._spans:
            self.node.set(style_spans=spans)
            self._spans = spans

    def _publish(self) -> None:
        """The state the view shows: the flags of the format at the caret or in the selection, its link and color, a description for assistive technology, and the selection."""
        start, end = self.selection()
        marks = self.format_at()
        names = _names()
        described = [names[name] for name in FLAGS if getattr(marks, name)]
        if marks.link:
            described.append(T("Link"))
        state = {**{name: bool(getattr(marks, name)) for name in FLAGS}, "link": marks.link or "", "color": marks.color or "", "size": marks.size or 0.0, "family": marks.family or "",
                 "description": ", ".join(described), "selection": [start, end]}
        if state != self.state:
            self.state = state
            if self._write_state is not None:
                self._write_state(state)
