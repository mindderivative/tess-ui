"""Date Range Picker (ux spec Date Range Picker, AC-DRP-1 to 18): the rules with no window (`tess_ui.daterange`), then the view -- the field pair, the popup, the selection order, the preview, the limits, the
keys, the quick ranges, the typed fields, events, the accessibility tree, the pixels and the density. Every date is fixed: today is 2026-03-15."""

import datetime
import math
import re

import pytest
from loguru import logger

from tess_ui import App, Signal, ViewModel, daterange, tel, tokens
from tess_ui.daterange import RangeModel, panel_count, parse, preset_range, sizes, span_text, validate
from tess_ui.shipped import shipped_views

TODAY = datetime.date(2026, 3, 15)


@pytest.fixture(autouse=True)
def _today_is_fixed(monkeypatch):
    monkeypatch.setattr(tel, "_local_today", lambda: TODAY)


# -- the rules ----------------------------------------------------------------------------------------------------------------


def model(**settings):
    m = RangeModel(settings.pop("level", "default"))
    m.configure(**settings)
    return m


def opened_model(start="", end="", origin="", panels=2, **settings):
    m = model(**settings)
    m.begin(start, end, origin=origin, panels=panels, today=TODAY)
    return m


def days_of(m, field):
    """The ISO dates of every cell of the panels that has `field` true (or a non-empty text)."""
    return [c["iso"] for p in m.panels() for w in p["weeks"] for c in w if c.get(field)]


def cell_of(m, iso):
    return next(c for p in m.panels() for w in p["weeks"] for c in w if c["iso"] == iso)


def test_a_date_is_year_month_day_and_a_month_is_added_with_the_clamp_rule():
    assert parse("2026-03-05") == datetime.date(2026, 3, 5)
    assert [parse(t) for t in ("2026-02-30", "2026-3-5", "", "abcd-ef-gh", None, "2026-03-051")] == [None] * 6
    assert daterange.add_months(datetime.date(2026, 3, 31), 1) == datetime.date(2026, 4, 30)
    assert daterange.add_months(datetime.date(2028, 2, 29), 12) == datetime.date(2029, 2, 28)
    assert daterange.add_months(datetime.date(2026, 1, 31), -2) == datetime.date(2025, 11, 30)


def test_the_range_is_said_as_text_with_its_length_in_days():
    assert span_text(datetime.date(2026, 3, 3), datetime.date(2026, 3, 9)) == "March 3 to March 9, 7 days"
    assert span_text(datetime.date(2026, 3, 3), datetime.date(2026, 3, 3)) == "March 3, 1 day"
    assert daterange.months_title(2026, 4, 2) == "April 2026 and May 2026" and daterange.months_title(2026, 12, 2) == "December 2026 and January 2027"
    assert daterange.months_title(2026, 4, 1) == "April 2026"
    assert daterange.day_name(datetime.date(2026, 3, 3)) == "Tuesday, 3 March 2026"


@pytest.mark.parametrize("level, row", [
    ("default", (40, 16, 24, 616, 312, 352, 128)),
    ("compact", (32, 12, 16, 488, 248, 280, 112)),
    ("dense", (28, 8, 12, 420, 212, 240, 96)),
])
def test_the_sizes_are_those_of_the_spec_table_at_each_level_AC_DRP_1(level, row):
    two, one = sizes(level, 2), sizes(level, 1)
    assert (two["pitch"], two["padding"], two["gap"], two["width"], one["width"], two["height"], two["presets"]) == tuple(float(v) for v in row)
    assert sizes(level, 2, presets=True)["width"] == two["width"] + two["presets"] + two["gap"]  # 768, 616, 528
    assert sizes(level, 1, presets=True)["width"] == one["width"]  # the presets wrap above one panel


def test_two_panels_show_when_the_window_less_24_dp_on_each_side_holds_them_AC_DRP_2():
    assert (panel_count(664, "default", False), panel_count(663, "default", False)) == (2, 1)
    assert (panel_count(816, "default", True), panel_count(815, "default", True)) == (2, 1)
    assert panel_count(664, "compact", True) == 2 and panel_count(663, "compact", True) == 1
    assert panel_count(468, "dense", False) == 2 and panel_count(467, "dense", False) == 1


def test_the_first_pick_is_a_draft_the_second_commits_and_a_pick_before_the_start_swaps_them_AC_DRP_3():
    m = opened_model()
    assert m.pick("2026-03-05") and (m.start, m.end, m.open, m.take()) == ("", "", True, None)
    assert (m.draft_start, m.draft_end) == ("2026-03-05", "")
    assert m.said == "Start date March 5, choose an end date"
    assert m.pick("2026-03-09") and (m.start, m.end, m.open) == ("2026-03-05", "2026-03-09", False)
    assert m.take() == ("2026-03-05", "2026-03-09") and m.take() is None
    m = opened_model()
    m.pick("2026-03-09")
    m.pick("2026-03-05")
    assert (m.start, m.end) == ("2026-03-05", "2026-03-09")  # the earlier day is the start whatever the order
    m = opened_model()
    m.pick("2026-03-05")
    m.pick("2026-03-05")
    assert (m.start, m.end, m.said) == ("2026-03-05", "2026-03-05", "March 5, 1 day")


def test_a_pick_after_a_complete_range_starts_a_new_draft_and_the_range_stays_until_it_is_completed_AC_DRP_3():
    m = opened_model("2026-03-05", "2026-03-09")
    assert days_of(m, "circle") == ["2026-03-05", "2026-03-09"]
    m.pick("2026-03-20")
    assert (m.draft_start, m.draft_end, m.start, m.end, m.open) == ("2026-03-20", "", "2026-03-05", "2026-03-09", True)  # the committed range is only replaced by a completed one
    assert days_of(m, "circle") == ["2026-03-20"]
    m.end_open()
    assert (m.draft_start, m.draft_end) == ("2026-03-05", "2026-03-09")  # a close without a commit drops the draft


def test_opened_from_the_end_field_with_a_start_the_end_is_chosen_next_AC_DRP_9():
    m = opened_model("2026-03-05", "2026-03-09", origin="end")
    assert (m.draft_start, m.draft_end) == ("2026-03-05", "")
    m.pick("2026-03-12")
    assert (m.start, m.end) == ("2026-03-05", "2026-03-12")
    m = opened_model("", "", origin="end")  # no start to keep: the first pick is the start
    m.pick("2026-03-12")
    assert (m.draft_start, m.draft_end, m.open) == ("2026-03-12", "", True)


def test_the_preview_runs_from_the_start_to_the_pointer_or_else_the_focused_day_either_side_AC_DRP_4():
    m = opened_model()
    m.pick("2026-03-10")
    assert m.preview_days() == []  # no pointer, and the grid has not the keyboard
    m.hover("2026-03-12")
    assert m.preview_days() == ["2026-03-10", "2026-03-11", "2026-03-12"]
    m.hover("2026-03-08")
    assert m.preview_days() == ["2026-03-08", "2026-03-09", "2026-03-10"]
    m.leave()
    assert m.preview_days() == []
    m.grid_focus, m.focus = True, "2026-03-13"
    assert m.preview_days() == ["2026-03-10", "2026-03-11", "2026-03-12", "2026-03-13"]
    m.hover("2026-03-11")
    assert m.preview_days() == ["2026-03-10", "2026-03-11"]  # the pointer is over the focused one
    assert (m.start, m.end, m.draft_start, m.draft_end) == ("", "", "2026-03-10", "")  # it changes no value


def test_the_preview_marks_the_band_with_a_dashed_bar_and_outlines_the_day_it_ends_on():
    m = opened_model()
    m.pick("2026-03-10")
    m.hover("2026-03-12")
    assert days_of(m, "band") == ["2026-03-10", "2026-03-11", "2026-03-12"]
    assert [cell_of(m, d)["band"] for d in ("2026-03-10", "2026-03-11", "2026-03-12")] == ["right", "full", "left"]
    assert {cell_of(m, d)["bar"] for d in ("2026-03-10", "2026-03-11", "2026-03-12")} == {"dashed"}
    assert days_of(m, "circle") == ["2026-03-10"] and cell_of(m, "2026-03-12")["outline"] and not cell_of(m, "2026-03-12")["circle"]
    m.hover("2026-03-10")  # on the start: nothing to preview
    assert days_of(m, "band") == [] and days_of(m, "outline") == ["2026-03-15"]  # today keeps its outline


def test_a_range_is_circles_at_the_ends_and_a_band_with_a_solid_bar_between_AC_DRP_5():
    m = opened_model("2026-03-05", "2026-03-09")
    assert days_of(m, "circle") == ["2026-03-05", "2026-03-09"] and days_of(m, "selected") == ["2026-03-05", "2026-03-09"]
    assert days_of(m, "middle") == ["2026-03-06", "2026-03-07", "2026-03-08"]
    assert [cell_of(m, f"2026-03-0{d}")["band"] for d in range(5, 10)] == ["right", "full", "full", "full", "left"]
    assert {cell_of(m, f"2026-03-0{d}")["bar"] for d in range(5, 10)} == {"solid"}
    assert days_of(m, "bar") == [f"2026-03-0{d}" for d in range(5, 10)]
    one = opened_model("2026-03-05", "2026-03-05")
    assert days_of(one, "circle") == ["2026-03-05"] and days_of(one, "band") == [] and days_of(one, "bar") == []  # a one-day range: the circle only


