"""The line chart and the sparkline (`tess_ui.chart_controls`, `views/LineChart_View.tdl`, `views/Sparkline_View.tdl`).

The plan tests need no window: a fixed measuring function puts every tick label at a known size, so the plot area and the pixel of each point are exact numbers, checked against the arithmetic of `tess_ui.charts`.
The view tests open small charts, drive them with simulated pointer and key events and read what was drawn (path data, the tooltip's text, the announcement) and what the app was told.
"""

import re

import pytest

from tess_ui import App, Signal, ViewModel, chart_controls, charts, tokens
from tess_ui.chart_controls import Axis, hits_at, metrics_for, nearest_x, plan_chart, read_series
from tess_ui.i18n_tools import write_mo

NAN = float("nan")


def measure(text):
    return (6.0 * len(text), 14.0)


def plan_of(series, width=400, height=240, **options):
    lines, kind = read_series(series)
    return plan_chart(lines, Axis(kind, options.pop("labels", None)), width, height, metrics_for("default"), measure, **options)


CPU = [12, 40, None, 30, 80, 55, 61]

# -- the data -----------------------------------------------------------------------------------------------------------------


def test_series_are_read_into_lines_with_gaps_and_an_axis_kind():
    lines, kind = read_series([{"name": "CPU", "values": CPU}])
    assert kind == "index" and lines[0].name == "CPU"
    assert lines[0].ys[2] is None and lines[0].vi == [0, 1, 3, 4, 5, 6] and lines[0].vx == [0, 1, 3, 4, 5, 6]
    assert read_series([{"name": "a", "values": [1, 2], "x": [10, 20]}])[1] == "number"
    lines, kind = read_series([{"name": "a", "values": [1, NAN, 3], "x": ["2026-03-01", "2026-03-02", "2026-03-04"]}])
    assert kind == "time" and lines[0].vx == [lines[0].xs[0], lines[0].xs[2]] and lines[0].xs[2] - lines[0].xs[0] == 3
    assert read_series([{"values": [1]}])[0][0].name == "Series 1"


def test_points_given_out_of_order_are_sorted_by_x_and_keep_their_place():
    (line,), _ = read_series([{"name": "a", "values": [5, 6, 7], "x": [3, 1, 2]}])
    assert line.vx == [1, 2, 3] and line.vy == [6, 7, 5] and line.vi == [1, 2, 0]


@pytest.mark.parametrize("series", [
    "text", [5], [{"name": "a"}], [{"name": "a", "values": [1, "x"]}], [{"name": "a", "values": [1, 2], "x": [1]}],
    [{"name": "a", "values": [1], "x": ["2026-03-01"]}, {"name": "b", "values": [1]}], [{"name": "a", "values": [1], "color": 5}],
])
def test_a_bad_series_names_what_is_wrong(series):
    with pytest.raises(ValueError, match="Series"):
        read_series(series)


# -- the plan ------------------------------------------------------------------------------------------------------------------


def test_the_plot_leaves_room_for_the_ticks_and_the_points_are_where_the_scales_put_them():
    plan = plan_of([{"name": "CPU", "values": CPU}])
    assert plan.area == charts.PlotArea(32.0, 12.0, 356.0, 194.0)  # 12 + the widest y label (12) + 8 on the left; 12 + 14 + 8 under the plot
    assert [text for _, text in plan.y_ticks] == ["0", "20", "40", "60", "80"]
    sx, sy = charts.Scale(0, 6, 32, 388), charts.Scale(0, 80, 12, 206, inverted=True)
    assert [p for p in plan.traces[0].points if p] == [(sx.to_pixel(i), sy.to_pixel(v)) for i, v in enumerate(CPU) if v is not None]
    assert [y for y, _ in plan.y_ticks] == [sy.to_pixel(v) for v in (0, 20, 40, 60, 80)]
    expected = charts.ChartGeometry.line_path_data(charts.ChartGeometry.line_points(CPU, (sx, sy)))
    assert plan.traces[0].line_data == expected and expected.count("M") == 2  # the gap breaks the line


def test_a_gap_starts_a_new_run_and_nothing_is_drawn_for_it():
    plan = plan_of([{"name": "a", "values": [1, None, NAN, 4, 5]}])
    points = plan.traces[0].points
    assert points.count(None) == 1 and len([p for p in points if p]) == 3
    assert plan.traces[0].line_data.count("M") == 2


