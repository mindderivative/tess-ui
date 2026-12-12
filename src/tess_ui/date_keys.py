"""The keyboard of a date picker's day grid, without a window: where the focused day goes for a key, where it starts, and whether typed text is a day that can be chosen.

`DatePicker_View.tdl` calls these through the expression functions `date_focus`, `date_start` and `date_valid` (`tess_ui.tel`). Days are `datetime.date`; the functions at
the bottom of the file take and give `year-month-day` text as the views hold it. A day outside `earliest` and `latest` (either may be `None`) is never returned: a key that
would land on one stops at the boundary instead.
"""

from __future__ import annotations

import calendar
import datetime
import re
from typing import Optional

__all__ = ["next_focus", "start_focus", "is_choosable", "focus_text", "start_text", "valid_text"]

_STEPS = {"arrow_left": -1, "arrow_right": 1, "arrow_up": -7, "arrow_down": 7}
_TEXT = re.compile(r"\d{4}-\d{2}-\d{2}")


def _clamp(day: datetime.date, earliest: Optional[datetime.date], latest: Optional[datetime.date]) -> datetime.date:
    if latest is not None and day > latest:
        day = latest
    if earliest is not None and day < earliest:
        day = earliest
    return day


def _month_shift(day: datetime.date, months: int) -> datetime.date:
    """`day` moved by `months`, keeping the day number, else the last day of that month (31 March, one month on, is 30 April)."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return datetime.date(year, month + 1, min(day.day, last))


def next_focus(day: datetime.date, key: str, shift: bool, week_starts: str, earliest: Optional[datetime.date], latest: Optional[datetime.date]) -> datetime.date:
    """The day the keyboard is on after `key` (an engine key name, `shift` held or not) with the keyboard on `day`; `day` itself for a key the grid does not use or one that
    cannot move (the year 1 or 9999, or the boundary). Left and Right move a day, Up and Down a week, Home and End go to the first and last day of the week (which starts on
    `week_starts`: `sunday` or `monday`), Page Up and Page Down a month and with `shift` a year. The result is held between `earliest` and `latest`."""
    try:
        if key in _STEPS:
            moved = day + datetime.timedelta(days=_STEPS[key])
        elif key in ("home", "end"):
            back = (day.weekday() - (6 if week_starts == "sunday" else 0)) % 7
            moved = day - datetime.timedelta(days=back) + datetime.timedelta(days=6 if key == "end" else 0)
        elif key in ("page_up", "page_down"):
            moved = _month_shift(day, (12 if shift else 1) * (-1 if key == "page_up" else 1))
        else:
            return day
    except (OverflowError, ValueError):
        return day
    return _clamp(moved, earliest, latest)


def is_choosable(day: datetime.date, earliest: Optional[datetime.date], latest: Optional[datetime.date]) -> bool:
    """Whether `day` is inside `earliest` and `latest`."""
    return (earliest is None or day >= earliest) and (latest is None or day <= latest)


def start_focus(current: Optional[datetime.date], today: datetime.date, earliest: Optional[datetime.date], latest: Optional[datetime.date]) -> datetime.date:
    """The day the keyboard starts on when the picker opens: `current` (the date the picker holds) if it can be chosen, else `today` if it can, else the nearest day that can."""
    for day in (current, today):
        if day is not None and is_choosable(day, earliest, latest):
            return day
    return _clamp(current or today, earliest, latest)


def _parse(text: object) -> Optional[datetime.date]:
    """The day `text` writes as `year-month-day`; `None` for empty text, text of another form and a day that does not exist."""
    value = str(text)
    if not _TEXT.fullmatch(value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def focus_text(iso: object, key: object, shift: object, week_starts: object, earliest: object, latest: object) -> str:
    """The day (`year-month-day`) the keyboard moves to from `iso` on `key`; `iso` for a key the day grid does not use. `earliest` and `latest` are `year-month-day` or empty."""
    day = _parse(iso)
    if day is None:
        return str(iso)
    return next_focus(day, str(key), bool(shift), str(week_starts), _parse(earliest), _parse(latest)).isoformat()


def start_text(date: object, today: object, earliest: object, latest: object) -> str:
    """The day (`year-month-day`) the keyboard starts on in a date picker holding `date` (empty for none) on `today`: `date` if it can be chosen, else `today`, else the nearest day that can."""
    now = _parse(today)
    if now is None:
        raise ValueError(f"{today!r} is not a date written year-month-day (2026-10-09)")
    return start_focus(_parse(date), now, _parse(earliest), _parse(latest)).isoformat()


def valid_text(text: object, earliest: object, latest: object) -> bool:
    """Whether `text` is a day written `year-month-day` that exists and lies between `earliest` and `latest` (empty for no limit)."""
    day = _parse(text)
    return day is not None and is_choosable(day, _parse(earliest), _parse(latest))
