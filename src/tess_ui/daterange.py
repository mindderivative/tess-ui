"""The rules of the Date Range Picker (the `DateRangePicker` view; ux spec Date Range Picker), with no window.

`RangeModel` holds what the popup knows: the committed `start` and `end`, the draft of the person who is choosing, the months shown, the day with the keyboard, the day the pointer is over,
and what each key and each pointer move means. `panels` is what the calendar draws (a day's states, its band and its accessible name), `preset_rows` the quick ranges, `validate` the
rules of the two typed fields. `sizes` and `panel_count` are the spec's tables.

Selection order: the first pick sets the start and clears the end (the draft); the second sets the end, commits and closes; a second pick before the start swaps them; the same day twice
is a one-day range; a pick after a complete range starts a new draft. While the start is set and the end is not, the band previews from the start to the day under the pointer, else to the
day with the keyboard; the preview changes no value. Days outside `min` and `max` are disabled, and while the end is to choose, so is every day more than `max_span` days (both ends
counted) from the start.

Dates are text, `year-month-day`. Not built: the touch pitch of 48. In right to left the view hands `key` the key with
Left and Right swapped (`event.step_key`) and draws the band's sides the other way round; the rules here do not change. The names of months and weekdays and the other words are translated (`tess_ui.i18n`) each time they are made.
"""

from __future__ import annotations

import calendar
import datetime
from dataclasses import dataclass
from typing import Any, Optional

from loguru import logger

from tess_ui import i18n, tokens
from tess_ui.i18n import N_, T

__all__ = ["FIRST_DAYS", "PRESET_LABELS", "RangeModel", "Validation", "add_months", "day_name", "level_of", "months_title", "panel_count", "parse", "preset_range", "prepare_presets",
           "short_date", "sizes", "span_text", "validate"]

#: The first day of the week: the `weekday()` (Monday 0) of the day a week starts on.
FIRST_DAYS = {"MONDAY": 0, "SUNDAY": 6, "SATURDAY": 5}
#: The quick ranges and their labels, in the order the spec lists them.
PRESET_LABELS = {"TODAY": N_("Today"), "LAST_7_DAYS": N_("Last 7 days"), "LAST_30_DAYS": N_("Last 30 days"), "THIS_MONTH": N_("This month")}
#: The window's edge margin: two panels show when the window less this on each side holds the popup.
EDGE = 24.0

#: How far a key looks for an enabled day, in steps.
REACH = 800


def level_of(density: Any) -> str:
    """The density level (`default`, `compact`, `dense`) of the view's `density` (empty is the default)."""
    return density if density in tokens.DENSITY_LEVELS else "default"


def parse(text: Any) -> Optional[datetime.date]:
    """The day of `year-month-day` (ten characters, a real day), else None."""
    if not isinstance(text, str) or len(text) != 10 or text[4] != "-" or text[7] != "-" or not (text[:4] + text[5:7] + text[8:]).isdigit():
        return None
    try:
        return datetime.date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        return None


def add_months(day: datetime.date, months: int) -> datetime.date:
    """The same day number `months` later, else the last day of that month (31 March plus one month is 30 April; 29 February plus 12 is 28 February)."""
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return datetime.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def short_date(day: datetime.date) -> str:
    """`March 3`."""
    return T("{month} {day}", month=i18n.month_name(day.month), day=day.day)


def day_name(day: datetime.date) -> str:
    """`Tuesday, 3 March 2026`: what a screen reader says of a day."""
    return T("{weekday}, {day} {month} {year}", weekday=i18n.weekday_name(day.weekday()), day=day.day, month=i18n.month_name(day.month), year=day.year)


def month_title(year: int, month: int) -> str:
    return T("{month} {year}", month=i18n.month_name(month), year=year)


def months_title(year: int, month: int, panels: int) -> str:
    """`April 2026 and May 2026` (one title with one panel)."""
    first = month_title(year, month)
    if panels < 2:
        return first
    y, m = divmod(year * 12 + month, 12)
    return T("{first} and {second}", first=first, second=month_title(y, m + 1))


def span_text(start: datetime.date, end: datetime.date) -> str:
    """`March 3 to March 9, 7 days`, `March 3, 1 day`."""
    days = (end - start).days + 1
    if days == 1:
        return T("{start}, 1 day", start=short_date(start))
    return T("{start} to {end}, {n} day", "{start} to {end}, {n} days", days, start=short_date(start), end=short_date(end))