def test_least_and_most_fix_the_y_axis_and_the_ticks_stay_inside_it():
    plan = plan_of([{"name": "a", "values": [12, 80]}], y_min=10, y_max=90)
    assert plan.y_scale.domain_lo == 10 and plan.y_scale.domain_hi == 90
    assert [text for _, text in plan.y_ticks] == ["20", "40", "60", "80"]
    with pytest.raises(ValueError, match="Least"):
        plan_of([{"name": "a", "values": [1]}], y_min=5, y_max=1)


def test_the_y_axis_is_rounded_out_to_ticks_and_an_area_includes_zero():
    plan = plan_of([{"name": "a", "values": [33, 87]}])
    assert (plan.y_scale.domain_lo, plan.y_scale.domain_hi) == (20, 100)
    assert plan_of([{"name": "a", "values": [33, 87]}], area=True).y_scale.domain_lo == 0


def test_a_long_series_is_reduced_to_the_cap_and_keeps_its_peak():
    values = [(i % 97) * 0.1 for i in range(100_000)]
    values[54_321] = 500.0
    plan = plan_of([{"name": "a", "values": values}], max_points=2000)
    points = [p for p in plan.traces[0].points if p]
    assert len(points) <= 2000 and len(points) <= 2 * int(plan.area.w) + 2
    assert min(p[1] for p in points) == plan.y_scale.to_pixel(500.0)  # the spike is the highest pixel of the line
    narrow = plan_of([{"name": "a", "values": values}], width=140, max_points=2000)
    assert len([p for p in narrow.traces[0].points if p]) <= 2 * int(narrow.area.w) + 2  # the pixel width of the plot sets the count too


def test_an_area_closes_down_to_the_baseline_of_zero():
    plan = plan_of([{"name": "a", "values": [-20, 40, 80]}], area=True)
    data = plan.traces[0].area_data
    zero = plan.y_scale.to_pixel(0)
    assert plan.baseline == zero and data.endswith("Z") and charts._n(zero) in data
    runs = plan_of([{"name": "a", "values": [1, 2, None, 4, 5]}], area=True).traces[0].area_data
    assert runs.count("Z") == 2  # each run is its own closed shape
    floor = plan_of([{"name": "a", "values": [50, 60]}], area=True, y_min=40)
    assert floor.baseline == floor.area.bottom  # zero is below the axis: the shape stops at its edge


def test_markers_dashes_and_the_legend_style_differ_by_series():
    plan = plan_of([{"name": "a", "values": [1, 2]}, {"name": "b", "values": [2, 3]}], markers=True)
    assert plan.traces[0].dash == () and plan.traces[1].dash != ()
    assert plan.traces[0].marker != plan.traces[1].marker
    assert plan.traces[0].marker_data.count("M") == 2
    assert plan_of([{"name": "a", "values": [1, 2]}]).traces[0].marker_data == ""


def test_a_date_axis_ticks_at_dates_and_an_index_axis_takes_the_labels():
    days = [f"2026-03-{d:02d}" for d in (1, 8, 15, 22)]
    plan = plan_of([{"name": "a", "values": [1, 2, 3, 4], "x": days}])
    assert [text for _, text in plan.x_ticks] == [text for _, text in charts.time_ticks("2026-03-01", "2026-03-22", len(plan.x_ticks))]
    assert plan.x_ticks[0][0] >= plan.area.x
    labeled = plan_of([{"name": "a", "values": [1, 2, 3]}], labels=["12:00", "13:00", "14:00"])
    assert [text for _, text in labeled.x_ticks] == ["12:00", "13:00", "14:00"]
    crowded = plan_of([{"name": "a", "values": list(range(40))}], labels=[f"{h:02d}:00" for h in range(40)], width=200)
    assert 2 <= len(crowded.x_ticks) < 40 and crowded.x_ticks[0][1] == "00:00"  # only as many as fit, every nth


