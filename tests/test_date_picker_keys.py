"""The keyboard and the assistive technology tree of the date picker's day grid (ux spec Date Picker, AC-DTP-3, AC-DTP-6, AC-DTP-7, AC-DTP-8)."""

import datetime

import pytest

from tess_ui import date_keys, tel
from tess_ui.date_keys import next_focus, start_focus

from test_date_picker import VM, day, day_path, opened, p, settle  # noqa: F401  (VM is the view model `opened` binds)

D = datetime.date.fromisoformat


def go(iso, key, shift=False, week="sunday", earliest=None, latest=None):
    return next_focus(D(iso), key, shift, week, D(earliest) if earliest else None, D(latest) if latest else None).isoformat()


# -- the keys, without a window ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("start, key, expected", [
    ("2026-12-11", "arrow_right", "2026-12-12"),
    ("2026-12-11", "arrow_left", "2026-12-10"),
    ("2026-12-11", "arrow_down", "2026-12-18"),
    ("2026-12-11", "arrow_up", "2026-12-04"),
    ("2026-12-31", "arrow_right", "2027-01-01"),
    ("2026-03-01", "arrow_left", "2026-02-28"),
    ("2026-12-28", "arrow_down", "2027-01-04"),
    ("2026-01-03", "arrow_up", "2025-12-27"),
    ("2024-02-28", "arrow_right", "2024-02-29"),
])
def test_the_arrows_move_a_day_or_a_week_across_the_borders_of_the_months(start, key, expected):
    assert go(start, key) == expected


@pytest.mark.parametrize("start, key, week, expected", [
    ("2026-12-11", "home", "sunday", "2026-12-06"),   # a Friday
    ("2026-12-11", "end", "sunday", "2026-12-12"),
    ("2026-12-11", "home", "monday", "2026-12-07"),
    ("2026-12-11", "end", "monday", "2026-12-13"),
    ("2026-12-06", "home", "sunday", "2026-12-06"),   # a Sunday opens a sunday week and closes a monday week
    ("2026-12-06", "end", "sunday", "2026-12-12"),
    ("2026-12-06", "home", "monday", "2026-11-30"),
    ("2026-12-06", "end", "monday", "2026-12-06"),
    ("2026-12-07", "home", "monday", "2026-12-07"),   # a Monday
    ("2026-12-07", "home", "sunday", "2026-12-06"),
    ("2026-12-07", "end", "sunday", "2026-12-12"),
])
def test_home_and_end_go_to_the_first_and_last_day_of_the_week_the_picker_starts_on(start, key, week, expected):
    assert go(start, key, week=week) == expected


@pytest.mark.parametrize("start, key, shift, expected", [
    ("2026-03-31", "page_down", False, "2026-04-30"),
    ("2026-03-31", "page_up", False, "2026-02-28"),
    ("2026-12-15", "page_down", False, "2027-01-15"),
    ("2026-01-15", "page_up", False, "2025-12-15"),
    ("2028-03-31", "page_up", False, "2028-02-29"),
    ("2024-02-29", "page_down", True, "2025-02-28"),
    ("2024-02-29", "page_up", True, "2023-02-28"),
    ("2024-02-29", "page_down", True, "2025-02-28"),
    ("2026-10-09", "page_down", True, "2027-10-09"),
    ("2026-10-09", "page_up", True, "2025-10-09"),
])
def test_page_keys_change_the_month_or_with_shift_the_year_and_keep_the_day_or_the_last_one(start, key, shift, expected):
    assert go(start, key, shift) == expected


def test_a_key_the_grid_does_not_use_leaves_the_day():
    assert go("2026-12-11", "enter") == go("2026-12-11", "a") == go("2026-12-11", "tab") == "2026-12-11"


@pytest.mark.parametrize("start, key, shift, expected", [
    ("2026-12-11", "arrow_left", False, "2026-12-10"),
    ("2026-12-10", "arrow_left", False, "2026-12-10"),     # the first day that can be chosen: nothing moves
    ("2026-12-12", "arrow_up", False, "2026-12-10"),       # a week back is before it: stops at it
    ("2026-12-20", "arrow_right", False, "2026-12-20"),
    ("2026-12-18", "arrow_down", False, "2026-12-20"),
    ("2026-12-14", "home", False, "2026-12-13"),
    ("2026-12-11", "home", False, "2026-12-10"),            # Sunday the 6th is before the limit
    ("2026-12-19", "end", False, "2026-12-19"),
    ("2026-12-15", "page_up", False, "2026-12-10"),
    ("2026-12-15", "page_down", False, "2026-12-20"),
    ("2026-12-15", "page_down", True, "2026-12-20"),
    ("2026-12-15", "page_up", True, "2026-12-10"),
])
def test_keys_never_land_on_a_day_outside_the_limits_and_stop_at_the_boundary(start, key, shift, expected):
    assert go(start, key, shift, earliest="2026-12-10", latest="2026-12-20") == expected


