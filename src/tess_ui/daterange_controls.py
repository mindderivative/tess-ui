"""The date range picker's mind (`DateRange`, the control of the `DateRangePicker` view; ux spec Date Range Picker).

`DateRangeControl` wraps `tess_ui.daterange.RangeModel` and the typed-field rules (`validate`): the view hands it the committed `start` and `end`, the text of the two fields, the limits, the
presets and whether the popup is `popup_open`; it answers with the panels to draw, the quick ranges, the day with the keyboard, the error line and the announcement. A key the calendar hears
(`command`: `key arrow_down shift`), a press on a day (`click 2026-03-05`), the pointer over one (`hover 2026-03-05`), a quick range (`preset LAST_7_DAYS`), the month buttons (`prev`, `next`),
the calendar taking or losing the keyboard (`focus`, `blur`) and the leaving of the field pair or Enter in a field (`commit`) are done here. A completed change (the second day, a quick range,
a valid typed pair) writes `start` and `end` and tells the view once (`on_input`), which closes the popup and calls the host.

Code that sets `start` and `end` is read as it is: both days, the start not after the end, or both empty; anything else is ignored with one warning.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any, Optional

from loguru import logger

from tess_ui import daterange
from tess_ui.i18n import T
from tess_ui.listeners import listen_window
from tess_ui.mind import Mind
from tess_ui.reactive import Signal

__all__ = ["DateRangeControl"]

#: The names whose change is a change of the settings.
_SETTINGS = ("earliest", "latest", "max_span_days", "presets", "first_day_of_week", "level", "required")


class DateRangeControl(Mind):
    """The control of the widget kind `DateRange` (made by the view builder; `values` are the node's properties).

    Two-way: `start`, `end` (the committed range) and `start_text`, `end_text` (what the two fields hold). Read: `earliest`, `latest`, `max_span_days`, `presets`, `first_day_of_week`, `required`, `level`,
    `popup_open` (the popup is open) and `origin` (`start` or `end`: the field it was opened from), `command`. Out: `panels`, `preset_rows`, `focus_day`, `geo` (`panels`, how many months show),
    `error` and `error_field`, `announce`."""

    TWO_WAY = ("range_start", "range_end", "start_text", "end_text", "popup_open")
    READ = (*_SETTINGS, "origin")

    def __init__(self, window: Any, values: dict[str, Any], *, theme: Any = None, listen: Any = None) -> None:
        super().__init__(window, values, theme=theme, listen=listen)
        self.model = daterange.RangeModel(daterange.level_of(values.get("level")))
        self.range_start = Signal("")
        self.range_end = Signal("")
        self.start_text = Signal("")
        self.end_text = Signal("")
        self.panels = Signal([])
        self.preset_rows = Signal([])
        self.focus_day = Signal("")
        self.geo = Signal({"panels": 2})
        self.popup_open = Signal(False)
        self.error = Signal("")
        self.error_field = Signal("")
        self.announce = Signal("")
        self._texts = {"start": "", "end": ""}  # what the control has put in the fields or taken from them: a text that differs is the person's typing
        self._last = "end"  # the field typed in last
        self._said: set[str] = set()
        self._warned: set[tuple[str, str]] = set()
        self._unlisten: list[Callable[[], None]] = []
        self._judging = False
        self.start_soon()

    # -- the settings --------------------------------------------------------------------------------------------------------------

    def _settings(self, values: dict[str, Any]) -> None:
        names = daterange.prepare_presets(values.get("presets"), self._said)
        self.model.configure(earliest=str(values.get("earliest") or ""), latest=str(values.get("latest") or ""), max_span=values.get("max_span_days"),
                             first_day=str(values.get("first_day_of_week") or "MONDAY"), presets=names, level=values.get("level"))

    def _validate_args(self, values: dict[str, Any]) -> dict[str, Any]:
        return {"earliest": self.model.earliest, "latest": self.model.latest, "max_span": self.model.max_span, "required": bool(values.get("required"))}

    def _today(self) -> datetime.date:
        from tess_ui import tel

        return tel._local_today()

    def _room(self) -> float:
        return float(self.window.root.get("layout_width") or 800.0)

    def _panels(self) -> int:
        return daterange.panel_count(self._room(), self.model.level, bool(self.model.presets))

    # -- the view's values -----------------------------------------------------------------------------------------------------

    def _begin(self, values: dict[str, Any]) -> None:
        self._settings(values)
        self._take_code(values, first=True)
        self._sync()

    def _follow(self, values: dict[str, Any], edited: Callable[[str], bool]) -> bool:
        changed = False
        if any(edited(name) for name in _SETTINGS):
            self._settings(values)
            changed = True
        if edited("range_start") or edited("range_end"):
            changed = self._take_code(values) or changed
        if edited("start_text") or edited("end_text"):
            changed = self._typed(values) or changed
        if edited("popup_open"):
            wanted = bool(values.get("popup_open"))
            self.popup_open.set(wanted)  # what the view holds is what the control holds (a flush writes it back)
            if wanted and not self.model.open:
                self._open(values)
            elif not wanted and (self.model.open or self._unlisten):
                self._stop()
            changed = True
        return changed

    def _take_code(self, values: dict[str, Any], first: bool = False) -> bool:
        """The host's `start` and `end`: a range, or both empty; else ignored with one warning."""
        start, end = str(values.get("range_start") or ""), str(values.get("range_end") or "")
        if (start, end) == (self.model.start, self.model.end) and not first:
            return False
        first_day, last_day = daterange.parse(start), daterange.parse(end)
        if (not start and not end) or (first_day is not None and last_day is not None and first_day <= last_day):
            self.model.set_committed(start, end)
            self._write_texts(start, end)
            self.error.set("")
            self.error_field.set("")
            self.range_start.set(start)
            self.range_end.set(end)
            return True
        if not self._judging:  # the host may be setting the two in turn: it is judged once the turn is over
            self._judging = True
            self.window.after(0, self._judge)
        return False

    def _judge(self) -> None:
        self._judging = False
        if self._dead:
            return
        start, end = str(self._values.get("range_start") or ""), str(self._values.get("range_end") or "")
        first_day, last_day = daterange.parse(start), daterange.parse(end)
        if (start, end) == (self.model.start, self.model.end) or (not start and not end) or (first_day is not None and last_day is not None and first_day <= last_day):
            return
        if (start, end) not in self._warned:
            self._warned.add((start, end))
            logger.warning(f"DateRangePicker: Start {start!r} and End {end!r} are not a range (both days with the start not after the end, or both empty); they are ignored")

    def _write_texts(self, start: str, end: str) -> None:
        self._texts = {"start": start, "end": end}
        self.start_text.set(start)
        self.end_text.set(end)

    # -- the typed fields ------------------------------------------------------------------------------------------------------

    def _typed(self, values: dict[str, Any]) -> bool:
        """The person typed in a field: after an error the pair is checked on every change (a valid one commits); before one, on `commit` only."""
        typed = {"start": str(values.get("start_text") or ""), "end": str(values.get("end_text") or "")}
        moved = [name for name in ("start", "end") if typed[name] != self._texts[name]]
        if not moved:
            return False
        self._last = moved[-1]
        self._texts = typed
        self.start_text.set(typed["start"])  # what the view holds is what the control holds, so a flush does not give the view an older text back
        self.end_text.set(typed["end"])
        if self.error.get():
            return self._check(values)
        return False

    def _check(self, values: dict[str, Any]) -> bool:
        """The rules of the typed pair: an error is shown (the other field named in its text), or a valid pair is committed. True when anything the view shows changed."""
        verdict = daterange.validate(self._texts["start"], self._texts["end"], last=self._last, **self._validate_args(values))
        if not verdict.ok:
            changed = (self.error.get(), self.error_field.get()) != (verdict.message, verdict.field)
            self.error.set(verdict.message)
            self.error_field.set(verdict.field)
            return changed
        changed = bool(self.error.get())
        self.error.set("")
        self.error_field.set("")
        if (verdict.start, verdict.end) != (self.model.start, self.model.end):
            self.model.set_committed(verdict.start, verdict.end)
            self._write_texts(verdict.start, verdict.end)
            self.range_start.set(verdict.start)
            self.range_end.set(verdict.end)
            self.model.said = daterange.span_text(daterange.parse(verdict.start), daterange.parse(verdict.end)) if verdict.start else T("Date range cleared")  # type: ignore[arg-type]
            self._announce()
            self._finish((verdict.start, verdict.end))
            return True
        return changed

    # -- the popup ---------------------------------------------------------------------------------------------------------------

    def _open(self, values: dict[str, Any]) -> None:
        self.model.begin(self.model.start, self.model.end, origin=str(values.get("origin") or ""), panels=self._panels(), today=self._today())
        if not self._unlisten:
            self._unlisten = [listen_window(self.window, "resize", self._resized), listen_window(self.window, "active", self._activated)]

    def _stop(self) -> None:
        self.model.end_open()
        for undo in self._unlisten:
            undo()
        self._unlisten = []

    def _resized(self, event: Any = None) -> None:
        if not self.model.open:
            return
        self.model.set_panels(self._panels())
        self._sync()
        self._flush_soon()

    def _activated(self, event: Any = None) -> None:
        """The window lost the focus while the popup is open: it closes without writing, and the draft is dropped."""
        if self.model.open and getattr(event, "active", True) is False:
            self._stop()
            self.popup_open.set(False)
            self._sync()
            self._flush_soon()

    def _run(self, word: str, rest: str) -> None:
        model = self.model
        if word == "commit":
            if not model.open:
                self._check(self._values)
            return
        if not model.open:  # a second key in the frame the popup closed in does nothing
            return
        argument = rest.partition(" ")[0]
        if word == "key":
            model.key(argument, "shift" in rest.split(" ")[1:])
        elif word == "click":
            model.pick(argument)
        elif word == "hover":
            model.hover(argument)
        elif word == "leave":
            model.leave()
        elif word == "preset":
            model.preset(argument)
        elif word == "prev":
            model.shift(-1)
        elif word == "next":
            model.shift(1)
        elif word == "focus":
            model.grid_focus = True
        elif word == "blur":
            model.grid_focus = False
        result = model.take()
        if result is not None:
            self._committed(*result)
        self._announce()

    def _committed(self, start: str, end: str) -> None:
        self._write_texts(start, end)
        self.error.set("")
        self.error_field.set("")
        self.range_start.set(start)
        self.range_end.set(end)
        self._finish((start, end))

    def _announce(self) -> None:
        if self.model.said:
            self.announce.set(self.model.said)
            self.model.said = ""

    # -- for the view ----------------------------------------------------------------------------------------------------------

    def _sync(self) -> None:
        model = self.model
        shown = model.open
        self.panels.set(model.panels() if shown else [])
        self.preset_rows.set(model.preset_rows() if shown else [])
        self.focus_day.set(model.focus if shown and model.grid_focus else "")
        self.geo.set({"panels": model.panels_shown})

    def dispose(self) -> None:
        self._stop()
        super().dispose()