def test_the_point_under_a_column_is_the_nearest_one_of_each_series():
    plan = plan_of([{"name": "CPU", "values": CPU}, {"name": "Mem", "values": [20, 25, 30, 35, 40, 45, 50]}])
    assert nearest_x(plan, plan.x_scale.to_pixel(2.2)) == 2  # CPU has no point at 2 but Mem has
    assert nearest_x(plan, plan.x_scale.to_pixel(2.9)) == 3
    hits = hits_at(plan, 2)
    assert [(h.name, h.index, h.value) for h in hits] == [("Mem", 2, 30.0)]  # CPU's nearest points are a column and a half away on each side: it has no value there
    assert [h.name for h in hits_at(plan, 3)] == ["CPU", "Mem"]
    assert [h.name for h in hits_at(plan, 2, reach=100)] == ["CPU", "Mem"] and hits_at(plan, 2, reach=100)[0].index == 1  # a tie goes to the earlier point
    assert hits[0].px == plan.x_scale.to_pixel(2)


def test_density_sets_strokes_and_padding():
    assert metrics_for("default").stroke == 2.0 and metrics_for("dense").stroke == 1.5
    assert metrics_for("dense").pad < metrics_for("default").pad
    assert metrics_for("nonsense") == metrics_for("default")
    assert metrics_for("compact", sparkline=True).dot == tokens.density_token("compact", "spark_dot")


def test_a_sparkline_has_no_axes_and_keeps_its_dot_inside():
    lines, kind = read_series([{"name": "", "values": [3, 5, None, 9, 2, 7]}])
    m = metrics_for("default", sparkline=True)
    plan = plan_chart(lines, Axis(kind), 120, 32, m, measure, axes=False)
    assert plan.x_ticks == [] and plan.y_ticks == [] and plan.area == charts.PlotArea.of(120, 32, m.pad)
    assert (plan.y_scale.domain_lo, plan.y_scale.domain_hi) == (2, 9)  # the data's own range, not rounded out
    last = plan.last_point()
    assert last == (plan.area.right, plan.y_scale.to_pixel(7)) and last[0] + m.dot <= 120


# -- the views -----------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.series = Signal([{"name": "CPU", "values": CPU}, {"name": "Mem", "values": [20, 25, 30, 35, 40, 45, 50]}])
        self.labels = Signal(["00:00", "01:00", "02:00", "03:00", "04:00", "05:00", "06:00"])
        self.values = Signal([3, 5, None, 9, 2, 7])
        self.picked = []

    def chose(self, series, index):
        self.picked.append((series, index))