def _range_text(start: datetime.date, end: datetime.date) -> str:
    """`March 3 to March 9` (a preset's description)."""
    return short_date(start) if start == end else T("{start} to {end}", start=short_date(start), end=short_date(end))


def preset_range(name: str, today: datetime.date) -> tuple[datetime.date, datetime.date]:
    """The range of the quick range `name` with `today` the current day."""
    if name == "TODAY":
        return today, today
    if name == "LAST_7_DAYS":
        return today - datetime.timedelta(days=6), today
    if name == "LAST_30_DAYS":
        return today - datetime.timedelta(days=29), today
    if name == "THIS_MONTH":
        return today.replace(day=1), today.replace(day=calendar.monthrange(today.year, today.month)[1])
    raise ValueError(f"no preset {name!r} (known: {', '.join(PRESET_LABELS)})")


def prepare_presets(value: Any, said: Optional[set[str]] = None) -> list[str]:
    """The names of the `Presets` (comma separated or a list), in the order written; an unknown name is ignored with one warning (`said` keeps what has been said)."""
    parts = value.split(",") if isinstance(value, str) else [str(v) for v in value] if isinstance(value, (list, tuple)) else []
    names: list[str] = []
    for part in parts:
        name = part.strip().upper()
        if not name:
            continue
        if name not in PRESET_LABELS:
            if said is None or name not in said:
                logger.warning(f"DateRangePicker: the preset {part.strip()!r} is not one of {', '.join(PRESET_LABELS)}; it is ignored")
                if said is not None:
                    said.add(name)
            continue
        if name not in names:
            names.append(name)
    return names


#: The tokens the popup's sizes come from: (default, compact, dense) beside the control height.
def sizes(level: str, panels: int = 2, presets: bool = False) -> dict[str, float]:
    """The sizes of the spec's table: `pitch` (the day, the field height), `panel` (7 pitches), `gap` (between panels and before the presets), `padding`, `presets` (the column's width), `width` (the
    popup, with the presets column when there is one and it is beside the panels) and `height` (8 pitches and the padding, without the presets that wrap above one panel)."""
    level = level_of(level)
    pitch = tokens.density_token(level, "control_height")
    panel = 7 * pitch
    gap = tokens.density_token(level, "range_gap")
    padding = tokens.density_token(level, "range_padding")
    column = tokens.density_token(level, "range_presets")
    width = panels * panel + (panels - 1) * gap + 2 * padding + ((column + gap) if (presets and panels > 1) else 0.0)
    return {"pitch": pitch, "panel": panel, "gap": gap, "padding": padding, "presets": column, "width": width, "height": 8 * pitch + 2 * padding}


def panel_count(window_width: float, level: str, presets: bool) -> int:
    """Two panels when the window less 24 dp on each side holds the two-month popup (with the presets column when there are presets), else one."""
    return 2 if window_width - 2 * EDGE >= sizes(level, 2, presets)["width"] else 1


@dataclass(frozen=True)
class Validation:
    """What the two typed fields say: `ok` and the pair (`start`, `end`, possibly empty), else the `message` and which field it is about (`field`: `start` or `end`)."""
    ok: bool
    start: str = ""
    end: str = ""
    message: str = ""
    field: str = ""


def _limits_text(earliest: str, latest: str) -> str:
    if earliest and latest:
        return T("Enter a date as year-month-day between {earliest} and {latest}", earliest=earliest, latest=latest)
    if earliest:
        return T("Enter a date as year-month-day on or after {earliest}", earliest=earliest)
    if latest:
        return T("Enter a date as year-month-day on or before {latest}", latest=latest)
    return T("Enter a date as year-month-day")