def test_the_band_is_rounded_at_the_first_and_last_cell_of_a_row_and_of_a_month_AC_DRP_5():
    m = opened_model("2026-03-05", "2026-03-20", panels=1)
    # Monday-first: Sun 8 March ends a row, Mon 9 starts the next; Mon 16 starts one, Sun 15 ends one
    assert (cell_of(m, "2026-03-08")["cap_right"], cell_of(m, "2026-03-09")["cap_left"]) == (True, True)
    assert (cell_of(m, "2026-03-15")["cap_right"], cell_of(m, "2026-03-16")["cap_left"]) == (True, True)
    assert (cell_of(m, "2026-03-10")["cap_left"], cell_of(m, "2026-03-10")["cap_right"]) == (False, False)
    assert cell_of(m, "2026-03-05")["cap_right"] is False and cell_of(m, "2026-03-20")["cap_left"] is False  # the circles end the band there
    e = opened_model("2026-03-25", "2026-04-04", panels=1)  # the range goes past the month shown: the band ends at the last day shown
    assert cell_of(e, "2026-03-31")["cap_right"] is True and cell_of(e, "2026-03-31")["band"] == "full"
    two = opened_model("2026-03-25", "2026-04-04", panels=2)
    assert cell_of(two, "2026-03-31")["cap_right"] is True and cell_of(two, "2026-04-01")["cap_left"] is True  # the next panel starts its own band


def test_a_day_is_named_by_its_full_date_and_what_it_is_in_the_range_AC_DRP_14():
    m = opened_model("2026-03-03", "2026-03-09")
    assert cell_of(m, "2026-03-03")["label"] == "Tuesday, 3 March 2026, range start"
    assert cell_of(m, "2026-03-09")["label"] == "Monday, 9 March 2026, range end"
    assert cell_of(m, "2026-03-05")["label"] == "Thursday, 5 March 2026, in range"
    assert cell_of(m, "2026-03-12")["label"] == "Thursday, 12 March 2026"
    assert cell_of(opened_model("2026-03-03", "2026-03-03"), "2026-03-03")["label"] == "Tuesday, 3 March 2026, range start, range end"
    d = opened_model()
    d.pick("2026-03-03")
    assert cell_of(d, "2026-03-03")["label"].endswith(", range start") and cell_of(d, "2026-03-03")["selected"]
    assert cell_of(m, "2026-03-15")["today"] and not cell_of(m, "2026-03-14")["today"]


def test_a_panel_has_six_weeks_of_seven_cells_and_a_day_is_drawn_once_AC_DRP_2():
    m = opened_model()
    panels = m.panels()
    assert [p["title"] for p in panels] == ["March 2026", "April 2026"] and [(p["first"], p["last"]) for p in panels] == [(True, False), (False, True)]
    for p in panels:
        assert len(p["weeks"]) == 6 and all(len(w) == 7 for w in p["weeks"])
    real = [c["iso"] for p in panels for w in p["weeks"] for c in w if c["iso"]]
    assert len(real) == 31 + 30 and len(set(real)) == 61  # the neighboring month is blank: a day is never drawn twice
    assert all(c["blank"] and c["day"] == "" for w in panels[0]["weeks"] for c in w if c["iso"] == "")


def test_the_weekday_row_and_the_first_cell_follow_the_first_day_of_the_week_AC_DRP_18():
    def row(first):
        m = opened_model(first_day=first, panels=1)
        p = m.panels()[0]
        return "".join(w["initial"] for w in p["weekdays"]), p["weekdays"][0]["name"], next(c["iso"] for c in p["weeks"][0] if c["iso"])

    assert row("MONDAY") == ("MTWTFSS", "Monday", "2026-03-01")  # 1 March 2026 is a Sunday: the last cell of the first Monday-first row
    assert row("SUNDAY") == ("SMTWTFS", "Sunday", "2026-03-01")
    assert row("SATURDAY") == ("SSMTWTF", "Saturday", "2026-03-01")
    assert opened_model(first_day="nonsense").first_day == "MONDAY"


@pytest.mark.parametrize("first, week_first, week_last", [("MONDAY", "2026-11-30", "2026-12-06"), ("SUNDAY", "2026-11-29", "2026-12-05"), ("SATURDAY", "2026-12-05", "2026-12-11")])
def test_home_and_end_are_the_first_and_last_day_of_the_week_AC_DRP_18(first, week_first, week_last):
    m = model(first_day=first)
    m.begin("2026-12-05", "2026-12-05", panels=2, today=TODAY)  # Saturday 5 December 2026
    m.key("home")
    assert m.focus == week_first
    m.key("end")
    assert m.focus == week_last


def test_the_arrow_keys_cross_the_border_of_the_two_panels_and_shift_both_by_a_month_when_they_leave_the_outer_one_AC_DRP_7():
    m = opened_model("2026-03-30", "2026-03-30")
    m.key("arrow_right")  # 31 March, the last day of the first panel's month
    assert (m.focus, m.month) == ("2026-03-31", 3)
    m.key("arrow_right")
    assert (m.focus, m.month) == ("2026-04-01", 3)  # the first day of the second panel's month: the months do not move
    m.focus = "2026-04-30"
    m.key("arrow_right")
    assert (m.focus, m.year, m.month) == ("2026-05-01", 2026, 4)  # leaving the second panel shifts both by one
    m.key("arrow_left")
    assert (m.focus, m.month) == ("2026-04-30", 4)
    m.focus = "2026-04-01"  # the first day of the first panel (the months are April and May now)
    m.key("arrow_left")
    assert (m.focus, m.month) == ("2026-03-31", 3)  # leaving the first panel shifts both back
    m.key("arrow_down")
    assert (m.focus, m.month) == ("2026-04-07", 3)
    m.key("arrow_up")
    assert m.focus == "2026-03-31"


def test_page_keys_move_both_panels_by_a_month_or_a_year_with_the_clamp_rule_AC_DRP_7():
    m = opened_model("2026-03-31", "2026-03-31")
    m.key("page_down")
    assert (m.focus, m.year, m.month) == ("2026-04-30", 2026, 4)  # 31 March plus a month is 30 April; the panels are April and May now
    m.key("page_up")
    assert (m.focus, m.month) == ("2026-03-30", 3)  # the day number the clamp left is kept: 30 April less a month is 30 March
    m = opened_model("2028-02-29", "2028-02-29")
    m.key("page_down", shift=True)
    assert (m.focus, m.year, m.month) == ("2029-02-28", 2029, 2)
    m.key("page_up", shift=True)
    assert (m.focus, m.year) == ("2028-02-28", 2028)
    second = opened_model("2026-04-10", "2026-04-10")  # the months are April and May, the focus is in the first panel: both shift with it
    second.key("page_down")
    assert (second.focus, second.month) == ("2026-05-10", 5)


def test_the_keys_skip_disabled_days_and_stop_at_the_last_enabled_one_AC_DRP_6():
    m = opened_model("2026-03-12", "2026-03-12", earliest="2026-03-10", latest="2026-03-14")
    m.key("arrow_left")
    m.key("arrow_left")
    assert m.focus == "2026-03-10"
    m.key("arrow_left")
    assert m.focus == "2026-03-10"  # the last enabled day: the key does nothing
    m.key("arrow_down")
    assert m.focus == "2026-03-10"  # the same weekday next week is disabled
    m.key("end")
    assert m.focus == "2026-03-14"
    m.key("home")
    assert m.focus == "2026-03-10"
    gap = opened_model("2026-03-12", "2026-03-12")
    gap.pick("2026-03-10")  # a span of 3 days: only 8 to 12 March are within reach
    gap.max_span = 3
    gap.focus = "2026-03-11"
    gap.key("arrow_right")
    assert gap.focus == "2026-03-12"
    gap.key("arrow_right")
    assert gap.focus == "2026-03-12"


def test_the_initial_focus_is_the_start_day_else_today_else_the_nearest_enabled_day():
    assert opened_model("2026-03-05", "2026-03-09").focus == "2026-03-05"
    assert opened_model().focus == "2026-03-15"
    assert opened_model(latest="2026-03-01").focus == "2026-03-01"
    assert opened_model(earliest="2026-04-20").focus == "2026-04-20"
    m = opened_model()
    assert (m.year, m.month) == (2026, 3)  # the popup opens on the month of today
    assert (opened_model("2026-07-04", "2026-07-06").year, opened_model("2026-07-04", "2026-07-06").month) == (2026, 7)


def test_days_outside_the_limits_are_disabled_and_cannot_be_chosen_AC_DRP_6():
    m = opened_model(earliest="2026-03-10", latest="2026-03-20")
    assert not m.pick("2026-03-09") and not m.pick("2026-03-21") and m.draft_start == ""
    assert cell_of(m, "2026-03-09")["disabled"] and cell_of(m, "2026-03-09")["description"] == "Outside the allowed dates"
    assert not cell_of(m, "2026-03-10")["disabled"] and not cell_of(m, "2026-03-20")["disabled"]
    assert m.pick("2026-03-10") and m.draft_start == "2026-03-10"


