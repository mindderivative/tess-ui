"""The fast paths of the chart data (`read_series`, `charts.describe`, the plan of a long series) give what the point-by-point reading gives: the same lines, gaps and errors, whatever the values are."""

import math
import random

import pytest

from tess_ui import chart_controls, charts
from tess_ui.chart_controls import Axis, metrics_for, plan_chart, read_series

NAN, INF = float("nan"), float("inf")


class Float(float):
    """A subclass of `float` (what numpy's float64 is): not a plain float, so it takes the slow way."""


def reference(values):
    """What each value reads as, one at a time (`_number_of`): a float, `None` for a gap, or the error."""
    out = []
    for k, v in enumerate(values):
        out.append(chart_controls._number_of(v, f"Series[0] value {k}"))
    return out


def read_values(values):
    (line,), _ = read_series([{"name": "a", "values": values}])
    return line.ys


CASES = {
    "floats": [1.5, 2.5, -3.0, 4.0],
    "whole numbers": [1, 2, 3, 4],
    "mixed": [1, 2.5, 3, 4.5],
    "gaps": [1.0, None, 3.0, None, None, 6.0],
    "nan and inf": [1.0, NAN, 3.0, INF, -INF, 6.0],
    "all gaps": [None, None, NAN],
    "huge sum": [1e308, 1e308, 1e308],
    "empty": [],
    "one": [7],
    "subclass": [1.0, Float(2.0), 3.0],
    "subclass nan": [1.0, Float("nan"), 3.0],
}


@pytest.mark.parametrize("name", CASES)
def test_the_fast_read_equals_the_one_at_a_time_read(name):
    values = CASES[name]
    got, want = read_values(values), reference(values)
    assert repr(got) == repr(want)


@pytest.mark.parametrize("values, text", [([1.0, True, 3.0], "True"), ([1.0, "x"], "'x'"), ([1.0, [2]], "[2]"), ([None, 1.0, False], "False")])
def test_a_value_that_is_no_number_still_names_itself(values, text):
    with pytest.raises(ValueError, match=r"Series\[0\] value \d is a number or None, not " + __import__("re").escape(text)):
        read_series([{"name": "a", "values": values}])


def test_lines_with_and_without_gaps_have_the_same_points_either_way():
    random.seed(7)
    for n in (0, 1, 2, 9, 200):
        for gap_rate in (0.0, 0.3):
            values = [None if random.random() < gap_rate else random.uniform(-9, 9) for _ in range(n)]
            xs = sorted(random.uniform(0, 50) for _ in range(n))
            (line,), _ = read_series([{"name": "a", "values": values, "x": xs}])
            have = [(x, y, i) for i, (x, y) in enumerate(zip(xs, values)) if y is not None]
            assert line.xs == xs and line.ys == values
            assert (line.vx, line.vy, line.vi) == ([h[0] for h in have], [h[1] for h in have], [h[2] for h in have])


def test_the_lines_do_not_share_the_callers_lists():
    values, xs = [1.0, 2.0, 3.0], [0.0, 1.0, 2.0]
    (line,), _ = read_series([{"name": "a", "values": values, "x": xs}])
    for mine in (line.xs, line.ys, line.vx, line.vy, line.vi):
        mine.append(99)
    assert values == [1.0, 2.0, 3.0] and xs == [0.0, 1.0, 2.0]
    assert line.vx is not line.xs and line.vy is not line.ys


def test_a_long_series_without_gaps_is_drawn_as_the_series_with_its_gap_runs_is():
    random.seed(3)
    values = [math.sin(i / 20) * 50 + random.random() for i in range(6000)]
    lines, kind = read_series([{"name": "a", "values": values}])
    metrics, measure = metrics_for("default"), lambda text: (7.0 * len(text), 12.0)
    plan = plan_chart(lines, Axis(kind), 400, 240, metrics, measure)
    (trace,) = plan.traces
    # the same plan as one made through `gap_runs` of the whole series: one run, decimated to the pixel width
    columns = max(1, min(int(plan.area.w), (2000 - 2) // 2))
    (run_x, run_y), = charts.gap_runs(lines[0].xs, lines[0].ys)
    run_x, run_y = charts.decimate(run_x, run_y, columns)
    want = charts.ChartGeometry.line_points(run_y, (plan.x_scale, plan.y_scale), xs=run_x)
    assert trace.points == want and 0 < len(trace.points) <= 2 * columns + 2


def test_a_gap_still_breaks_the_drawn_line_and_an_empty_series_draws_nothing():
    lines, kind = read_series([{"name": "a", "values": [1.0, 2.0, None, 4.0, 5.0]}, {"name": "b", "values": []}])
    plan = plan_chart(lines, Axis(kind), 400, 240, metrics_for("default"), lambda text: (7.0 * len(text), 12.0))
    assert [p is None for p in plan.traces[0].points] == [False, False, True, False, False] and plan.traces[1].points == []


@pytest.mark.parametrize("name", CASES)
def test_describe_reads_the_same_values_the_slow_way_does(name):
    values = CASES[name]
    slow = [float(v) for v in values if not charts._is_gap(v) and math.isfinite(v)]
    assert charts._finite_numbers(values) == slow
    text = charts.describe("line", [{"name": "a", "values": values}], "u")
    assert text.startswith("Line chart, 1 series.")
    if not slow:
        assert text.endswith("a has no data.")
