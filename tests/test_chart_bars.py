"""The bar chart, the gauge and the data table alternative (`tess_ui.chart_controls`, `views/BarChart_View.tdl`, `views/Gauge_View.tdl`, `Show_Table` of `LineChart` and `BarChart`).

The plan tests need no window: a fixed measuring function puts every tick label at a known size, so the plot area and each bar's rectangle are exact numbers worked out by hand below. The view tests open small charts, drive
them with simulated pointer and key events and read what was drawn (rectangles, path data, the tooltip's text, the announcement) and what the app was told.
"""

import math
import re

import pytest

from tess_ui import App, Signal, ViewModel, chart_controls, charts, tokens
from tess_ui.chart_controls import bar_at, bar_walk, metrics_for, plan_bars, plan_gauge, read_bars, read_zones, zone_color
from tess_ui.charts import ChartGeometry, PlotArea, Scale
from tess_ui.i18n_tools import write_mo

NAN = float("nan")
SALES = [{"name": "A", "values": [10, 20, 30]}, {"name": "B", "values": [5, 15, -25]}]
QUARTERS = ["Q1", "Q2", "Q3"]


def measure(text):
    return (6.0 * len(text), 14.0)


def plan_of(series=SALES, categories=QUARTERS, width=400, height=240, **options):
    lines, names = read_bars(series, categories)
    return plan_bars(lines, names, width, height, metrics_for("default"), measure, **options)


# -- the geometry of horizontal bars ----------------------------------------------------------------------------------------------


def test_horizontal_bars_lie_along_the_value_scale_with_the_first_category_at_the_top():
    sx, sy = Scale(0, 40, 100, 300), Scale(0, 2, 0, 100)  # 5 px per unit from x 100; two bands of 50 px
    bars = ChartGeometry.bar_rects([[10, -20], [20, None]], ["a", "b"], (sx, sy), gap=0, orientation="horizontal")
    assert [(b.series, b.category, b.x, b.y, b.w, b.h, b.value) for b in bars] == [
        (0, 0, 100, 0, 50, 25, 10), (1, 0, 100, 25, 100, 25, 20), (0, 1, 100, 50, 0, 25, -20)]  # -20 is clipped at the plot's start edge: nothing is left of zero
    sx = Scale(-20, 20, 100, 300)  # zero is the middle
    bars = ChartGeometry.bar_rects([[10, -20]], ["a", "b"], (sx, sy), gap=0, orientation="horizontal")
    assert [(b.x, b.w) for b in bars] == [(200, 50), (100, 100)]  # a negative bar hangs left from the zero line
    stacked = ChartGeometry.bar_rects([[10], [5], [-5]], ["a"], (sx, Scale(0, 1, 0, 100)), "stacked", gap=0.5, orientation="horizontal")
    assert [(b.x, b.y, b.w, b.h) for b in stacked] == [(200, 25, 50, 50), (250, 25, 25, 50), (175, 25, 25, 50)]
    with pytest.raises(ValueError):
        ChartGeometry.bar_rects([[1]], ["a"], (sx, sy), orientation="diagonal")


# -- the plan --------------------------------------------------------------------------------------------------------------------


def test_grouped_bars_stand_on_the_zero_line_and_a_negative_one_hangs_from_it():
    plan = plan_of()
    assert plan.area == PlotArea(38.0, 12.0, 350.0, 194.0)  # 12 + the widest value label (-40: 18) + 8 on the left; 12 + 14 + 8 under the plot
    assert [text for _, text in plan.value_ticks] == ["-40", "-20", "0", "20", "40"]
    assert plan.baseline == 109.0 and [pixel for pixel, _ in plan.value_ticks] == [206.0, 157.5, 109.0, 60.5, 12.0]  # 194 px over 80 units: 2.425 px a unit
    band = 350 / 3
    group = 0.8 * band
    first = 38 + (band - group) / 2
    wide = group / 2
    assert [(b.series, b.category, b.value) for b in plan.bars] == [(0, 0, 10), (1, 0, 5), (0, 1, 20), (1, 1, 15), (0, 2, 30), (1, 2, -25)]
    a1, b1, *_, b3 = plan.bars
    assert (a1.x, a1.y, a1.w, a1.h) == pytest.approx((first, 109 - 24.25, wide, 24.25))
    assert (b1.x, b1.y, b1.h) == pytest.approx((first + wide, 109 - 12.125, 12.125))
    assert (b3.y, b3.h) == pytest.approx((109.0, 25 * 2.425))  # the negative bar starts at the zero line and goes down
    assert [text for _, text in plan.category_ticks] == QUARTERS
    assert [pixel for pixel, _ in plan.category_ticks] == pytest.approx([38 + band * (i + 0.5) for i in range(3)])


def test_stacked_bars_pile_up_from_zero_and_the_axis_holds_the_biggest_pile():
    plan = plan_of(mode="stacked")
    assert plan.area.y == 12.0 and plan.baseline == 109.0
    assert (plan.value_ticks[0][1], plan.value_ticks[-1][1]) == ("-40", "40")  # the piles are 15, 35, 30 and -25
    a, b = plan.bars[0], plan.bars[1]
    assert a.x == b.x and a.w == b.w == pytest.approx(0.8 * 350 / 3)
    assert (a.y + a.h, b.y + b.h) == pytest.approx((109.0, a.y))  # B sits on A
    assert (plan.bars[5].y, plan.bars[4].y + plan.bars[4].h) == pytest.approx((109.0, 109.0))  # the negative one hangs from zero, A of the third category stands on it


