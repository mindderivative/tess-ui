"""The rich-text editor's behavior on one `TextInput`: a `RichDoc` kept in step with what is typed, its marks shown as the input's `style_spans`, and the format commands (Bold, Italic, Underline, Strikethrough, a link, a color, lists, headings).

`RichBinding` is made by `ComposedView` for an input that has `Rich_Doc` (the `RichEditor` view puts one there). It listens to the input: an edit is read from the input's new text (`RichDoc.edit_from`, with
the caret to settle a doubled letter), so the marks stay with their words; a caret move or a selection is read to say what the format is there (`state`: what the toolbar shows pressed). A format command
with a selection changes the marks of the range; with none it sets a pending format that the next typed text takes (and that goes when the caret moves). A change the program makes to the doc
(`doc.toggle(...)`, `doc.replace(...)`) is followed: the input's text and spans are set from it. While an IME composes the doc is left alone until the composition ends.

With a picture store, on an engine whose text input takes `inline_nodes`, the doc's images are drawn (`tess_ui.rich_images`): they are sent only when the engine cannot have them already (the images changed, the
text is set from here, or a placeholder's colors changed), and pictures can be inserted by the dialog, a command, a paste or a drop.

There are no clocks in it: everything runs from the input's events and the doc's `version`.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from loguru import logger

from tess_ui import tokens
from tess_ui.colour import format_hex
from tess_ui.follow import app_of
from tess_ui.i18n import T
from tess_ui.listeners import listen_window
from tess_ui.portal import Filter
from tess_ui.reactive import Effect, untrack
from tess_ui.rich_images import MAX_BYTES, MAX_SIDE, ImageStore, PictureError, Pictures, inline_images_supported, load_pixels, read_bounded
from tess_ui.richtext_model import HEADING_LEVELS, LINK_SCHEMES, LIST_KINDS, OBJECT, Image, Marks, RichDoc, app_link_name, link_check, list_marker
from tess_ui.spec import richtext

__all__ = ["COLOR_PALETTE", "FLAGS", "LINK_SCHEMES", "LOW_CONTRAST", "RichBinding", "check_link", "contrast_ratio"]

#: The flags the toolbar and the keys toggle: Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X.
FLAGS = ("bold", "italic", "underline", "strike")
_KEYS = {("b", False): "bold", ("i", False): "italic", ("u", False): "underline", ("x", True): "strike"}
_LIST_KEYS = {"7": "number", "&": "number", "8": "bullet", "*": "bullet"}  # Ctrl+Shift+7 and Ctrl+Shift+8: the key's name is the digit or what Shift makes of it
_HEADING_KEYS = {"1": 1, "2": 2, "3": 3, "0": 0}  # Ctrl+Alt+1 to 3: a heading of that level; Ctrl+Alt+0: a plain paragraph. Alt makes no other character of these keys
#: The theme roles of the color palette (what the palette's swatches set as a mark's `color`: a role follows the theme, light or dark) and the contrast ratio below which a color against the field's surface is flagged.
COLOR_PALETTE = ("primary", "secondary", "tertiary", "error", "on_surface_variant")
LOW_CONTRAST = 4.5
_MARKER_WIDTH = 8.0  # pixels a marker's character takes in the gutter, and what is added to them
_MARKER_PAD = 16.0
_MARKER_INDENT = 12.0  # pixels a marker moves toward the text for each level an item is nested (the text itself is not indented)
_BAR_GAP = 4.0  # pixels between a block's bar and what is nearer the text
_QUOTE_BAR = (4.0, "outline")  # a quote's bar: its width and theme role
_CODE_BAR = (2.0, "tertiary")  # a code block's: another width too, so that color is not the only difference
_QUOTE_KEYS = frozenset({"9", "("})  # Ctrl+Shift+9: the key's name is the digit or what Shift makes of it
_MODIFIER_KEYS = frozenset({"shift", "control", "ctrl", "alt", "alt_gr", "altgr", "meta", "super", "caps_lock"})  # keys that are only a modifier going down: they change nothing about Escape then Tab
_INDENT_KEYS = {"]": 1, "bracket_right": 1, "bracketright": 1, "[": -1, "bracket_left": -1, "bracketleft": -1}  # Ctrl+] makes a list item one level deeper, Ctrl+[ one level shallower
_ALL = ("bold", "italic", "underline", "strike", "color", "link", "size", "family")


def _names() -> dict[str, str]:
    return {"bold": T("Bold"), "italic": T("Italic"), "underline": T("Underline"), "strike": T("Strikethrough")}


def check_link(raw: Any) -> tuple[str | None, str]:
    """`(href, "")` for the text typed in the link dialog, or `(None, why)` when it is not a link the editor takes: `http:` and `https:` with a host, and `mailto:` with an address; nothing else
    (`javascript:`, `data:`, `file:`, a bare word, and not `app:` either: the dialog is for web and mail addresses, an app makes an `app:` link with `rich_set_link`). The edges are trimmed; a space, a control character or more than 2048 characters inside it is refused. The text is data: it is only stored.
    The rule is the model's (`link_check`); this gives its refusal in words for the dialog."""
    href, why = link_check(raw)
    if href is not None and app_link_name(href) is not None:
        href, why = None, "scheme"
    if href is not None:
        return href, ""
    return None, {"empty": T("Type a web address or an email address."), "chars": T("A link has no spaces or control characters."), "invalid": T("That is not a link."),
                  "scheme": T("A link starts with http://, https:// or mailto:."), "mailto": T("Add the email address after mailto:."), "host": T("Add the site's name after the slashes."), "app": T("A link starts with http://, https:// or mailto:."), "app_name": T("A link starts with http://, https:// or mailto:.")}[why]