def test_end_stops_at_the_last_day_that_can_be_chosen_when_the_week_goes_on_past_it():
    assert go("2026-12-16", "end", week="monday", earliest="2026-12-10", latest="2026-12-20") == "2026-12-20"
    assert go("2026-12-16", "end", week="monday", earliest="2026-12-10", latest="2026-12-18") == "2026-12-18"
    assert go("2026-12-16", "home", week="monday", earliest="2026-12-15", latest="2026-12-20") == "2026-12-15"


def test_the_keyboard_starts_on_the_date_else_today_else_the_nearest_day_that_can_be_chosen():
    today = D("2026-12-11")
    assert start_focus(D("2026-12-05"), today, None, None) == D("2026-12-05")
    assert start_focus(None, today, None, None) == today
    assert start_focus(D("2026-12-05"), today, D("2026-12-08"), None) == today     # the date is before the limit: today
    assert start_focus(D("2026-12-05"), today, D("2026-12-12"), None) == D("2026-12-12")  # neither: the nearest day that can be chosen
    assert start_focus(None, today, None, D("2026-12-01")) == D("2026-12-01")
    assert start_focus(D("2027-01-09"), today, None, D("2026-12-01")) == D("2026-12-01")


def test_the_text_forms_the_views_call_take_and_give_year_month_day():
    assert tel.HOST_FUNCTIONS["date_focus"]("2026-03-31", "page_down", False, "sunday", "", "") == "2026-04-30"
    assert tel.HOST_FUNCTIONS["date_start"]("", "2026-12-11", "", "") == "2026-12-11"
    assert tel.HOST_FUNCTIONS["date_valid"]("2026-12-11", "2026-12-01", "2026-12-31") is True
    assert tel.HOST_FUNCTIONS["date_valid"]("2027-01-01", "2026-12-01", "2026-12-31") is False
    assert [date_keys.valid_text(t, "", "") for t in ("2026-02-29", "2026-13-01", "2026-1-1", "20261225", "", "2026-02-28")] == [False, False, False, False, False, True]


# -- the grid in a window ------------------------------------------------------------------------------------------------


def focused(view):
    found = [k for k, n in view._built.nodes.items() if n.get("focused") is True and ".day[" in k and k.endswith("]")]
    assert len(found) == 1, found
    return found[0][found[0].index(".day[") + 5:-1]


def press(view, *keys):
    for key in keys:
        shift = key.startswith("shift+")
        view.window.simulate("key_down", key=key.removeprefix("shift+"), shift=shift)
        settle(view, 6)


def heading(view):
    return p(view, "month_bar.month").get("text")


def test_the_picker_opens_with_the_keyboard_on_the_day_of_the_date(tmp_path):
    view, _ = opened(tmp_path)
    assert focused(view) == "2026-10-09"


def test_the_arrows_and_page_keys_walk_the_grid_across_months_and_update_the_heading(tmp_path):
    view, _ = opened(tmp_path, date="2026-03-31")
    assert focused(view) == "2026-03-31" and heading(view) == "March 2026"
    steps = [("page_down", "2026-04-30", "April 2026"), ("page_up", "2026-03-30", "March 2026"), ("arrow_down", "2026-04-06", "April 2026"),
             ("arrow_up", "2026-03-30", "March 2026"), ("arrow_right", "2026-03-31", "March 2026"), ("arrow_right", "2026-04-01", "April 2026"),
             ("arrow_left", "2026-03-31", "March 2026"), ("home", "2026-03-29", "March 2026"), ("end", "2026-04-04", "April 2026")]
    for key, iso, month in steps:
        press(view, key)
        assert (focused(view), heading(view)) == (iso, month), key


def test_shift_page_keys_change_the_year_and_the_last_day_of_february_is_kept(tmp_path):
    view, _ = opened(tmp_path, date="2024-02-29")
    press(view, "shift+page_down")
    assert (focused(view), heading(view)) == ("2025-02-28", "February 2025")
    press(view, "shift+page_up", "shift+page_up")
    assert (focused(view), heading(view)) == ("2023-02-28", "February 2023")