def test_horizontal_bars_run_along_the_bottom_axis_and_the_names_are_on_the_left():
    plan = plan_of(horizontal=True)
    assert plan.area == PlotArea(32.0, 12.0, 356.0, 194.0)  # 12 + the widest name (12) + 8; the last tick label (-40..40) is centered on the right edge
    assert plan.baseline == 210.0 and [pixel for pixel, _ in plan.value_ticks] == [32.0, 121.0, 210.0, 299.0, 388.0]  # 356 px over 80 units
    band = 194 / 3
    assert [(round(pixel, 3), text) for pixel, text in plan.category_ticks] == [(round(12 + band * (i + 0.5), 3), name) for i, name in enumerate(QUARTERS)]
    first = plan.bars[0]
    assert (first.x, first.w, first.value) == (210.0, 10 * 4.45, 10)
    assert plan.bars[1].y == pytest.approx(first.y + first.h)  # grouped: the second series is under the first
    negative = plan.bars[5]
    assert (negative.x + negative.w, negative.w) == pytest.approx((210.0, 25 * 4.45))  # hangs left from zero


def test_least_and_most_fix_the_value_axis_and_a_bar_beyond_them_is_clipped():
    plan = plan_of([{"name": "A", "values": [10, 200]}], ["a", "b"], y_min=0, y_max=100)
    assert (plan.value_ticks[0][1], plan.value_ticks[-1][1]) == ("0", "100")
    assert plan.bars[1].y == plan.area.y and plan.bars[1].h == plan.area.h  # 200 stops at the top of the plot
    with pytest.raises(ValueError, match="Least"):
        plan_of(y_min=5, y_max=1)


def test_categories_missing_a_name_are_called_by_their_place_and_short_series_have_gaps():
    lines, names = read_bars([{"name": "A", "values": [1, 2, 3]}, {"name": "B", "values": [4]}], ["x"])
    assert names == ["x", "2", "3"] and lines[1].ys == [4, None, None]
    plan = plan_bars(lines, names, 400, 240, metrics_for("default"), measure)
    assert [(b.series, b.category) for b in plan.bars] == [(0, 0), (1, 0), (0, 1), (0, 2)]  # a gap has no bar
    assert read_bars([], None) == ([], []) and read_bars([{"name": "A", "values": [1, NAN]}], None)[0][0].ys == [1, None]
    assert read_bars([{"name": "A", "values": [1, 2], "x": [5, 1]}])[0][0].ys == [1, 2]  # the place of a value is its category: an x is not a position here


@pytest.mark.parametrize("series, categories, text", [
    ("text", None, "Series"), ([{"name": "A"}], None, "Series"), ([{"name": "A", "values": [1, "x"]}], None, "Series"), ([{"name": "A", "values": [1]}], "abc", "Categories"),
])
def test_bad_bar_data_names_what_is_wrong(series, categories, text):
    with pytest.raises(ValueError, match=text):
        read_bars(series, categories)


def test_value_labels_sit_outside_grouped_bars_and_inside_stacked_ones_that_are_big_enough():
    plan = plan_of(values=True)
    x, y, text, inside = plan.labels[0]  # the first bar: 10
    bar = plan.bars[0]
    assert (text, inside) == ("10", False) and x == pytest.approx(bar.x + bar.w / 2 - 6) and y == pytest.approx(bar.y - 14 - 2)
    assert plan.labels[5][1] == pytest.approx(plan.bars[5].y + plan.bars[5].h + 2)  # a negative bar's label is under it
    assert plan.area.y == 12 + 14 + 2  # room above the highest bar for its label
    stacked = plan_of(mode="stacked", values=True)
    assert all(inside for *_, inside in stacked.labels.values())
    assert 1 not in stacked.labels and 0 in stacked.labels  # B in the first category is 11 px tall: too low for a 14 px text
    narrow = plan_of([{"name": f"s{n}", "values": [1000000]} for n in range(8)], ["a"], values=True)
    assert narrow.labels == {}  # no room beside its neighbors for a 42 px text over a bar that is 35 px wide
    flat = plan_of(values=True, horizontal=True)
    bar = flat.bars[0]
    assert flat.labels[0][:3] == (pytest.approx(bar.x + bar.w + 4), pytest.approx(bar.y + bar.h / 2 - 7), "10")
    assert flat.area.right == 400 - (12 + 18 + 4)  # the widest label (-25) is 18 px: it fits right of the longest bar


def test_the_pointer_finds_the_bar_nearest_it_in_the_category_it_is_over():
    plan = plan_of()
    a, b = plan.bars[0], plan.bars[1]
    assert bar_at(plan, a.x + 5, a.y + 5) == 0 and bar_at(plan, b.x + 5, b.y + 5) == 1
    assert bar_at(plan, a.x + 5, 20) == 0  # over the empty space above a bar: still the bar below
    assert bar_at(plan, b.x + 0.5, 100) == 1
    assert bar_at(plan, 10, 50) is None and bar_at(plan, 200, 5) is None  # outside the plot area
    assert bar_at(plan_of(series=[]), 100, 100) is None
    flat = plan_of(horizontal=True)
    c = flat.bars[2]  # second category, series 0
    assert bar_at(flat, c.x + 3, c.y + 3) == 2