def validate(start: str, end: str, *, last: str = "end", earliest: str = "", latest: str = "", max_span: int = 0, required: bool = False) -> Validation:
    """The rules of the typed pair (spec, Behavior, typed mode). `last` is the field changed last: only it is named in an error, when both are wrong. Order: a text that is not a real day or is
    outside `earliest` and `latest`; one field empty; the end before the start; the period longer than `max_span`; both empty is valid unless `required`."""
    start, end = start.strip(), end.strip()
    low, high = parse(earliest), parse(latest)
    days: dict[str, Optional[datetime.date]] = {"start": parse(start), "end": parse(end)}
    texts = {"start": start, "end": end}
    bad = [f for f in ((last, "start" if last == "end" else "end")) if texts[f] != "" and (days[f] is None or (low and days[f] < low) or (high and days[f] > high))]  # type: ignore[operator]
    if bad:
        return Validation(False, start, end, _limits_text(earliest, latest), bad[0])
    if not start and not end:
        return Validation(False, "", "", T("Enter a start and an end date"), last) if required else Validation(True, "", "")
    if not start or not end:
        return Validation(False, start, end, T("Enter an end date, or clear both dates") if not end else T("Enter a start date, or clear both dates"), last)
    first, second = days["start"], days["end"]
    assert first is not None and second is not None
    if second < first:
        if last == "start":
            return Validation(False, start, end, T("Start date must be on or before the end date {end}", end=end), "start")
        return Validation(False, start, end, T("End date must be on or after the start date {start}", start=start), "end")
    if max_span and (second - first).days + 1 > max_span:
        return Validation(False, start, end, T("The period is at most {n} day", "The period is at most {n} days", max_span), last)
    return Validation(True, start, end)


