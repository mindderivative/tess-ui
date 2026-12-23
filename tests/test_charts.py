"""The charts core (`tess_ui.charts`): ticks, scales, geometry, decimation, descriptions and the palette. Pure Python, no window."""

import math
import random

import pytest

from tess_ui import Theme, i18n, tokens
from tess_ui.charts import (
    ChartGeometry, PlotArea, Scale, decimate, describe, format_tick, gap_runs, nice_ticks, palette, series_style, time_ticks,
)
from tess_ui.i18n_tools import write_mo
from tests._contrast import ratio
from tests.helpers import timed_against_workload

NAN = float("nan")


# -- ticks ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("lo, hi, ticks, step", [
    (0, 100, [0, 20, 40, 60, 80, 100], 20),
    (0, 1, [0, 0.2, 0.4, 0.6, 0.8, 1], 0.2),
    (-5, 5, [-5, 0, 5], 5),
    (3.2, 3.9, [3.2, 3.4, 3.6, 3.8, 4.0], 0.2),
    (1e-9, 1e-8, [0, 2e-9, 4e-9, 6e-9, 8e-9, 1e-8], 2e-9),
    (1e12, 5e12, [1e12, 2e12, 3e12, 4e12, 5e12], 1e12),
    (7, 7, [6, 6.5, 7, 7.5, 8], 0.5),
    (0, 0, [-1, -0.5, 0, 0.5, 1], 0.5),
    (10, 0, [0, 2, 4, 6, 8, 10], 2),
    (-7.3, -2.1, [-8, -6, -4, -2], 2),
    (0.1, 0.3, [0.1, 0.15, 0.2, 0.25, 0.3], 0.05),
])
def test_ticks_are_one_two_five_steps_around_the_range(lo, hi, ticks, step):
    values, nice_lo, nice_hi, got = nice_ticks(lo, hi)
    assert values == ticks and got == step
    assert nice_lo == values[0] <= min(lo, hi) and nice_hi == values[-1] >= max(lo, hi)


def test_tick_values_are_exact_decimals_not_float_sums():
    values = nice_ticks(0, 0.3, target=4)[0]
    assert values == [0.0, 0.1, 0.2, 0.3]
    assert all(repr(v) == str(float(repr(v))) for v in values)
    assert 0.1 + 0.2 not in values


@pytest.mark.parametrize("bad", [NAN, math.inf, -math.inf, None, "3"])
def test_ticks_reject_bounds_that_are_not_finite_numbers(bad):
    with pytest.raises(ValueError):
        nice_ticks(0, bad)
    with pytest.raises(ValueError):
        nice_ticks(bad, 1)


def test_ticks_cover_the_whole_float_range_and_reject_a_tiny_target():
    values = nice_ticks(-1e308, 1e308)[0]
    assert values[0] <= -1e308 and values[-1] >= 1e308
    with pytest.raises(ValueError):
        nice_ticks(0, 1, target=1)


def test_tick_labels_use_the_decimals_of_the_step():
    assert [format_tick(v, 0.2) for v in (0, 0.2, 1)] == ["0.0", "0.2", "1.0"]
    assert [format_tick(v, 20) for v in (0, 40, 1200)] == ["0", "40", "1,200"]
    assert format_tick(2e-9, 2e-9) == "0.000000002"
    assert format_tick(-0.0001, 1) == "0"
    assert format_tick(2.5, 0.5) == "2.5"


def test_time_ticks_pick_days_weeks_months_and_years():
    assert time_ticks("2026-01-01", "2026-01-03") == [(20454, "2026-01-01"), (20455, "2026-01-02"), (20456, "2026-01-03")]
    weeks = time_ticks("2026-01-01", "2026-01-31")
    assert [label for _, label in weeks] == ["2026-01-05", "2026-01-12", "2026-01-19", "2026-01-26"]  # Mondays
    assert [label for _, label in time_ticks("2026-01-01", "2026-12-31")] == ["2026-01", "2026-04", "2026-07", "2026-10"]
    assert [label for _, label in time_ticks("2020-01-01", "2026-12-31")] == ["2020", "2022", "2024", "2026"]
    assert time_ticks(0, 2) == [(0, "1970-01-01"), (1, "1970-01-02"), (2, "1970-01-03")]
    assert time_ticks("2026-01-03", "2026-01-01") == time_ticks("2026-01-01", "2026-01-03")


def test_time_ticks_reject_bad_dates():
    with pytest.raises(ValueError):
        time_ticks("2026-13-01", "2026-12-31")
    with pytest.raises(ValueError):
        time_ticks(0, NAN)


# -- scales --------------------------------------------------------------------------------------------------------------------