def contrast_ratio(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    """The WCAG contrast ratio (1 to 21) of two colors, as `(r, g, b, a)` tuples; the alpha is ignored."""
    def light(color: tuple[int, int, int, int]) -> float:
        parts = [c / 255 for c in color[:3]]
        r, g, b_ = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _file_paths(uri_list: bytes) -> tuple[str, ...]:
    """The local files a `text/uri-list` names (RFC 2483: one URI a line, `#` a comment). A URI of another scheme or of another machine is left out: nothing is fetched."""
    found = []
    for line in uri_list.decode("utf-8", errors="replace").splitlines():
        if line.strip() and not line.startswith("#"):
            parts = urlsplit(line.strip())
            if parts.scheme == "file" and parts.netloc in ("", "localhost") and parts.path:
                found.append(unquote(parts.path))
    return tuple(found)


def _rtl(text: str) -> bool:
    """Whether the first letter of `text` that has a direction is a right-to-left one (the paragraph's base direction: an empty one or one with no letter is left to right)."""
    for char in text:
        kind = unicodedata.bidirectional(char)
        if kind in ("R", "AL"):
            return True
        if kind == "L":
            return False
    return False


#: How long between two turns of loading pictures, and after how many turns what has arrived is shown while more is to come.
_POLL_MS = 16
_SEND_TURNS = 30


class RichBinding:
    """One input's doc. `scheme` gives the theme's colors (a function, asked each time); `listen` is `Listeners.listen`; `write_text(text)` and `write_state(dict)` put the text and the state in the names the view bound
    (either may be `None`); `write_typed(text)` is `write_text` for the person's own typing (it may be `None`); `on_change()` is called after the person's edit has reached the doc; `stack` is an optional `UndoStack` the format commands go through;
    `images` is an optional picture store (`rich_images.ImageStore`), `write_image_open(bool)` and `write_image_alt(text)` work the view's image dialog, and `inserted()` is called after a picture has been put in."""

    def __init__(self, window: Any, node: Any, doc: RichDoc, *, scheme: Callable[[], Any], listen: Callable[[Any, str, Callable[[Any], None]], Callable[[], None]],
                 write_text: Callable[[str], None] | None = None, write_state: Callable[[dict[str, Any]], None] | None = None,
                 on_change: Callable[[], None] | None = None, stack: Any = None, read_only: bool = False,
                 write_typed: Callable[[str], None] | None = None, images: ImageStore | None = None, write_image_open: Callable[[bool], None] | None = None,
                 write_image_alt: Callable[[str], None] | None = None, inserted: Callable[[], None] | None = None) -> None:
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
        self._kept: tuple[int, int, str] | None = None  # the last selection that was not a caret, and the text it was in: the link dialog takes the focus (and the selection) away from the input
        self._link_error = ""
        self._asked: tuple[int, int, str] | None = None  # the selection the color palette was opened on (the palette takes the focus away from the input), and its text
        self._tab: tuple[str, int, int] | None = None  # the text and selection of a Tab that nested a list item, until a tab character the engine typed anyway has been taken out again
        self._tab_free = False  # Escape was the last key: the next Tab is the engine's own (it is how a keyboard user leaves the field)
        self._back: tuple[str, int] | None = None  # the text and caret of a Backspace at the start of a list item, until the engine's own deletion of the line feed has been put back
        self._markers: dict[str, Any] = {"markers_left": [], "markers_right": [], "bars_left": [], "bars_right": [], "gutter_left": 0.0, "gutter_right": 0.0}
        self._soon = False  # the markers are asked for and not yet made
        self._run = 0  # which run of typing the stack's merge key names: a new one starts when the caret leaves the run
        self._run_at: int | None = None  # where the next typed or deleted character must be for the run to go on (`None`: nowhere)
        self._size: Any = None
        self._cursor = "text"  # the pointer shape the input has now: a hand over a link that a click follows
        self._listen = listen
        self._write_image_open = write_image_open
        self._write_image_alt = write_image_alt
        self._inserted = inserted
        self._store: ImageStore | None = None
        self._pictures: Pictures | None = None
        self._sent: tuple[Any, ...] | None = ()  # the images the engine has, as `_images_key` says them (`None`: send them whatever they are)
        self._setting = False  # the text is about to be set with the images: a sync of the view in between is not to send them too
        self._box_colors: tuple[Any, Any] | None = None  # the colors of the placeholders the engine has, when it has any
        self._polling = False  # a turn of loading the pictures is due
        self._arrived = 0  # turns since a picture was loaded and not yet sent (0: none waits)
        self._crowded = False  # the pictures last sent held more pixels than there is room for, and some are being scaled down
        self._shape: tuple[float, float] | None = None  # the scale factor and field width the pictures were last looked at for
        self._pick: dict[str, Any] | None = None  # what the image dialog is about
        self._offered = False  # the toolbar has been told there are pictures (a frame after the start: what is published while the view is built is not followed)
        self._drop_undos: list[Callable[[], None]] = []  # the drop listeners, while a picture can be dropped in
        self._undos: list[Callable[[], None]] = []
        for event, fn in (("change", self._edited), ("caret_move", self._caret), ("focus", self._focused), ("key_down", self._key),
                          ("compose_start", self._compose_start), ("compose_end", self._compose_end), ("pointer_move", self._hover),
                          ("pointer_leave", self._hover), ("text_scroll", self._moved)):
            self._undos.append(listen(node, event, fn))
        if window is not None:
            self._undos.append(listen_window(window, "frame", self._frame))
            self._undos.append(listen_window(window, "closed", self._closed))
        self._use_store(images)
        self._effect = Effect(self._follow_doc)
        self._show_text()
        self._apply()
        self._engine_read_only()
        self._publish()
        self._markers_soon()
        self._offer_soon()

    def _offer_soon(self) -> None:
        if self._pictures is not None and not self._offered:
            self.window.after(0, self._offer)

    def _offer(self) -> None:
        if not self._gone and not self._offered:
            self._offered = True
            self._publish()

    def detach(self) -> None:
        """Stops listening; the input keeps what it shows."""
        self._gone = True
        if self._pictures is not None:
            self._pictures.close()
        self._effect.dispose()
        for undo in (*self._undos, *self._drop_undos):
            undo()
        self._undos, self._drop_undos = [], []

    def use(self, doc: RichDoc, *, read_only: bool, stack: Any, images: ImageStore | None = None) -> None:
        """The view's `Rich_Doc`, `Read_Only`, `Undo_Stack` and picture store as they are now: another doc is followed from here on."""
        self.read_only, self.stack = read_only, stack
        self._engine_read_only()
        if images is not self._store:
            self._use_store(images)
        self._wire_drops()
        if doc is not self.doc:
            self.doc = doc
            self._pending = None
            self._run_at = None
            self._effect.dispose()
            self._effect = Effect(self._follow_doc)
            self._show_text()
            self._apply()
            self._markers_soon()
        self._send_images()  # another store, or another theme for the placeholders
        self._offer_soon()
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
            self._set_text()

    # -- the pictures -------------------------------------------------------------------------------------------------------------

    def _use_store(self, store: ImageStore | None) -> None:
        had = self._pictures is not None
        if self._pictures is not None:
            self._pictures.close()
        self._arrived = 0
        self._store = store
        self._pictures = Pictures(store) if store is not None and inline_images_supported(self.window) else None
        self._sent = None if self._pictures is not None and had else ()
        if had and self._pictures is None:
            self.node.set(inline_nodes=[])
            self._box_colors = None
        self._wire_drops()

    def _wire_drops(self) -> None:
        """Listens for drops only while a picture can be put in: the engine takes a file drag over a node that listens for `file_drop` whatever its handlers say. The events are those of an engine that has inline images."""
        wanted = self._pictures is not None and not self.read_only
        if wanted and not self._drop_undos:
            self._drop_undos = [self._listen(self.node, event, fn) for event, fn in (("drag_over", self._drag_over), ("drop", self._drop), ("file_drop", self._file_drop))]
        elif not wanted and self._drop_undos:
            for undo in self._drop_undos:
                undo()
            self._drop_undos = []

    def _placeholder_colors(self) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int]]:
        scheme = self._scheme() or tokens.baseline_scheme()
        fill, edge = (tokens.resolve_color(name, scheme) for name in ("surface_variant", "outline"))
        return (fill[0], fill[1], fill[2], fill[3]), (edge[0], edge[1], edge[2], edge[3])

    def _images_key(self) -> tuple[Any, ...]:
        """What tells one list of the engine's images from another: each picture's source, size and description, in order, and which object character of the text it is on. Positions are not in it: the engine
        moves the images with the text."""
        text, nth, last = self.doc.text, 0, 0
        found = []
        for pos, image in self.doc.images:
            nth += text.count(OBJECT, last, pos)
            last = pos
            found.append((nth, image.source, image.width, image.height, image.alt))
        return tuple(found)

    def _entries(self) -> list[Any]:
        """The doc's images as `inline_nodes`, noted as what the engine has from here on."""
        assert self._pictures is not None
        self._measure()
        entries, placeholder = self._pictures.entries(self.doc.images, self.doc.text, self._placeholder_colors)
        self._sent = self._images_key()
        self._box_colors = self._placeholder_colors() if placeholder else None
        self._crowded = self._pictures.oversized(self.doc.images)
        self._watch()
        return entries

    # -- loading the pictures: a turn each frame or so while any is to come -----------------------------------------------------------

    def _measure(self) -> tuple[float, float]:
        """The window's scale factor and the field's width, given to the pictures."""
        scale, room = 1.0, 0.0
        try:
            scale = float(self.window.get("scale_factor") or 1.0)
            room = float(self.node.get("layout_width") or 0.0)
        except (AttributeError, TypeError, ValueError):
            pass
        if self._pictures is not None:
            self._pictures.scale, self._pictures.room = scale, room
        return scale, room

    def _refit(self) -> None:
        """After a picture left the text: those held with another number of pixels than they now are to have are loaded again, and sent together when they are there."""
        assert self._pictures is not None
        self._measure()
        if self._pictures.wants_more(self.doc.images):
            self._watch()

    def _watch(self) -> None:
        if not self._polling and not self._gone and self.window is not None and self._pictures is not None and (self._pictures.pending or self._arrived):
            self._polling = True
            self.window.after(_POLL_MS, self._load_step)

    def _load_step(self) -> None:
        """One turn of loading. What has arrived is sent when nothing more is to come, as soon as the pictures that held too many pixels have all been scaled down (there is room for others then), or
        every `_SEND_TURNS` turns in a long load: each send gives the engine all the pixels again, so not one for each picture."""
        self._polling = False
        if self._gone or self._pictures is None:
            return
        self._measure()
        if self._pictures.step(self.doc.images) and not self._arrived:
            self._arrived = 1
        elif self._arrived:
            self._arrived += 1
        freed = self._crowded and not self._pictures.oversized(self.doc.images)
        if self._arrived and (not self._pictures.pending or freed or self._arrived > _SEND_TURNS) and not self._composing and self._text() == self.doc.text:
            self._arrived = 0
            self._sent = None
            self._send_images()
            self._markers_soon()  # a picture's row is another height now
        self._watch()

    def _closed(self, _event: Any) -> None:
        """The window is gone: nothing more is loaded for it."""
        self._gone = True
        if self._pictures is not None:
            self._pictures.close()

    def _send_images(self) -> None:
        """Sends the images when the engine cannot have them already."""
        if self._pictures is None or self._setting or self._text() != self.doc.text:
            return
        if self._images_key() != self._sent or (self._box_colors is not None and self._box_colors != self._placeholder_colors()):
            entries = self._entries()
            self.node.set(inline_nodes=entries)

    def _set_text(self) -> None:
        """Puts the doc's text in the bound `Text` and in the input. The images go in the same call as the input's text: an entry is kept only where its old place still holds the object character."""
        if self._write_text is not None:
            self._setting = True
            try:
                self._write_text(self.doc.text)
            finally:
                self._setting = False
        if self._pictures is None:
            self.node.set(text=self.doc.text)
        else:
            self.node.set(text=self.doc.text, inline_nodes=self._entries())

    def _image_near(self) -> tuple[int, Image] | None:
        """The image the selection is, or the one right before the caret."""
        start, end = self.selection()
        pos = start if end == start + 1 else start - 1 if start == end else -1
        if not 0 <= pos < len(self.doc.text):
            return None
        image = self.doc.image_at(pos)
        return None if image is None else (pos, image)

    def _can_insert(self) -> bool:
        return self._pictures is not None and not self.read_only and not self._composing and not self._gone

    def _all_code(self, start: int, end: int) -> bool:
        """Whether every paragraph the range touches is code: it has no marks and no image, so what makes them does nothing there."""
        first, last = self.doc.paragraph_at(start), self.doc.paragraph_at(end)
        return all(kind == "code" for kind in self.doc.formats[first:last + 1])

    def _open_dialog(self, pick: dict[str, Any], alt: str | None) -> None:
        self._pick = pick
        if alt is not None and self._write_image_alt is not None:
            self._write_image_alt(alt)
        self._publish()
        if self._write_image_open is not None:
            self._write_image_open(True)

    def _close_dialog(self) -> None:
        self._pick = None
        if self._write_image_open is not None:
            self._write_image_open(False)
        self._publish()

    def _new_pick(self, where: tuple[int, int]) -> dict[str, Any]:
        return {"mode": "insert", "range": where, "text": self.doc.text, "data": None, "file": "", "error": "", "via": "", "paths": ()}

    def ask_image(self) -> bool:
        """Opens the image dialog (the toolbar's button): for the description of the image that is selected or right before the caret, else to choose one. Returns whether it opened."""
        if not self._can_insert() or self._all_code(*self.selection()):
            return False
        found = self._image_near()
        if found is None:
            self._open_dialog(self._new_pick(self.selection()), "")
        else:
            self._open_dialog({**self._new_pick((found[0], found[0] + 1)), "mode": "edit"}, found[1].alt)
        return True

    @staticmethod
    def _usable(data: bytes) -> str:
        """Why `data` cannot be inserted, in the dialog's words, or `""`."""
        try:
            load_pixels(data)
        except PictureError as error:
            if error.reason == "large":
                return T("The picture is too large: at most {side} pixels on a side and {size} MiB.", side=MAX_SIDE, size=MAX_BYTES // (1024 * 1024))
            return T("This file is not a picture that can be used.")
        return ""

    def _take(self, pick: dict[str, Any], data: bytes, name: str) -> bool:
        """Puts a picture's bytes in `pick`, or the reason they cannot be used. Returns whether they can."""
        error = self._usable(data)
        pick.update(data=None if error else data, file=name, error=error)
        return not error

    def _take_file(self, pick: dict[str, Any], paths: tuple[str, ...]) -> None:
        """The first of the files that is a picture; when none is, the reason for the first."""
        first = ""
        for path in paths:
            try:
                data = read_bounded(path)
            except OSError:
                pick.update(data=None, file=Path(path).name, error=T("This file is not a picture that can be used."))
            else:
                if self._take(pick, data, Path(path).name):
                    return
            first = first or pick["error"]
        pick["error"] = first

    def choose_image(self) -> bool:
        """The dialog's Choose file: asks for a picture with the app's file chooser. Returns whether it was asked for."""
        app = app_of(self.window)
        pick = self._pick
        if app is None or pick is None or pick["mode"] != "insert":
            return False

        def chosen(result: Any) -> None:
            if self._pick is pick and result.paths:
                self._take_file(pick, tuple(result.paths[:1]))
                self._publish()

        app.choose_file(T("Choose file"), filters=[Filter(T("Image"), ("*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "image/png", "image/jpeg", "image/gif", "image/webp"))],
                        on_result=chosen, window=app._appwindow_for(self.window))
        return True

    def apply_image(self, raw: Any) -> bool:
        """The dialog's Apply: with a description that is not blank, inserts the chosen picture, or gives the image its new description. Returns whether the doc changed."""
        pick = self._pick
        alt = " ".join(str(raw or "").replace(OBJECT, " ").splitlines()).strip()
        if pick is None or not alt or self.read_only:
            return False
        if pick["mode"] == "edit":
            pos = pick["range"][0]
            image = self.doc.image_at(pos) if pick["text"] == self.doc.text else None
            self._close_dialog()
            return False if image is None else self._describe(pos, replace(image, alt=alt))
        if pick["data"] is None or self._store is None:
            return False
        try:
            image = Image(self._store.add(pick["data"], pick["file"]), alt)
        except (OSError, ValueError) as error:
            logger.warning("rich text: the picture could not be kept: {}", error)
            pick["error"] = T("This file is not a picture that can be used.")
            self._publish()
            return False
        where = pick["range"] if pick["text"] == self.doc.text else self.selection()
        self._close_dialog()
        return self._insert(where[0], where[1], image)

    def insert_image(self, source: str, alt: str) -> bool:
        """Inserts the image `source` (one the app already has) over the selection, or at the caret. `ValueError` for a bad source or a blank description. Returns whether it was inserted (not in a read-only editor)."""
        image = Image(source, alt)
        if self.read_only:
            return False
        start, end = self.selection()
        return self._insert(start, end, image)

    def _insert(self, start: int, end: int, image: Image) -> bool:
        if self.doc.formats[self.doc.paragraph_at(start)] == "code":
            return False  # a code block holds no picture
        before = self.doc.copy() if self.stack is not None else None
        self._own = True
        try:
            self.doc.replace(start, end, "")
            self.doc.insert_image(start, image)
        finally:
            self._own = False
        self._pending = None
        self._run_at = None
        self._reset_input(start + 1)
        self._record(T("Image"), before, start, start + 1)
        self._finish_edit()
        if self._inserted is not None:
            self._inserted()
        return True

    def _describe(self, pos: int, image: Image) -> bool:
        before = self.doc.copy() if self.stack is not None else None
        caret = self.selection()[1]
        self._own = True
        try:
            if not self.doc.set_image(pos, image):
                return False
        finally:
            self._own = False
        self._run_at = None
        self._record(T("Image description"), before, caret, caret)
        self._finish_edit()
        return True

    def _paste(self, event: Any) -> None:
        """Ctrl+V when the clipboard offers a picture and no plain text: the dialog opens with it. Otherwise the engine pastes as it does."""
        app = app_of(self.window)
        clipboard = None if app is None else app._clipboard()
        if clipboard is None:
            return
        serial = clipboard.serial()
        mimes = clipboard.mimes()
        if "image/png" not in mimes or any(mime.startswith("text/plain") for mime in mimes):
            return
        data = clipboard.read("image/png", serial=serial)
        if data is None:
            return
        try:
            event.prevent_default()
        except (AttributeError, ValueError):
            pass  # nothing to prevent: a picture on the clipboard is nothing the engine pastes
        pick = self._new_pick(self.selection())
        self._take(pick, data, "pasted.png")
        self._open_dialog(pick, "")

    def _drag_over(self, event: Any) -> None:
        if self._can_insert() and "text/uri-list" in (getattr(event, "mimes", None) or ()) and "copy" in (getattr(event, "actions", None) or ("copy",)):
            event.accept("text/uri-list", "copy")

    def _dropped(self, event: Any, paths: tuple[str, ...], where: tuple[int, int], via: str) -> None:
        stop = getattr(event, "stop", None)
        if callable(stop):
            stop()
        pick = {**self._new_pick(where), "via": via, "paths": paths}
        self._take_file(pick, paths)
        self._open_dialog(pick, "")

    def _drop(self, event: Any) -> None:
        """A drop of files: the dialog opens with the first picture, to be put where it was dropped."""
        if not self._can_insert() or "text/uri-list" not in (getattr(event, "mimes", None) or ()):
            return
        data = event.read("text/uri-list")
        paths = () if data is None else _file_paths(data)
        if not paths:
            return
        at = self.offset_at(getattr(event, "x", None), getattr(event, "y", None))  # type: ignore[arg-type]
        self._dropped(event, paths, self.selection() if at is None else (at, at), "drop")

    def _file_drop(self, event: Any) -> None:
        """The engine's other event for dropped files, which has no place in it: the caret's is taken. One that only repeats a `drop` is passed over."""
        paths = tuple(str(path) for path in (getattr(event, "paths", None) or ()))
        if not paths or not self._can_insert():
            return
        if self._pick is not None and self._pick["via"] == "drop" and self._pick["paths"] == paths:
            stop = getattr(event, "stop", None)
            if callable(stop):
                stop()
            return
        self._dropped(event, paths, self.selection(), "file_drop")

    # -- what the person does ------------------------------------------------------------------------------------------------------

    def _edited(self, _event: Any) -> None:
        """An edit of the input's text: the doc takes it, the marks staying with their words."""
        if self._composing or self._gone or self.read_only:  # in a read-only field the view puts the text right: the doc does not take the edit
            return
        text = self._text()
        if text == self.doc.text:
            return
        _, caret = self.selection()
        caret = min(caret, len(text))
        before, kinds = self.doc.text, self.doc.lists
        formats, quotes = self.doc.formats, self.doc.quotes
        snap = self.doc.copy() if self.stack is not None else None
        back, self._back = self._back, None
        tab, self._tab = self._tab, None
        if tab is not None and before == tab[0] and text == before[:tab[1]] + "\t" + before[tab[2]:]:
            self._reset_input(tab[1], tab[2])  # Tab nested a list item and the engine typed a tab character as well: it is taken out again, the selection put back
            self._apply()
            self._publish()
            self._markers_soon()
            return
        if back is not None and back[0] == before and text == before[:back[1] - 1] + before[back[1]:]:
            self._put_back(before, back[1])  # Backspace at the start of a list item took the item out of the list: the engine also joined the line to the one above, which is not wanted
            return
        marks = self._pending if self._pending is not None and len(text) > len(self.doc.text) else None
        self._own = True
        try:
            start, removed, inserted = self.doc.edit_from(text, caret=caret, marks=marks)
            if removed == 0 and inserted == 1 and text[start] == "\n" and self._empty_item(before, kinds, start):
                # Enter in an empty list item lowers its level, or at level 0 ends the list: the line feed just typed is taken out again and the item is one level shallower or a plain paragraph
                self.doc.replace(start, start + 1, "")
                nested = self.doc.level_at(start) > 0
                if nested:
                    self.doc.indent(start, start, -1)
                else:
                    self.doc.set_list(start, start, None)
                self._own = False
                self._pending = None
                self._run_at = None
                self._reset_input(start)
                self._record(T("Outdent") if nested else T("End list"), snap, start, start)
                self._finish_edit()
                return
            ends = self._ends_block(before, formats, quotes, start) if removed == 0 and inserted == 1 and text[start] == "\n" else None
            if ends is not None:
                self.doc.replace(start, start + 1, "")  # the line feed just typed: no line is added
                at = start
                if ends == "code":
                    at = start - 1
                    self.doc.replace(at, start, "")  # the two empty lines become one
                    self.doc.set_format(at, at, None)
                else:
                    self.doc.set_quote(at, at, False)
                self._own = False
                self._pending = None
                self._run_at = None
                self._reset_input(at)
                self._record(T("End code block") if ends == "code" else T("End quote"), snap, start, at)
                self._finish_edit()
                return
        finally:
            self._own = False
        self._pending = None
        if self._pictures is not None and self._box_colors is None:
            key = self._images_key()  # the engine moved its images with the edit and dropped those whose character went. (With a placeholder shown, one more may now be within the limits: send.)
            gone, self._sent = key != self._sent, key
            if gone:
                self._refit()
        if self._write_typed is not None:
            # The view's own listener writes the typed text to the bound `Text` after this one. `_publish` below can sync the view (the state it writes is read by it), and a sync that finds
            # the bound text still the old one puts the old text back in the input: the doc and the input part, and the caret goes to the end. Write it first.
            self._write_typed(text)
        self._record_typing(snap, before, start, removed, inserted)
        self._finish_edit()

    # -- the undo stack: what is typed, and the changes that no format command made -----------------------------------------------------

    def _record(self, label: str, before: RichDoc | None, undo_caret: int, redo_caret: int, merge_key: str | None = None) -> None:
        """Puts a change that is already in the doc on the stack as one step, which sets the doc to what it was (`before`) or is now, and the caret where `undo_caret` or `redo_caret` says."""
        if self.stack is None or before is None:
            return
        after = self.doc.copy()
        fresh = [True]

        def do() -> None:
            if fresh[0]:  # `UndoStack.run` calls it once at once: the doc is already as the step leaves it
                fresh[0] = False
                return
            self._restore(after, redo_caret)

        self.stack.run(label, do, lambda: self._restore(before, undo_caret), merge_key=merge_key)

    def _restore(self, state: RichDoc, caret: int) -> None:
        """Undo and redo of a recorded step: the doc becomes `state` and the input follows, with the caret at `caret`."""
        self._pending = None
        self._run_at = None
        self._own = True  # the input is set once, below: with images, each set sends all their pixels
        try:
            self.doc.assign(state)
        finally:
            self._own = False
        self._reset_input(min(caret, len(self.doc.text)))
        self._apply()
        self._publish()
        self._markers_soon()

    def _record_typing(self, before: RichDoc | None, old: str, start: int, removed: int, inserted: int) -> None:
        """A person's edit of the text. One character typed or deleted joins the run before it (one step) while the caret has not left the run and the stack's gap has not passed; a line feed, a paste, a
        replaced selection or a composed word is a step of its own."""
        single = (removed == 0 and inserted == 1) or (removed == 1 and inserted == 0)
        if single and "\n" in (old[start:start + removed] if removed else self.doc.text[start:start + inserted]):
            single = False
        if not single:
            self._run_at = None
            self._record(T("Typing") if inserted else T("Delete"), before, start + removed, start + inserted)
            return
        if inserted:
            goes_on, at = self._run_at == start, start + 1
        else:
            goes_on, at = self._run_at in (start, start + 1), start
        if not goes_on:
            self._run += 1
        self._run_at = at
        self._record(T("Typing") if inserted else T("Delete"), before, start + removed, start + inserted, merge_key=f"typing:{self._run}")

    def _finish_edit(self) -> None:
        self._apply()
        self._publish()
        self._markers_soon()
        if self._on_change is not None:
            self._on_change()

    @staticmethod
    def _empty_item(text: str, kinds: tuple[str | None, ...], at: int) -> bool:
        """Whether `at` in `text` is in a paragraph with nothing in it that is a list item."""
        return kinds[text.count("\n", 0, at)] is not None and (at == 0 or text[at - 1] == "\n") and (at == len(text) or text[at] == "\n")

    @staticmethod
    def _ends_block(text: str, formats: tuple[str | None, ...], quotes: tuple[bool, ...], at: int) -> str | None:
        """What an Enter typed at `at` of `text` leaves: `"code"` in an empty last line of a code block whose line above is empty too, `"quote"` in an empty quoted paragraph that is the quote's last (code
        goes on instead), else `None`. A list item has its own rule, which comes first."""
        if not ((at == 0 or text[at - 1] == "\n") and (at == len(text) or text[at] == "\n")):
            return None
        index = text.count("\n", 0, at)
        last = index + 1 == len(formats)
        if formats[index] == "code":
            above = index > 0 and formats[index - 1] == "code" and quotes[index - 1] == quotes[index] and (at == 1 or text[at - 2] == "\n")
            return "code" if above and (last or formats[index + 1] != "code" or quotes[index + 1] != quotes[index]) else None
        return "quote" if quotes[index] and (last or not quotes[index + 1]) else None

    def _reset_input(self, caret: int, end: int | None = None) -> None:
        """The input's text is the doc's again, with the caret at character `caret` (the doc was changed after the input's own edit), or the selection from `caret` to `end`."""
        text = self.doc.text
        self._set_text()
        at = len(text[:caret].encode())
        self.node.set(selection=(at, at if end is None else len(text[:end].encode())))

    def _put_back(self, text: str, caret: int) -> None:
        self._reset_input(caret)
        self._finish_edit()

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
        """Ctrl+B, Ctrl+I, Ctrl+U, Ctrl+Shift+X, Ctrl+K (the link dialog), Ctrl+Shift+7 and Ctrl+Shift+8 (the lists), Ctrl+Alt+1 to 3 (headings; 0 a plain paragraph), Backspace at the start of a list item, Tab and Shift+Tab in
        a list item and Ctrl+] and Ctrl+[ (a list item one level deeper or shallower). Escape, then Tab, is the engine's own Tab."""
        key = str(getattr(event, "key", "")).lower()
        if key in _MODIFIER_KEYS:
            return  # a modifier going down is no key of its own: Escape, then Shift+Tab still counts as Escape, then Tab
        self._back = None
        self._tab = None
        free, self._tab_free = self._tab_free, False
        ctrl, alt, shift = bool(getattr(event, "ctrl", False)), bool(getattr(event, "alt", False)), bool(getattr(event, "shift", False))
        if not ctrl and not alt and key == "escape":
            self._tab_free = True  # the next Tab is not taken for nesting
            return
        if key == "tab" and not ctrl and not alt:
            if not free:
                self._tab_key(event, -1 if shift else 1)
            return
        if ctrl and not alt and not shift and key in _INDENT_KEYS:
            self.indent(_INDENT_KEYS[key])
            return
        if not ctrl and not alt and not shift and key == "backspace":
            self._backspace()
            return
        if ctrl and not alt and not shift and key == "v" and self._can_insert() and not self._all_code(*self.selection()):
            self._paste(event)
            return
        if ctrl and not alt and key in ("z", "y") and self.stack is not None and not self.read_only:
            self._undo_key(event, key, shift)
            return
        if ctrl and alt and not shift and key in _HEADING_KEYS:
            self.set_heading(_HEADING_KEYS[key], toggle=True)
            return
        if ctrl and alt and shift and key == "c":
            self.toggle_code()
            return
        if not ctrl or alt:
            return
        if shift and key in _QUOTE_KEYS:
            self.toggle_quote()
            return
        if key == "k" and not shift:
            self.ask_link()
            return
        kind = _LIST_KEYS.get(key) if shift else None
        if kind is not None:
            self.toggle_list(kind)
            return
        name = _KEYS.get((key, shift))
        if name is not None:
            self.toggle(name)

    def _undo_key(self, event: Any, key: str, shift: bool) -> None:
        """Ctrl+Z, Ctrl+Shift+Z and Ctrl+Y in an editor that has a stack: the stack's step (text, line breaks, lists and formats are all on it). The key is not the engine's own undo of the text, which
        would not know the formats; the key event is stopped so the window's action table does not run the same step again."""
        stop = getattr(event, "stop", None)
        if callable(stop):
            stop()
        if key == "y" or shift:
            self.stack.redo()
        else:
            self.stack.undo()

    def _tab_key(self, event: Any, delta: int) -> None:
        """Tab (`delta` 1) and Shift+Tab (-1): in a list item, or with a selection that touches one, the key nests the items one level deeper or shallower and is the editor's, never a typed tab character
        (an item that cannot move, the first one or one at its limit, takes the key too). Anywhere else, in a read-only editor and while an input method composes, it is left to the engine as it was. Escape
        first makes the next Tab the engine's own."""
        if self.read_only or self._composing:
            return
        start, end = self.selection()
        first, last = self.doc.paragraph_at(start), self.doc.paragraph_at(end)
        if not any(kind is not None for kind in self.doc.lists[first:last + 1]):
            return
        stop = getattr(event, "prevent_default", None)
        if callable(stop):
            try:
                stop()
            except ValueError:
                pass  # an engine that cannot cancel this key types a tab character: `_edited` takes it out again
        self._tab = (self.doc.text, start, end)
        self._indent(delta, start, end)

    def indent(self, delta: int = 1) -> bool:
        """Makes the list items of the selection (or the caret's) one level deeper (`delta` 1) or one shallower (-1): what Tab, Shift+Tab, Ctrl+] and Ctrl+[ do in an item. The first item of a list cannot go deeper, an item
        is at most one level deeper than the item above it and no deeper than level 5, and a paragraph that is no item is left alone. Returns whether anything changed (nothing in a read-only editor)."""
        if isinstance(delta, bool) or delta not in (-1, 1):
            raise ValueError(f"rich_indent: delta is 1 (deeper) or -1 (shallower), got {delta!r}")
        if self.read_only:
            return False
        start, end = self.selection()
        return self._indent(delta, start, end)

    def _indent(self, delta: int, start: int, end: int) -> bool:
        before = self.doc.copy() if self.stack is not None else None
        if not self.doc.indent(start, end, delta):  # the doc's own change: the field follows it
            return False
        self._record(T("Indent") if delta > 0 else T("Outdent"), before, start, end)
        self._pending = None
        self._run_at = None
        self._markers_soon()
        if self._on_change is not None:
            self._on_change()
        return True

    def _backspace(self) -> None:
        """Backspace with the caret at the start of a list item makes a nested item one level shallower, and an item of level 0 a plain paragraph; it joins nothing. An engine that cannot cancel the key deletes
        the line feed before the caret as well: `_edited` puts it back (`_back`)."""
        start, end = self.selection()
        if self.read_only or self._composing or start != end or (start > 0 and self.doc.text[start - 1] != "\n"):
            return
        index = self.doc.paragraph_at(start)
        formats, quotes = self.doc.formats, self.doc.quotes
        before = self.doc.copy() if self.stack is not None else None
        if self.doc.list_at(start) is not None:
            nested = self.doc.level_at(start) > 0
            if nested:
                self.doc.indent(start, start, -1)  # the doc's own change: the field follows it
            else:
                self.doc.set_list(start, start, None)
            label = T("Outdent") if nested else T("End list")
        elif formats[index] == "code" and (index == 0 or formats[index - 1] != "code" or quotes[index - 1] != quotes[index]):
            self.doc.set_format(start, start, None)
            label = T("End code block")
        elif quotes[index] and (index == 0 or not quotes[index - 1]):
            self.doc.set_quote(start, start, False)
            label = T("End quote")
        else:
            return
        self._record(label, before, start, start)
        self._back = (self.doc.text, start) if start > 0 else None
        self._markers_soon()
        if self._on_change is not None:
            self._on_change()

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
        if self._all_code(start, end):
            return False
        if start == end:
            base = self._pending if self._pending is not None else self.doc.marks_at(start)
            self._pending = base.with_(**{name: not getattr(base, name)})
            self._publish()
            return True
        return self._change(start, end, {name: not self.doc.has(start, end, name)}, _names()[name])

    def set_link(self, href: str | None) -> bool:
        """Makes the selection a link to `href`, an http, https or mailto address or an `app:name` link (`None` takes the link off; this is how an app makes an `app:` link, the dialog does not). No selection: nothing changes. Any other text is a `ValueError`: the model takes no other link."""
        if href is not None and link_check(href)[0] is None:
            raise ValueError(f"rich_set_link: the link is an http, https, mailto or app: link, or None, got {href!r}")
        if href is not None:
            href = link_check(href)[0]
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"link": href}, T("Link"))

    # -- the link dialog ---------------------------------------------------------------------------------------------------------

    def _range_to_link(self) -> tuple[int, int] | None:
        """The text a link is made on: the selection, or the last one that was not a caret when the dialog has taken the focus (and the selection) away; `None` when there is none."""
        start, end = self.selection()
        if start == end:
            if self._kept is None or self._kept[2] != self.doc.text:
                return None
            start, end = self._kept[0], self._kept[1]
        return None if self._all_code(start, end) else (start, end)

    def ask_link(self) -> bool:
        """Gets ready for the link dialog (the button and Ctrl+K): forgets an earlier refusal and keeps the selection. Returns whether there is something to link (not in a read-only editor, and with a selection);
        the dialog is the view's, and opens only when this is true (`can_link` of the state)."""
        self._link_error = ""
        self._publish()
        return not self.read_only and self._range_to_link() is not None

    def apply_link(self, raw: Any) -> bool:
        """Makes the selection a link to what was typed in the dialog, when `check_link` takes it; else nothing changes and the reason is the state's `link_error`. Returns whether the link was made."""
        href, why = check_link(raw)
        found = None if self.read_only else self._range_to_link()
        if href is not None and found is None:
            href, why = None, T("Select the text to make a link first.")
        self._link_error = why
        if href is None or found is None:
            self._publish()
            return False
        self._change(found[0], found[1], {"link": href}, T("Link"))
        self._publish()
        return True

    def remove_link(self) -> bool:
        """Takes the link off the selection (the dialog's Remove). Returns whether anything changed."""
        self._link_error = ""
        found = None if self.read_only else self._range_to_link()
        if found is None or not any(m.link and a < found[1] and b > found[0] for a, b, m in self.doc.marks):
            self._publish()
            return False
        self._change(found[0], found[1], {"link": None}, T("Remove link"))
        self._publish()
        return True

    # -- lists --------------------------------------------------------------------------------------------------------------------

    def toggle_list(self, kind: str) -> bool:
        """Makes the paragraphs of the selection (or the caret's) `kind` items (`bullet` or `number`), or plain paragraphs when they all are such items already. Returns whether anything changed
        (nothing in a read-only editor)."""
        if kind not in LIST_KINDS:
            raise ValueError(f"rich_toggle_list: {kind!r} is not a list, expected {', '.join(LIST_KINDS)}")
        if self.read_only:
            return False
        start, end = self.selection()
        first, last = self.doc.paragraph_at(start), self.doc.paragraph_at(end)
        target = None if all(self.doc.lists[i] == kind for i in range(first, last + 1)) else kind
        self._paragraphs(T("Bulleted list") if kind == "bullet" else T("Numbered list"), target)
        return True

    def set_heading(self, level: int, toggle: bool = False) -> bool:
        """Makes the paragraphs of the selection (or the caret's) headings of `level` (1 to 3), or plain paragraphs for 0. With `toggle` (the keys) paragraphs that all are such headings already become plain
        ones. Returns whether there was anything to do (nothing in a read-only editor)."""
        if isinstance(level, bool) or level not in (0, *HEADING_LEVELS):
            raise ValueError(f"rich_set_heading: the level is 0 (a plain paragraph) or {', '.join(map(str, HEADING_LEVELS))}, got {level!r}")
        if self.read_only:
            return False
        start, end = self.selection()
        first, last = self.doc.paragraph_at(start), self.doc.paragraph_at(end)
        same = all(self.doc.headings[i] == level and self.doc.formats[i] != "code" for i in range(first, last + 1))  # "Paragraph" on code makes it one
        target = None if level == 0 or (toggle and same) else f"h{level}"
        if not toggle and same:
            return False
        self._paragraphs(T("Paragraph") if target is None else T("Heading {level}", level=level), target)
        return True

    # -- quotes and code blocks -----------------------------------------------------------------------------------------------------

    def toggle_quote(self) -> bool:
        """Puts the paragraphs of the selection (or the caret's) in a quote, or takes them out when they all are in one. Returns whether anything changed (nothing in a read-only editor or while an input
        method composes)."""
        if self.read_only or self._composing:
            return False
        start, end = self.selection()
        on = not all(self.doc.quotes[self.doc.paragraph_at(start):self.doc.paragraph_at(end) + 1])
        self._step(T("Quote") if on else T("Remove quote"), lambda: self.doc.set_quote(start, end, on))
        return True

    def toggle_code(self) -> bool:
        """Makes the paragraphs of the selection (or the caret's) a code block, or plain paragraphs when they all are code. Returns whether anything changed (nothing in a read-only editor, while an input
        method composes, or when one of the paragraphs holds a picture)."""
        if self.read_only or self._composing:
            return False
        start, end = self.selection()
        if self._all_code(start, end):
            self._paragraphs(T("Remove code block"), None)
        elif not self._can_code(start, end):
            return False
        else:
            self._paragraphs(T("Code block"), "code")
        return True

    def _can_code(self, start: int, end: int) -> bool:
        a = self.doc.paragraph_range(self.doc.paragraph_at(start))[0]
        b = self.doc.paragraph_range(self.doc.paragraph_at(end))[1]
        return not any(a <= pos < b for pos, _ in self.doc.images)

    def _paragraphs(self, label: str, target: str | None) -> None:
        """Sets the format of the paragraphs of the selection as one step of the undo stack."""
        start, end = self.selection()
        self._step(label, lambda: self.doc.set_format(start, end, target))

    def _step(self, label: str, change: Callable[[], object]) -> None:
        """A change of paragraphs as one step of the undo stack, which gives each paragraph what it had (done and undone only while the text is the one it was made on)."""
        snap = self.doc.copy() if self.stack is not None else None  # the paragraphs after the range may have been pulled up a level (an item under one that stopped being an item): the whole doc comes back, not only the range
        text = self.doc.text

        def do() -> None:
            if self.doc.text == text:
                change()

        def undo() -> None:
            if self.doc.text == text and snap is not None:  # only a stack calls it, and then there is one
                self.doc.assign(snap)

        if self.stack is not None:
            self.stack.run(label, do, undo)
        else:
            do()

    def set_color(self, color: str | None) -> bool:
        """Colors the selection (a theme role or a CSS color; `None` takes the color off). No selection: nothing changes."""
        if color is not None and (not isinstance(color, str) or not color):
            raise ValueError(f"rich_set_color: the color is a non-empty text or None, got {color!r}")
        start, end = self.selection()
        return False if self.read_only or start == end else self._change(start, end, {"color": color}, T("Color"))

    def ask_color(self) -> bool:
        """Gets ready for the color palette (the toolbar's color button): keeps the selection, which the palette's buttons take the focus away from. Returns whether the palette may open (not in a read-only
        editor). With no selection the color chosen is the one of the text typed next."""
        start, end = self.selection()
        if self.read_only or self._all_code(start, end):
            return False
        self._asked = (start, end, self.doc.text) if start != end else None
        self._publish()  # the picker starts at the color here, in the theme of now
        return True

    def apply_color(self, color: str | None) -> bool:
        """Colors what the palette was opened on (`ask_color`), or the selection when it was not: `color` is a theme role or a CSS color, `None` takes the color off. With no selection the color is the one
        of the text typed next. The range is forgotten. Returns whether anything changed (nothing in a read-only editor)."""
        if color is not None and (not isinstance(color, str) or not color):
            raise ValueError(f"rich_apply_color: the color is a non-empty text or None, got {color!r}")
        asked, self._asked = self._asked, None
        if self.read_only:
            return False
        start, end = (asked[0], asked[1]) if asked is not None and asked[2] == self.doc.text else self.selection()
        if self._all_code(start, end):
            return False
        if start == end:
            base = self._pending if self._pending is not None else self.doc.marks_at(start)
            self._pending = base.with_(color=color)
            self._publish()
            return True
        return self._change(start, end, {"color": color}, T("Color"))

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
        """Sets marks on a range, as a step of the undo stack when there is one (it does and undoes only while the text is still the one it was made on). A range that is all code takes none."""
        if self._all_code(start, end):
            return False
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
        self._markers_soon()

    def _apply(self) -> None:
        """The doc's marks as the input's `style_spans`, when they are not what it has. A link is drawn as one, and its name goes to the engine when its text input keeps it (then a Ctrl+click on it,
        a click in a read-only field, is a `link` event); a size and a family go to the engine when its spans take them, and are left out when they do not."""
        scheme = self._scheme() or tokens.baseline_scheme()
        def color(name: str) -> tuple[int, int, int, int] | None:
            try:
                r, g, b, a = tokens.resolve_color(name, scheme)
            except (ValueError, KeyError, TypeError):
                return None  # a stored color that cannot be read is not drawn; the doc keeps it
            return (r, g, b, a)

        taken = richtext.engine_keys(self.window)
        spans = [(start, end, {key: value for key, value in style.items() if key not in richtext.ENGINE_KEYS or key in taken})
                 for start, end, style in self.doc.style_spans(color, tokens.resolve_color("primary", scheme))]
        spans = [span for span in spans if span[2]]
        if spans != self._spans:
            self.node.set(style_spans=spans)
            self._spans = spans
        self._send_images()

    # -- the markers of the lists ----------------------------------------------------------------------------------------------------

    def _markers_soon(self) -> None:
        """The markers are made once for all that came before the next frame (a scroll sends an event for each pointer move)."""
        if not self._soon and not self._gone and (self._has_gutter() or any(self._markers[key] for key in ("markers_left", "markers_right", "bars_left", "bars_right"))):
            self._soon = True
            self.window.after(0, self._flush_markers)

    def _has_gutter(self) -> bool:
        """Whether something is drawn beside the text: a list's markers, or a quote's or code block's bar."""
        return self.doc.has_list_items or any(self.doc.quotes) or "code" in self.doc.formats

    def _moved(self, _event: Any) -> None:
        if self._has_gutter():
            self._markers_soon()

    def _frame(self, _event: Any) -> None:
        """What no event of the input tells: the input has another size (the window was resized, a wrapped line broke elsewhere) or the window another scale factor."""
        if not self._gone and self._pictures is not None and self.doc.images:
            shape = self._measure()
            if shape != self._shape:
                self._shape = shape
                if self._pictures.wants_more(self.doc.images):
                    self._watch()
        if self._gone or not self._has_gutter():
            return
        try:
            size = (self.node.get("layout_width"), self.node.get("layout_height"))
        except ValueError:
            return
        if size != self._size:
            self._size = size
            self._markers_soon()

    def _flush_markers(self) -> None:
        self._soon = False
        if self._gone:
            return
        found = self._made_markers()
        if found != self._markers:
            self._markers = found
            self._publish(force=True)

    def _made_markers(self) -> dict[str, Any]:
        """Where the markers and bars go: a marker for each list item the engine shows, at the top of its first row (`line_rect`: the engine places the lines, wrapped, scrolled and folded), and a bar for each
        quoted or code paragraph, down to the next paragraph's top (the last one: its first row). A marker and a quote's bar are on the side the paragraph starts on (the left for left-to-right text, the
        right for right-to-left), a code block's bar on the left. The bars are outermost. An engine whose input has no `line_rect` shows none; the doc still has the lists and blocks."""
        left: list[dict[str, Any]] = []
        right: list[dict[str, Any]] = []
        bars_left: list[dict[str, Any]] = []
        bars_right: list[dict[str, Any]] = []
        find = getattr(self.node, "line_rect", None)
        if callable(find) and self._has_gutter():
            try:
                shown = float(self.node.get("layout_height") or 0.0)
            except (ValueError, TypeError):
                shown = 0.0

            def rect_of(index: int) -> Any:
                try:
                    return find(index)
                except ValueError:
                    return None

            def seen(top: float, height: float) -> bool:
                return not shown or (top + height >= 0 and top <= shown)

            numbers = self.doc.list_numbers()
            levels = self.doc.levels
            for index, kind in self.doc.list_items:
                rect = rect_of(index)
                if rect is None or not seen(rect[0], rect[1]):
                    continue
                a, b = self.doc.paragraph_range(index)
                (right if _rtl(self.doc.text[a:b]) else left).append({"line": index, "y": float(rect[0]), "h": float(rect[1]), "label": list_marker(kind, levels[index], numbers[index]), "level": levels[index]})
            formats, quotes = self.doc.formats, self.doc.quotes
            for index, (form, quoted) in enumerate(zip(formats, quotes)):
                if form != "code" and not quoted:
                    continue
                rect = rect_of(index)
                if rect is None:
                    continue
                below = rect_of(index + 1) if index + 1 < len(formats) else None
                top, height = float(rect[0]), float(rect[1])
                if below is not None:
                    height = max(height, float(below[0]) - top)
                if not seen(top, height):
                    continue
                if quoted:
                    a, b = self.doc.paragraph_range(index)
                    (bars_right if _rtl(self.doc.text[a:b]) else bars_left).append({"key": f"quote{index}", "kind": "quote", "y": top, "h": height, "w": _QUOTE_BAR[0], "color": _QUOTE_BAR[1]})
                if form == "code":
                    bars_left.append({"key": f"code{index}", "kind": "code", "y": top, "h": height, "w": _CODE_BAR[0], "color": _CODE_BAR[1]})

        def width(items: list[dict[str, Any]]) -> float:
            return _MARKER_PAD + _MARKER_WIDTH * max(len(item["label"]) for item in items) + _MARKER_INDENT * max(item["level"] for item in items) if items else 0.0

        def room(bars: list[dict[str, Any]], kind: str, size: float) -> float:
            return size + _BAR_GAP if any(bar["kind"] == kind for bar in bars) else 0.0

        quote_left, code_left, quote_right = room(bars_left, "quote", _QUOTE_BAR[0]), room(bars_left, "code", _CODE_BAR[0]), room(bars_right, "quote", _QUOTE_BAR[0])
        gutter_left, gutter_right = width(left), width(right)
        for items, gutter, side in ((left, gutter_left, "left"), (right, gutter_right, "right")):
            deepest = max((item["level"] for item in items), default=0)
            for item in items:
                inset = _MARKER_INDENT * (deepest - item["level"])  # a deeper item's marker is nearer the text, on the side the paragraph starts on; the text itself is not indented
                item["x"], item["w"] = (0.0, gutter - inset) if side == "left" else (inset, gutter - inset)
        for item in left:
            item["x"] += quote_left + code_left
        for bar in bars_left:
            bar["x"] = 0.0 if bar["kind"] == "quote" else quote_left
        for bar in bars_right:
            bar["x"] = gutter_right + _BAR_GAP  # outermost, past the markers
        return {"markers_left": left, "markers_right": right, "bars_left": bars_left, "bars_right": bars_right, "gutter_left": gutter_left + quote_left + code_left, "gutter_right": gutter_right + quote_right}

    def _describe_list(self, start: int) -> str:
        kind = self.doc.list_at(start)
        if kind is None:
            return ""
        item = T("Bulleted list item") if kind == "bullet" else f"{T('Numbered list item')} {self.doc.list_numbers()[self.doc.paragraph_at(start)]}"
        level = self.doc.level_at(start)
        return f"{item}, {T('level {level}', level=level + 1)}" if level else item

    def _low_contrast(self, color: str | None) -> bool:
        """Whether `color` is below `LOW_CONTRAST` against the surface the text is on, in the theme in use."""
        if color is None:
            return False
        scheme = self._scheme() or tokens.baseline_scheme()
        try:
            return contrast_ratio(tokens.resolve_color(color, scheme), tokens.resolve_color("surface", scheme)) < LOW_CONTRAST
        except (ValueError, KeyError, TypeError):
            return False

    def _color_hex(self, color: str | None) -> str:
        """`color` (a role or a CSS color) as the `#rrggbb` the picker starts at: the text's own color, `on_surface`, when there is none or it cannot be read."""
        scheme = self._scheme() or tokens.baseline_scheme()
        for name in (color, "on_surface"):
            if name is not None:
                try:
                    return format_hex(*tokens.resolve_color(name, scheme)[:3])
                except (ValueError, KeyError, TypeError):
                    pass
        return "#000000"

    def _publish(self, force: bool = False) -> None:
        """The state the view shows: the flags of the format at the caret or in the selection, its link and color, a description for assistive technology, the selection, the list format and the heading level of the
        caret's paragraph, whether its color is of low contrast, whether there is something to make a link of, the link dialog's refusal, and the list markers with the width of their gutters."""
        start, end = self.selection()
        if start != end:
            self._kept = (start, end, self.doc.text)
        marks = self.format_at()
        names = _names()
        described = [names[name] for name in FLAGS if getattr(marks, name)]
        if marks.link:
            described.append(T("Link"))
        item = self._describe_list(start)
        level = self.doc.heading_at(start)
        if level:
            item = T("Heading level {level}", level=level)
        if self.doc.formats[self.doc.paragraph_at(start)] == "code":
            item = T("Code block")
        if item:
            described.insert(0, item)
        if self.doc.quote_at(start):
            described.insert(0, T("Quote"))
        near = self._image_near()
        if near is not None:
            described.append(T("Image: {alt}", alt=near[1].alt))
        pick = self._pick
        state = {**{name: bool(getattr(marks, name)) for name in FLAGS}, "link": marks.link or "", "color": marks.color or "", "color_low_contrast": self._low_contrast(marks.color), "color_hex": self._color_hex(marks.color), "heading": level, "size": marks.size or 0.0, "family": marks.family or "",
                 "description": ", ".join(described), "selection": [start, end], "list": self.doc.list_at(start) or "", "list_level": self.doc.level_at(start), "can_link": not self.read_only and self._range_to_link() is not None,
                 "link_error": self._link_error, "images": self._offered and self._pictures is not None,
                 "image_mode": "" if pick is None else pick["mode"], "image_file": "" if pick is None else pick["file"], "image_error": "" if pick is None else pick["error"],
                 "image_ready": pick is not None and (pick["mode"] == "edit" or pick["data"] is not None),
                 "quote": all(self.doc.quotes[self.doc.paragraph_at(start):self.doc.paragraph_at(end) + 1]), "code": self._all_code(start, end), "can_code": self._all_code(start, end) or self._can_code(start, end), **self._markers}
        if force or state != self.state:
            self.state = state
            if self._write_state is not None:
                self._write_state(state)
