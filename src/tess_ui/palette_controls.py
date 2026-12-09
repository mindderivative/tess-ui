"""The command palette's mind (`Palette`, the control of the `CommandPalette` view; ux spec Command Palette).

`PaletteControl` wraps `tess_ui.palette.PaletteModel`: the view hands it the host's `commands`, the field's `text`, the density and the room; it answers with the rows to draw, the
active row, the scroll offset that shows it, the sizes of the container and the announcement. The commands are read when the palette opens (going `open`) and not again while it is
open; the query is empty at every opening. A key the field hears (`command`: `key arrow_down`), a press on a row (`click 3`) and the pointer over one (`hover 3`) are done here, and
running a command tells the view once (`on_input` with the item the host gave), which closes the layer and calls the host.

The count is announced once, 300 ms after the last edit, as the text of a live region the view shows: `announce`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from tess_ui import breadcrumb, palette
from tess_ui.listeners import listen_window
from tess_ui.mind import Mind
from tess_ui.reactive import Signal

__all__ = ["ANNOUNCE_MS", "PaletteControl"]

#: How long after the last edit the count is announced.
ANNOUNCE_MS = 300


class PaletteControl(Mind):
    """The control of the widget kind `Palette` (made by the view builder; `values` are the node's properties).

    Two-way: `text` (the field's text) and `scroll` (the list's scroll offset). Read: `open`, `commands`, `max_results`, `level`, `command`. Out: `rows` (see `PaletteModel`), `active`
    (the place of the active row among `rows`, -1 none), `count` (how many commands match), `geo` (`width`, `top`, `max_height`, `list_height` of the container), `icons` (whether any command has an icon),
    `announce` (the count, said after a pause) and `ran` (the command last run, written before `on_input`)."""

    TWO_WAY = ("text", "scroll")
    READ = ("commands", "max_results", "level", "open")

    def __init__(self, window: Any, values: dict[str, Any], *, theme: Any = None, listen: Any = None) -> None:
        super().__init__(window, values, theme=theme, listen=listen)
        self.model = palette.PaletteModel(palette.level_of(values.get("level")))
        self.text = Signal("")
        self.scroll = Signal(0.0)
        self.rows = Signal([])
        self.active = Signal(-1)
        self.count = Signal(0)
        self.geo = Signal(palette.geometry(800.0, 600.0, "default", 0.0))
        self.icons = Signal(False)
        self.announce = Signal("")
        self.ran = Signal("")
        self._max_results = 8
        self._timer: Optional[Any] = None
        self._unlisten: Optional[Callable[[], None]] = None
        self.start_soon()

    # -- what the window says --------------------------------------------------------------------------------------------------

    def _room(self) -> tuple[float, float]:
        root = self.window.root
        return float(root.get("layout_width") or 800.0), float(root.get("layout_height") or 600.0)

    def _measure(self) -> None:
        """The sizes of the container, and the rows laid out in it (the text is measured in the window's own font)."""
        width, height = self._room()
        geo = palette.geometry(width, height, self.model.level, self.model.height(), self._max_results)
        breadcrumb.measure_with(self.window)
        self.model.fit(geo["width"])
        self.geo.set(geo)
        self.rows.set(list(self.model.rows))

    def _resized(self, event: Any = None) -> None:
        """The window changed size while the palette is open: it is centered and clamped again in the same frame; the query and the active row stay."""
        if not self.model.open:
            return
        self._measure()
        self.scroll.set(self.model.reveal(self.scroll.get(), self.geo.get()["list_height"]))
        self._flush_soon()

    # -- the view's values -----------------------------------------------------------------------------------------------------

    def _begin(self, values: dict[str, Any]) -> None:
        self._max_results = int(values.get("max_results") or 8)
        self.model.begin(values.get("commands") or [], values.get("level"))
        self.text.set("")
        self.scroll.set(0.0)
        self.announce.set("")
        if self._unlisten is None:
            self._unlisten = listen_window(self.window, "resize", self._resized)
        self._sync()

    def _stop(self) -> None:
        self.model.open = False
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self._unlisten is not None:
            self._unlisten()
            self._unlisten = None

    def _follow(self, values: dict[str, Any], edited: Callable[[str], bool]) -> bool:
        if not self._active:
            if self.model.open or self._unlisten is not None:
                self._stop()
            return False
        model, changed = self.model, False
        self._max_results = int(values.get("max_results") or 8)
        if palette.level_of(values.get("level")) != model.level:
            model.set_level(values.get("level"))
            changed = True
        if edited("text") and model.open and str(values.get("text") or "") != model.query:
            model.type(str(values.get("text") or ""))
            self.scroll.set(0.0)
            self._say_later()
            changed = True
        if edited("scroll") and float(values.get("scroll") or 0.0) != self.scroll.get():
            self.scroll.set(float(values.get("scroll") or 0.0))
        return changed

    def _run(self, word: str, rest: str) -> None:
        model = self.model
        if not model.open:  # a second Enter in the frame the palette closed in runs nothing
            return
        if word == "key":
            model.key(rest.partition(" ")[0], self.geo.get()["list_height"])
        elif word == "click" and rest.lstrip("-").isdigit():
            model.run(int(rest))
        elif word == "hover" and rest.lstrip("-").isdigit():
            model.hover(int(rest))
            self.active.set(model.active)  # the pointer is over it: it is on screen, so the list does not scroll
            return
        self._measure()
        self.scroll.set(model.reveal(self.scroll.get(), self.geo.get()["list_height"]))
        if model.result is not None:
            command, model.result = model.result, None
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self.ran.set(command.item)
            self._finish(command.item)

    # -- the announcement ------------------------------------------------------------------------------------------------------

    def _say_later(self) -> None:
        """One announcement 300 ms after the last edit: every edit before it starts the wait again."""
        if self._timer is not None:
            self._timer.cancel()
        self._timer = self.window.after(ANNOUNCE_MS, self._say)

    def _say(self) -> None:
        self._timer = None
        if self._dead or not self.model.open:
            return
        self.announce.set(palette.announcement(self.model.query, self.model.count, len(self.model.commands)))
        self._flush_soon()

    # -- for the view ----------------------------------------------------------------------------------------------------------

    def _sync(self) -> None:
        model = self.model
        self._measure()
        self.active.set(model.active)
        self.count.set(model.count)
        self.icons.set(model.has_icons)
        self.text.set(model.query)

    def dispose(self) -> None:
        self._stop()
        super().dispose()