def test_the_keys_walk_the_bars_by_category_then_by_series():
    lines, names = read_bars([{"name": "A", "values": [1, 2, None]}, {"name": "B", "values": [3, None, 5]}], ["x", "y", "z"])
    plan = plan_bars(lines, names, 400, 240, metrics_for("default"), measure)
    walk = lambda at, move: bar_walk(plan, at, move)
    assert walk(None, "next_category") == (0, 0) and walk(None, "prev_series") == (1, 2) and walk(None, "last") == (1, 2) and walk(None, "first") == (0, 0)
    assert walk((0, 0), "next_series") == (1, 0) and walk((1, 0), "next_series") == (1, 0) and walk((1, 0), "prev_series") == (0, 0) and walk((0, 0), "prev_series") == (0, 0)
    assert walk((0, 0), "next_category") == (0, 1)
    assert walk((0, 1), "next_category") == (1, 2)  # A has no bar in z: the nearest series that has one
    assert walk((1, 2), "next_category") == (1, 2) and walk((0, 0), "prev_category") == (0, 0)
    assert walk((1, 0), "next_category") == (0, 1)  # B has no bar in y
    assert walk((0, 1), "first") == (0, 0) and walk((0, 1), "last") == (1, 2)
    assert walk((0, 1), "prev_series") == (0, 1)  # y has only A
    assert bar_walk(plan_of(series=[]), None, "first") is None


def test_gauge_zones_color_by_range_and_the_last_one_reaches_the_end():
    zones = read_zones([{"upto": 90, "color": "error"}, {"upto": 50, "color": "primary"}, {"upto": 75, "color": "tertiary"}])
    assert zones == [(50, "primary"), (75, "tertiary"), (90, "error")]  # in order of upto
    assert [zone_color(zones, v) for v in (0, 50, 50.1, 75, 80, 90, 120)] == ["primary", "primary", "tertiary", "tertiary", "error", "error", "error"]
    assert zone_color([], 5) == "primary" and zone_color([], 5, "secondary") == "secondary"
    for bad in ("x", [5], [{"upto": 1}], [{"color": "error"}], [{"upto": "1", "color": "error"}], [{"upto": 1, "color": 5}]):
        with pytest.raises(ValueError, match="Zones"):
            read_zones(bad)


def test_the_gauge_arc_is_a_three_quarter_dial_sized_to_its_box():
    m = metrics_for("default")
    plan = plan_gauge(75, 0, 100, [(50, "primary"), (100, "error")], "percent", 160, 140, m, 14.0, measure)
    # the radius fits the width (160 - 2 * 12) / 2 = 68 and the height (140 - 24 - 22) / 1.7071 = 55.06: the height rules
    assert plan.radius == pytest.approx(94 / (1 + math.cos(math.radians(45))))
    assert (plan.cx, plan.thickness) == (80.0, 14.0)
    assert plan.cy - plan.radius == pytest.approx(12.0 + (140 - 24 - 22 - (1 + math.cos(math.radians(45))) * plan.radius) / 2)  # centered in the room above the end labels
    geometry = ChartGeometry.gauge_arc(75, 0, 100, -135, 135, plan.radius, 14.0, plan.cx, plan.cy)
    assert plan.geometry == geometry and plan.geometry.fraction == 0.75
    assert plan.zones == [(0.0, 0.5, "primary"), (0.5, 1.0, "error")] and plan.color == "error"
    assert (plan.value_text, plan.min_text, plan.max_text) == ("75 percent", "0", "100")
    assert plan.ends[0][0] < plan.cx < plan.ends[1][0] and plan.ends[0][1] == pytest.approx(plan.ends[1][1])
    assert plan_gauge(1, 0, 100, [], None, 20, 20, m, 14.0, measure) is None  # too small for a dial
    with pytest.raises(ValueError, match="Most"):
        plan_gauge(1, 5, 5, [], None, 160, 140, m, 14.0, measure)
    assert plan_gauge(None, 0, 100, [], None, 160, 140, m, 14.0, measure).value_text == "–"
    assert plan_gauge(5, 0, 100, [], None, 160, 140, m, 99.0, measure).thickness == plan.radius / 2  # a thickness that does not fit is held to half the radius
    assert plan_gauge(5, 0, 100, [(10, "error")], None, 160, 140, m, 14.0, measure).zones == [(0.0, 1.0, "error")]  # the only zone runs to the end


# -- the table alternative --------------------------------------------------------------------------------------------------------


def test_the_table_of_a_bar_chart_has_a_row_for_each_category_and_a_column_for_each_series():
    columns = chart_controls.table_columns("bar", SALES, QUARTERS, "percent")
    assert [(c["key"], c["title"]) for c in columns] == [("x", "Category"), ("s0", "A (percent)"), ("s1", "B (percent)")]
    assert [c.get("align") for c in columns] == [None, "END", "END"]
    rows = chart_controls.table_rows("bar", [{"name": "A", "values": [1000, 2.5, None]}, {"name": "B", "values": [7, 8, 9]}], ["Q1", "Q2"])
    assert rows == [{"id": 0, "x": "Q1", "s0": "1,000", "s1": "7"}, {"id": 1, "x": "Q2", "s0": "2.50", "s1": "8"}, {"id": 2, "x": "3", "s0": "", "s1": "9"}]
    assert chart_controls.table_height("bar", SALES, QUARTERS, None) == 4 * tokens.density_token("default", "row_height")
    many = [{"name": "A", "values": list(range(50))}]
    assert chart_controls.table_height("bar", many, None, "dense") == (chart_controls.TABLE_ROWS + 1) * tokens.density_token("dense", "row_height")