def test_while_the_end_is_to_choose_a_day_more_than_the_span_from_the_start_is_disabled_either_side_AC_DRP_6():
    m = opened_model(max_span=7)
    assert days_of(m, "disabled") == []  # no start yet: no limit
    m.pick("2026-03-10")
    off = days_of(m, "disabled")
    assert "2026-03-04" not in off and "2026-03-16" not in off  # 7 days, both ends counted
    assert "2026-03-03" in off and "2026-03-17" in off
    assert cell_of(m, "2026-03-03")["description"] == "More than 7 days from the start"
    assert not m.pick("2026-03-17") and m.open
    m.hover("2026-03-17")
    assert m.preview_days() == []  # no preview for a disabled day
    assert m.pick("2026-03-16") and (m.start, m.end) == ("2026-03-10", "2026-03-16")
    m.begin("2026-03-10", "2026-03-16", panels=2, today=TODAY)
    assert days_of(m, "disabled") == []  # a complete range: the span limits the next choice only while an end is to choose


def test_the_presets_are_the_spec_ranges_in_the_written_order_AC_DRP_10():
    assert preset_range("TODAY", TODAY) == (TODAY, TODAY)
    assert tuple(d.isoformat() for d in preset_range("LAST_7_DAYS", TODAY)) == ("2026-03-09", "2026-03-15")
    assert tuple(d.isoformat() for d in preset_range("LAST_30_DAYS", TODAY)) == ("2026-02-14", "2026-03-15")
    assert tuple(d.isoformat() for d in preset_range("THIS_MONTH", TODAY)) == ("2026-03-01", "2026-03-31")
    assert tuple(d.isoformat() for d in preset_range("THIS_MONTH", datetime.date(2028, 2, 10))) == ("2028-02-01", "2028-02-29")
    m = opened_model(presets=["THIS_MONTH", "TODAY"])
    rows = m.preset_rows()
    assert [r["name"] for r in rows] == ["THIS_MONTH", "TODAY"] and [r["label"] for r in rows] == ["This month", "Today"]
    assert rows[0]["text"] == "March 1 to March 31" and rows[1]["text"] == "March 15" and all(r["enabled"] for r in rows)
    assert m.preset("TODAY") and (m.start, m.end, m.open, m.take()) == ("2026-03-15", "2026-03-15", False, ("2026-03-15", "2026-03-15"))
    assert not m.preset("LAST_7_DAYS")  # not offered
    assert opened_model().preset_rows() == []  # no Presets: no column


def test_a_preset_that_breaks_a_limit_is_disabled_with_its_reason_and_never_clipped_AC_DRP_6():
    m = opened_model(presets=["TODAY", "LAST_7_DAYS", "LAST_30_DAYS"], earliest="2026-03-10", max_span=5)
    rows = {r["name"]: r for r in m.preset_rows()}
    assert rows["TODAY"]["enabled"] and rows["TODAY"]["description"] == "March 15"
    assert not rows["LAST_7_DAYS"]["enabled"] and rows["LAST_7_DAYS"]["reason"] == "Outside the allowed dates" and rows["LAST_7_DAYS"]["description"] == "Outside the allowed dates"
    assert not rows["LAST_30_DAYS"]["enabled"]
    assert not m.preset("LAST_7_DAYS") and m.open and m.take() is None
    spanning = opened_model(presets=["LAST_7_DAYS"], max_span=5)
    assert spanning.preset_rows()[0]["reason"] == "The period is at most 5 days"


def test_an_unknown_preset_is_ignored_with_one_warning():
    said = set()
    records = []
    sink = logger.add(lambda message: records.append(str(message)), level="WARNING", format="{message}")
    try:
        names = daterange.prepare_presets("today, Last_7_days, NEXT_WEEK, THIS_MONTH, NEXT_WEEK,, today", said)
        again = daterange.prepare_presets("NEXT_WEEK", said)
    finally:
        logger.remove(sink)
    assert names == ["TODAY", "LAST_7_DAYS", "THIS_MONTH"] and again == []
    assert len([r for r in records if "NEXT_WEEK" in r]) == 1
    assert daterange.prepare_presets("", None) == [] and daterange.prepare_presets(None, None) == []


def test_the_month_buttons_move_both_panels_and_announce_the_new_titles_once():
    m = opened_model("2026-03-20", "2026-03-20")
    assert m.shift(1) and (m.year, m.month, m.said) == (2026, 4, "April 2026 and May 2026")
    assert m.focus == "2026-04-20"  # the day with the keyboard goes with the months
    m.said = ""
    m.shift(-1)
    m.shift(-1)
    assert (m.year, m.month, m.said) == (2026, 2, "February 2026 and March 2026")
    one = opened_model(panels=1)
    one.shift(-3)
    assert one.said == "December 2025"


def test_a_narrower_window_shows_one_month_and_keeps_the_focused_day_in_view():
    m = opened_model("2026-04-10", "2026-04-10", panels=2)  # the months are April and May
    m.focus = "2026-05-02"
    m.set_panels(1)
    assert (m.year, m.month, len(m.panels())) == (2026, 5, 1)
    m.set_panels(2)
    assert len(m.panels()) == 2


def test_the_two_fields_are_checked_by_the_rules_of_the_spec_AC_DRP_11_AC_DRP_12():
    ok = validate("2026-03-05", "2026-03-09")
    assert ok.ok and (ok.start, ok.end) == ("2026-03-05", "2026-03-09")
    assert validate("2026-03-05", "2026-03-05").ok
    end_first = validate("2026-03-05", "2026-03-01", last="end")
    assert (end_first.ok, end_first.field, end_first.message) == (False, "end", "End date must be on or after the start date 2026-03-05")
    start_last = validate("2026-03-05", "2026-03-01", last="start")
    assert (start_last.field, start_last.message) == ("start", "Start date must be on or before the end date 2026-03-01")
    assert validate("2026-03-05", "2026-3-9", last="end").message == "Enter a date as year-month-day"
    assert validate("2026-03-05", "2026-03-09", earliest="2026-03-06", latest="2026-03-31", last="start").message == "Enter a date as year-month-day between 2026-03-06 and 2026-03-31"
    assert validate("2026-03-05", "2026-03-09", earliest="2026-03-06", last="start").message == "Enter a date as year-month-day on or after 2026-03-06"
    assert validate("2026-03-05", "2026-03-09", latest="2026-03-07", last="end").message == "Enter a date as year-month-day on or before 2026-03-07"
    assert validate("2026-03-05", "2026-03-20", max_span=7, last="end").message == "The period is at most 7 days"
    assert validate("2026-03-05", "2026-03-11", max_span=7).ok  # both ends counted
    assert validate("", "").ok and validate("", "").start == ""
    assert validate("", "", required=True).message == "Enter a start and an end date"
    assert validate("2026-03-05", "", last="start").message == "Enter an end date, or clear both dates"
    assert validate("", "2026-03-05", last="end").message == "Enter a start date, or clear both dates"
    both = validate("2026-02-30", "2026-03-0", last="end")
    assert both.field == "end"  # both wrong: the field changed last is the one named


def test_the_popup_drops_its_draft_when_it_closes_and_a_closed_popup_ignores_keys_and_picks():
    m = opened_model()
    m.pick("2026-03-05")
    m.end_open()
    assert (m.draft_start, m.draft_end, m.open) == ("", "", False)
    assert not m.pick("2026-03-06")
    m.key("arrow_right")
    assert m.focus == "2026-03-05"  # unchanged: the key was not heard


# -- the view -----------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.s = Signal("")
        self.e = Signal("")
        self.log = []

    def changed(self):
        self.log.append((self.s.get(), self.e.get()))