def shape(data):
    """Path data as its commands and numbers: the engine writes it back its own way (`M1,2 L3,4`)."""
    return re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", data)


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
    app = App(root=tmp_path, width=600, height=400, **options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    return app, view, vm


def chart(view, name="root.c"):
    return chart_controls.controller(view, name)


LINE = 'LineChart { Name: c, Series: <| series |>, Legend: none, Style { Width: 400, Height: 240 } }'


def drawn_count(ctl):
    d = ctl.drawn
    return sum(len(group) for group in (d.areas, d.lines, d.markers, d.x_labels, d.y_labels, d.dots)) + sum(n is not None for n in (d.grid, d.axes, d.crosshair, d.anchor, d.dot))


def test_a_chart_is_drawn_in_its_plot_from_the_plan(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE)
    ctl = chart(view)
    plan = ctl.plan
    assert (plan.width, plan.height) == (400.0, 240.0) and plan.area.y == 12.0 and plan.area.x > 28
    sx, sy = plan.area.scales((0, 6), (0, 80))
    assert shape(ctl.drawn.lines[0].get("data")) == shape(charts.ChartGeometry.line_path_data(charts.ChartGeometry.line_points(CPU, (sx, sy))))
    scheme = view._scheme or tokens.BASELINE
    palette = charts.palette(scheme, 2)
    assert [tuple(n.get("stroke_color")) for n in ctl.drawn.lines] == [palette[0], palette[1]]  # the theme's chart colors, one for each series
    assert tuple(ctl.drawn.axes.get("stroke_color")) == tuple(scheme["outline"]) and tuple(ctl.drawn.grid.get("stroke_color")) == tuple(scheme["outline_variant"])
    assert [n.get("stroke_dash") for n in ctl.drawn.lines] == [None, [6.0, 4.0]]
    assert [n.get("text") for n in ctl.drawn.y_labels] == ["0", "20", "40", "60", "80"]
    assert [n.get("text") for n in ctl.drawn.x_labels] == ["0", "1", "2", "3", "4", "5", "6"]
    # one grid, one axes, a line each, y and x labels, the crosshair, a dot each and the tooltip anchor
    assert len(ctl.host.children()) == 2 + 2 + 5 + 7 + 1 + 2 + 1 == drawn_count(ctl)
    assert [n.get("layout_y") + n.get("layout_height") / 2 for n in ctl.drawn.y_labels] == pytest.approx([y for y, _ in plan.y_ticks], abs=1.0)  # each label is centered on its tick


def test_an_explicit_color_wins_and_the_markers_and_area_are_drawn(tmp_path):
    body = "    LineChart { Name: c, Legend: none, Area: true, Markers: true, Series: <| [{'name': 'a', 'values': [1, 4, 2], 'color': 'error'}, {'name': 'b', 'values': [2, 3, 1]}] |>, Style { Width: 300, Height: 200 } }"
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    scheme = view._scheme or tokens.BASELINE
    assert tuple(ctl.drawn.lines[0].get("stroke_color")) == tuple(scheme["error"])
    assert tuple(ctl.drawn.lines[1].get("stroke_color")) == charts.palette(scheme, 2)[1]
    assert len(ctl.drawn.areas) == 2 and len(ctl.drawn.markers) == 2
    assert tuple(ctl.drawn.areas[0].get("fill"))[:3] == tuple(scheme["error"])[:3] and ctl.drawn.areas[0].get("fill")[3] < 255
    assert shape(ctl.drawn.areas[0].get("data"))[-1] == "Z"


def test_the_legend_has_a_swatch_and_a_name_for_each_series_and_can_be_left_out(tmp_path):
    app, view, vm = opened(tmp_path, '    LineChart { Name: c, Series: <| series |>, Title: Load, Style { Width: 400, Height: 240 } }')
    ctl = chart(view)
    assert [name.get("text") for _, name in ctl.drawn.legend] == ["CPU", "Mem"]
    palette = charts.palette(view._scheme or tokens.BASELINE, 2)
    assert [tuple(swatch.get("fill")) for swatch, _ in ctl.drawn.legend] == palette
    assert view.node("root.c.title").get("text") == "Load"
    app2, view2, vm2 = opened(tmp_path / "b", "    " + LINE)
    assert "root.c.legend" not in view2._built.nodes and chart(view2).drawn.legend == []


def test_new_data_draws_again_in_one_frame_and_leaves_no_old_nodes(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE)
    ctl = chart(view)
    before = len(ctl.host.children())
    first = ctl.drawn.lines[0].get("data")
    vm.series.set([{"name": "CPU", "values": [5, 6, 7, 8, 9, 10, 11]}, {"name": "Mem", "values": [1, 1, 1, 1, 1, 1, 1]}])
    view.window.advance(100)
    assert ctl.drawn.lines[0].get("data") != first
    assert len(ctl.host.children()) == drawn_count(ctl) and before == 20  # what was drawn before is gone, not kept beside the new
    vm.series.set([{"name": "Only", "values": [1, 2]}])
    settle(view, 2)
    assert len(ctl.drawn.lines) == 1 and [n.get("text") for n in ctl.drawn.x_labels] == ["0", "1"]
    vm.series.set([])
    settle(view, 2)
    assert ctl.drawn.lines == [] and ctl.plan.traces == []  # an empty chart is its axes and nothing else


def test_a_burst_of_changes_is_one_redraw(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE)
    ctl = chart(view)
    draws = []
    original = ctl._paint
    ctl._paint = lambda *a, **k: (draws.append(1), original(*a, **k))[1]
    for n in range(5):
        vm.series.set([{"name": "CPU", "values": [n, n + 1]}])
    settle(view, 2)
    assert len(draws) == 1


def test_a_new_size_draws_the_plot_again(tmp_path):
    app, view, vm = opened(tmp_path, '    Container { Name: box, Style { Width: 300, Height: 200 }, Children { LineChart { Name: c, Series: <| series |>, Legend: none, Style { Width: 100%, Height: 100% } } } }')
    ctl = chart(view, "root.box.c")
    assert ctl.plan.width == 300.0
    view.node("root.box").set(width=450.0)
    view.window.simulate("resize", width=620, height=400)  # the engine says a size changed with a resize event; the chart reads its box again
    settle(view, 3)
    assert ctl.plan.width == 450.0 and ctl.host.get("width") == 450.0


def test_hovering_the_plot_shows_the_crosshair_and_a_tooltip_of_the_nearest_values(tmp_path):
    body = "    Container { Name: pad, Style { Padding { Left: 70, Top: 30 } }, Children { " + LINE.replace("Name: c", "Name: c, X_Labels: <| labels |>") + " } }"
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view, "root.pad.c")
    plot = view._built.nodes["root.pad.c.plot"]
    assert (plot.get("layout_x"), plot.get("layout_y")) == (70.0, 30.0)  # the pointer is read from the plot's own corner, not the window's
    plan = ctl.plan
    view.window.simulate("pointer_move", x=70 + plan.x_scale.to_pixel(4) + 3, y=60)
    settle(view, 2)
    assert ctl.cursor_x == 4 and ctl.tip_texts == ["04:00", "CPU: 80", "Mem: 40"]
    assert ctl.drawn.crosshair.get("visible") is True and ctl.drawn.crosshair.get("x") == pytest.approx(plan.x_scale.to_pixel(4) - 0.5)
    assert [d.get("visible") for d in ctl.drawn.dots] == [True, True]
    assert ctl.drawn.dots[0].get("y") == pytest.approx(plan.y_scale.to_pixel(80) - chart_controls.HOVER_DOT)
    view.window.simulate("pointer_move", x=70 + plan.x_scale.to_pixel(2.9), y=60)  # CPU has a gap at 2: the nearest point of the chart is 3
    assert ctl.cursor_x == 3 and ctl.tip_texts[1:] == ["CPU: 30", "Mem: 35"]
    view.window.simulate("pointer_move", x=2, y=2)
    settle(view, 2)
    assert ctl.cursor_x is None and ctl.tip is None and ctl.drawn.crosshair.get("visible") is False