def test_the_table_of_a_line_chart_follows_its_axis_and_leaves_a_gap_empty():
    series = [{"name": "CPU", "values": [12, None, 30], "x": ["2026-03-01", "2026-03-02", "2026-03-04"]}, {"name": "Mem", "values": [20, 25], "x": ["2026-03-01", "2026-03-03"]}]
    assert [c["title"] for c in chart_controls.table_columns("line", series)] == ["Date", "CPU", "Mem"]
    assert chart_controls.table_rows("line", series) == [
        {"id": 0, "x": "2026-03-01", "s0": "12", "s1": "20"}, {"id": 1, "x": "2026-03-02", "s0": "", "s1": ""}, {"id": 2, "x": "2026-03-03", "s0": "", "s1": "25"},
        {"id": 3, "x": "2026-03-04", "s0": "30", "s1": ""}]
    plain = [{"name": "CPU", "values": [12, 40]}]
    assert chart_controls.table_columns("line", plain)[0]["title"] == "Position" and chart_controls.table_columns("line", plain, ["a", "b"])[0]["title"] == "Category"
    assert [r["x"] for r in chart_controls.table_rows("line", plain, ["12:00", "13:00"])] == ["12:00", "13:00"]
    assert chart_controls.table_columns("line", [{"name": "a", "values": [1], "x": [5]}])[0]["title"] == "X"


# -- the views -------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.series = Signal([dict(entry) for entry in SALES])
        self.categories = Signal(list(QUARTERS))
        self.value = Signal(75)
        self.picked = []

    def chose(self, series, index, category):
        self.picked.append((series, index, category))


def settle(view, frames=10):
    for _ in range(frames):
        view.window.advance(100)