def test_a_scale_maps_both_ways_and_inverts_for_y():
    x = Scale(0, 100, 10, 210)
    y = Scale(0, 100, 10, 210, inverted=True)
    assert (x.to_pixel(50), y.to_pixel(50), y.to_pixel(100), y.to_pixel(0)) == (110, 110, 10, 210)
    for v in (-20, 0, 33.3, 100, 250):
        assert x.from_pixel(x.to_pixel(v)) == pytest.approx(v)
        assert y.from_pixel(y.to_pixel(v)) == pytest.approx(v)
    assert x.to_pixel(500, clip=True) == 210 and y.to_pixel(-5, clip=True) == 210
    assert Scale(5, 5, 0, 10).to_pixel(5) == 5


def test_the_plot_area_is_the_box_inside_the_padding():
    area = PlotArea.of(400, 200, (40, 8, 8, 24))
    assert (area.x, area.y, area.w, area.h, area.right, area.bottom) == (40, 8, 352, 168, 392, 176)
    assert PlotArea.of(10, 10, 20) == PlotArea(20, 20, 0, 0)
    sx, sy = area.scales((0, 10), (0, 50))
    assert (sx.to_pixel(0), sx.to_pixel(10), sy.to_pixel(0), sy.to_pixel(50)) == (40, 392, 176, 8)


# -- geometry ------------------------------------------------------------------------------------------------------------------


@pytest.fixture
def scales():
    return PlotArea.of(100, 50, (10, 5, 10, 5)).scales((0, 4), (0, 10))


def test_line_points_and_path_data_for_known_input(scales):
    points = ChartGeometry.line_points([0, 5, 10, 2, 2], scales)
    assert points == [(10, 45), (30, 25), (50, 5), (70, 37), (90, 37)]
    assert ChartGeometry.line_path_data(points) == "M10 45L30 25L50 5L70 37L90 37"
    assert ChartGeometry.area_path_data(points, 45) == "M10 45L10 45L30 25L50 5L70 37L90 37L90 45Z"


def test_line_points_are_clipped_to_the_plot(scales):
    points = ChartGeometry.line_points([-50, 100, 5], scales, xs=[0, 2, 9])
    assert points == [(10, 45), (50, 5)]  # x 9 is outside the domain: left out; y is clamped
    assert ChartGeometry.line_points([1, 2], scales, xs=[0, 1])[0] == (10, 41)
    with pytest.raises(ValueError):
        ChartGeometry.line_points([1, 2], scales, xs=[0])


def test_gaps_break_the_line_and_split_the_area(scales):
    points = ChartGeometry.line_points([0, 5, None, 10, 2], scales)
    assert points == [(10, 45), (30, 25), None, (70, 5), (90, 37)]
    assert ChartGeometry.line_path_data(points) == "M10 45L30 25M70 5L90 37"
    assert ChartGeometry.area_path_data(points, 45) == "M10 45L10 45L30 25L30 45ZM70 45L70 5L90 37L90 45Z"
    lone = ChartGeometry.line_points([0, NAN, 5, None, 2], scales)
    assert lone == [(10, 45), None, (50, 25), None, (90, 37)]
    assert ChartGeometry.line_path_data(lone) == "M10 45M50 25M90 37"


def test_empty_and_single_point_series(scales):
    assert ChartGeometry.line_points([], scales) == []
    assert ChartGeometry.line_path_data([]) == "" and ChartGeometry.area_path_data([None], 45) == ""
    assert ChartGeometry.line_path_data([(10, 20)]) == "M10 20"
    assert ChartGeometry.line_path_data([None, (10, 20), None]) == "M10 20"
    assert ChartGeometry.area_path_data([(10, 20)], 45) == "M10 45L10 20L10 45Z"


def test_smooth_lines_do_not_overshoot_the_data():
    points = [(0, 40), (10, 10), (20, 10), (30, 40)]
    path = ChartGeometry.line_path_data(points, smooth=True)
    assert path.startswith("M0 40C") and path.count("C") == 3
    ys = [float(v) for c in path.split("C")[1:] for v in c.split()[1::2]]
    assert min(ys) >= 10 and max(ys) <= 40
    assert ChartGeometry.line_path_data(points[:2], smooth=True) == "M0 40L10 10"


def test_grouped_and_stacked_bars(scales):
    grouped = ChartGeometry.bar_rects([[1, 2], [3, -1]], ["a", "b"], scales)
    assert [(b.series, b.category, b.x, b.y, b.w, b.h, b.value) for b in grouped] == [
        (0, 0, 14, 41, 16, 4, 1), (1, 0, 30, 33, 16, 12, 3), (0, 1, 54, 37, 16, 8, 2), (1, 1, 70, 45, 16, 0, -1)]
    stacked = ChartGeometry.bar_rects([[1, 2], [3, 1]], ["a", "b"], scales, "stacked", gap=0)
    assert [(b.x, b.y, b.w, b.h) for b in stacked] == [(10, 41, 40, 4), (10, 29, 40, 12), (50, 37, 40, 8), (50, 33, 40, 4)]