def test_weeks_that_start_on_a_monday_make_home_and_end_follow_them(tmp_path):
    view, _ = opened(tmp_path, "Week_Starts: monday")  # 2026-10-09 is a Friday
    press(view, "home")
    assert focused(view) == "2026-10-05"
    press(view, "end")
    assert focused(view) == "2026-10-11"


def test_the_grid_has_one_tab_stop_the_day_the_keyboard_is_on(tmp_path):
    view, _ = opened(tmp_path)
    press(view, "arrow_right")
    stops = [k for k in view._built.nodes if ".day[" in k and k.endswith("]") and view._built.nodes[k].get("tab_index") == 0]
    assert [k[k.index(".day[") + 5:-1] for k in stops] == ["2026-10-10"]


def test_the_keys_skip_days_outside_the_limits_and_stop_at_the_boundary(tmp_path):
    view, _ = opened(tmp_path, "Earliest: 2026-10-08, Latest: 2026-10-12")
    assert focused(view) == "2026-10-09"
    press(view, "arrow_left", "arrow_left")
    assert focused(view) == "2026-10-08"
    press(view, "arrow_down")  # a week on is past the limit: the last day that can be chosen
    assert focused(view) == "2026-10-12"
    press(view, "arrow_right", "page_down")
    assert focused(view) == "2026-10-12" and heading(view) == "October 2026"
    assert day(view, "2026-10-13").get("disabled") is True and day(view, "2026-10-12").get("disabled") is not True


def test_the_keyboard_starts_on_today_when_the_date_is_outside_the_limits(tmp_path, monkeypatch):
    monkeypatch.setattr(tel, "_local_today", lambda: datetime.date(2026, 10, 20))
    view, _ = opened(tmp_path, "Earliest: 2026-10-15, Latest: 2026-10-25", date="2026-10-02")
    assert focused(view) == "2026-10-20"


def test_the_keyboard_starts_on_the_nearest_day_that_can_be_chosen(tmp_path):
    view, _ = opened(tmp_path, "Earliest: 2026-10-15, Latest: 2026-10-25", date="2026-10-02")  # today (2001) and the date are both outside
    assert focused(view) == "2026-10-15"


def test_enter_on_the_day_the_keys_moved_to_chooses_it(tmp_path):
    view, _ = opened(tmp_path)
    press(view, "arrow_down", "arrow_left")
    assert focused(view) == "2026-10-15"
    press(view, "enter")
    assert p(view, "header.chosen").get("text") == "Thu, Oct 15"


def test_the_month_buttons_take_the_tab_stop_along(tmp_path):
    view, _ = opened(tmp_path)
    view.window.simulate("click", node=p(view, "month_bar.next"))
    settle(view, 6)
    stops = [k for k in view._built.nodes if ".day[" in k and k.endswith("]") and view._built.nodes[k].get("tab_index") == 0]
    assert [k[k.index(".day[") + 5:-1] for k in stops] == ["2026-11-09"]


# -- the typed date -----------------------------------------------------------------------------------------------------


def typed_mode(view):
    view.window.simulate("click", node=p(view, "header.mode_button"))
    settle(view, 6)
    box = view.node("root.dp.panel.entry.box.body.input")
    box.focus()
    settle(view, 2)
    return box


def type_text(view, box, text):
    box.set(text="")
    view.window.simulate("input", text=text)
    settle(view, 8)


@pytest.mark.parametrize("text", ["20261340", "20260230", "2026"])
def test_a_typed_text_that_is_not_a_day_shows_the_error_and_turns_ok_off(tmp_path, text):
    view, vm = opened(tmp_path)
    box = typed_mode(view)
    type_text(view, box, text)
    assert p(view, "header.chosen").get("text") == "Fri, Oct 9"
    assert box.get("description") == "Enter a date as year-month-day"
    assert box.get("invalid") is True and p(view, "footer.ok").get("disabled") is True
    view.window.simulate("click", node=p(view, "footer.ok"))
    settle(view, 6)
    assert vm.d.get() == "2026-10-09" and vm.open.get() is True