HEADER = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
"""
D = "root.drp"
LAYER = D + ".layer"
S = LAYER + ".surface"
CAL = S + ".months.calendar"
START = D + ".pair.start_box.start_input"
END = D + ".pair.end_box.end_input"
BUTTON = D + ".pair.calendar_button"


def body(props="", width=900, height=700, top=20):
    lines = "".join(f"\n      {line}" for line in re.split(r", (?=[A-Z][A-Za-z_]*:)", props)) if props else ""
    return f"""Container {{
  Name: main
  Style {{ Width: {width}, Height: {height}, Padding {{ Left: 20, Right: 20, Top: {top}, Bottom: 20 }} }}
  Children {{
    DateRangePicker {{
      Name: drp
      Start: <| s |>
      End: <| e |>
      On_Change: changed{lines}
    }}
    Button {{
      Name: after
      Label: After
    }}
  }}
}}
"""


class Rig:
    def __init__(self, tmp_path, props="", start="", end="", width=900, height=700, density="default", dark=False, top=20, **app_options):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + body(props, width, height, top))
        self.app = App(root=tmp_path, width=width, height=height, density=density, dark=dark, **app_options)
        self.app.bind(VM)
        self.view = self.app.open_view("Main")
        self.vm = self.app.bindings.viewmodel_for("main")
        if start or end:
            self.vm.s.set(start)
            self.vm.e.set(end)
        self.app.show("main")
        self.settle(6)

    def settle(self, n=8):
        for _ in range(n):
            self.view.window.advance(16)

    def wait(self, ms):
        for _ in range(math.ceil(ms / 16)):
            self.view.window.advance(16)

    @property
    def nodes(self):
        return self.view._built.nodes

    def node(self, node_id):
        return self.view._built.nodes[node_id]

    def outer(self, node_id):
        return self.view._built.outer[node_id]

    def control(self):
        return self.view._built.controls[D + ".mind"]

    def model(self):
        return self.control().model

    @property
    def is_open(self):
        return LAYER in self.view._shown_layers

    def rect(self, node_id):
        n = self.outer(node_id)
        return tuple(float(n.get(k)) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))

    def center_of(self, node_id):
        x, y, w, h = self.rect(node_id)
        return x + w / 2, y + h / 2

    def day_id(self, iso):
        prefix = f"{CAL}.panel[{iso[:7]}]."
        return next(k for k in self.nodes if k.startswith(prefix) and k.endswith(f".day[{iso}]"))

    def day(self, iso):
        return self.outer(self.day_id(iso))

    def click(self, node_id):
        self.view.window.simulate("click", node=self.outer(node_id))
        self.settle()

    def click_day(self, iso):
        self.click(self.day_id(iso))

    def hover(self, node_id):
        x, y = self.center_of(node_id)
        self.view.window.simulate("pointer_move", x=x, y=y)
        self.settle()

    def hover_day(self, iso):
        self.hover(self.day_id(iso))

    def key(self, key, n=1, **mods):
        for _ in range(n):
            self.view.window.simulate("key_down", key=key, **mods)
        self.settle()

    def type(self, text):
        for ch in text:
            self.view.window.simulate("input", text=ch)
        self.settle(4)

    def focused(self):
        return [i for i, n in self.nodes.items() if n.get("focused") is True]

    def focus(self, node_id):
        self.node(node_id).focus()
        self.settle(2)

    def open_popup(self):
        self.click(BUTTON)
        assert self.is_open
        return self

    def press_at(self, x, y):
        self.view.window.simulate("pointer_down", x=x, y=y)
        self.view.window.simulate("pointer_up", x=x, y=y)
        self.settle()

    def texts(self):
        return self.node(START).get("text"), self.node(END).get("text")

    def error(self):
        node = self.nodes.get(D + ".error_line")
        return node.get("text") if node is not None else ""

    def say(self):
        return self.node(D + ".live").get("text")


def rig(tmp_path, **kwargs):
    return Rig(tmp_path, **kwargs)


def test_it_is_shipped():
    assert "DateRangePicker" in shipped_views() and "DateRangeDay" in shipped_views()


def fresh(tmp_path, name):
    """A directory of its own for a second window of the same test."""
    path = tmp_path / name
    path.mkdir()
    return path


def test_the_pair_is_a_group_of_two_named_fields_a_separator_and_a_calendar_button_AC_DRP_14(tmp_path):
    r = rig(tmp_path)
    group = r.outer(D)
    assert (group.get("role"), group.get("label")) == ("group", "Date range")
    for field, name in ((START, "Start date"), (END, "End date")):
        node = r.node(field)
        assert (node.get("role"), node.get("label"), node.get("description")) == ("textbox", name, "Year-month-day, for example 2026-03-03")
    button = r.outer(BUTTON)
    assert (button.get("role"), button.get("label")) == ("button", "Choose dates")
    assert r.node(D + ".pair.separator").get("text") == "–" and r.outer(D + ".pair.separator").get("a11y_hidden") is True
    assert not r.is_open and D + ".layer.surface" not in r.nodes  # the calendar is built when the popup opens
    assert r.outer(D + ".live").get("live") == "polite"


def test_the_label_names_the_group(tmp_path):
    r = rig(tmp_path, props='Label: "Report period"')
    assert r.outer(D).get("label") == "Report period"


@pytest.mark.parametrize("level, pitch, padding, gap, two, one, height, column, size", [
    ("default", 40, 16, 24, 616, 312, 352, 128, 14),
    ("compact", 32, 12, 16, 488, 248, 280, 112, 14),
    ("dense", 28, 8, 12, 420, 212, 240, 96, 13),
])
def test_the_fields_and_the_popup_have_the_sizes_of_the_density_AC_DRP_1(tmp_path, level, pitch, padding, gap, two, one, height, column, size):
    r = rig(fresh(tmp_path, "plain"), density=level, width=900)
    assert r.rect(D + ".pair.start_box")[3] == pitch and r.rect(D + ".pair.end_box")[3] == pitch
    assert r.rect(BUTTON)[3] == pitch
    assert r.node(START).get("font_size") == size
    r.open_popup()
    x, y, w, h = r.rect(S)
    assert (w, h) == (two, height)
    assert r.rect(CAL + ".panel[2026-03]")[2] == 7 * pitch
    first, second = r.rect(CAL + ".panel[2026-03]"), r.rect(CAL + ".panel[2026-04]")
    assert second[0] - (first[0] + first[2]) == gap and first[0] - x == padding
    for iso in ("2026-03-05", "2026-04-10"):
        assert r.rect(r.day_id(iso))[2:] == (pitch, pitch)
    assert r.rect(CAL + ".panel[2026-03].weekdays")[3] == pitch and r.rect(r.day_id("2026-03-05"))[3] == pitch
    assert r.node(r.day_id("2026-03-05") + ".circle.number").get("font_size") == size
    assert r.outer(r.day_id("2026-03-05") + ".circle").get("corner_radius") >= pitch / 2
    p = rig(fresh(tmp_path, "presets"), density=level, width=900, props='Presets: "TODAY, LAST_7_DAYS"')
    p.open_popup()
    assert p.rect(S)[2:] == (two + column + gap, height) and p.rect(S + ".presets")[2] == column
    narrow = rig(fresh(tmp_path, "narrow"), density=level, width=int(two) + 48)
    narrow.open_popup()
    assert narrow.rect(S)[2:] == (two, height)  # the window less 48 holds the two panels
    single = rig(fresh(tmp_path, "single"), density=level, width=int(two) + 47)
    single.open_popup()
    assert single.rect(S)[2:] == (one, height)  # one dp less: one panel


def test_two_panels_show_in_a_window_664_wide_and_one_in_663_AC_DRP_2(tmp_path):
    for width, panels in ((664, 2), (663, 1)):
        r = rig(fresh(tmp_path, str(width)), width=width)
        r.open_popup()
        titles = [k for k in r.nodes if k.startswith(CAL + ".panel[") and k.count(".") == CAL.count(".") + 1]
        assert len(titles) == panels
        assert r.rect(S)[2:] == ((616.0 if panels == 2 else 312.0), 352.0)
        for k in titles:
            weeks = [n for n in r.nodes if n.startswith(k + ".week[") and n.count(".") == k.count(".") + 1]
            assert len(weeks) == 6 and all(len([c for c in r.nodes if c.startswith(w + ".day[") and c.count(".") == w.count(".") + 1]) == 7 for w in weeks)


def test_with_presets_the_limit_is_816_and_one_panel_has_them_above_it_AC_DRP_2(tmp_path):
    names = ("TODAY", "LAST_7_DAYS", "LAST_30_DAYS", "THIS_MONTH")
    for width, panels in ((816, 2), (815, 1)):
        r = rig(fresh(tmp_path, str(width)), width=width, props='Presets: "TODAY, LAST_7_DAYS, LAST_30_DAYS, THIS_MONTH"')
        r.open_popup()
        presets = r.rect(S + ".presets")
        calendar = r.rect(CAL)
        if panels == 2:
            assert r.rect(S)[2] == 768.0 and presets[0] + presets[2] <= calendar[0]  # beside the months
        else:
            assert r.rect(S)[2] == 312.0 and presets[1] + presets[3] <= r.rect(S + ".months.bar")[1]  # above them
            assert len({round(r.rect(f"{S}.presets.preset[{n}]")[1]) for n in names}) >= 2  # they wrap


def test_the_popup_opens_below_the_pair_aligned_with_it_and_has_the_surface_look(tmp_path):
    r = rig(tmp_path)
    pair = r.rect(D + ".pair")
    r.open_popup()
    x, y, w, h = r.rect(S)
    assert y == pair[1] + pair[3] and abs(x - pair[0]) <= 0.5
    surface = r.outer(S)
    assert tuple(surface.get("fill")) == tuple(tokens.BASELINE["surface_container_high"]) and surface.get("corner_radius") == 16
    assert not surface.get("modal")


def test_the_popup_opens_above_when_there_is_no_room_below_AC_DRP_17(tmp_path):
    r = rig(tmp_path, top=420)
    pair = r.rect(D + ".pair")
    r.open_popup()
    x, y, w, h = r.rect(S)
    assert y + h <= pair[1] + 0.5 and y >= 0


def test_the_calendar_takes_the_keyboard_on_open_and_the_ring_is_on_the_start_day_else_today_AC_DRP_8(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    assert r.focused() == [CAL] and r.control().model.focus == "2026-03-05"
    assert r.outer(CAL).get("active_descendant") == r.day("2026-03-05")
    assert r.nodes.get(r.day_id("2026-03-05") + ".ring") is not None
    assert r.nodes.get(r.day_id("2026-03-06") + ".ring") is None
    sub = tmp_path / "today"
    sub.mkdir()
    t = rig(sub)
    t.open_popup()
    assert t.outer(CAL).get("active_descendant") == t.day("2026-03-15")


def test_clicking_5_then_9_March_sets_the_range_closes_and_runs_on_change_once_AC_DRP_3(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.click_day("2026-03-05")
    assert r.is_open and (r.vm.s.get(), r.vm.e.get()) == ("", "") and r.vm.log == []  # the first day is a draft
    assert r.model().draft_start == "2026-03-05"
    r.click_day("2026-03-09")
    assert not r.is_open and (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-09") and r.vm.log == [("2026-03-05", "2026-03-09")]
    assert r.texts() == ("2026-03-05", "2026-03-09")


def test_clicking_9_then_5_gives_the_same_pair_and_5_twice_a_one_day_range_AC_DRP_3(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.click_day("2026-03-09")
    r.click_day("2026-03-05")
    assert (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-09")
    sub = tmp_path / "again"
    sub.mkdir()
    o = rig(sub)
    o.open_popup()
    o.click_day("2026-03-05")
    o.click_day("2026-03-05")
    assert (o.vm.s.get(), o.vm.e.get(), o.is_open, o.vm.log) == ("2026-03-05", "2026-03-05", False, [("2026-03-05", "2026-03-05")])


def test_a_third_click_after_a_range_starts_a_new_draft_with_the_end_empty_AC_DRP_3(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    r.click_day("2026-03-20")
    assert r.is_open and r.model().draft_start == "2026-03-20" and r.model().draft_end == ""
    assert (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-09") and r.vm.log == []
    r.click_day("2026-03-25")
    assert (r.vm.s.get(), r.vm.e.get(), r.is_open) == ("2026-03-20", "2026-03-25", False)


def test_hovering_a_day_previews_the_band_from_the_start_and_leaving_the_grid_removes_it_AC_DRP_4(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.click_day("2026-03-10")
    assert [k for k in r.nodes if k.endswith(".band") and ".day[" in k] == []
    r.hover_day("2026-03-12")
    banded = sorted(k.split(".day[")[1].split("]")[0] for k in r.nodes if k.endswith(".band") and ".day[" in k)
    assert banded == ["2026-03-10", "2026-03-11", "2026-03-12"]
    assert r.nodes.get(r.day_id("2026-03-11") + ".dashes") is not None and r.nodes.get(r.day_id("2026-03-11") + ".bar") is None  # dashed, not solid
    r.hover_day("2026-03-02")
    banded = sorted(k.split(".day[")[1].split("]")[0] for k in r.nodes if k.endswith(".band") and ".day[" in k)
    assert banded == [f"2026-03-{d:02d}" for d in range(2, 11)]
    assert (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("", "", [])  # no value changed
    r.view.window.simulate("pointer_move", x=2.0, y=2.0)  # out of the grid
    r.settle()
    assert [k for k in r.nodes if k.endswith(".band") and ".day[" in k] == []


def test_focusing_a_day_by_the_keys_previews_up_to_it_AC_DRP_4(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.key("arrow_left", 5)  # 10 March
    r.key("enter")
    assert r.model().draft_start == "2026-03-10"
    r.key("arrow_right", 2)
    assert r.model().preview_days() == ["2026-03-10", "2026-03-11", "2026-03-12"]
    banded = sorted(k.split(".day[")[1].split("]")[0] for k in r.nodes if k.endswith(".band") and ".day[" in k)
    assert banded == ["2026-03-10", "2026-03-11", "2026-03-12"]
    r.key("arrow_left", 4)  # before the start
    assert r.model().preview_days() == ["2026-03-08", "2026-03-09", "2026-03-10"]


def test_enter_on_two_days_sets_the_range_commits_and_closes_with_the_focus_on_the_opener_AC_DRP_8(tmp_path):
    r = rig(tmp_path)
    r.focus(BUTTON)
    r.key("enter")
    assert r.is_open
    r.key("arrow_left", 5)
    r.key("enter")
    assert r.is_open and r.vm.log == []
    r.key("arrow_right", 3)
    r.key("space")
    assert not r.is_open and (r.vm.s.get(), r.vm.e.get()) == ("2026-03-10", "2026-03-13") and r.vm.log == [("2026-03-10", "2026-03-13")]
    assert r.focused() == [BUTTON]


def test_escape_after_the_first_enter_closes_and_leaves_the_values_as_they_were_AC_DRP_8(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    r.key("arrow_right", 10)
    r.key("enter")
    assert r.model().draft_start == "2026-03-15"
    r.key("escape")
    assert not r.is_open and (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-09") and r.vm.log == []
    assert r.focused() == [BUTTON]
    assert r.model().draft_start == "2026-03-05" and r.model().draft_end == "2026-03-09"  # the draft is dropped
    r.open_popup()
    assert r.model().draft_start == "2026-03-05"


def test_a_press_outside_closes_without_writing_and_drops_the_draft_AC_DRP_17(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.click_day("2026-03-05")
    r.press_at(880.0, 690.0)
    assert not r.is_open and (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("", "", []) and r.model().draft_start == ""


def test_alt_down_in_either_field_opens_the_popup_and_from_the_end_field_the_end_is_chosen_next_AC_DRP_9(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.focus(START)
    r.key("arrow_down", alt=True)
    assert r.is_open and r.focused() == [CAL] and r.model().draft_end == "2026-03-09"
    r.key("escape")
    assert not r.is_open and r.focused() == [START]
    r.focus(END)
    r.key("arrow_down", alt=True)
    assert r.is_open and (r.model().draft_start, r.model().draft_end) == ("2026-03-05", "")  # the start stays, the end is to choose
    r.click_day("2026-03-12")
    assert (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-12") and r.focused() == [END]


def test_a_plain_arrow_down_in_a_field_does_not_open_the_popup(tmp_path):
    r = rig(tmp_path)
    r.focus(START)
    r.key("arrow_down")
    assert not r.is_open


def test_the_tab_order_is_the_start_field_the_end_field_and_the_calendar_button_AC_DRP_9(tmp_path):
    r = rig(tmp_path)
    r.focus(START)
    order = [r.focused()[0]]
    for _ in range(2):
        r.key("tab")
        order.append(r.focused()[0])
    assert order == [START, END, BUTTON]


def test_in_the_popup_the_presets_are_one_stop_then_the_month_buttons_then_the_calendar_AC_DRP_9(tmp_path):
    r = rig(tmp_path, props='Presets: "TODAY, LAST_7_DAYS"')
    r.open_popup()
    assert r.focused() == [CAL]
    previous = S + ".months.bar.month_bar[2026-03].previous"
    nxt = S + ".months.bar.month_bar[2026-04].next"
    r.key("tab", shift=True)
    assert r.focused() == [nxt]
    r.key("tab", shift=True)
    assert r.focused() == [previous]
    r.key("tab", shift=True)
    assert r.focused()[0].startswith(S + ".presets.preset[")
    first = r.focused()[0]
    r.key("arrow_down")
    assert r.focused()[0] != first and r.focused()[0].startswith(S + ".presets.preset[")  # one stop, Up and Down move
    r.key("tab")
    assert r.focused() == [previous]


def test_a_preset_commits_once_and_closes_AC_DRP_10(tmp_path):
    r = rig(tmp_path, props='Presets: "THIS_MONTH, LAST_7_DAYS, TODAY"')
    r.open_popup()
    names = [k.split("preset[")[1].split("]")[0] for k in r.nodes if k.startswith(S + ".presets.preset[") and k.endswith("]")]
    assert names == ["THIS_MONTH", "LAST_7_DAYS", "TODAY"]  # the order written
    assert [r.node(f"{S}.presets.preset[{n}].label").get("text") for n in names] == ["This month", "Last 7 days", "Today"]
    r.click(S + ".presets.preset[LAST_7_DAYS]")
    assert not r.is_open and (r.vm.s.get(), r.vm.e.get()) == ("2026-03-09", "2026-03-15") and r.vm.log == [("2026-03-09", "2026-03-15")]
    assert r.texts() == ("2026-03-09", "2026-03-15")
    assert r.say() == "March 9 to March 15, 7 days"


def test_the_presets_give_the_ranges_of_the_spec_for_today_2026_03_15_AC_DRP_10(tmp_path):
    expected = {"TODAY": ("2026-03-15", "2026-03-15"), "LAST_7_DAYS": ("2026-03-09", "2026-03-15"), "LAST_30_DAYS": ("2026-02-14", "2026-03-15"), "THIS_MONTH": ("2026-03-01", "2026-03-31")}
    for name, pair in expected.items():
        sub = tmp_path / name
        sub.mkdir()
        r = rig(sub, props=f'Presets: "{name}"')
        r.open_popup()
        r.click(f"{S}.presets.preset[{name}]")
        assert (r.vm.s.get(), r.vm.e.get(), r.is_open, len(r.vm.log)) == (*pair, False, 1)


def test_an_unknown_preset_name_is_ignored_and_no_presets_means_no_column_AC_DRP_10(tmp_path):
    r = rig(tmp_path, props='Presets: "TODAY, YESTERDAY"')
    r.open_popup()
    assert [k for k in r.nodes if k.startswith(S + ".presets.preset[") and k.endswith("]")] == [S + ".presets.preset[TODAY]"]
    sub = tmp_path / "none"
    sub.mkdir()
    n = rig(sub)
    n.open_popup()
    assert S + ".presets" not in n.nodes


def test_a_preset_that_breaks_a_limit_is_disabled_and_described_by_its_reason_AC_DRP_6(tmp_path):
    r = rig(tmp_path, props='Presets: "TODAY, LAST_30_DAYS", Earliest: "2026-03-01"')
    r.open_popup()
    today, month = r.outer(S + ".presets.preset[TODAY]"), r.outer(S + ".presets.preset[LAST_30_DAYS]")
    assert today.get("disabled") is not True and today.get("description") == "March 15"
    assert month.get("disabled") is True and month.get("description") == "Outside the allowed dates"
    r.click(S + ".presets.preset[LAST_30_DAYS]")
    assert r.is_open and r.vm.log == []


def test_the_days_outside_the_limits_are_disabled_in_the_grid_and_cannot_be_pressed_AC_DRP_6(tmp_path):
    r = rig(tmp_path, props='Earliest: "2026-03-10", Latest: "2026-03-20"')
    r.open_popup()
    for iso, disabled in (("2026-03-09", True), ("2026-03-10", False), ("2026-03-20", False), ("2026-03-21", True)):
        node = r.day(iso)
        assert (node.get("disabled") is True) is disabled, iso
        assert node.get("description") == ("Outside the allowed dates" if disabled else "")
    r.click_day("2026-03-09")
    assert r.model().draft_start == ""
    r.key("arrow_left", 30)
    assert r.model().focus == "2026-03-10"  # the arrows skip them and stop at the last enabled day


def test_with_a_span_limit_the_days_too_far_from_the_start_are_disabled_while_the_end_is_to_choose_AC_DRP_6(tmp_path):
    r = rig(tmp_path, props="Max_Span_Days: 7")
    r.open_popup()
    r.click_day("2026-03-10")
    for iso, disabled in (("2026-03-04", False), ("2026-03-16", False), ("2026-03-03", True), ("2026-03-17", True)):
        assert (r.day(iso).get("disabled") is True) is disabled, iso
    assert r.day("2026-03-17").get("description") == "More than 7 days from the start"
    r.click_day("2026-03-17")
    assert r.is_open
    r.click_day("2026-03-16")
    assert (r.vm.s.get(), r.vm.e.get()) == ("2026-03-10", "2026-03-16")


def test_the_keys_work_across_both_panels_in_the_view_AC_DRP_7(tmp_path):
    r = rig(tmp_path, start="2026-03-30", end="2026-03-30")
    r.open_popup()
    r.key("arrow_right")
    assert r.model().focus == "2026-03-31" and r.outer(CAL).get("active_descendant") == r.day("2026-03-31")
    r.key("arrow_right")
    assert r.model().focus == "2026-04-01" and r.outer(CAL).get("active_descendant") == r.day("2026-04-01") and r.nodes.get(r.day_id("2026-04-01") + ".ring") is not None
    assert r.model().month == 3
    r.key("page_down")
    assert (r.model().focus, r.model().month) == ("2026-05-01", 4)
    titles = [r.node(S + f".months.bar.month_bar[{k}].month").get("text") for k in ("2026-04", "2026-05")]
    assert titles == ["April 2026", "May 2026"]
    r.key("page_up", shift=True)
    assert (r.model().focus, r.model().year, r.model().month) == ("2025-05-01", 2025, 4)


def test_the_month_buttons_move_both_panels_and_say_the_titles_once_AC_DRP_15(tmp_path):
    r = rig(tmp_path)
    r.open_popup()
    r.click(S + ".months.bar.month_bar[2026-03].previous")
    assert sorted(k for k in r.nodes if k.startswith(CAL + ".panel[") and k.count(".") == CAL.count(".") + 1) == [CAL + ".panel[2026-02]", CAL + ".panel[2026-03]"]
    assert r.say() == "February 2026 and March 2026"
    r.click(S + ".months.bar.month_bar[2026-03].next")
    assert r.say() == "March 2026 and April 2026"
    for name, label in (("previous", "Previous month"), ("next", "Next month")):
        node = next(k for k in r.nodes if k.endswith("." + name) and k.startswith(S))
        assert (r.outer(node).get("role"), r.outer(node).get("label")) == ("button", label)


def test_the_announcements_are_the_texts_of_the_spec_AC_DRP_15(tmp_path):
    r = rig(tmp_path)
    assert r.say() == ""
    r.open_popup()
    assert r.say() == ""  # opening says nothing
    r.click_day("2026-03-03")
    assert r.say() == "Start date March 3, choose an end date"
    r.hover_day("2026-03-08")
    assert r.say() == "Start date March 3, choose an end date"  # moving the preview says nothing more
    r.click_day("2026-03-09")
    assert r.say() == "March 3 to March 9, 7 days"
    one = tmp_path / "one"
    one.mkdir()
    o = rig(one, start="2026-03-03", end="2026-03-03")
    o.open_popup()
    o.click_day("2026-03-03")
    o.click_day("2026-03-03")
    assert o.say() == "March 3, 1 day"


def test_typing_in_a_field_announces_nothing_per_key_AC_DRP_15(tmp_path):
    r = rig(tmp_path)
    r.focus(START)
    seen = set()
    for ch in "2026-03-0":
        r.type(ch)
        seen.add(r.say())
    assert seen == {""}


# -- the typed fields ----------------------------------------------------------------------------------------------------------


def type_into(r, field, text):
    r.focus(field)
    r.key("a", ctrl=True)
    r.key("backspace")
    r.type(text)


def test_a_valid_typed_pair_commits_once_on_enter_AC_DRP_11(tmp_path):
    r = rig(tmp_path)
    type_into(r, START, "2026-03-05")
    type_into(r, END, "2026-03-09")
    assert r.vm.log == [] and r.error() == ""  # nothing is checked per key
    r.key("enter")
    assert (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("2026-03-05", "2026-03-09", [("2026-03-05", "2026-03-09")])
    assert r.say() == "March 5 to March 9, 5 days" and r.error() == ""


def test_the_end_before_the_start_shows_the_message_under_the_pair_and_only_the_end_field_is_in_error_AC_DRP_11(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    type_into(r, END, "2026-03-01")
    r.key("enter")
    assert r.error() == "End date must be on or after the start date 2026-03-05"
    assert r.texts() == ("2026-03-05", "2026-03-01")  # the text is kept
    assert (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("2026-03-05", "2026-03-09", [])
    assert tuple(r.outer(D + ".pair.end_box").get("stroke_color")) == tuple(tokens.BASELINE["error"])
    assert r.outer(D + ".pair.start_box").get("stroke_color") != tuple(tokens.BASELINE["error"])
    assert r.node(END).get("invalid") is True and r.node(START).get("invalid") is not True
    assert r.error() and r.rect(D + ".error_line")[1] >= r.rect(D + ".pair")[1] + r.rect(D + ".pair")[3]  # one line under the pair


def test_correcting_the_text_clears_the_error_on_the_next_change_and_commits_AC_DRP_11(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    type_into(r, END, "2026-03-01")
    r.key("enter")
    assert r.error() != ""
    type_into(r, END, "2026-03-12")
    assert r.error() == "" and (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("2026-03-05", "2026-03-12", [("2026-03-05", "2026-03-12")])
    assert r.outer(D + ".pair.end_box").get("stroke_color") != tuple(tokens.BASELINE["error"])


def test_a_malformed_or_out_of_range_date_shows_the_date_picker_message_AC_DRP_11(tmp_path):
    r = rig(tmp_path, props='Earliest: "2026-03-01", Latest: "2026-03-31"', start="2026-03-05", end="2026-03-09")
    type_into(r, END, "2026-04-02")
    r.key("enter")
    assert r.error() == "Enter a date as year-month-day between 2026-03-01 and 2026-03-31" and r.node(END).get("invalid") is True
    type_into(r, END, "2026-02-30")
    r.key("enter")
    assert r.error() == "Enter a date as year-month-day between 2026-03-01 and 2026-03-31"
    assert r.vm.log == []


def test_a_period_longer_than_the_span_limit_shows_its_message_AC_DRP_11(tmp_path):
    r = rig(tmp_path, props="Max_Span_Days: 7", start="2026-03-05", end="2026-03-09")
    type_into(r, END, "2026-03-20")
    r.key("enter")
    assert r.error() == "The period is at most 7 days" and r.vm.log == []
    type_into(r, END, "2026-03-11")
    assert r.error() == "" and (r.vm.s.get(), r.vm.e.get()) == ("2026-03-05", "2026-03-11")


def test_both_fields_empty_is_a_valid_empty_range_that_runs_on_change_once_AC_DRP_12(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    type_into(r, START, "")
    type_into(r, END, "")
    r.key("enter")
    assert r.error() == "" and (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("", "", [("", "")])
    assert r.say() == "Date range cleared"


def test_one_field_filled_shows_the_message_on_commit_and_writes_nothing_AC_DRP_12(tmp_path):
    r = rig(tmp_path)
    type_into(r, START, "2026-03-05")
    r.key("enter")
    assert r.error() == "Enter an end date, or clear both dates" and (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("", "", [])
    sub = tmp_path / "end"
    sub.mkdir()
    e = rig(sub)
    type_into(e, END, "2026-03-05")
    e.key("enter")
    assert e.error() == "Enter a start date, or clear both dates"


def test_a_required_row_with_both_fields_empty_says_so_AC_DRP_12(tmp_path):
    r = rig(tmp_path, props="Required: true", start="2026-03-05", end="2026-03-09")
    type_into(r, START, "")
    type_into(r, END, "")
    r.key("enter")
    assert r.error() == "Enter a start and an end date" and (r.vm.s.get(), r.vm.e.get(), r.vm.log) == ("2026-03-05", "2026-03-09", [])


def test_moving_from_the_start_field_to_the_end_field_does_not_check_the_pair_but_leaving_the_pair_does(tmp_path):
    r = rig(tmp_path)
    type_into(r, START, "2026-03-05")
    r.key("tab")
    assert r.focused() == [END] and r.error() == ""
    r.type("2026-03-09")
    r.key("tab")  # to the calendar button: still inside the pair
    assert r.error() == "" and r.vm.log == []
    r.key("tab")  # out of the pair
    assert r.vm.log == [("2026-03-05", "2026-03-09")] and r.error() == ""


def test_leaving_the_pair_with_one_field_filled_shows_the_message(tmp_path):
    r = rig(tmp_path)
    type_into(r, START, "2026-03-05")
    r.key("tab", 3)
    assert r.error() == "Enter an end date, or clear both dates" and r.vm.log == []


def test_an_untouched_pair_runs_no_on_change_when_the_keyboard_leaves_it(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.focus(START)
    r.key("tab", 3)
    assert r.vm.log == [] and r.error() == ""


# -- code sets the range --------------------------------------------------------------------------------------------------------


def test_code_that_sets_the_range_fills_the_fields_and_runs_no_on_change_AC_DRP_13(tmp_path):
    r = rig(tmp_path)
    r.vm.s.set("2026-03-05")
    r.vm.e.set("2026-03-09")
    r.settle()
    assert r.texts() == ("2026-03-05", "2026-03-09") and r.vm.log == []
    r.vm.s.set("")
    r.vm.e.set("")
    r.settle()
    assert r.texts() == ("", "") and r.vm.log == []


def test_code_that_sets_only_one_date_or_an_end_before_the_start_is_ignored_with_one_warning_AC_DRP_13(tmp_path):
    records = []
    sink = logger.add(lambda message: records.append(str(message)), level="WARNING", format="{message}")
    try:
        r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
        r.vm.s.set("2026-03-20")  # the start alone, after the end
        r.settle()
        r.settle()
        assert r.texts() == ("2026-03-05", "2026-03-09") and r.model().start == "2026-03-05"
        r.vm.e.set("2026-03-01")  # now an end before the start
        r.settle()
        assert r.texts() == ("2026-03-05", "2026-03-09")
        r.vm.s.set("2026-03-02")
        r.vm.e.set("")  # only one date
        r.settle()
        assert r.texts() == ("2026-03-05", "2026-03-09") and r.vm.log == []
    finally:
        logger.remove(sink)
    assert len([m for m in records if "are not a range" in m]) >= 2
    assert len([m for m in records if "'2026-03-20'" in m and "'2026-03-09'" in m]) == 1  # the same pair is said once


def test_a_range_given_in_the_view_is_shown_in_the_fields_and_in_the_popup(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    assert r.texts() == ("2026-03-05", "2026-03-09")
    r.open_popup()
    assert r.model().draft_start == "2026-03-05" and r.model().draft_end == "2026-03-09"
    assert r.day("2026-03-07").get("label") == "Saturday, 7 March 2026, in range"


# -- the accessibility tree -----------------------------------------------------------------------------------------------------


def test_the_popup_is_a_non_modal_dialog_each_panel_a_grid_named_by_its_month_AC_DRP_14(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    surface = r.outer(S)
    assert (surface.get("role"), surface.get("label")) == ("dialog", "Choose date range") and not surface.get("modal")
    for key, title in (("2026-03", "March 2026"), ("2026-04", "April 2026")):
        panel = r.outer(f"{CAL}.panel[{key}]")
        assert (panel.get("role"), panel.get("label")) == ("grid", title)
        heads = [r.outer(f"{CAL}.panel[{key}].weekdays.weekday[{k}]") for k in range(7)]
        assert [h.get("role") for h in heads] == ["columnheader"] * 7
        assert [h.get("label") for h in heads] == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        assert [r.node(f"{CAL}.panel[{key}].weekdays.weekday[{k}].initial").get("text") for k in range(7)] == list("MTWTFSS")
        assert r.outer(f"{CAL}.panel[{key}].weekdays").get("role") == "row"
        assert all(r.outer(f"{CAL}.panel[{key}].week[{w}]").get("role") == "row" for w in range(6))
    assert r.outer(CAL).get("focusable") is not False


def test_each_real_day_is_a_gridcell_named_by_the_full_date_and_blank_cells_are_absent_AC_DRP_14(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    cells = [k for k in r.nodes if k.startswith(CAL + ".panel[2026-03].week[") and ".day[" in k and k.count(".") == CAL.count(".") + 3]
    exposed = [k for k in cells if r.outer(k).get("a11y_hidden") is not True]
    assert len(cells) == 42 and len(exposed) == 31
    start, end, middle, plain = (r.day(f"2026-03-{d:02d}") for d in (5, 9, 7, 12))
    assert [n.get("role") for n in (start, end, middle, plain)] == ["gridcell"] * 4
    assert [n.get("label") for n in (start, end, middle, plain)] == ["Thursday, 5 March 2026, range start", "Monday, 9 March 2026, range end", "Saturday, 7 March 2026, in range", "Thursday, 12 March 2026"]
    assert [n.get("selected") for n in (start, end, middle, plain)] == [True, True, False, False]  # only the start and the end are selected
    assert r.day("2026-03-15").get("current") == "date" and not r.day("2026-03-14").get("current")


def test_a_disabled_day_carries_its_reason_and_the_live_region_is_polite_AC_DRP_14(tmp_path):
    r = rig(tmp_path, props='Latest: "2026-03-20"')
    r.open_popup()
    late = r.day("2026-03-21")
    assert late.get("disabled") is True and late.get("description") == "Outside the allowed dates"
    assert r.outer(D + ".live").get("live") == "polite"


# -- the pixels -----------------------------------------------------------------------------------------------------------------


def scheme(r):
    return r.view._scheme or tokens.BASELINE


def test_the_start_and_end_days_are_primary_circles_with_on_primary_numbers_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    colors = scheme(r)
    for iso in ("2026-03-05", "2026-03-09"):
        circle = r.outer(r.day_id(iso) + ".circle")
        assert tuple(circle.get("fill")) == tuple(colors["primary"]) and circle.get("corner_radius") >= 20
        assert tuple(r.node(r.day_id(iso) + ".circle.number").get("fill")) == tuple(colors["on_primary"])
    plain = r.outer(r.day_id("2026-03-12") + ".circle")
    assert tuple(plain.get("fill")) == (0, 0, 0, 0)
    assert tuple(r.node(r.day_id("2026-03-12") + ".circle.number").get("fill")) == tuple(colors["on_surface"])


def test_the_in_range_days_carry_a_band_and_a_2_dp_primary_bar_along_the_bottom_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    colors = scheme(r)
    for iso in ("2026-03-06", "2026-03-07", "2026-03-08"):
        band, bar = r.outer(r.day_id(iso) + ".band"), r.outer(r.day_id(iso) + ".bar")
        assert tuple(band.get("fill")) == tuple(colors["surface_container_highest"]) and tuple(bar.get("fill")) == tuple(colors["primary"])
        assert r.rect(r.day_id(iso) + ".band")[2:] == (40.0, 40.0) and r.rect(r.day_id(iso) + ".bar")[2:] == (40.0, 2.0)
        assert r.rect(r.day_id(iso) + ".bar")[1] + 2 == r.rect(r.day_id(iso))[1] + 40  # along the bottom edge
        assert tuple(r.node(r.day_id(iso) + ".circle.number").get("fill")) == tuple(colors["on_surface"])
    start_band = r.rect(r.day_id("2026-03-05") + ".band")
    assert start_band[2] == 20.0 and start_band[0] == r.rect(r.day_id("2026-03-05"))[0] + 20  # from the center of the circle toward the end
    end_band = r.rect(r.day_id("2026-03-09") + ".band")
    assert end_band[2] == 20.0 and end_band[0] == r.rect(r.day_id("2026-03-09"))[0]
    assert r.nodes.get(r.day_id("2026-03-12") + ".band") is None and r.nodes.get(r.day_id("2026-03-12") + ".bar") is None


def test_the_bar_still_marks_every_day_when_the_band_fill_is_the_container_color_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    for iso in ("2026-03-05", "2026-03-06", "2026-03-07", "2026-03-08", "2026-03-09"):
        assert r.nodes.get(r.day_id(iso) + ".bar") is not None  # the bar does not depend on the fill of the band
        assert tuple(r.outer(r.day_id(iso) + ".bar").get("fill")) == tuple(scheme(r)["primary"])


def test_a_one_day_range_is_the_circle_only_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-05")
    r.open_popup()
    assert r.nodes.get(r.day_id("2026-03-05") + ".band") is None and r.nodes.get(r.day_id("2026-03-05") + ".bar") is None
    assert tuple(r.outer(r.day_id("2026-03-05") + ".circle").get("fill")) == tuple(scheme(r)["primary"])


def test_a_row_break_gets_rounded_caps_in_the_band_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-20", width=664)
    r.open_popup()
    sunday, monday, tuesday = (r.outer(r.day_id(f"2026-03-{d:02d}") + ".band") for d in (8, 9, 10))
    assert sunday.get("corner_radius") == (0.0, 9999.0, 9999.0, 0.0)  # the right end of a row is round
    assert monday.get("corner_radius") == (9999.0, 0.0, 0.0, 9999.0)  # the left end of the next one
    assert tuesday.get("corner_radius") == 0.0  # a day in the middle of a row has square ends
    assert r.outer(r.day_id("2026-03-05") + ".band").get("corner_radius") == 0.0 and r.outer(r.day_id("2026-03-20") + ".band").get("corner_radius") == 0.0  # the circles end the band


def test_the_preview_has_a_dashed_bar_and_an_outline_on_the_day_it_ends_on(tmp_path):
    p = rig(tmp_path)
    p.open_popup()
    p.click_day("2026-03-10")
    p.hover_day("2026-03-12")
    end = p.outer(p.day_id("2026-03-12") + ".circle")
    assert end.get("stroke_width") == 1 and tuple(end.get("stroke_color")) == tuple(scheme(p)["primary"]) and tuple(end.get("fill")) == (0, 0, 0, 0)  # an outline instead of a fill
    dashes = sorted(k for k in p.nodes if k.startswith(p.day_id("2026-03-11") + ".dashes.dash["))
    assert len(dashes) == 5 and all(p.rect(k)[2:] == (4.0, 2.0) for k in dashes)
    assert tuple(p.outer(dashes[0]).get("fill")) == tuple(scheme(p)["primary"])
    assert p.rect(dashes[1])[0] - (p.rect(dashes[0])[0] + 4) == 4.0  # 4 dp on, 4 dp off


def test_today_is_outlined_in_primary_and_keeps_the_outline_inside_the_band_AC_DRP_5(tmp_path):
    r = rig(tmp_path, start="2026-03-10", end="2026-03-20")
    r.open_popup()
    today = r.outer(r.day_id("2026-03-15") + ".circle")
    assert today.get("stroke_width") == 1 and tuple(today.get("stroke_color")) == tuple(scheme(r)["primary"])
    assert r.nodes.get(r.day_id("2026-03-15") + ".band") is not None
    assert r.outer(r.day_id("2026-03-14") + ".circle").get("stroke_width") == 0


def test_a_disabled_day_has_its_number_at_38_percent_AC_DRP_6(tmp_path):
    r = rig(tmp_path, props='Latest: "2026-03-20"')
    r.open_popup()
    fill = tuple(r.node(r.day_id("2026-03-21") + ".circle.number").get("fill"))
    assert fill[:3] == tuple(scheme(r)["on_surface"][:3]) and fill[3] == round(0.38 * 255)
    assert tuple(r.node(r.day_id("2026-03-19") + ".circle.number").get("fill")) == tuple(scheme(r)["on_surface"])


def test_the_focus_ring_is_3_dp_of_secondary_over_the_day(tmp_path):
    r = rig(tmp_path, start="2026-03-05", end="2026-03-09")
    r.open_popup()
    ring = r.outer(r.day_id("2026-03-05") + ".ring")
    assert ring.get("stroke_width") == 3 and tuple(ring.get("stroke_color")) == tuple(scheme(r)["secondary"])
    r.key("arrow_right")
    assert r.nodes.get(r.day_id("2026-03-05") + ".ring") is None and r.nodes.get(r.day_id("2026-03-06") + ".ring") is not None


def test_the_fields_are_outlined_with_a_primary_border_while_they_have_the_keyboard_and_error_when_wrong(tmp_path):
    r = rig(tmp_path)
    box = D + ".pair.start_box"
    assert (r.outer(box).get("stroke_width"), r.outer(box).get("corner_radius")) == (1, 4) and tuple(r.outer(box).get("stroke_color")) == tuple(scheme(r)["outline"])
    r.focus(START)
    assert r.outer(box).get("stroke_width") == 2 and tuple(r.outer(box).get("stroke_color")) == tuple(scheme(r)["primary"])


@pytest.mark.parametrize("dark, contrast", [(False, 0.0), (True, 0.0), (False, 1.0), (True, 1.0)])
def test_the_numbers_circles_bars_and_ring_have_the_contrast_the_spec_asks_for_AC_DRP_16(dark, contrast):
    def luminance(c):
        def f(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])

    def ratio(a, b):
        hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    colors = tokens.resolve_scheme((103, 80, 164, 255), dark, None, None, contrast)
    ground, band = colors["surface_container_high"], colors["surface_container_highest"]
    assert ratio(colors["on_surface"], ground) >= 4.5 and ratio(colors["on_surface"], band) >= 4.5  # the numbers, in range too
    assert ratio(colors["on_surface_variant"], ground) >= 4.5  # the titles and the weekday initials
    assert ratio(colors["on_primary"], colors["primary"]) >= 4.5
    assert ratio(colors["primary"], ground) >= 3.0  # the bar, the circles and today's outline
    assert ratio(colors["secondary"], ground) >= 3.0 and ratio(colors["secondary"], band) >= 3.0  # the focus ring, over the band too


def test_the_state_layers_of_a_day_are_8_10_and_10_percent_AC_DRP_16():
    assert tuple(tokens.STATE_LAYER[k] for k in ("hover", "focus", "pressed")) == (0.08, 0.10, 0.10)


# -- tooltips --------------------------------------------------------------------------------------------------------------------


def tips(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def test_the_calendar_button_has_a_tooltip_after_600_ms_and_a_day_has_none_AC_DRP_17(tmp_path):
    r = rig(tmp_path)
    r.hover(BUTTON)
    r.wait(600)
    assert tips(r.view) == ["Choose dates"]
    r.view.window.simulate("pointer_move", x=2.0, y=2.0)
    r.wait(400)
    r.open_popup()
    r.hover_day("2026-03-12")
    r.wait(1000)
    assert tips(r.view) == []
    nxt = S + ".months.bar.month_bar[2026-04].next"
    r.hover(nxt)
    r.wait(600)
    assert tips(r.view) == ["Next month"]


# -- first day of the week and the window ----------------------------------------------------------------------------------------


def test_the_first_day_of_the_week_orders_the_weekday_row_and_the_keys_in_the_view_AC_DRP_18(tmp_path):
    r = rig(tmp_path, props="First_Day_Of_Week: SUNDAY", start="2026-12-05", end="2026-12-05")
    r.open_popup()
    key = "2026-12"
    assert [r.node(f"{CAL}.panel[{key}].weekdays.weekday[{k}].initial").get("text") for k in range(7)] == list("SMTWTFS")
    assert [r.outer(f"{CAL}.panel[{key}].weekdays.weekday[{k}]").get("label") for k in (0, 6)] == ["Sunday", "Saturday"]
    r.key("home")
    assert r.model().focus == "2026-11-29"
    r.key("end")
    assert r.model().focus == "2026-12-05"


def test_resizing_the_window_while_the_popup_is_open_changes_the_number_of_panels(tmp_path):
    r = rig(tmp_path, width=900)
    r.open_popup()
    assert r.rect(S)[2] == 616.0
    r.view.window.simulate("resize", width=600.0, height=700.0)
    r.settle()
    assert r.rect(S)[2] == 312.0 and r.model().panels_shown == 1
    r.view.window.simulate("resize", width=900.0, height=700.0)
    r.settle()
    assert r.rect(S)[2] == 616.0


def test_in_a_narrow_container_the_fields_stack_without_the_separator(tmp_path):
    r = rig(tmp_path, width=300)
    start, end = r.rect(D + ".pair.start_box"), r.rect(D + ".pair.end_box")
    assert end[1] >= start[1] + start[3] and D + ".pair.separator" not in r.nodes
    wide = tmp_path / "wide"
    wide.mkdir()
    w = rig(wide, width=900)
    a, b = w.rect(D + ".pair.start_box"), w.rect(D + ".pair.end_box")
    assert a[1] == b[1] and abs(a[2] - b[2]) <= 1.0 and D + ".pair.separator" in w.nodes  # the fields share the width equally
    assert a[2] >= 112