class RangeModel:
    """See the module's note. `begin` opens the popup; `pick`, `key`, `hover`, `leave`, `preset`, `shift` and `set_panels` are what the person does in it; `result` holds a commit until
    it is taken (`take`)."""

    def __init__(self, level: str = "default") -> None:
        self.level = level_of(level)
        self.earliest = ""
        self.latest = ""
        self.max_span = 0
        self.first_day = "MONDAY"
        self.presets: list[str] = []
        self.start = ""
        self.end = ""
        self.draft_start = ""
        self.draft_end = ""
        self.open = False
        self.panels_shown = 2
        self.year = 2000
        self.month = 1
        self.focus = ""
        self.hovered = ""
        self.grid_focus = False
        self.today = datetime.date.today()
        self.result: Optional[tuple[str, str]] = None
        self.said = ""

    # -- the settings --------------------------------------------------------------------------------------------------------------

    def configure(self, *, earliest: Any = "", latest: Any = "", max_span: Any = 0, first_day: Any = "MONDAY", presets: list[str] | None = None, level: Any = None) -> None:
        """The limits and the settings the view hands over (the texts that are not a day count as none)."""
        self.earliest = earliest if parse(earliest) else ""
        self.latest = latest if parse(latest) else ""
        try:
            self.max_span = max(0, int(max_span or 0))
        except (TypeError, ValueError):
            self.max_span = 0
        self.first_day = first_day if first_day in FIRST_DAYS else "MONDAY"
        if presets is not None:
            self.presets = list(presets)
        if level is not None:
            self.level = level_of(level)

    # -- the limits ----------------------------------------------------------------------------------------------------------------

    def _to_choose(self) -> bool:
        """The end is to choose: the start is set and the end is not."""
        return bool(self.draft_start) and not self.draft_end

    def reason(self, day: datetime.date) -> str:
        """Why `day` cannot be chosen: `Outside the allowed dates`, `More than N days from the start`, or empty (in the app's language)."""
        text = day.isoformat()
        if (self.earliest and text < self.earliest) or (self.latest and text > self.latest):
            return T("Outside the allowed dates")
        if self.max_span and self._to_choose():
            anchor = parse(self.draft_start)
            if anchor is not None and abs((day - anchor).days) + 1 > self.max_span:
                return T("More than {n} day from the start", "More than {n} days from the start", self.max_span)
        return ""

    def enabled(self, day: datetime.date) -> bool:
        """Whether `day` can be chosen."""
        return self.reason(day) == ""

    def nearest_enabled(self, day: datetime.date) -> Optional[datetime.date]:
        """`day` if it can be chosen, else the nearest day that can (the later one first), else None."""
        for offset in range(REACH):
            for sign in (1, -1):
                try:
                    candidate = day + datetime.timedelta(days=sign * offset)
                except OverflowError:
                    continue
                if self.enabled(candidate):
                    return candidate
        return None

    def range_reason(self, start: datetime.date, end: datetime.date) -> str:
        """Why the range cannot be applied as a quick range (never clipped): outside the limits, or longer than `max_span`."""
        text_start, text_end = start.isoformat(), end.isoformat()
        if (self.earliest and text_start < self.earliest) or (self.latest and text_end > self.latest):
            return T("Outside the allowed dates")
        if self.max_span and (end - start).days + 1 > self.max_span:
            return T("The period is at most {n} day", "The period is at most {n} days", self.max_span)
        return ""

    # -- opening -------------------------------------------------------------------------------------------------------------------

    def begin(self, start: str, end: str, *, origin: str = "", panels: int = 2, today: Optional[datetime.date] = None) -> None:
        """Opens the popup on the committed range. From the End field with a start (`origin: end`) the end is to choose and the start stays. The months start on the start's month, else today's;
        the keyboard is on the start day, else today, else the nearest enabled day."""
        self.today = today or datetime.date.today()
        self.start, self.end = (start, end) if parse(start) and parse(end) else ("", "")
        self.draft_start, self.draft_end = self.start, self.end
        if origin == "end" and self.start:
            self.draft_end = ""
        self.hovered = ""
        self.grid_focus = False
        self.result = None
        self.said = ""
        self.panels_shown = 2 if panels >= 2 else 1
        anchor = parse(self.start) or self.today
        found = self.nearest_enabled(anchor) or anchor
        self.focus = found.isoformat()
        self.year, self.month = anchor.year, anchor.month
        self.open = True
        self._reveal()

    def end_open(self) -> None:
        """The popup closed without a commit (Escape, a press outside, focus loss): the draft is dropped."""
        self.open = False
        self.draft_start, self.draft_end = self.start, self.end
        self.hovered = ""
        self.grid_focus = False

    def set_committed(self, start: str, end: str) -> None:
        """The committed range changed from outside the popup (code, a typed pair): while the popup is closed the draft follows it."""
        self.start, self.end = start, end
        if not self.open:
            self.draft_start, self.draft_end = start, end

    def take(self) -> Optional[tuple[str, str]]:
        """The commit waiting to be told (`(start, end)`), once; None when there is none."""
        result, self.result = self.result, None
        return result

    # -- the months ----------------------------------------------------------------------------------------------------------------

    def _index(self, day: datetime.date) -> int:
        return day.year * 12 + day.month - 1

    def _reveal(self) -> None:
        """Shifts the months, by the least, so the day with the keyboard is in a panel."""
        day = parse(self.focus)
        if day is None:
            return
        first = self.year * 12 + self.month - 1
        index = self._index(day)
        if index < first:
            first = index
        elif index > first + self.panels_shown - 1:
            first = index - (self.panels_shown - 1)
        self.year, self.month = divmod(first, 12)
        self.month += 1

    def set_panels(self, panels: int) -> None:
        """The window changed width: one panel or two; the day with the keyboard stays in view."""
        self.panels_shown = 2 if panels >= 2 else 1
        if self.open:
            self._reveal()

    def shift(self, months: int) -> bool:
        """The previous and next buttons: both panels move by `months`; the day with the keyboard moves with them (the same day number, else the last). True when the months changed."""
        if not months:
            return False
        first = self.year * 12 + self.month - 1 + months
        self.year, self.month = divmod(first, 12)
        self.month += 1
        day = parse(self.focus)
        if day is not None:
            moved = add_months(day, months)
            target = moved if self.enabled(moved) else self.nearest_enabled(moved)
            if target is not None:
                self.focus = target.isoformat()
        self.said = months_title(self.year, self.month, self.panels_shown)
        return True

    # -- the person's moves ---------------------------------------------------------------------------------------------------------

    def pick(self, iso: str) -> bool:
        """A press, Enter or Space on a day (see the module's note). False when the day cannot be chosen."""
        day = parse(iso)
        if day is None or not self.open or not self.enabled(day):
            return False
        self.focus = iso
        if self._to_choose():
            low, high = sorted((self.draft_start, iso))
            self._commit(low, high)
        else:
            self.draft_start, self.draft_end = iso, ""
            self.said = T("Start date {date}, choose an end date", date=short_date(day))
        self._reveal()
        return True

    def _commit(self, start: str, end: str) -> None:
        self.start = self.draft_start = start
        self.end = self.draft_end = end
        self.result = (start, end)
        self.said = span_text(parse(start), parse(end))  # type: ignore[arg-type]
        self.open = False
        self.hovered = ""
        self.grid_focus = False

    def preset(self, name: str) -> bool:
        """A quick range: committed at once and the popup closes; False for one that is not offered or that breaks a limit."""
        if name not in self.presets:
            return False
        start, end = preset_range(name, self.today)
        if self.range_reason(start, end):
            return False
        self._commit(start.isoformat(), end.isoformat())
        return True

    def hover(self, iso: str) -> None:
        """The pointer is over a day (empty or a day that cannot be chosen: none)."""
        day = parse(iso)
        self.hovered = iso if day is not None and self.enabled(day) else ""

    def leave(self) -> None:
        """The pointer left the grid: the preview goes."""
        self.hovered = ""

    def _step(self, days: int) -> None:
        """Arrow keys: `days` later or earlier, skipping the days that cannot be chosen; none to land on: nothing moves."""
        day = parse(self.focus)
        if day is None:
            return
        for _ in range(REACH):
            try:
                day += datetime.timedelta(days=days)
            except OverflowError:
                return
            if self.enabled(day):
                self.focus = day.isoformat()
                return
            if (self.earliest and days < 0 and day.isoformat() < self.earliest) or (self.latest and days > 0 and day.isoformat() > self.latest):
                return

    def _week_edge(self, last: bool) -> None:
        day = parse(self.focus)
        if day is None:
            return
        first = day - datetime.timedelta(days=(day.weekday() - FIRST_DAYS[self.first_day]) % 7)
        days = [first + datetime.timedelta(days=k) for k in range(7)]
        for candidate in (reversed(days) if last else days):
            if self.enabled(candidate):
                self.focus = candidate.isoformat()
                return

    def _page(self, months: int) -> None:
        day = parse(self.focus)
        if day is None:
            return
        moved = add_months(day, months)
        target = moved if self.enabled(moved) else self.nearest_enabled(moved)
        first = self.year * 12 + self.month - 1 + months  # both panels move by the same step, so the day stays in its panel
        self.year, self.month = divmod(first, 12)
        self.month += 1
        if target is not None:
            self.focus = target.isoformat()

    def key(self, name: str, shift: bool = False) -> None:
        """A key in the grid (AC-DTP-3 of the Date Picker, across both panels). Left and Right: a day; Up and Down: a week; Home and End: the first and last day of the week; Page Up and Page Down:
        a month (Shift: a year); Enter and Space pick the day."""
        if not self.open:
            return
        before = (self.year, self.month)
        self.grid_focus = True
        if name in ("arrow_right", "right"):
            self._step(1)
        elif name in ("arrow_left", "left"):
            self._step(-1)
        elif name in ("arrow_down", "down"):
            self._step(7)
        elif name in ("arrow_up", "up"):
            self._step(-7)
        elif name == "home":
            self._week_edge(False)
        elif name == "end":
            self._week_edge(True)
        elif name in ("page_down", "pagedown"):
            self._page(12 if shift else 1)
        elif name in ("page_up", "pageup"):
            self._page(-12 if shift else -1)
        elif name in ("enter", "space", " "):
            self.pick(self.focus)
            return
        else:
            return
        if name not in ("page_down", "pagedown", "page_up", "pageup"):
            self._reveal()
        if (self.year, self.month) != before:
            self.said = months_title(self.year, self.month, self.panels_shown)

    # -- what the calendar draws ------------------------------------------------------------------------------------------------------

    def _preview_end(self) -> str:
        """The day the preview runs to: the day under the pointer, else the one with the keyboard (when the grid has it), while the end is to choose."""
        if not self._to_choose():
            return ""
        target = self.hovered or (self.focus if self.grid_focus else "")
        day = parse(target)
        return target if day is not None and self.enabled(day) else ""

    def preview_days(self) -> list[str]:
        """The days of the preview band, in order (empty when there is none)."""
        target = self._preview_end()
        if not target:
            return []
        low, high = sorted((self.draft_start, target))
        first, last = parse(low), parse(high)
        assert first is not None and last is not None
        return [(first + datetime.timedelta(days=k)).isoformat() for k in range((last - first).days + 1)]

    def preset_rows(self) -> list[dict[str, Any]]:
        """The quick ranges, in the order written: `name`, `label`, `text` (the range), `enabled`, `reason` and `description` (the reason, else the range)."""
        rows = []
        for name in self.presets:
            start, end = preset_range(name, self.today)
            reason = self.range_reason(start, end)
            text = _range_text(start, end)
            rows.append({"name": name, "label": i18n.translate(PRESET_LABELS[name]), "text": text, "enabled": reason == "", "reason": reason, "description": reason or text})
        return rows

    def panels(self) -> list[dict[str, Any]]:
        """The panels: `title`, the seven `weekdays` ({initial, name}), six `weeks` of seven cells, and `first` / `last` (the previous and next buttons sit on them). A cell: `iso` (empty for a
        blank cell, a day of the next or previous month), `day`, `label` (the accessible name), `description`, and the states `start`, `end`, `selected`, `middle`, `today`, `disabled`, `focused`,
        `circle` (a filled circle), `outline`, `band` (`full`, or `left` / `right`: the half of the cell the band covers, up to the circle's center), `cap_left`, `cap_right` (the band's rounded
        ends, at the first and last cell of a row and of a month) and `bar` (`solid`, or `dashed` for the preview, along the bottom edge of the band)."""
        chosen_start, chosen_end = self.draft_start, self.draft_end
        target = self._preview_end()
        previewing = bool(target) and target != chosen_start
        if chosen_start and chosen_end:
            lo, hi = sorted((chosen_start, chosen_end))
        elif previewing:
            lo, hi = sorted((chosen_start, target))
        else:
            lo = hi = ""
        banded = bool(lo) and lo != hi
        dashed = previewing and not chosen_end
        today = self.today.isoformat()
        shown_first = self.year * 12 + self.month - 1
        first_weekday = FIRST_DAYS[self.first_day]
        panels = []
        for index in range(self.panels_shown):
            year, month = divmod(shown_first + index, 12)
            month += 1
            first = datetime.date(year, month, 1)
            lead = (first.weekday() - first_weekday) % 7
            weeks = []
            for row in range(6):
                cells: list[dict[str, Any]] = []
                for col in range(7):
                    day = first + datetime.timedelta(days=row * 7 + col - lead)
                    if day.month != month:
                        cells.append({"key": f"blank{row}{col}", "iso": "", "day": "", "blank": True, "label": "", "description": "", "start": False, "end": False, "selected": False, "middle": False,
                                      "today": False, "disabled": False, "focused": False, "circle": False, "outline": False, "band": "", "cap_left": False, "cap_right": False, "bar": ""})
                        continue
                    iso = day.isoformat()
                    left_real = col > 0 and cells[col - 1]["iso"] != ""
                    right_real = col < 6 and (day + datetime.timedelta(days=1)).month == month
                    is_start, is_end = iso == chosen_start, iso == chosen_end
                    circle = is_start or is_end
                    band, cap_left, cap_right = "", False, False
                    if banded and lo <= iso <= hi:
                        if iso == lo:
                            band, cap_right = "right", not right_real
                        elif iso == hi:
                            band, cap_left = "left", not left_real
                        else:
                            band, cap_left, cap_right = "full", not left_real, not right_real
                    kind = ""
                    if chosen_start and chosen_end:
                        if is_start and is_end:
                            kind = "both"
                        elif is_start:
                            kind = "start"
                        elif is_end:
                            kind = "end"
                        elif chosen_start < iso < chosen_end:
                            kind = "middle"
                    elif is_start:
                        kind = "start"
                    label = day_name(day)
                    if kind == "both":
                        label = T("{day}, range start, range end", day=label)
                    elif kind == "start":
                        label = T("{day}, range start", day=label)
                    elif kind == "end":
                        label = T("{day}, range end", day=label)
                    elif kind == "middle":
                        label = T("{day}, in range", day=label)
                    reason = self.reason(day)
                    cells.append({
                        "key": iso, "iso": iso, "day": str(day.day), "blank": False, "label": label, "description": reason,
                        "start": is_start, "end": is_end, "selected": circle, "middle": kind == "middle", "today": iso == today, "disabled": reason != "",
                        "focused": self.grid_focus and iso == self.focus, "circle": circle, "outline": not circle and (iso == today or (previewing and iso == target)),
                        "band": band, "cap_left": cap_left, "cap_right": cap_right, "bar": ("dashed" if dashed else "solid") if band else "",
                    })
                weeks.append(cells)
            names = [(first_weekday + k) % 7 for k in range(7)]
            panels.append({
                "key": f"{year:04d}-{month:02d}", "title": month_title(year, month), "first": index == 0, "last": index == self.panels_shown - 1,
                "weekdays": [{"initial": i18n.weekday_initial(n), "name": i18n.weekday_name(n)} for n in names], "weeks": weeks,
            })
        return panels