def test_negative_bars_hang_from_zero_and_gaps_have_no_bar():
    area = PlotArea.of(100, 100)
    sx, sy = area.scales((0, 2), (-10, 10))
    bars = ChartGeometry.bar_rects([[-5, None], [5, 20]], ["a", "b"], (sx, sy), gap=0)
    assert [(b.series, b.category, b.y, b.h) for b in bars] == [(0, 0, 50, 25), (1, 0, 25, 25), (1, 1, 0, 50)]  # 20 clipped to the top
    stacked = ChartGeometry.bar_rects([[-5], [5], [-5]], ["a"], (Scale(0, 1, 0, 100), sy), "stacked", gap=0)
    assert [(b.y, b.h) for b in stacked] == [(50, 25), (25, 25), (75, 25)]
    assert ChartGeometry.bar_rects([], [], (sx, sy)) == []
    with pytest.raises(ValueError):
        ChartGeometry.bar_rects([[1]], ["a", "b"], (sx, sy))
    with pytest.raises(ValueError):
        ChartGeometry.bar_rects([[1]], ["a"], (sx, sy), mode="side")


def test_gauge_angles_and_arcs():
    g = ChartGeometry.gauge_arc(75, 0, 100, -135, 135, 50, 10)
    assert g.fraction == 0.75 and g.angle == pytest.approx(67.5)
    assert g.needle[:2] == (0, 0) and g.needle[2] == pytest.approx(45 * math.sin(math.radians(67.5)))
    assert g.track == "M-35.36 35.36A50 50 0 1 1 35.36 35.36L28.28 28.28A40 40 0 1 0 -28.28 28.28Z"
    assert g.fill.startswith("M-35.36 35.36A50 50 0 1 1 ")
    assert g.arc == "M-31.82 31.82A45 45 0 1 1 31.82 31.82"  # the open arc along the middle of the thickness, over the whole sweep
    low = ChartGeometry.gauge_arc(-5, 0, 100, -135, 135, 50, 10)
    assert (low.fraction, low.angle, low.fill) == (0, -135, "")
    assert ChartGeometry.gauge_arc(500, 0, 100, -135, 135, 50, 10).angle == 135
    assert ChartGeometry.gauge_arc(NAN, 0, 100, -135, 135, 50, 10).fraction == 0
    half = ChartGeometry.gauge_arc(50, 0, 100, -90, 90, 20, 20, cx=100, cy=100)
    assert half.angle == 0 and half.needle == (100, 100, 100, 90) and "L100 100Z" in half.track
    with pytest.raises(ValueError):
        ChartGeometry.gauge_arc(1, 5, 5, 0, 90, 10, 2)


def test_nearest_point_by_binary_search():
    pts = [(0, 1), (10, 1), None, (20, 1), (30, 1), None, None]
    nearest = ChartGeometry.nearest_point
    assert [nearest(pts, x) for x in (-5, 0, 4, 5, 6, 14, 16, 29, 100)] == [0, 0, 0, 0, 1, 1, 3, 4, 4]
    assert nearest([], 3) is None and nearest([None, None], 3) is None
    assert nearest([(5, 1)], 100) == 0
    big = [(i * 2.0, 0) for i in range(100_000)]
    assert nearest(big, 99_999.4) == 50_000 and nearest(big, 1.0) == 0


# -- decimation ----------------------------------------------------------------------------------------------------------------


def test_decimation_keeps_extrema_ends_and_order_of_a_noisy_series():
    rng = random.Random(7)
    n = 100_000
    xs = list(range(n))
    ys = [math.sin(i / 3000) * 50 + rng.uniform(-5, 5) for i in range(n)]
    ys[12_345], ys[77_777] = 500.0, -500.0
    (dx, dy), units = timed_against_workload(lambda: decimate(xs, ys, 400))
    assert units < 3, units  # one pass is about 0.1; rescanning the earlier points at every 100th one is about 10
    assert len(dx) <= 2 * 400 + 2
    assert dx[0] == 0 and dx[-1] == n - 1 and dy[0] == ys[0] and dy[-1] == ys[-1]
    assert dx == sorted(dx) and len(set(dx)) == len(dx)
    assert all(ys[x] == y for x, y in zip(dx, dy))
    assert max(dy) == 500.0 and min(dy) == -500.0
    # every slice of the x range keeps its own lowest and highest point
    for c in range(0, 400, 37):
        lo, hi = int(c * n / 400), int((c + 1) * n / 400)
        part = ys[lo:hi]
        kept = [y for x, y in zip(dx, dy) if lo <= x < hi]
        assert min(kept) == min(part) and max(kept) == max(part)