def test_a_typed_day_outside_the_limits_is_an_error_that_names_them(tmp_path):
    view, _ = opened(tmp_path, "Earliest: 2026-10-01, Latest: 2026-10-31")
    box = typed_mode(view)
    type_text(view, box, "20261105")
    assert p(view, "header.chosen").get("text") == "Fri, Oct 9"
    assert box.get("description") == "Enter a date as year-month-day between 2026-10-01 and 2026-10-31"
    assert p(view, "footer.ok").get("disabled") is True


def test_a_valid_typed_day_sets_the_draft_and_clears_the_error(tmp_path):
    view, vm = opened(tmp_path, "Earliest: 2026-10-01, Latest: 2026-12-31")
    box = typed_mode(view)
    type_text(view, box, "20261340")
    assert p(view, "footer.ok").get("disabled") is True
    type_text(view, box, "20261120")
    assert p(view, "header.chosen").get("text") == "Fri, Nov 20" and box.get("description") == "year-month-day"
    assert p(view, "footer.ok").get("disabled") is not True and box.get("invalid") is not True
    view.window.simulate("click", node=p(view, "footer.ok"))
    settle(view, 6)
    assert vm.d.get() == "2026-11-20"


def test_the_mode_button_keeps_the_draft_both_ways(tmp_path):
    view, _ = opened(tmp_path)
    press(view, "arrow_right", "enter")  # the draft is the 10th
    assert p(view, "header.chosen").get("text") == "Sat, Oct 10"
    box = typed_mode(view)
    assert box.get("text") == "2026-10-10"
    type_text(view, box, "20261120")
    view.window.simulate("click", node=p(view, "header.mode_button"))
    settle(view, 6)
    assert p(view, "header.chosen").get("text") == "Fri, Nov 20"
    assert heading(view) == "November 2026" and day(view, "2026-11-20").get("selected") is True
    assert focused_or_stop(view) == "2026-11-20"


def focused_or_stop(view):
    stops = [k for k in view._built.nodes if ".day[" in k and k.endswith("]") and view._built.nodes[k].get("tab_index") == 0]
    return stops[0][stops[0].index(".day[") + 5:-1]


# -- the tree of the assistive technology --------------------------------------------------------------------------------


def test_the_grid_is_a_grid_named_by_the_month_with_rows_and_named_columns(tmp_path):
    view, _ = opened(tmp_path)
    grid = p(view, "grid")
    assert (grid.get("role"), grid.get("label")) == ("grid", "October 2026")
    assert [p(view, f"grid.weekdays.weekday[{k}]").get("role") for k in range(7)] == ["columnheader"] * 7
    assert [p(view, f"grid.weekdays.weekday[{k}]").get("label") for k in range(7)] == ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    assert p(view, "grid.weekdays").get("role") == "row" and [p(view, f"grid.week[{w}]").get("role") for w in range(6)] == ["row"] * 6
    press(view, "page_down")
    assert p(view, "grid").get("label") == "November 2026"


def test_weekday_names_follow_a_week_that_starts_on_a_monday(tmp_path):
    view, _ = opened(tmp_path, "Week_Starts: monday")
    assert [p(view, f"grid.weekdays.weekday[{k}]").get("label") for k in range(7)] == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def test_a_day_is_a_gridcell_named_by_its_full_date_with_its_states(tmp_path, monkeypatch):
    monkeypatch.setattr(tel, "_local_today", lambda: datetime.date(2026, 10, 14))
    view, _ = opened(tmp_path, "Earliest: 2026-10-05, Latest: 2026-10-28")
    chosen, today, early, outside = day(view, "2026-10-09"), day(view, "2026-10-14"), day(view, "2026-10-04"), day(view, "2026-09-30")
    assert (chosen.get("role"), chosen.get("label")) == ("gridcell", "Friday, 9 October 2026")
    assert chosen.get("selected") is True and today.get("selected") is not True
    assert today.get("current") == "date" and chosen.get("current") in (None, False)
    assert early.get("disabled") is True and chosen.get("disabled") is not True
    assert outside.get("label") == "Wednesday, 30 September 2026" and outside.get("disabled") is True
    assert day(view, "2026-10-28").get("disabled") is not True and day(view, "2026-10-29").get("disabled") is True


def test_the_full_names_of_days_in_a_leap_year_and_the_day_path_is_a_week_row(tmp_path):
    view, _ = opened(tmp_path, date="2024-02-29")
    assert day(view, "2024-02-29").get("label") == "Thursday, 29 February 2024"
    assert day_path(view, "2024-02-29").startswith("root.dp.panel.grid.week[") and ".day[" in day_path(view, "2024-02-29")