def test_the_unit_goes_after_each_value(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE.replace("Name: c", "Name: c, Unit: percent"))
    ctl = chart(view)
    view.window.simulate("pointer_move", x=ctl.plan.x_scale.to_pixel(1), y=50)
    assert ctl.tip_texts == ["1", "CPU: 40 percent", "Mem: 25 percent"]


def test_keys_move_the_point_and_say_it_politely(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE.replace("Name: c", "Name: c, X_Labels: <| labels |>"))
    ctl = chart(view)
    status = lambda: view.node("root.c.status").get("label")
    view.node("root.c").focus()
    settle(view, 2)
    key = lambda name: (view.window.simulate("key_down", key=name), settle(view, 2))
    assert status() == "" and ctl.cursor_x is None
    key("arrow_right")
    assert ctl.cursor_x == 0 and status() == "CPU: 12 at 00:00; Mem: 20 at 00:00"
    key("arrow_right")
    key("arrow_right")
    assert ctl.cursor_x == 2 and status() == "Mem: 30 at 02:00" and ctl.tip_texts == ["02:00", "Mem: 30"]  # CPU has a gap at 02:00: it says nothing there
    key("end")
    assert ctl.cursor_x == 6 and ctl.tip_texts[0] == "06:00"
    key("arrow_right")
    assert ctl.cursor_x == 6  # the end stays
    key("arrow_left")
    assert ctl.cursor_x == 5
    key("home")
    assert ctl.cursor_x == 0
    key("arrow_left")
    assert ctl.cursor_x == 0
    key("escape")
    assert ctl.cursor_x is None and ctl.tip is None and ctl.drawn.crosshair.get("visible") is False
    key("arrow_left")
    assert ctl.cursor_x == 6  # from nowhere Left goes to the last point


def test_left_and_right_are_physical_in_a_right_to_left_layout(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE, direction="rtl")
    ctl = chart(view)
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    view.window.simulate("key_down", key="arrow_right")
    assert ctl.cursor_x == 1  # right is toward later points, as the axis is drawn
    assert ctl.drawn.crosshair.get("x") > ctl.plan.area.x


def test_losing_the_focus_hides_what_the_keys_showed(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE + "\n    Button { Name: other, Label: Other }")
    ctl = chart(view)
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    assert ctl.cursor_x == 0
    view.node("root.other").focus()
    settle(view, 2)
    assert ctl.cursor_x is None and ctl.tip is None