def test_decimation_edge_cases():
    assert decimate([1, 2], [3, 4], 5) == ([1, 2], [3, 4])
    xs = list(range(50))
    ys = [i % 7 for i in xs]
    dx, dy = decimate(xs, ys, 3)
    assert len(dx) <= 8 and dx[0] == 0 and dx[-1] == 49
    assert decimate([5.0] * 20, list(range(20)), 2) == ([5.0, 5.0], [0, 19])
    with pytest.raises(ValueError):
        decimate(xs, ys[:-1], 3)
    with pytest.raises(ValueError):
        decimate(xs, [NAN] * 50, 3)
    with pytest.raises(ValueError):
        decimate(xs, ys, 0)
    assert gap_runs([0, 1, 2, 3, 4], [1, None, 3, NAN, 5]) == [([0], [1]), ([2], [3]), ([4], [5])]


# -- description ---------------------------------------------------------------------------------------------------------------


def test_describe_in_english():
    cpu = {"name": "CPU", "values": [12, 40, 30, 80]}
    assert describe("line", [cpu], "percent") == "Line chart, 1 series. CPU rises from 12 to 80 percent."
    assert describe("line", [{"name": "Disk", "values": [5, 9, 3, 1]}]) == "Line chart, 1 series. Disk falls from 5 to 1. Disk: lowest 1, highest 9."
    assert describe("area", [{"name": "A", "values": [3, None, 3]}]) == "Area chart, 1 series. A stays at 3."
    text = describe("sparkline", [cpu, {"name": "Mem", "values": []}, {"name": "x", "values": [1.25]}, {"name": "y", "values": [2]}])
    assert text == "Sparkline, 4 series. CPU rises from 12 to 80. Mem has no data. x: lowest 1.25, highest 1.25. 1 more series not described."
    assert describe("gauge", [{"name": "Speed", "values": [42]}], "km/h") == "Gauge, 1 series. Speed is at 42 km/h."
    assert describe("bar", [{"name": "Sales", "values": [1000, 2500]}]) == "Bar chart, 1 series. Sales: lowest 1,000, highest 2,500."
    with pytest.raises(ValueError):
        describe("pie", [])


def test_describe_goes_through_the_catalog(tmp_path):
    folder = tmp_path / "locale"
    write_mo(folder / "de" / "LC_MESSAGES" / "t.mo", {
        "Line chart": "Liniendiagramm",
        "{kind}, {n} series.\0{kind}, {n} series.": "{kind}, {n} Datenreihe.\0{kind}, {n} Datenreihen.",
        "{name} rises from {first} to {last} {unit}.": "{name} steigt von {first} auf {last} {unit}.",
        "{name} has no data.": "{name} hat keine Daten.",
    })
    translator = i18n.Translator("de")
    translator.add_catalog_dir("t", folder)
    original = i18n.translator
    i18n.translator = translator
    try:
        two = describe("line", [{"name": "CPU", "values": [12, 80]}, {"name": "RAM", "values": []}], "Prozent")
    finally:
        i18n.translator = original
    assert two == "Liniendiagramm, 2 Datenreihen. CPU steigt von 12 auf 80 Prozent. RAM hat keine Daten."


# -- palette -------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [(103, 80, 164, 255), (0, 105, 92, 255), (186, 26, 26, 255), (255, 214, 0, 255), (0, 90, 255, 255)])
@pytest.mark.parametrize("dark", [False, True])
def test_every_palette_color_has_3_to_1_against_the_surface(seed, dark):
    scheme = Theme.resolve(seed, dark).roles
    colors = palette(scheme, 12)
    assert len(colors) == 12 and len(set(colors)) == 12
    for c in colors:
        assert c[3] == 255 and ratio(c, scheme["surface"]) >= 3.0, c


def test_the_palette_is_deterministic_and_leaves_the_role_table_alone():
    before = list(tokens.ROLES)
    scheme = tokens.color_scheme((103, 80, 164, 255))
    assert palette(scheme) == palette(scheme) and len(palette(scheme)) == 8 and palette(scheme, 3) == palette(scheme)[:3]
    assert list(tokens.ROLES) == before and not any(r.startswith("chart") for r in tokens.ROLES)
    with pytest.raises(ValueError):
        palette(scheme, 0)


def test_series_styles_differ_so_color_is_not_the_only_cue():
    styles = [series_style(i) for i in range(20)]
    assert len({(s["dash"], s["marker"]) for s in styles}) == 20
    assert series_style(0) == {"dash": (), "marker": "circle"} and series_style(20) == series_style(0)
    with pytest.raises(ValueError):
        series_style(-1)