def opened(tmp_path, body, **options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
{body}
  }}
}}
""")
    app = App(root=tmp_path, width=600, height=500, **options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    return app, view, vm


def chart(view, name="root.c"):
    return chart_controls.controller(view, name)


BARS = 'BarChart { Name: c, Series: <| series |>, Categories: <| categories |>, Legend: none, Style { Width: 400, Height: 240 } }'


def rect(node):
    return (node.get("x"), node.get("y"), node.get("width"), node.get("height"))


def test_bars_are_drawn_where_the_plan_puts_them_in_the_colors_of_the_palette(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS)
    ctl = chart(view)
    plan = ctl.plan
    assert plan.area.y == 12.0 and plan.area.x > 28  # the real font measures its own labels
    assert [rect(node) for node in ctl.drawn.bars] == [pytest.approx((b.x, b.y, b.w, b.h)) for b in plan.bars]
    scheme = view._scheme or tokens.BASELINE
    palette = charts.palette(scheme, 2)
    assert [tuple(node.get("fill")) for node in ctl.drawn.bars] == [palette[b.series] for b in plan.bars]
    assert {tuple(node.get("stroke_color")) for node in ctl.drawn.bars} == {tuple(scheme["outline"])}  # the thin outline is the second cue
    assert tuple(ctl.drawn.axes.get("stroke_color")) == tuple(scheme["outline"]) and tuple(ctl.drawn.grid.get("stroke_color")) == tuple(scheme["outline_variant"])
    assert [n.get("text") for n in ctl.drawn.y_labels] == ["-40", "-20", "0", "20", "40"] and [n.get("text") for n in ctl.drawn.x_labels] == QUARTERS
    assert len(ctl.host.children()) == 2 + 6 + 5 + 3 + 2  # grid and axes, the bars, the value ticks, the categories, the ring and the tooltip anchor


def test_stacked_and_horizontal_bars_are_drawn_from_the_plan_too(tmp_path):
    body = "    " + BARS.replace("Name: c", "Name: c, Mode: STACKED, Orientation: HORIZONTAL, Values: true")
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    plan = ctl.plan
    assert plan.horizontal and plan.mode == "stacked"
    assert [rect(node) for node in ctl.drawn.bars] == [pytest.approx((b.x, b.y, b.w, b.h)) for b in plan.bars]
    assert ctl.drawn.bars[1].get("x") == pytest.approx(ctl.drawn.bars[0].get("x") + ctl.drawn.bars[0].get("width"))  # B continues where A ends
    assert [n.get("text") for n in ctl.drawn.y_labels] == QUARTERS  # the names are on the left
    assert [n.get("text") for n in ctl.drawn.values] == [plan.labels[k][2] for k in sorted(plan.labels)]


def test_gap_least_most_and_an_explicit_color_are_honored(tmp_path):
    body = "    BarChart { Name: c, Legend: none, Gap: 0.5, Least: 0, Most: 100, Series: <| [{'name': 'a', 'values': [50, 25], 'color': 'error'}] |>, Style { Width: 300, Height: 200 } }"
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    scheme = view._scheme or tokens.BASELINE
    assert tuple(ctl.drawn.bars[0].get("fill")) == tuple(scheme["error"])
    assert ctl.plan.value_ticks[-1][1] == "100"
    band = ctl.plan.area.w / 2
    assert ctl.drawn.bars[0].get("width") == pytest.approx(band * 0.5) and ctl.drawn.bars[0].get("height") == pytest.approx(ctl.plan.area.h / 2)
    assert ctl.drawn.bars[1].get("height") == pytest.approx(ctl.plan.area.h / 4)


def test_the_legend_names_the_series_in_drawing_order_with_the_outlined_swatch_of_the_bars(tmp_path):
    app, view, vm = opened(tmp_path, '    BarChart { Name: c, Series: <| series |>, Categories: <| categories |>, Title: Sales, Style { Width: 400, Height: 240 } }')
    ctl = chart(view)
    assert [name.get("text") for _, name in ctl.drawn.legend] == ["A", "B"]
    scheme = view._scheme or tokens.BASELINE
    assert [tuple(swatch.get("fill")) for swatch, _ in ctl.drawn.legend] == charts.palette(scheme, 2)
    assert {tuple(swatch.get("stroke_color")) for swatch, _ in ctl.drawn.legend} == {tuple(scheme["outline"])}
    assert view.node("root.c.title").get("text") == "Sales"


def test_new_data_draws_again_in_one_frame_and_leaves_no_old_nodes(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS)
    ctl = chart(view)
    draws = []
    original = ctl._paint
    ctl._paint = lambda *a, **k: (draws.append(1), original(*a, **k))[1]
    for n in range(5):
        vm.series.set([{"name": "A", "values": [n, n + 1]}])
    settle(view, 2)
    assert len(draws) == 1 and len(ctl.drawn.bars) == 2
    assert len(ctl.host.children()) == 2 + 2 + len(ctl.drawn.y_labels) + len(ctl.drawn.x_labels) + 2
    vm.categories.set(["only"])
    settle(view, 2)
    assert [n.get("text") for n in ctl.drawn.x_labels] == ["only", "2"]


def test_hovering_shows_a_ring_round_the_nearest_bar_and_its_tooltip(tmp_path):
    body = "    " + BARS.replace("Name: c", "Name: c, Unit: percent")
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    plan = ctl.plan
    second = plan.bars[3]  # B in Q2
    view.window.simulate("pointer_move", x=second.x + 5, y=second.y + 5)
    settle(view, 2)
    assert ctl.cursor == (1, 1) and ctl.tip_texts == ["Q2", "B: 15 percent"]
    assert rect(ctl.drawn.cursor) == pytest.approx((second.x - 1, second.y - 1, second.w + 2, second.h + 2)) and ctl.drawn.cursor.get("visible") is True
    view.window.simulate("pointer_move", x=plan.bars[0].x + 5, y=20)  # above A in Q1: the nearest bar of that category
    assert ctl.cursor == (0, 0) and ctl.tip_texts == ["Q1", "A: 10 percent"]
    view.window.simulate("pointer_move", x=second.x + 5, y=second.y + 5)
    view.window.simulate("pointer_move", x=2, y=2)  # the corner of the chart, outside the plot area: no bar is under it
    assert ctl.cursor is None and ctl.tip is None
    view.window.simulate("pointer_move", x=second.x + 5, y=second.y + 5)
    view.window.simulate("pointer_leave")
    settle(view, 2)
    assert ctl.cursor is None and ctl.tip is None and ctl.drawn.cursor.get("visible") is False


def test_keys_walk_the_bars_and_say_each_one_politely(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS)
    ctl = chart(view)
    status = lambda: view.node("root.c.status").get("label")
    view.node("root.c").focus()
    settle(view, 2)
    key = lambda name: (view.window.simulate("key_down", key=name), settle(view, 2))
    assert status() == "" and ctl.cursor is None
    key("arrow_right")
    assert ctl.cursor == (0, 0) and status() == "A: 10 at Q1" and ctl.tip_texts == ["Q1", "A: 10"]
    key("arrow_down")
    assert ctl.cursor == (1, 0) and status() == "B: 5 at Q1"
    key("arrow_right")
    assert ctl.cursor == (1, 1) and status() == "B: 15 at Q2"
    key("arrow_up")
    assert ctl.cursor == (0, 1)
    key("end")
    assert ctl.cursor == (0, 2) and status() == "A: 30 at Q3"
    key("arrow_right")
    assert ctl.cursor == (0, 2)  # the end stays
    key("arrow_left")
    key("home")
    assert ctl.cursor == (0, 0)
    key("escape")
    assert ctl.cursor is None and ctl.tip is None and ctl.drawn.cursor.get("visible") is False
    key("arrow_left")
    assert ctl.cursor == (1, 2)  # from nowhere a move back goes to the last bar


def test_in_a_horizontal_chart_up_and_down_walk_the_categories(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS.replace("Name: c", "Name: c, Orientation: HORIZONTAL"))
    ctl = chart(view)
    view.node("root.c").focus()
    key = lambda name: view.window.simulate("key_down", key=name)
    key("arrow_down")
    key("arrow_down")
    assert ctl.cursor == (0, 1)  # the first press from nowhere goes to the first bar
    key("arrow_right")
    assert ctl.cursor == (1, 1)
    key("arrow_left")
    key("arrow_up")
    assert ctl.cursor == (0, 0)


def test_the_keys_are_physical_in_a_right_to_left_layout(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS, direction="rtl")
    ctl = chart(view)
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    view.window.simulate("key_down", key="arrow_right")
    assert ctl.cursor == (0, 1) and ctl.drawn.cursor.get("x") > ctl.plan.bars[0].x


def test_losing_the_focus_hides_what_the_keys_showed(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS + "\n    Button { Name: other, Label: Other }")
    ctl = chart(view)
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    assert ctl.cursor == (0, 0)
    view.node("root.other").focus()
    settle(view, 2)
    assert ctl.cursor is None and ctl.tip is None


def test_a_click_or_enter_chooses_a_bar_and_says_which(tmp_path):
    body = "    " + BARS.replace("Name: c", 'Name: c, On_Select: "chose(event.series, event.index, event.category)"')
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    plot = view._built.nodes["root.c.plot"]
    bar = ctl.plan.bars[3]
    view.window.simulate("click", node=plot, x=bar.x + 4, y=bar.y + 4)
    assert vm.picked == [(1, 1, "Q2")] and ctl.cursor == (1, 1)
    view.node("root.c").focus()
    view.window.simulate("key_down", key="end")
    view.window.simulate("key_down", key="enter")
    settle(view, 2)
    assert vm.picked[1:] == [(1, 2, "Q3")]  # End from nowhere goes to the last bar


def test_the_chart_is_an_image_named_by_its_label_or_by_its_data(tmp_path):
    body = "    " + BARS.replace("Name: c", "Name: c, Unit: percent") + '\n    BarChart { Name: d, Series: <| series |>, Label: Sales, Description: By quarter, Legend: none, Style { Width: 100, Height: 80 } }'
    app, view, vm = opened(tmp_path, body)
    node = view._built.nodes["root.c"]
    assert node.get("role") == "img" and node.get("focusable") is True
    assert node.get("label") == "Bar chart, 2 series. A: lowest 10, highest 30. B: lowest -25, highest 15."
    assert not node.get("description")
    assert (view._built.nodes["root.d"].get("label"), view._built.nodes["root.d"].get("description")) == ("Sales", "By quarter")


def test_the_name_and_the_announcement_are_in_the_app_language(tmp_path):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {
        "Bar chart": "Balkendiagramm", "Gauge": "Anzeige", "Value": "Wert", "Category": "Kategorie", "Chart data": "Diagrammdaten",
        "{kind}, {n} series.\0{kind}, {n} series.": "{kind}, {n} Datenreihe.\0{kind}, {n} Datenreihen.",
        "{name}: lowest {low}, highest {high}.": "{name}: niedrigster {low}, höchster {high}.",
        "{name} is at {last}.": "{name} steht bei {last}.", "{name} is at {last} {unit}.": "{name} steht bei {last} {unit}.",
        "{name}: {value} at {x}": "{name}: {value} bei {x}", "{name}: {value}": "{name} = {value}",
    })
    options = {"domain": "tess_ui", "locale_dir": tmp_path / "locale", "locale": "en"}
    body = ("    " + BARS.replace("Series: <| series |>", "Series: <| [{'name': 'A', 'values': [10, 30]}] |>").replace("Name: c", "Name: c, Show_Table: true")
            + "\n    Gauge { Name: g, Value: <| value |>, Unit: Prozent }")
    app, view, vm = opened(tmp_path, body, **options)
    node, gauge = view._built.nodes["root.c"], view._built.nodes["root.g"]
    assert node.get("label") == "Bar chart, 1 series. A: lowest 10, highest 30."
    assert gauge.get("label") == "Gauge, 1 series. Value is at 75 Prozent."
    app.set_locale("de")
    settle(view, 2)
    assert node.get("label") == "Balkendiagramm, 1 Datenreihe. A: niedrigster 10, höchster 30."
    assert gauge.get("label") == "Anzeige, 1 Datenreihe. Wert steht bei 75 Prozent."
    assert chart_controls.table_columns("bar", [{"name": "A", "values": [1]}])[0]["title"] == "Kategorie"
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    settle(view, 2)
    assert view.node("root.c.status").get("label") == "A: 10 bei Q1" and chart(view).tip_texts == ["Q1", "A = 10"]
    assert view.node("root.c.table").get("label") == "Diagrammdaten"


def test_the_bars_grow_from_the_baseline_once_and_not_under_reduced_motion(tmp_path, monkeypatch):
    started = []
    original = chart_controls._BarChart._start_draw_in

    def spy(self, p):
        before = self.animated
        original(self, p)
        started.append((before, [(n.get("y"), n.get("height")) for n in self.drawn.bars], self.plan.baseline))
    monkeypatch.setattr(chart_controls._BarChart, "_start_draw_in", spy)
    app, view, vm = opened(tmp_path / "a", "    " + BARS, reduced_motion=False)
    assert started[0][0] is False and all(item == (started[0][2], 0.0) for item in started[0][1])  # every bar starts as a line on the zero baseline
    ctl = chart(view)
    settle(view, 20)
    assert [rect(n) for n in ctl.drawn.bars] == [pytest.approx((b.x, b.y, b.w, b.h)) for b in ctl.plan.bars]  # and ends where the plan put it
    vm.series.set([{"name": "A", "values": [1, 2, 3]}])
    settle(view, 2)
    assert started[-1][0] is True and [h for _, h in started[-1][1]] == [pytest.approx(b.h) for b in ctl.plan.bars]  # new data is drawn as it is
    started.clear()
    app2, view2, vm2 = opened(tmp_path / "b", "    " + BARS, reduced_motion=True)
    assert [h for _, h in started[0][1]] == [pytest.approx(b.h) for b in chart(view2).plan.bars]  # reduced motion: the final heights at once
    started.clear()
    app3, view3, vm3 = opened(tmp_path / "c", "    " + BARS.replace("Name: c", "Name: c, Animate: false"), reduced_motion=False)
    assert [h for _, h in started[0][1]] == [pytest.approx(b.h) for b in chart(view3).plan.bars]


def test_horizontal_bars_grow_along_their_length(tmp_path, monkeypatch):
    seen = []
    original = chart_controls._BarChart._start_draw_in
    monkeypatch.setattr(chart_controls._BarChart, "_start_draw_in", lambda self, p: (original(self, p), seen.append([(n.get("x"), n.get("width")) for n in self.drawn.bars], ))[0])
    app, view, vm = opened(tmp_path, "    " + BARS.replace("Name: c", "Name: c, Orientation: HORIZONTAL"), reduced_motion=False)
    ctl = chart(view)
    assert all(item == (ctl.plan.baseline, 0.0) for item in seen[0])
    settle(view, 20)
    assert [n.get("width") for n in ctl.drawn.bars] == [pytest.approx(b.w) for b in ctl.plan.bars]


def test_a_new_theme_draws_the_bars_in_its_colors_and_a_dense_app_draws_thinner(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS, dark=False, density="dense")
    ctl = chart(view)
    light = [tuple(n.get("fill")) for n in ctl.drawn.bars]
    app.set_dark(True)
    settle(view, 2)
    dark = [tuple(n.get("fill")) for n in ctl.drawn.bars]
    assert dark != light and dark[0] == charts.palette(view._scheme, 2)[0]
    assert ctl.drawn.y_labels[0].get("font_size") == 11.0


def test_closing_the_view_takes_the_tooltip_down(tmp_path):
    app, view, vm = opened(tmp_path, "    " + BARS)
    ctl = chart(view)
    bar = ctl.plan.bars[0]
    view.window.simulate("pointer_move", x=bar.x + 3, y=bar.y + 3)
    assert ctl.tip is not None
    view.close()
    assert ctl.tip is None


def test_a_bad_series_or_gap_is_an_error_in_the_view(tmp_path):
    with pytest.raises(Exception, match="Series"):
        opened(tmp_path, "    BarChart { Name: c, Series: <| [{'name': 'a'}] |> }")


# -- the table alternative on the screen ----------------------------------------------------------------------------------------


def test_show_table_puts_the_data_of_a_bar_chart_in_a_data_table_under_the_plot(tmp_path):
    body = "    " + BARS.replace("Name: c", "Name: c, Show_Table: true, Unit: percent").replace("Style { Width: 400, Height: 240 }", "Style { Width: 400 }")
    app, view, vm = opened(tmp_path, body)
    assert view.node("root.c.table").get("role") == "grid" and view.node("root.c.table").get("label") == "Chart data"
    row_h = tokens.density_token("default", "row_height")
    assert view.node("root.c").get("layout_height") == pytest.approx(tokens.density_token("default", "chart_height") + 4 * row_h + 4)  # the chart's own height and room for the header and 3 rows
    assert view.node("root.c.table").get("layout_height") == pytest.approx(4 * row_h)
    assert view.node("root.c.table").get("layout_y") >= view.node("root.c.plot").get("layout_y") + view.node("root.c.plot").get("layout_height") - 0.5  # under the plot
    sheet = "root.c.table.hscroll.sheet"
    assert [view.node(f"{sheet}.header.hcell[{k}]").get("label") for k in range(3)] == ["Category", "A (percent)", "B (percent)"]
    assert [[view.node(f"{sheet}.body_box.body.row[{r}].cell[{k}]").get("label") for k in range(3)] for r in range(3)] == [["Q1", "10", "5"], ["Q2", "20", "15"], ["Q3", "30", "-25"]]
    plain = opened(tmp_path / "plain", "    " + BARS)[1]
    assert "root.c.table" not in plain._built.nodes


def test_show_table_works_on_a_line_chart_and_follows_the_data(tmp_path):
    line = ('LineChart { Name: c, Series: <| [{"name": "CPU", "values": [12, 40, None]}] |>, X_Labels: <| ["00:00", "01:00", "02:00"] |>, Legend: none, Show_Table: true, Style { Width: 400, Height: 300 } }')
    app, view, vm = opened(tmp_path, "    " + line)
    table = view.node("root.c.table")
    assert table.get("role") == "grid" and table.get("set_size") == 3
    assert view.node("root.c.plot").get("layout_height") < 300 - 4 * tokens.density_token("default", "row_height")  # the table takes its share of the chart's height
    assert chart(view).plan is not None  # the plot is drawn all the same
    app2, view2, vm2 = opened(tmp_path / "b", "    " + BARS.replace("Name: c", "Name: c, Show_Table: true"))
    assert view2.node("root.c.table").get("set_size") == 3
    vm2.categories.set(["a", "b", "c", "d"])
    vm2.series.set([{"name": "A", "values": [1, 2, 3, 4]}])
    settle(view2, 4)
    assert view2.node("root.c.table").get("set_size") == 4


# -- the gauge -------------------------------------------------------------------------------------------------------------------


GAUGE = 'Gauge { Name: g, Value: <| value |>, Label: Load, Unit: percent, Zones: <| [{"upto": 60, "color": "primary"}, {"upto": 85, "color": "tertiary"}, {"upto": 100, "color": "error"}] |> }'


def test_a_gauge_draws_its_arc_in_the_color_of_the_zone_the_value_is_in(tmp_path):
    app, view, vm = opened(tmp_path, "    " + GAUGE, reduced_motion=True)
    ctl = chart(view, "root.g")
    plan = ctl.plan
    assert (plan.width, plan.height) == (160.0, 140.0) and plan.geometry.fraction == 0.75
    scheme = view._scheme or tokens.BASELINE
    numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", ctl.drawn.arc.get("data"))]  # the engine writes the arc back as curves: its two ends are where the plan's arc ends
    expected = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", plan.geometry.arc)]
    assert numbers[:2] == pytest.approx(expected[:2], abs=0.02) and numbers[-2:] == pytest.approx(expected[-2:], abs=0.02)
    assert ctl.drawn.arc.get("trim_end") == 0.75 and ctl.drawn.arc.get("trim_start") == 0.0
    assert tuple(ctl.drawn.arc.get("stroke_color")) == tuple(scheme["tertiary"]) and ctl.drawn.arc.get("stroke_width") == plan.thickness  # 75 is in the zone up to 85
    assert [(n.get("trim_start"), n.get("trim_end")) for n in ctl.drawn.track] == [(0.0, 0.6), (0.6, 0.85), (0.85, 1.0)]
    assert [tuple(n.get("stroke_color"))[:3] for n in ctl.drawn.track] == [tuple(scheme[r])[:3] for r in ("primary", "tertiary", "error")] and all(n.get("stroke_color")[3] < 255 for n in ctl.drawn.track)
    assert ctl.drawn.value.get("text") == "75 percent" and ctl.drawn.caption.get("text") == "Load"
    assert [n.get("text") for n in ctl.drawn.ends] == ["0", "100"]
    vm.value.set(95)
    settle(view, 2)
    assert tuple(ctl.drawn.arc.get("stroke_color")) == tuple(scheme["error"]) and ctl.drawn.arc.get("trim_end") == 0.95 and ctl.drawn.value.get("text") == "95 percent"


def test_a_gauge_without_zones_has_a_plain_track_and_the_primary_color(tmp_path):
    app, view, vm = opened(tmp_path, "    Gauge { Name: g, Value: 30, Least: 10, Most: 50 }", reduced_motion=True)
    ctl = chart(view, "root.g")
    scheme = view._scheme or tokens.BASELINE
    assert tuple(ctl.drawn.arc.get("stroke_color")) == tuple(scheme["primary"]) and ctl.drawn.arc.get("trim_end") == 0.5
    assert len(ctl.drawn.track) == 1 and tuple(ctl.drawn.track[0].get("stroke_color")) == tuple(scheme["outline_variant"]) and ctl.drawn.caption is None
    assert ctl.drawn.value.get("text") == "30" and [n.get("text") for n in ctl.drawn.ends] == ["10", "50"]


def test_a_gauge_is_a_progress_bar_with_its_value_and_range_and_a_generated_description(tmp_path):
    app, view, vm = opened(tmp_path, "    " + GAUGE + "\n    Gauge { Name: h, Value: <| value |>, Least: 20, Most: 80, Description: The load }")
    node = view._built.nodes["root.g"]
    assert node.get("role") == "progressbar" and not node.get("focusable")
    assert (node.get("value"), node.get("value_min"), node.get("value_max"), node.get("value_text")) == (75.0, 0.0, 100.0, "75 percent")
    assert node.get("label") == "Load" and node.get("description") == "Gauge, 1 series. Load is at 75 percent."
    other = view._built.nodes["root.h"]
    assert other.get("label") == "Gauge, 1 series. Value is at 75." and other.get("description") == "The load"
    assert (other.get("value"), other.get("value_min"), other.get("value_max")) == (75.0, 20.0, 80.0)
    vm.value.set(500)
    settle(view, 2)
    assert node.get("value") == 100.0 and node.get("value_text") == "500 percent"  # the value is held inside the range; the text says what was given
    vm.value.set(None)
    settle(view, 2)
    assert node.get("value") == 0.0 and node.get("value_text") == "–"


def test_the_arc_moves_to_each_new_value_and_not_under_reduced_motion(tmp_path):
    app, view, vm = opened(tmp_path / "a", "    " + GAUGE, reduced_motion=False)
    ctl = chart(view, "root.g")
    settle(view, 10)
    assert ctl.drawn.arc.get("trim_end") == 0.75
    vm.value.set(25)
    view.window.advance(0)
    settle(view, 1)
    view.window.advance(16)
    # the arc is on its way from 0.75 to 0.25, not there yet: the value text already says the new reading
    assert 0.25 < ctl.drawn.arc.get("trim_end") < 0.75 and ctl.drawn.value.get("text") == "25 percent"
    settle(view, 10)
    assert ctl.drawn.arc.get("trim_end") == 0.25
    app2, view2, vm2 = opened(tmp_path / "b", "    " + GAUGE, reduced_motion=True)
    ctl2 = chart(view2, "root.g")
    assert ctl2.drawn.arc.get("trim_end") == 0.75  # at once the first time
    vm2.value.set(25)
    view2.window.advance(16)
    assert ctl2.drawn.arc.get("trim_end") == 0.25  # and at once after
    app3, view3, vm3 = opened(tmp_path / "c", "    " + GAUGE.replace("Name: g", "Name: g, Animate: false"), reduced_motion=False)
    assert chart(view3, "root.g").drawn.arc.get("trim_end") == 0.75


def test_the_first_show_of_a_gauge_fills_the_arc_from_nothing(tmp_path, monkeypatch):
    seen = []
    original = chart_controls._Gauge._move

    def spy(self, target, p):
        original(self, target, p)
        seen.append((target, self.drawn.arc.get("trim_end")))
    monkeypatch.setattr(chart_controls._Gauge, "_move", spy)
    app, view, vm = opened(tmp_path, "    " + GAUGE, reduced_motion=False)
    assert seen[0] == (0.75, 0.0)


def test_a_gauge_follows_a_new_theme_and_a_new_size(tmp_path):
    app, view, vm = opened(tmp_path, '    Container { Name: box, Style { Width: 200, Height: 200 }, Children { Gauge { Name: g, Value: 50, Style { Width: 100%, Height: 100% } } } }', dark=False, reduced_motion=True)
    ctl = chart(view, "root.box.g")
    assert ctl.plan.width == 200.0
    light = tuple(ctl.drawn.arc.get("stroke_color"))
    app.set_dark(True)
    settle(view, 2)
    assert tuple(ctl.drawn.arc.get("stroke_color")) != light
    view.node("root.box").set(width=120.0, height=120.0)
    view.window.simulate("resize", width=640, height=500)
    settle(view, 3)
    assert ctl.plan.width == 120.0 and ctl.plan.radius < 60


def test_a_gauge_needs_most_above_least_and_good_zones(tmp_path):
    with pytest.raises(Exception, match="Most"):
        opened(tmp_path / "a", "    Gauge { Name: g, Value: 1, Least: 5, Most: 5 }")
    with pytest.raises(Exception, match="Zones"):
        opened(tmp_path / "b", "    Gauge { Name: g, Value: 1, Zones: <| [{'upto': 1}] |> }")