def test_a_click_or_enter_chooses_the_nearest_point(tmp_path):
    body = "    " + LINE.replace("Name: c", 'Name: c, On_Select: "chose(event.series, event.index)"')
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view)
    plot = view._built.nodes["root.c.plot"]
    x = ctl.plan.x_scale.to_pixel(4)
    view.window.simulate("click", node=plot, x=x, y=ctl.plan.y_scale.to_pixel(80) + 2)  # nearest the CPU point
    view.window.simulate("click", node=plot, x=x, y=ctl.plan.y_scale.to_pixel(40) + 2)  # nearest the Mem point
    assert vm.picked == [(0, 4), (1, 4)]
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    view.window.simulate("key_down", key="enter")
    settle(view, 2)
    assert vm.picked[2:] == [(0, 0)]


def test_the_chart_is_an_image_named_by_its_label_or_by_its_data(tmp_path):
    body = "    " + LINE.replace("Name: c", "Name: c, Unit: percent") + '\n    LineChart { Name: d, Series: <| series |>, Label: Server load, Description: Last hour, Legend: none, Style { Width: 100, Height: 80 } }' \
           '\n    LineChart { Name: e, Series: <| series |>, Label: Named, Legend: none, Style { Width: 100, Height: 80 } }'
    app, view, vm = opened(tmp_path, body)
    node = view._built.nodes["root.c"]
    assert node.get("role") == "img" and node.get("focusable") is True
    assert node.get("label") == "Line chart, 2 series. CPU rises from 12 to 61 percent. CPU: lowest 12, highest 80. Mem rises from 20 to 50 percent."
    assert not node.get("description")
    assert (view._built.nodes["root.d"].get("label"), view._built.nodes["root.d"].get("description")) == ("Server load", "Last hour")
    assert view._built.nodes["root.e"].get("description").startswith("Line chart, 2 series.")  # a Label names it; the data are its description


def test_the_name_and_the_announcement_are_in_the_app_language(tmp_path):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {
        "Line chart": "Liniendiagramm", "Sparkline": "Sparkline-Diagramm",
        "{kind}, {n} series.\0{kind}, {n} series.": "{kind}, {n} Datenreihe.\0{kind}, {n} Datenreihen.",
        "{name} rises from {first} to {last}.": "{name} steigt von {first} auf {last}.",
        "{name}: {value} at {x}": "{name}: {value} um {x}",
        "{name}: {value}": "{name} = {value}",
    })
    options = {"domain": "tess_ui", "locale_dir": tmp_path / "locale", "locale": "en"}
    body = "    " + LINE.replace("Series: <| series |>", "Series: <| [{'name': 'CPU', 'values': [12, 80]}] |>").replace("Name: c", "Name: c, X_Labels: <| labels |>")
    app, view, vm = opened(tmp_path, body, **options)
    node = view._built.nodes["root.c"]
    assert node.get("label") == "Line chart, 1 series. CPU rises from 12 to 80."
    app.set_locale("de")
    settle(view, 2)
    assert node.get("label") == "Liniendiagramm, 1 Datenreihe. CPU steigt von 12 auf 80."
    view.node("root.c").focus()
    view.window.simulate("key_down", key="home")
    settle(view, 2)
    assert view.node("root.c.status").get("label") == "CPU: 12 um 00:00" and chart(view).tip_texts == ["00:00", "CPU = 12"]


def test_a_sparkline_has_no_axes_and_a_dot_on_the_last_value(tmp_path):
    body = "    Sparkline { Name: s, Values: <| values |>, Label: Rate, Area: true }"
    app, view, vm = opened(tmp_path, body)
    ctl = chart(view, "root.s")
    plan = ctl.plan
    assert (plan.width, plan.height) == (120.0, 32.0)
    assert ctl.drawn.grid is None and ctl.drawn.axes is None and ctl.drawn.x_labels == [] and ctl.drawn.crosshair is None
    last = plan.last_point()
    assert last == (plan.area.right, plan.y_scale.to_pixel(7))
    dot = ctl.drawn.dot
    radius = tokens.density_token("default", "spark_dot")
    assert (dot.get("x") + radius, dot.get("y") + radius) == pytest.approx(last)
    assert tuple(dot.get("fill")) == tuple((view._scheme or tokens.BASELINE)["primary"])
    assert len(ctl.drawn.areas) == 1 and ctl.drawn.areas[0].get("data").count("Z") == 2  # a gap splits the area as it splits the line
    node = view._built.nodes["root.s"]
    assert node.get("role") == "img" and node.get("label") == "Rate" and "Rate rises from 3 to 7" in node.get("description")
    vm.values.set([1, 2, 3])
    settle(view, 2)
    assert ctl.plan.last_point()[1] == ctl.plan.y_scale.to_pixel(3)


def test_a_sparkline_without_a_label_is_named_by_its_data_and_takes_its_range_from_least_and_most(tmp_path):
    app, view, vm = opened(tmp_path, "    Sparkline { Name: s, Values: <| values |>, Least: 0, Most: 20, Color: error }")
    ctl = chart(view, "root.s")
    assert view._built.nodes["root.s"].get("label").startswith("Sparkline, 1 series. Values rises from 3 to 7.")
    assert (ctl.plan.y_scale.domain_lo, ctl.plan.y_scale.domain_hi) == (0, 20)
    assert tuple(ctl.drawn.lines[0].get("stroke_color")) == tuple((view._scheme or tokens.BASELINE)["error"])


def test_the_lines_draw_themselves_in_once_and_not_under_reduced_motion(tmp_path):
    app, view, vm = opened(tmp_path / "a", "    " + LINE, reduced_motion=False)
    ctl = chart(view)
    assert ctl.animated
    app2, view2, vm2 = opened(tmp_path / "b", "    " + LINE, reduced_motion=False)
    view2.window.advance(0)
    # a fresh chart starts at nothing drawn and ends at all of it
    ctl2 = chart(view2)
    settle(view2, 20)
    assert all(n.get("trim_end") == 1.0 for n in ctl2.drawn.lines)
    app3, view3, vm3 = opened(tmp_path / "c", "    " + LINE, reduced_motion=True)
    ctl3 = chart(view3)
    assert all(n.get("trim_end") == 1.0 for n in ctl3.drawn.lines)
    assert all(n.get("opacity") == 1.0 for n in ctl3.drawn.areas)


def test_the_draw_in_runs_on_the_first_show_only(tmp_path, monkeypatch):
    started = []
    original = chart_controls._Chart._start_draw_in

    def spy(self, p):
        before = self.animated
        original(self, p)
        started.append((before, [n.get("trim_end") for n in self.drawn.lines]))
    monkeypatch.setattr(chart_controls._Chart, "_start_draw_in", spy)
    app, view, vm = opened(tmp_path, "    " + LINE, reduced_motion=False)
    assert started[0][0] is False and started[0][1] == [0.0, 0.0]  # the first draw starts from nothing
    settle(view, 10)
    vm.series.set([{"name": "CPU", "values": [1, 2, 3]}])
    settle(view, 2)
    assert started[-1][0] is True and started[-1][1] == [1.0]  # new data is drawn as it is
    assert [n.get("trim_end") for n in chart(view).drawn.lines] == [1.0]


def test_animate_false_draws_at_once(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE.replace("Name: c", "Name: c, Animate: false"), reduced_motion=False)
    assert all(n.get("trim_end") == 1.0 for n in chart(view).drawn.lines)


def test_a_new_theme_draws_the_chart_in_its_colors(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE, dark=False)
    ctl = chart(view)
    light = [tuple(n.get("stroke_color")) for n in ctl.drawn.lines]
    app.set_dark(True)
    settle(view, 2)
    dark = [tuple(n.get("stroke_color")) for n in ctl.drawn.lines]
    assert dark == charts.palette(view._scheme, 2) and dark != light
    assert tuple(ctl.drawn.axes.get("stroke_color")) == tuple(view._scheme["outline"])


def test_a_dense_app_draws_thinner_lines(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE, density="dense")
    ctl = chart(view)
    assert ctl.drawn.lines[0].get("stroke_width") == 1.5 and ctl.plan.area.y < 12.0
    assert ctl.drawn.y_labels[0].get("font_size") == 11.0


def test_closing_the_view_takes_the_tooltip_down(tmp_path):
    app, view, vm = opened(tmp_path, "    " + LINE)
    ctl = chart(view)
    view.window.simulate("pointer_move", x=ctl.plan.x_scale.to_pixel(1), y=50)
    assert ctl.tip is not None
    view.close()
    assert ctl.tip is None


def test_a_bad_series_is_an_error_in_the_view(tmp_path):
    with pytest.raises(Exception, match="Series"):
        opened(tmp_path, "    LineChart { Name: c, Series: <| [{'name': 'a'}] |> }")
