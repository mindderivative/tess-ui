"""The charts (`views/LineChart_View.tdl`, `Sparkline_View.tdl`, `BarChart_View.tdl`, `Gauge_View.tdl`): the data read into series, the plan of what to draw, and the nodes drawn from it.

The three layers are kept apart so each can be checked alone:

* `read_series` and `read_bars` turn the caller's `Series` (`{name, values, x?, color?}`) into `Line`s (a bar chart ignores `x`: a value belongs to the category at its place); `read_series` also says whether the
  x axis is the index, numbers or dates. Nothing here needs a window.
* `plan_chart`, `plan_bars` and `plan_gauge` are functions of the data, the box and the density `Metrics`: the plot area, the scales, the ticks, and for each line the pixel points and the path data of the line, the
  area under it and its markers, for each bar its rectangle and value label, for a gauge its arc and zones. The text a tick needs measured is measured by a function the caller gives, so a test passes a fixed one. They are
  built on `tess_ui.charts` (`nice_ticks`, `time_ticks`, `PlotArea`, `ChartGeometry`, `decimate`).
* `wire(view)`, which `ComposedView._sync` calls after each build, draws the plan as `path`, `box` and `text` nodes in the box of the view's `plot` node (and the legend into its `legend` node), and listens for the pointer
  and the keys of a line chart and a bar chart. A change of the data, the options or the size draws again in one frame (a timer of 0 ms, so a burst of changes is one redraw); the size is read first and the nodes are
  written after.

Hover and keys: the pointer over the plot, or Left and Right while a line chart has the focus, put a crosshair at the nearest point and open a tooltip layer (the toolkit's own, `Window.show_layer`) listing the nearest
point of each series; Home and End go to the first and last point, Escape hides it. The keys are physical: the x axis is not mirrored in a right-to-left layout, so Left is always toward the start of the axis. The focused
point is announced politely (`CPU: 42 at 12:00`), and a click, or Enter on the focused chart, calls `On_Select` with `event.series`, `event.index`, `event.name`, `event.value` and `event.x`.

In a bar chart the pointer over a category's band puts a ring round the bar nearest it and a tooltip (the category and the bar's value); the arrows walk the bars (`bar_walk`: along the category axis, then between the
series of a category), Home and End go to the first and last category, and `On_Select` gets `event.series`, `event.index` (the category's place), `event.name`, `event.value` and `event.category`. A bar grows from the
baseline the first time the chart is shown, and a gauge's arc moves to each new value, unless motion is reduced.

`table_columns` and `table_rows` give a chart's data as the columns and rows of a `DataTable`: the accessible alternative to the picture (`Show_Table`).
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable, Optional

from tess_ui import charts, motion, tokens
from tess_ui.charts import ChartGeometry, PlotArea, Scale
from tess_ui.i18n import T
from tess_ui.reactive import Computed, Effect, Signal
from tess_ui.theme import Theme

__all__ = ["Axis", "BarPlan", "ChartPlan", "GaugePlan", "Hit", "Line", "Metrics", "REACH", "Trace", "bar_at", "bar_categories", "bar_walk", "close", "controller", "description_of", "gauge_text", "hits_at",
           "label_of", "marker_path", "metrics_for", "nearest_x", "plan_bars", "plan_chart", "plan_gauge", "read_bars", "read_series", "read_zones", "retheme", "table_columns", "table_height", "table_rows",
           "wire", "zone_color"]

WIDGETS = {"LineChart": "line", "Sparkline": "sparkline", "BarChart": "bar", "Gauge": "gauge"}
#: How long the line takes to draw in the first time the chart is shown (ms); under reduced motion it is drawn at once.
DRAW_IN_MS = 700
#: The tooltip's distance above the point (dp), and the radius (dp) of the dot that marks a point under the crosshair.
TIP_OFFSET = 8.0
#: How far (dp) from the cursor a series' point may be and still be shown for it: a series with a gap at the cursor has no value there.
REACH = 16.0
HOVER_DOT = 4.5
_CLEAR = (0, 0, 0, 0)


# -- the data ---------------------------------------------------------------------------------------------------------------------


@dataclass
class Line:
    """One series as read: `xs` and `ys` in x order (a gap is `None` in `ys`), and the points that have a value as `vx`, `vy` and `vi` (their place in the caller's `values`)."""

    index: int
    name: str
    color: Optional[str]
    xs: list[float]
    ys: list[Optional[float]]
    vx: list[float] = field(default_factory=list)
    vy: list[float] = field(default_factory=list)
    vi: list[int] = field(default_factory=list)


@dataclass
class Axis:
    """What the x axis counts: `index` (the place of a value; `labels` name the places), `number` or `time` (days since 1970-01-01, written as dates)."""

    kind: str = "index"
    labels: Optional[list[str]] = None

    def format(self, x: float) -> str:
        """The text of the x position `x`: a date, a label, or a number."""
        if self.kind == "time":
            return charts._date_of(int(round(x))).isoformat()
        if self.labels is not None and abs(x - round(x)) < 1e-9 and 0 <= round(x) < len(self.labels):
            return self.labels[int(round(x))]
        return charts._number(x)


def _number_of(value: Any, where: str) -> Optional[float]:
    """`value` as a float, or `None` for a gap (`None`, NaN, infinity); a `ValueError` for anything that is no number."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{where} is a number or None, not {value!r}")
    return float(value) if math.isfinite(value) else None


def _numbers_of(raw: Any, where: str) -> list[Optional[float]]:
    """`_number_of` for each of `raw`'s values (`where` names the series; the error names the value). A list of plain floats and whole numbers, with or without `None`, is read
    in a few passes in C (`map`, `sum`) instead of one call for each value; a list with anything else in it (a `bool`, a text, a subclass of `float`) takes the slow way, so
    what is accepted, what is a gap and what the error says are the same."""
    kinds = set(map(type, raw))
    if kinds <= _PLAIN_NUMBERS:
        if type(None) in kinds:
            out: list[Optional[float]] = [None if v is None else float(v) for v in raw]
            known = [v for v in out if v is not None]
        else:
            out = known = list(map(float, raw))  # type: ignore[assignment]
        if math.isfinite(sum(known)):  # a NaN, an infinity, or a sum too large to add
            return out
        return [v if v is not None and math.isfinite(v) else None for v in out]
    return [_number_of(v, f"{where} value {k}") for k, v in enumerate(raw)]


_PLAIN_NUMBERS = {float, int, type(None)}


def _line_of(index: int, name: str, color: Optional[str], xs: list[float], values: list[Optional[float]]) -> Line:
    if xs != sorted(xs):  # not in x order (a NaN cannot be here: `read_series` takes none)
        order = sorted(range(len(xs)), key=xs.__getitem__)
        line = Line(index, name, color, [xs[i] for i in order], [values[i] for i in order])
    else:
        order = None  # already in x order: no reordering to do
        line = Line(index, name, color, list(xs), list(values))
    if None not in values:  # no gaps: every point has a value
        line.vx, line.vy, line.vi = list(line.xs), list(line.ys), list(order if order is not None else range(len(xs)))  # type: ignore[arg-type]
        return line
    for i in order if order is not None else range(len(xs)):
        if values[i] is not None:
            line.vx.append(xs[i])
            line.vy.append(values[i])  # type: ignore[arg-type]
            line.vi.append(i)
    return line


def read_series(raw: Any, what: str = "Series") -> tuple[list[Line], str]:
    """`(lines, axis kind)` for the caller's `Series`: a list of `{name, values}` and optionally `x` (numbers, or ISO dates for a time axis, one per value; the index when left out) and `color` (a theme role or a CSS
    color). The kind is `time` when any `x` is a date, `number` when one is a number, else `index`. A value that is `None`, NaN or infinite is a gap. A `ValueError` names the entry that is wrong."""
    if raw is None:
        raw = []
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{what} is a list of {{name, values}}, not {raw!r}")
    entries: list[tuple[int, str, Optional[str], list[Optional[float]], Optional[list[Any]]]] = []
    for i, entry in enumerate(raw):
        where = f"{what}[{i}]"
        if not isinstance(entry, Mapping) or not isinstance(entry.get("values"), (list, tuple)):
            raise ValueError(f"{where} is {{name, values}} (and optionally x and color), not {entry!r}")
        values = _numbers_of(entry["values"], where)
        xs = entry.get("x")
        if xs is not None:
            if not isinstance(xs, (list, tuple)) or len(xs) != len(values):
                raise ValueError(f"{where}: x has one entry for each of the {len(values)} values, not {xs!r}")
            xs = list(xs)
        color = entry.get("color")
        if color is not None and not isinstance(color, str):
            raise ValueError(f"{where}: color is a theme role or a color as text, not {color!r}")
        name = entry.get("name")
        entries.append((i, str(name) if name not in (None, "") else T("Series {n}", n=i + 1), color, values, xs))
    time = any(isinstance(x, str) for *_, xs in entries if xs is not None for x in xs)
    kind = "time" if time else "number" if any(xs is not None for *_, xs in entries) else "index"
    lines = []
    for i, name, color, values, xs in entries:
        if xs is None:
            if time:
                raise ValueError(f"{what}[{i}]: a time axis needs x on every series")
            numbers = list(map(float, range(len(values))))
        elif time:
            numbers = [float(charts._day_number(x)) for x in xs]
        else:
            numbers = []
            for k, x in enumerate(xs):
                number = _number_of(x, f"{what}[{i}] x {k}")
                if number is None:
                    raise ValueError(f"{what}[{i}] x {k} is a number, not {x!r}")
                numbers.append(number)
        lines.append(_line_of(i, name, color, numbers, values))
    return lines, kind


def label_of(kind: str, series: Any, label: Any, unit: Any) -> str:
    """The accessible name of a chart: its `Label`, else a sentence that says what it shows (`charts.describe`), in the app's language. For a sparkline `series` is the list of numbers."""
    return str(label) if label else _sentence(kind, series, label, unit)


def description_of(kind: str, series: Any, label: Any, description: Any, unit: Any) -> Optional[str]:
    """The accessible description: `Description` when given; else, when a `Label` is the name, the sentence that says what the chart shows; else nothing (the name is that sentence)."""
    if description:
        return str(description)
    return _sentence(kind, series, label, unit) if label else None


def _sentence(kind: str, series: Any, label: Any, unit: Any) -> str:
    if kind == "sparkline":
        lines, _ = read_series([{"name": label or T("Values"), "values": list(series or [])}], "Values")
    elif kind == "gauge":
        lines, _ = read_series([{"name": label or T("Value"), "values": [series]}], "Value")
    else:
        lines, _ = read_series(series)
    return charts.describe(kind, [{"name": line.name, "values": line.ys} for line in lines], str(unit or ""))


# -- the plan ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Metrics:
    """The sizes a chart is drawn at, in dp (density tokens `chart_*` and `spark_*`): the padding round the plot, the tick text size and its gap to the plot, the line and grid widths, a marker's radius, the
    legend swatch and the gap between legend entries."""

    pad: float
    tick: float
    gap: float
    stroke: float
    grid: float
    marker: float
    swatch: float
    legend_gap: float
    dot: float = 0.0


def metrics_for(level: str, sparkline: bool = False) -> Metrics:
    """The `Metrics` at density `level` (`default`, `compact` or `dense`; anything else is `default`). A sparkline has no axes: its padding is its dot and half its line."""
    level = level if level in tokens.DENSITY_LEVELS else "default"

    def token(name: str) -> float:
        return tokens.density_token(level, name)
    if sparkline:
        dot, stroke = token("spark_dot"), token("spark_stroke")
        return Metrics(dot + stroke / 2 + 1, token("chart_tick_size"), 0.0, stroke, 0.0, token("chart_marker"), 0.0, 0.0, dot)
    return Metrics(token("chart_pad"), token("chart_tick_size"), token("chart_tick_gap"), token("chart_stroke"), token("chart_grid_stroke"), token("chart_marker"), token("chart_swatch"),
                   token("chart_legend_gap"), token("chart_marker"))


@dataclass
class Trace:
    """What is drawn for one line: `points` are its pixels (`None` between runs), `line_data`, `area_data` and `marker_data` the paths, and `dash` and `marker` its style."""

    line: Line
    color_index: int
    points: list[Optional[tuple[float, float]]]
    line_data: str
    area_data: str
    marker_data: str
    dash: tuple[float, ...]
    marker: str


@dataclass
class ChartPlan:
    """Everything a chart draws, as numbers and text: the plot `area`, the `x_scale` and `y_scale`, the ticks as `(pixel, text)`, the `baseline` row of an area, one `Trace` per line and the `Axis`."""

    width: float
    height: float
    area: PlotArea
    x_scale: Scale
    y_scale: Scale
    x_ticks: list[tuple[float, str]]
    y_ticks: list[tuple[float, str]]
    baseline: float
    traces: list[Trace]
    axis: Axis
    axes: bool

    def last_point(self, trace: int = 0) -> Optional[tuple[float, float]]:
        """The pixel of the last point with a value of trace `trace`."""
        if trace >= len(self.traces):
            return None
        return next((p for p in reversed(self.traces[trace].points) if p is not None), None)


def marker_path(shape: str, cx: float, cy: float, r: float) -> str:
    """Path data of one marker of radius `r` at `(cx, cy)`: `circle`, `square`, `triangle`, `diamond` or `cross`."""
    n = charts._n
    if shape == "circle":
        return f"M{n(cx - r)} {n(cy)}a{n(r)} {n(r)} 0 1 0 {n(2 * r)} 0a{n(r)} {n(r)} 0 1 0 {n(-2 * r)} 0Z"
    if shape == "square":
        return f"M{n(cx - r)} {n(cy - r)}h{n(2 * r)}v{n(2 * r)}h{n(-2 * r)}Z"
    if shape == "triangle":
        return f"M{n(cx)} {n(cy - r)}L{n(cx + r)} {n(cy + r)}L{n(cx - r)} {n(cy + r)}Z"
    if shape == "diamond":
        return f"M{n(cx)} {n(cy - r)}L{n(cx + r)} {n(cy)}L{n(cx)} {n(cy + r)}L{n(cx - r)} {n(cy)}Z"
    if shape == "cross":
        a = r * 0.35
        corners = [(-a, -r), (a, -r), (a, -a), (r, -a), (r, a), (a, a), (a, r), (-a, r), (-a, a), (-r, a), (-r, -a), (-a, -a)]
        return "M" + "L".join(f"{n(cx + dx)} {n(cy + dy)}" for dx, dy in corners) + "Z"
    raise ValueError(f"unknown marker {shape!r}")


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def plan_chart(lines: Sequence[Line], axis: Axis, width: float, height: float, m: Metrics, measure: Callable[[str], tuple[float, float]], *, y_min: Optional[float] = None,
               y_max: Optional[float] = None, area: bool = False, smooth: bool = False, markers: bool = False, max_points: int = 2000, axes: bool = True) -> ChartPlan:
    """The plan of a chart `width` by `height` dp. `measure(text)` gives the size of a tick's text. With `axes` the plot leaves room for the tick labels and the y domain is rounded out to the ticks (a `y_min` or
    `y_max` (the view's `Least` and `Most`) fixes its side); without them (a sparkline) the plot has `m.pad` on every side and the domain is the data's. At most `max_points` points are drawn for a line (`charts.decimate` keeps the peaks); a gap
    breaks the line."""
    if y_min is not None and y_max is not None and y_min > y_max:
        raise ValueError(f"Least ({y_min}) is above Most ({y_max})")
    values = [v for line in lines for v in line.vy]
    low, high = (min(values), max(values)) if values else (0.0, 1.0)
    if area:
        low, high = min(low, 0.0), max(high, 0.0)
    low, high = (low if y_min is None else y_min), (high if y_max is None else y_max)
    y_ticks_raw: list[float] = []
    step = 1.0
    if axes:
        y_ticks_raw, nice_low, nice_high, step = charts.nice_ticks(low, high)
        low, high = (nice_low if y_min is None else y_min), (nice_high if y_max is None else y_max)
        slack = step * 1e-9
        y_ticks_raw = [t for t in y_ticks_raw if low - slack <= t <= high + slack]
    y_labels = [charts.format_tick(t, step) for t in y_ticks_raw]
    # the x domain
    if axis.kind == "index":
        count = max([len(line.xs) for line in lines] + [len(axis.labels or [])], default=0)
        x_low, x_high = 0.0, float(max(count - 1, 0))
    else:
        xs = [x for line in lines for x in line.vx]
        x_low, x_high = (min(xs), max(xs)) if xs else (0.0, 1.0)
    tick_h = measure("0")[1]
    if axes:
        left = m.pad + max((measure(text)[0] for text in y_labels), default=0.0) + m.gap
        widest_x = (measure("0000-00-00")[0] if axis.kind == "time" else max((measure(text)[0] for text in (axis.labels or [])), default=0.0) if axis.labels
                    else measure(axis.format(x_high))[0])
        right = max(m.pad, widest_x / 2)
        top = max(m.pad, tick_h / 2)
        bottom = m.pad + tick_h + m.gap
    else:
        left = top = right = bottom = m.pad
    plot = PlotArea.of(width, height, (left, top, right, bottom))
    sx, sy = plot.scales((x_low, x_high), (low, high))
    # ticks
    x_ticks: list[tuple[float, str]] = []
    if axes:
        if axis.kind == "time":
            label_w = measure("0000-00-00")[0]
            target = int(_clamp(plot.w // (label_w + 2 * m.gap), 2, 8))
            x_ticks = [(sx.to_pixel(day), text) for day, text in charts.time_ticks(x_low, x_high, target)]
        elif axis.labels:
            label_w = max(measure(text)[0] for text in axis.labels)
            room = max(2, int(plot.w // (label_w + 2 * m.gap)))
            stride = max(1, math.ceil(len(axis.labels) / room))
            x_ticks = [(sx.to_pixel(float(i)), axis.labels[i]) for i in range(0, min(len(axis.labels), int(x_high) + 1), stride)]
        else:
            label_w = measure(axis.format(x_high))[0]
            target = int(_clamp(plot.w // (label_w + 2 * m.gap), 2, 8))
            ticks, _, _, x_step = charts.nice_ticks(x_low, x_high, target)
            if axis.kind == "index" and x_step < 1:  # the places of values are whole numbers
                ticks, x_step = [float(i) for i in range(int(x_high) + 1)], 1.0
            slack = x_step * 1e-9
            x_ticks = [(sx.to_pixel(t), charts.format_tick(t, x_step)) for t in ticks if x_low - slack <= t <= x_high + slack]
    baseline = sy.to_pixel(0.0, clip=True)
    columns = max(1, min(int(plot.w), (max(max_points, 4) - 2) // 2))
    many = len(lines) > 1
    traces = []
    for position, line in enumerate(lines):
        style = charts.series_style(position)
        points: list[Optional[tuple[float, float]]] = []
        # a series with no gap is one run of the points that have a value, which `read_series` already has
        for run_x, run_y in ([(line.vx, line.vy)] if line.vx else []) if len(line.vx) == len(line.xs) else charts.gap_runs(line.xs, line.ys):
            if len(run_x) > 2 * columns + 2:
                run_x, run_y = charts.decimate(run_x, run_y, columns)
            run_points = ChartGeometry.line_points(run_y, (sx, sy), xs=run_x)
            if points and run_points:
                points.append(None)
            points.extend(run_points)
        line_data = ChartGeometry.line_path_data(points, smooth)
        area_data = ChartGeometry.area_path_data(points, baseline, smooth) if area else ""
        marker_data = "".join(marker_path(style["marker"], p[0], p[1], m.marker) for p in points if p is not None) if markers else ""
        traces.append(Trace(line, position, points, line_data, area_data, marker_data, tuple(style["dash"]) if many else (), style["marker"]))
    return ChartPlan(width, height, plot, sx, sy, x_ticks, [(sy.to_pixel(t), text) for t, text in zip(y_ticks_raw, y_labels)], baseline, traces, axis, axes)


# -- the point under the pointer or the keys ---------------------------------------------------------------------------------------


@dataclass
class Hit:
    """The point of one series at the cursor: `series` is its place in the caller's `Series`, `index` its place in `values`; `px` and `py` are its pixel."""

    series: int
    trace: int
    index: int
    name: str
    x: float
    value: float
    px: float
    py: float


def _nearest(xs: Sequence[float], x: float) -> Optional[int]:
    """The place in `xs` (ascending) of the value nearest `x`; the earlier one on a tie."""
    if not xs:
        return None
    k = bisect_left(xs, x)
    if k == 0:
        return 0
    if k == len(xs):
        return k - 1
    return k - 1 if x - xs[k - 1] <= xs[k] - x else k


def hits_at(plan: ChartPlan, x: float, reach: float = REACH) -> list[Hit]:
    """The point of each line nearest the data position `x`, for the lines that have one within `reach` dp of it (a line with a gap there has none)."""
    hits = []
    here = plan.x_scale.to_pixel(x)
    for trace in plan.traces:
        line = trace.line
        k = _nearest(line.vx, x)
        if k is not None and abs(plan.x_scale.to_pixel(line.vx[k]) - here) <= reach:
            hits.append(Hit(line.index, trace.color_index, line.vi[k], line.name, line.vx[k], line.vy[k], plan.x_scale.to_pixel(line.vx[k]), plan.y_scale.to_pixel(line.vy[k], clip=True)))
    return hits


def nearest_x(plan: ChartPlan, pixel: float) -> Optional[float]:
    """The x of the point (of any line) nearest the pixel column `pixel`, or `None` where there is no point."""
    target = plan.x_scale.from_pixel(pixel)
    best: Optional[float] = None
    for trace in plan.traces:
        k = _nearest(trace.line.vx, target)
        if k is not None and (best is None or abs(trace.line.vx[k] - target) < abs(best - target)):
            best = trace.line.vx[k]
    return best


# -- bars ---------------------------------------------------------------------------------------------------------------------------


def bar_categories(categories: Any, count: int) -> list[str]:
    """The names of `count` categories: the text of each of `categories`, and for any it leaves out the place of the category (counted from 1)."""
    if categories is not None and not isinstance(categories, (list, tuple)):
        raise ValueError(f"Categories is a list of text, not {categories!r}")
    names = [str(c) for c in categories or []]
    return names + [str(i + 1) for i in range(len(names), count)]


def read_bars(raw: Any, categories: Any = None) -> tuple[list[Line], list[str]]:
    """`(series, category names)` for a bar chart's `Series` (a list of `{name, values}` and optionally `color`; an `x` is ignored: a value belongs to the category at its place)
    and `Categories`. Every series is made as long as there are categories (a short one has gaps at the end) and there are as many categories as the longest of the series and
    `Categories`, the missing names being the places counted from 1. A `ValueError` names the entry that is wrong."""
    entries = [{k: v for k, v in e.items() if k != "x"} if isinstance(e, Mapping) else e for e in raw] if isinstance(raw, (list, tuple)) else raw
    lines, _ = read_series(entries)
    given = bar_categories(categories, 0)
    count = max([len(line.ys) for line in lines] + [len(given)])
    for line in lines:
        line.ys = line.ys + [None] * (count - len(line.ys))
        line.xs = [float(i) for i in range(count)]
    return lines, bar_categories(given, count)


@dataclass
class BarPlan:
    """Everything a bar chart draws, as numbers and text: the plot `area`, the `Bar`s (ordered by category, then series: `bar.series` is the place in `lines`), the pixel of
    zero on the value axis (`baseline`), the ticks of both axes as `(pixel, text)` (a category's pixel is the middle of its band), and the value labels (`labels` maps a bar's place
    in `bars` to `(x, y, text, inside)`, the top left corner of the text; stacked bars label the ones that are big enough). `index` finds a bar by `(series, category)`."""

    width: float
    height: float
    area: PlotArea
    horizontal: bool
    mode: str
    baseline: float
    categories: list[str]
    category_ticks: list[tuple[float, str]]
    value_ticks: list[tuple[float, str]]
    lines: list[Line]
    bars: list[charts.Bar]
    labels: dict[int, tuple[float, float, str, bool]] = field(default_factory=dict)
    index: dict[tuple[int, int], int] = field(default_factory=dict)
    by_category: list[list[int]] = field(default_factory=list)

    def anchor(self, bar: charts.Bar) -> tuple[float, float]:
        """Where a tooltip points: the middle of the bar's top edge."""
        return bar.x + bar.w / 2, bar.y


def _bar_range(rows: Sequence[Sequence[Optional[float]]], count: int, stacked: bool) -> tuple[float, float]:
    """The lowest and highest value a bar reaches (zero is always inside): the values, or for stacked bars the sum of the positive and of the negative ones of each category."""
    low = high = 0.0
    if stacked:
        for i in range(count):
            column = [v for v in (row[i] for row in rows) if v is not None]
            low, high = min(low, sum(v for v in column if v < 0)), max(high, sum(v for v in column if v > 0))
    else:
        for row in rows:
            for v in row:
                if v is not None:
                    low, high = min(low, v), max(high, v)
    return low, high


def plan_bars(lines: Sequence[Line], categories: Sequence[str], width: float, height: float, m: Metrics, measure: Callable[[str], tuple[float, float]], *, y_min: Optional[float] = None,
              y_max: Optional[float] = None, mode: str = "grouped", horizontal: bool = False, gap: float = 0.2, values: bool = False) -> BarPlan:
    """The plan of a bar chart `width` by `height` dp. The value axis is rounded out to nice ticks (it includes zero; `y_min` and `y_max`, the view's `Least` and `Most`, fix a side) and
    runs up the left (vertical bars) or along the bottom (horizontal bars, whose first category is at the top). The plot leaves room for the tick labels and, with `values`, for the
    value labels outside the bars. `gap` is the share of a category's band left empty."""
    if y_min is not None and y_max is not None and y_min > y_max:
        raise ValueError(f"Least ({y_min}) is above Most ({y_max})")
    count = len(categories)
    rows = [list(line.ys) for line in lines]
    low, high = _bar_range(rows, count, mode == "stacked")
    low, high = (low if y_min is None else y_min), (high if y_max is None else y_max)
    ticks, nice_low, nice_high, step = charts.nice_ticks(low, high)
    low, high = (nice_low if y_min is None else y_min), (nice_high if y_max is None else y_max)
    slack = step * 1e-9
    ticks = [t for t in ticks if low - slack <= t <= high + slack]
    tick_texts = [charts.format_tick(t, step) for t in ticks]
    tick_h = measure("0")[1]
    widest_tick = max((measure(text)[0] for text in tick_texts), default=0.0)
    widest_value = max((measure(charts._number(v))[0] for row in rows for v in row if v is not None), default=0.0) if values else 0.0
    if horizontal:
        padding = (m.pad + max((measure(c)[0] for c in categories), default=0.0) + m.gap, m.pad, max(m.pad, widest_tick / 2) + (widest_value + 4.0 if values else 0.0), m.pad + tick_h + m.gap)
    else:
        padding = (m.pad + widest_tick + m.gap, max(m.pad, tick_h / 2) + (tick_h + 2.0 if values else 0.0), m.pad, m.pad + tick_h + m.gap)
    area = PlotArea.of(width, height, padding)
    span = float(max(count, 1))
    if horizontal:
        value_scale, category_scale = Scale(low, high, area.x, area.right), Scale(0.0, span, area.y, area.bottom)
        scales = (value_scale, category_scale)
    else:
        category_scale, value_scale = Scale(0.0, span, area.x, area.right), Scale(low, high, area.y, area.bottom, inverted=True)
        scales = (category_scale, value_scale)
    band = (category_scale.pixel_hi - category_scale.pixel_lo) / count if count else 0.0
    category_ticks: list[tuple[float, str]] = []
    if count and band > 0:
        need = tick_h + 2.0 if horizontal else max(measure(c)[0] for c in categories) + m.gap
        stride = max(1, math.ceil(need / band))
        category_ticks = [(category_scale.pixel_lo + (i + 0.5) * band, categories[i]) for i in range(0, count, stride)]
    bars = ChartGeometry.bar_rects(rows, list(categories), scales, mode, gap, "horizontal" if horizontal else "vertical") if rows else []
    plan = BarPlan(width, height, area, horizontal, mode, value_scale.to_pixel(0.0, clip=True), list(categories), category_ticks, [(value_scale.to_pixel(t), text) for t, text in zip(ticks, tick_texts)],
                   list(lines), bars)
    plan.by_category = [[] for _ in range(count)]
    for k, bar in enumerate(bars):
        plan.index[(bar.series, bar.category)] = k
        plan.by_category[bar.category].append(k)
    if values:
        stacked = mode == "stacked"
        share = 1.0 if stacked else 1.0 / (1.0 - gap)
        for k, bar in enumerate(bars):
            text = charts._number(bar.value)
            w, h = measure(text)
            if horizontal:
                if h > bar.h * share or (stacked and w > bar.w):
                    continue
                y = bar.y + bar.h / 2 - h / 2
                x = bar.x + bar.w / 2 - w / 2 if stacked else bar.x + bar.w + 4.0 if bar.value >= 0 else bar.x - w - 4.0
            else:
                if w > bar.w * share or (stacked and h > bar.h):
                    continue
                x = bar.x + bar.w / 2 - w / 2
                y = bar.y + bar.h / 2 - h / 2 if stacked else bar.y - h - 2.0 if bar.value >= 0 else bar.y + bar.h + 2.0
            plan.labels[k] = (x, y, text, stacked)
    return plan


def bar_at(plan: BarPlan, x: float, y: float) -> Optional[int]:
    """The place in `plan.bars` of the bar nearest the plot point `(x, y)`, among the bars of the category the point is over (a point over a gap is nearest the bar beside it): `None` outside
    the plot area and in a category with no bar."""
    area, count = plan.area, len(plan.categories)
    if not count or not (area.x <= x <= area.right and area.y <= y <= area.bottom):
        return None
    along, start, size = (y, area.y, area.h) if plan.horizontal else (x, area.x, area.w)
    if size <= 0:
        return None
    category = min(count - 1, int((along - start) / (size / count)))
    best: Optional[int] = None
    best_distance = math.inf
    for k in plan.by_category[category]:
        bar = plan.bars[k]
        distance = math.hypot(max(bar.x - x, 0.0, x - (bar.x + bar.w)), max(bar.y - y, 0.0, y - (bar.y + bar.h)))
        if distance < best_distance:
            best, best_distance = k, distance
    return best


def bar_walk(plan: BarPlan, current: Optional[tuple[int, int]], move: str) -> Optional[tuple[int, int]]:
    """Where the keys go from the bar `current` (`(series, category)`, `None` for no bar yet): `move` is `next_category` or `prev_category` (the same series, or the nearest one when it has no bar
    there), `next_series` or `prev_series` (within the category, skipping series with no bar), `first` or `last` (the first and last category with a bar). From no bar the first move forward, and
    `first`, go to the first bar and any move back, and `last`, to the last. At an end the bar stays. `None` when the chart has no bar."""
    if not plan.bars:
        return None
    first, last = plan.bars[0], plan.bars[-1]
    if current is None or current not in plan.index:
        target = last if move in ("prev_category", "prev_series", "last") else first
        return target.series, target.category
    series, category = current

    def nearest(c: int) -> Optional[tuple[int, int]]:
        ks = plan.by_category[c]
        if not ks:
            return None
        k = min(ks, key=lambda k: abs(plan.bars[k].series - series))
        return plan.bars[k].series, c

    if move in ("next_series", "prev_series"):
        others = sorted(plan.bars[k].series for k in plan.by_category[category])
        beyond = [s for s in others if (s > series if move == "next_series" else s < series)]
        return (beyond[0] if move == "next_series" else beyond[-1], category) if beyond else current
    if move == "first" or move == "last":
        cats = [c for c in range(len(plan.categories)) if plan.by_category[c]]
        return nearest(cats[0] if move == "first" else cats[-1])
    step = 1 if move == "next_category" else -1
    c = category + step
    while 0 <= c < len(plan.categories):
        found = nearest(c)
        if found is not None:
            return found
        c += step
    return current


# -- the gauge -----------------------------------------------------------------------------------------------------------------------

#: The dial runs from -135 to 135 degrees (0 is the top, clockwise): three quarters of a circle that leaves the bottom open for the two end labels.
GAUGE_START, GAUGE_END = -135.0, 135.0
_BELOW = math.cos(math.radians(45.0))  # how far under the center the ends of that arc are, in radii


def read_zones(raw: Any) -> list[tuple[float, str]]:
    """The gauge's `Zones` as `(upto, color)` pairs in order of `upto`: a list of `{upto, color}` where `color` is a theme role or a color. A `ValueError` names the entry that is wrong."""
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"Zones is a list of {{upto, color}}, not {raw!r}")
    zones: list[tuple[float, str]] = []
    for i, zone in enumerate(raw):
        if not isinstance(zone, Mapping) or not isinstance(zone.get("color"), str):
            raise ValueError(f"Zones[{i}] is {{upto, color}} with a theme role or a color as text, not {zone!r}")
        upto = _number_of(zone.get("upto"), f"Zones[{i}] upto")
        if upto is None:
            raise ValueError(f"Zones[{i}] upto is a number, not {zone.get('upto')!r}")
        zones.append((upto, zone["color"]))
    return sorted(zones, key=lambda z: z[0])


def zone_color(zones: Sequence[tuple[float, str]], value: float, default: str = "primary") -> str:
    """The color of the zone `value` is in: the first zone whose `upto` is at or above it, the last zone's for a value above them all, `default` when there are no zones."""
    for upto, color in zones:
        if value <= upto:
            return color
    return zones[-1][1] if zones else default


def gauge_text(value: Any, unit: Any = None) -> str:
    """The text of a gauge's value: the number (grouped by thousands) and the `unit` after it; an en dash for no value."""
    number = _float(value)
    if number is None:
        return "–"
    return f"{charts._number(number)} {unit}" if unit else charts._number(number)


@dataclass
class GaugePlan:
    """Everything a gauge draws: the dial's center and outer `radius` and the arc's `thickness` in a box `width` by `height`, the `geometry` (`charts.Gauge`: the arc as a stroke path and the
    fraction of the value), the `zones` as `(from fraction, to fraction, color)`, the `color` of the zone of the value, and the texts: the value, the two ends of the range, and the name."""

    width: float
    height: float
    cx: float
    cy: float
    radius: float
    thickness: float
    geometry: charts.Gauge
    zones: list[tuple[float, float, str]]
    color: str
    value_text: str
    min_text: str
    max_text: str
    ends: tuple[tuple[float, float], tuple[float, float]]


def plan_gauge(value: Optional[float], least: float, most: float, zones: Sequence[tuple[float, str]], unit: Any, width: float, height: float, m: Metrics, thickness: float,
               measure: Callable[[str], tuple[float, float]]) -> Optional[GaugePlan]:
    """The plan of a gauge in a box `width` by `height` dp: the biggest dial that fits inside the padding `m.pad` with the two end labels under it, centered. `None` when the box is too
    small for a dial."""
    if not most > least:
        raise ValueError(f"Most ({most}) must be above Least ({least})")
    pad = m.pad
    label_h = measure("0")[1] + m.gap
    radius = min((width - 2 * pad) / 2, (height - 2 * pad - label_h) / (1 + _BELOW))
    if radius < 12:
        return None
    thickness = min(thickness, radius / 2)
    cx = width / 2
    cy = pad + (height - 2 * pad - label_h - (1 + _BELOW) * radius) / 2 + radius
    shown = least if value is None else value
    geometry = ChartGeometry.gauge_arc(shown, least, most, GAUGE_START, GAUGE_END, radius, thickness, cx, cy)
    segments: list[tuple[float, float, str]] = []
    start = 0.0
    for position, (upto, color) in enumerate(zones):
        end = 1.0 if position == len(zones) - 1 else _clamp((upto - least) / (most - least), 0.0, 1.0)
        if end > start:
            segments.append((start, end, color))
            start = end
    middle = radius - thickness / 2
    ends = [(cx + middle * math.sin(math.radians(deg)), cy - middle * math.cos(math.radians(deg))) for deg in (GAUGE_START, GAUGE_END)]
    return GaugePlan(width, height, cx, cy, radius, thickness, geometry, segments, zone_color(zones, shown), gauge_text(value, unit), charts._number(least), charts._number(most), (ends[0], ends[1]))


# -- the table alternative -----------------------------------------------------------------------------------------------------------

#: How many rows of the data table show before it scrolls.
TABLE_ROWS = 6


def _labels_of(labels: Any) -> Optional[list[str]]:
    if labels is not None and not isinstance(labels, (list, tuple)):
        raise ValueError(f"X_Labels is a list of text, not {labels!r}")
    return [str(t) for t in labels] if labels else None


def _table_source(kind: str, series: Any, labels: Any) -> tuple[str, list[float], list[str], list[Line], list[dict[float, Optional[float]]]]:
    """`(title of the first column, the key of each row, its text, the series, each series' value at each key)` of a chart's data."""
    if kind == "bar":
        lines, names = read_bars(series, labels)
        keys = [float(i) for i in range(len(names))]
        return T("Category"), keys, names, lines, [dict(zip(keys, line.ys)) for line in lines]
    lines, axis_kind = read_series(series)
    axis = Axis(axis_kind, _labels_of(labels))
    keys = sorted({x for line in lines for x in line.xs})
    title = T("Date") if axis_kind == "time" else T("X") if axis_kind == "number" else T("Category") if axis.labels else T("Position")
    return title, keys, [axis.format(x) for x in keys], lines, [dict(zip(line.xs, line.ys)) for line in lines]


def table_columns(kind: str, series: Any, labels: Any = None, unit: Any = None) -> list[dict[str, Any]]:
    """The columns of the data table that shows a chart's data (`kind` is `line` or `bar`): the x (or category) and one column of numbers for each series, named for it and the `unit`."""
    title, _, _, lines, _ = _table_source(kind, series, labels)
    columns: list[dict[str, Any]] = [{"key": "x", "title": title, "width": 140}]
    for position, line in enumerate(lines):
        columns.append({"key": f"s{position}", "title": T("{name} ({unit})", name=line.name, unit=unit) if unit else line.name, "align": "END"})
    return columns


def table_rows(kind: str, series: Any, labels: Any = None, unit: Any = None) -> list[dict[str, Any]]:
    """The rows of that table: one for each x or category, the numbers written with `format_number` and an empty cell for a gap."""
    _, keys, texts, lines, cells = _table_source(kind, series, labels)
    rows = []
    for place, (key, text) in enumerate(zip(keys, texts)):
        row: dict[str, Any] = {"id": place, "x": text}
        for position, held in enumerate(cells):
            value = held.get(key)
            row[f"s{position}"] = "" if value is None else charts._number(value)
        rows.append(row)
    return rows


def table_height(kind: str, series: Any, labels: Any, density: Any) -> float:
    """The height in dp of the data table under a chart: its header and up to `TABLE_ROWS` rows."""
    _, keys, *_ = _table_source(kind, series, labels)
    level = density if density in tokens.DENSITY_LEVELS else "default"
    return (min(len(keys), TABLE_ROWS) + 1) * tokens.density_token(level, "row_height")


# -- the chart on the screen --------------------------------------------------------------------------------------------------------


def _held(scope: Any, name: str, default: Any = None) -> Any:
    try:
        held = scope.lookup(name)
    except KeyError:
        return default
    return held.get() if isinstance(held, (Signal, Computed)) else held


def _identity(inst: Any) -> Any:
    return next(x for x in inst.identities if x.widget in WIDGETS and x.part is None)


def _charts(view: Any) -> list[Any]:
    return [i for i in view.handle.composition.walk() if i.id in view._built.nodes and any(x.widget in WIDGETS and x.part is None for x in i.identities)]


def _controllers(view: Any) -> dict[str, "_Chart"]:
    return view.__dict__.setdefault("_charts", {})


def controller(view: Any, name: str) -> "_Chart":
    """The chart the view has under `name` (its id in the view, `root.cpu`): for a test or a tool that reads what was drawn."""
    return _controllers(view)[name]


class _Chart:
    """What one LineChart or Sparkline keeps between builds: the nodes drawn, the plan they were drawn from, the cursor and the tooltip layer."""

    def __init__(self, view: Any, inst_id: str, widget: str) -> None:
        self.view = view
        self.inst_id = inst_id
        self.kind = WIDGETS[widget]
        self.inst: Any = None
        self.node: Any = None
        self.plot: Any = None
        self.legend: Any = None
        self.host: Any = None
        self.legend_host: Any = None
        self.effect: Optional[Effect] = None
        self.params = SimpleNamespace()
        self.lines: list[Line] = []
        self.axis = Axis()
        self.plan: Any = None  # a `ChartPlan`, a `BarPlan` or a `GaugePlan`, by the kind of chart
        self.drawn = SimpleNamespace(grid=None, axes=None, areas=[], lines=[], markers=[], x_labels=[], y_labels=[], crosshair=None, dots=[], anchor=None, dot=None, legend=[])
        self.animated = False
        self.cursor_x: Optional[float] = None
        self.tip: Any = None
        self.tip_texts: list[str] = []
        self.hovering = False
        self.focused = False
        self._measure_cache: dict[tuple[str, float, float], tuple[float, float]] = {}
        self._all_x: Optional[list[float]] = None

    # -- what the view says -----------------------------------------------------------------------------------------------------

    @property
    def sparkline(self) -> bool:
        return self.kind == "sparkline"

    @property
    def interactive(self) -> bool:
        """Whether the pointer and the keys are heard: a line chart and a bar chart."""
        return self.kind in ("line", "bar")

    def _param(self, name: str, default: Any = None) -> Any:
        return _held(_identity(self.inst).scope, name, default)

    def _follow(self) -> None:
        """Reads everything a drawing depends on (this is what the effect follows) and asks for one redraw in the next frame."""
        inst = self.inst
        p = SimpleNamespace(**{name: self._param(name) for name in ("least", "most", "area", "smooth", "animate", "max_points", "unit", "color", "markers", "grid", "legend", "x_labels", "density")})
        p.size = (float(inst.state["w"].get() or 0.0), float(inst.state["h"].get() or 0.0))
        if self.sparkline:
            raw = self._param("values")
            self.lines, kind = read_series([{"name": self._param("label") or "", "values": list(raw or []), "color": self._param("color") or "primary"}], "Values")
        else:
            self.lines, kind = read_series(self._param("series"))
        labels = self._param("x_labels") if kind == "index" else None
        if labels is not None and not isinstance(labels, (list, tuple)):
            raise ValueError(f"X_Labels is a list of text, not {labels!r}")
        self.axis = Axis(kind, [str(t) for t in labels] if labels else None)
        self.params = p
        self.view.timers.after(0, self.refresh, f"chart:{self.inst_id}")

    # -- drawing ----------------------------------------------------------------------------------------------------------------

    def _measure(self, font: Mapping[str, Any]) -> Callable[[str], tuple[float, float]]:
        window = self.view.window
        size, weight, family = float(font["font_size"]), float(font.get("font_weight") or 400), font["font_family"]

        def measure(text: str) -> tuple[float, float]:
            key = (text, size, weight)
            held = self._measure_cache.get(key)
            if held is None:
                try:
                    found = window.measure_text(text, font_family=family, font_size=size, font_weight=weight)
                    held = (float(found[0]), float(found[1]))
                except Exception:  # noqa: BLE001 - a window that is gone: an estimate
                    held = (len(text) * size * 0.6, size * 1.3)
                if len(self._measure_cache) > 512:
                    self._measure_cache.clear()
                self._measure_cache[key] = held
            return held
        return measure

    def _ensure(self, node: Any, host_name: str, size: tuple[float, float]) -> Any:
        """The box that holds what is drawn in `node`: made again when the build made `node` again."""
        host = getattr(self, host_name)
        if host is None or host.parent() != node:
            if host is not None:
                host.destroy()
            host = self.view.window.create("box", position="absolute", x=0.0, y=0.0, width=size[0], height=size[1], hit_testable=False, a11y_hidden=True)
            node.add_child(host)
            setattr(self, host_name, host)
        else:
            host.set(width=size[0], height=size[1])
        return host

    def _colors(self, scheme: Mapping[str, Any]) -> list[tuple[int, int, int, int]]:
        count = max(1, len(self.lines))
        colors = charts.palette(scheme, count)
        for position, line in enumerate(self.lines):
            if line.color is not None:
                colors[position] = tokens.resolve_color(line.color, dict(scheme))
        return colors

    def refresh(self) -> None:
        """Draws the chart again from what the view says now: reads the size, then writes the nodes."""
        inst, view = self.inst, self.view
        if inst is None or inst.disposed or view.handle.closed or inst.id not in view._built.nodes:
            return
        plot = view._built.nodes.get(f"{inst.id}.plot")
        if plot is None:
            return
        self._hide_tip()
        p = self.params
        width, height = p.size
        scheme = view._scheme or tokens.BASELINE
        level = p.density if p.density in tokens.DENSITY_LEVELS else "default"
        m = metrics_for(level, self.sparkline)
        font = {**view._tip_text("label_small"), "font_size": m.tick}
        measure = self._measure(font)
        legend_node = view._built.nodes.get(f"{inst.id}.legend")
        # read: everything above; write: below
        host = self._ensure(plot, "host", (max(width, 0.0), max(height, 0.0)))
        self.plot = plot
        old = host.children()
        if width <= 0 or height <= 0:
            self.plan = None
            host.set_children([])
            for gone in old:
                gone.destroy()
            self._reset_drawn()
            return
        plan = self._make_plan(width, height, m, measure)
        self.plan, self._all_x = plan, None
        colors = self._colors(scheme)
        nodes = self._paint(plan, colors, scheme, m, font, measure, bool(p.grid) if p.grid is not None else True)
        host.set_children(nodes)
        for gone in old:
            gone.destroy()
        if legend_node is not None:
            self._paint_legend(legend_node, p.legend, colors, scheme, m, font)
        self._start_draw_in(p)
        self._restore_cursor()

    def _make_plan(self, width: float, height: float, m: Metrics, measure: Callable[[str], tuple[float, float]]) -> Any:
        p = self.params
        return plan_chart(self.lines, self.axis, width, height, m, measure, y_min=_float(p.least), y_max=_float(p.most), area=bool(p.area), smooth=bool(p.smooth), markers=bool(p.markers),
                          max_points=_whole(p.max_points, 2000), axes=not self.sparkline)

    def _restore_cursor(self) -> None:
        """After a redraw: the cursor goes back to where it was, if there is still a point."""
        plan = self.plan
        if self.cursor_x is not None and plan is not None and not self.sparkline:
            self.cursor_x = nearest_x(plan, plan.x_scale.to_pixel(self.cursor_x))
            self._place_cursor(self.cursor_x, announce=False) if self.cursor_x is not None else self._clear_cursor()

    def _reset_drawn(self) -> None:
        self.drawn = SimpleNamespace(grid=None, axes=None, areas=[], lines=[], markers=[], x_labels=[], y_labels=[], crosshair=None, dots=[], anchor=None, dot=None, legend=[])

    def _paint(self, plan: ChartPlan, colors: list[Any], scheme: Mapping[str, Any], m: Metrics, font: Mapping[str, Any], measure: Callable[[str], tuple[float, float]], grid: bool) -> list[Any]:
        create = self.view.window.create
        self._reset_drawn()
        d = self.drawn
        nodes: list[Any] = []
        area, w, h = plan.area, plan.width, plan.height

        def path(data: str, **style: Any) -> Any:
            return create("path", data=data, view_box=(0.0, 0.0, w, h), position="absolute", x=0.0, y=0.0, width=w, height=h, fill=_CLEAR, hit_testable=False, a11y_hidden=True, **style)
        if plan.axes:
            if grid and plan.y_ticks:
                data = "".join(f"M{charts._n(area.x)} {charts._n(y)}H{charts._n(area.right)}" for y, _ in plan.y_ticks)
                d.grid = path(data, stroke_color=tuple(scheme["outline_variant"]), stroke_width=m.grid)
                nodes.append(d.grid)
            d.axes = path(f"M{charts._n(area.x)} {charts._n(area.y)}V{charts._n(area.bottom)}H{charts._n(area.right)}", stroke_color=tuple(scheme["outline"]), stroke_width=m.grid)
            nodes.append(d.axes)
        for trace in plan.traces:
            color = tuple(colors[trace.color_index])
            if trace.area_data:
                shade = create("path", data=trace.area_data, view_box=(0.0, 0.0, w, h), position="absolute", x=0.0, y=0.0, width=w, height=h, fill=(color[0], color[1], color[2], 56),
                               hit_testable=False, a11y_hidden=True)
                d.areas.append(shade)
                nodes.append(shade)
            stroke: dict[str, Any] = {"stroke_color": color, "stroke_width": m.stroke, "trim_start": 0.0, "trim_end": 1.0}
            if trace.dash:
                stroke["stroke_dash"] = list(trace.dash)
            line = path(trace.line_data or "M0 0", **stroke)
            if not trace.line_data:
                line.set(visible=False)
            d.lines.append(line)
            nodes.append(line)
            if trace.marker_data:
                marks = create("path", data=trace.marker_data, view_box=(0.0, 0.0, w, h), position="absolute", x=0.0, y=0.0, width=w, height=h, fill=color, hit_testable=False, a11y_hidden=True)
                d.markers.append(marks)
                nodes.append(marks)
        if plan.axes:
            ink = tuple(scheme["on_surface_variant"])
            for y, text in plan.y_ticks:
                label_w, label_h = measure(text)
                d.y_labels.append(create("text", text=text, position="absolute", x=area.x - m.gap - label_w, y=y - label_h / 2, fill=ink, hit_testable=False, a11y_hidden=True, **font))
            for x, text in plan.x_ticks:
                label_w, _ = measure(text)
                d.x_labels.append(create("text", text=text, position="absolute", x=_clamp(x - label_w / 2, 0.0, max(0.0, w - label_w)), y=area.bottom + m.gap, fill=ink, hit_testable=False,
                                         a11y_hidden=True, **font))
            nodes.extend(d.y_labels + d.x_labels)
            d.crosshair = create("box", position="absolute", x=0.0, y=area.y, width=1.0, height=area.h, fill=tuple(scheme["on_surface_variant"]), visible=False, hit_testable=False, a11y_hidden=True)
            for trace in plan.traces:
                dot = create("box", position="absolute", x=0.0, y=0.0, width=2 * HOVER_DOT, height=2 * HOVER_DOT, corner_radius=HOVER_DOT, fill=tuple(colors[trace.color_index]),
                             stroke_color=tuple(scheme["surface"]), stroke_width=2.0, visible=False, hit_testable=False, a11y_hidden=True)
                d.dots.append(dot)
            d.anchor = create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, visible=False, hit_testable=False, a11y_hidden=True)
            nodes.extend([d.crosshair, *d.dots, d.anchor])
        else:
            last = plan.last_point(0)
            if last is not None:
                d.dot = create("box", position="absolute", x=last[0] - m.dot, y=last[1] - m.dot, width=2 * m.dot, height=2 * m.dot, corner_radius=m.dot, fill=tuple(colors[0]), hit_testable=False,
                               a11y_hidden=True)
                nodes.append(d.dot)
        return nodes

    def _swatch(self, m: Metrics, color: Any, position: int) -> Any:
        """The mark of a series in the legend: a short thick line."""
        thick = max(m.stroke, 3.0)
        return self.view.window.create("box", width=m.swatch, height=thick, corner_radius=thick / 2, fill=tuple(color), hit_testable=False, a11y_hidden=True)

    def _paint_legend(self, node: Any, legend: Any, colors: list[Any], scheme: Mapping[str, Any], m: Metrics, font: Mapping[str, Any]) -> None:
        """The legend: a swatch and the name of each series, wrapped in rows. It follows the layout direction (the node's row is reversed in right-to-left)."""
        create = self.view.window.create
        host = self.legend_host
        if host is None or host.parent() != node:
            if host is not None:
                host.destroy()
            host = self.legend_host = create("box", flex_direction="horizontal", flex_wrap="wrap", column_gap=m.legend_gap, row_gap=4.0, align_items="center", hit_testable=False, a11y_hidden=True)
            node.add_child(host)
        old = host.children()
        entries = []
        self.drawn.legend = []
        if legend == "bottom":
            text_font = {**self.view._tip_text("label_medium")}
            for position, line in enumerate(self.lines):
                entry = create("box", flex_direction="horizontal", gap=6.0, align_items="center", hit_testable=False, a11y_hidden=True)
                swatch = self._swatch(m, colors[position], position)
                name = create("text", text=line.name, fill=tuple(scheme["on_surface_variant"]), hit_testable=False, a11y_hidden=True, **text_font)
                entry.add_child(swatch)
                entry.add_child(name)
                entries.append(entry)
                self.drawn.legend.append((swatch, name))
        host.set_children(entries)
        for gone in old:
            gone.destroy()

    def _start_draw_in(self, p: Any) -> None:
        """The first time the chart is shown with a size, each line draws itself in from its start (`trim_end` 0 to 1) and each area and marker set fades in; at once under reduced motion."""
        if self.animated:
            return
        self.animated = True
        ms = motion.duration(self.view.window, DRAW_IN_MS)
        if p.animate is False or not ms:
            return
        easing = Theme.easing("emphasized_decelerate")
        for line in self.drawn.lines:
            line.set(trim_end=0.0)
            line.animate("trim_end", 1.0, ms, easing=easing)
        for node in (*self.drawn.areas, *self.drawn.markers):
            node.set(opacity=0.0)
            node.animate("opacity", 1.0, ms, easing=easing)

    # -- the cursor and its tooltip ---------------------------------------------------------------------------------------------

    def _x_values(self) -> list[float]:
        if self._all_x is None:
            self._all_x = sorted({x for line in self.lines for x in line.vx})
        return self._all_x

    def _value_text(self, value: float) -> str:
        unit = self._param("unit")
        text = charts._number(value)
        return f"{text} {unit}" if unit else text

    def _place_cursor(self, x: float, announce: bool) -> None:
        plan = self.plan
        if plan is None or not plan.axes or self.drawn.crosshair is None:
            return
        hits = hits_at(plan, x)
        if not hits:
            self._clear_cursor()
            return
        d = self.drawn
        cx = plan.x_scale.to_pixel(x)
        d.crosshair.set(x=cx - 0.5, visible=True)
        for dot, trace in zip(d.dots, plan.traces):
            hit = next((h for h in hits if h.trace == trace.color_index), None)
            if hit is None:
                dot.set(visible=False)
            else:
                dot.set(x=hit.px - HOVER_DOT, y=hit.py - HOVER_DOT, visible=True)
        top = min(h.py for h in hits)
        d.anchor.set(x=cx, y=top, visible=True)
        self.cursor_x = x
        self._show_tip(hits, plan.axis.format(x))
        if announce:
            self.inst.state["said"].set("; ".join(T("{name}: {value} at {x}", name=h.name, value=self._value_text(h.value), x=plan.axis.format(h.x)) for h in hits))

    def _clear_cursor(self) -> None:
        self.cursor_x = None
        self._hide_tip()
        d = self.drawn
        for node in (d.crosshair, d.anchor, *d.dots):
            if node is not None:
                node.set(visible=False)

    def _show_tip(self, hits: list[Hit], header: str) -> None:
        self._hide_tip()
        self._open_tip([header, *(T("{name}: {value}", name=h.name, value=self._value_text(h.value)) for h in hits)])

    def _open_tip(self, texts: list[str]) -> None:
        """Opens the tooltip layer above the anchor with one line for each of `texts`."""
        view = self.view
        scheme = view._scheme or tokens.BASELINE
        ink = tuple(scheme["inverse_on_surface"])
        font = view._tip_text("body_small")
        layer = view.window.create("box", flex_direction="vertical", gap=2.0, fill=tuple(scheme["inverse_surface"]), corner_radius=4.0, max_width=view.TIP_WIDTH, padding_left=8.0, padding_right=8.0,
                                   padding_top=4.0, padding_bottom=4.0, hit_testable=False, a11y_hidden=True, role="tooltip")
        for text in texts:
            layer.add_child(view.window.create("text", text=text, fill=ink, **font))
        view.window.show_layer(layer, anchor=self.drawn.anchor, placement="above", modal=False, dismissible=False, offset=(0.0, -TIP_OFFSET))
        self.tip, self.tip_texts = layer, texts

    def _hide_tip(self) -> None:
        layer, self.tip = self.tip, None
        if layer is not None:
            try:
                self.view.window.hide_layer(layer)
            except Exception:  # noqa: BLE001 - a layer the window already dropped
                pass
        self.tip_texts = []

    # -- events -----------------------------------------------------------------------------------------------------------------

    def _plot_x(self, event: Any) -> Optional[float]:
        x = getattr(event, "x", None)
        return None if x is None else float(x)

    def moved(self, event: Any) -> None:
        self.hovering = True
        plan, x = self.plan, self._plot_x(event)
        if plan is None or x is None or not plan.axes or not plan.area.x <= x <= plan.area.right:
            return
        found = nearest_x(plan, x)
        if found is not None and found != self.cursor_x:
            self._place_cursor(found, announce=False)

    def left(self, event: Any = None) -> None:
        self.hovering = False
        if not self.focused:
            self._clear_cursor()

    def focus_in(self, event: Any) -> None:
        if event.target == self.node:
            self.focused = True

    def focus_out(self, event: Any) -> None:
        if event.target == self.node:
            self.focused = False
            if not self.hovering:
                self._clear_cursor()

    def key_down(self, event: Any) -> None:
        if event.target != self.node or self.plan is None or event.ctrl or event.alt or event.meta:
            return
        key = str(event.key)
        xs = self._x_values()
        if key == "escape":
            if self.cursor_x is not None:
                self._clear_cursor()
                event.stop()
            return
        if key in ("enter", "space") and self.cursor_x is not None:
            self._choose(hits_at(self.plan, self.cursor_x), None)
            event.stop()
            return
        if not xs or key not in ("arrow_left", "arrow_right", "home", "end"):
            return
        if key == "home":
            target = xs[0]
        elif key == "end":
            target = xs[-1]
        elif self.cursor_x is None:
            target = xs[0] if key == "arrow_right" else xs[-1]
        else:
            step = 1 if key == "arrow_right" else -1
            target = xs[int(_clamp(bisect_left(xs, self.cursor_x) + step, 0, len(xs) - 1))]
        self._place_cursor(target, announce=True)
        event.stop()

    def clicked(self, event: Any) -> None:
        """A click chooses the point nearest it. (A click with no position is the engine's activation by Enter or Space, which `key_down` has taken.)"""
        plan, x = self.plan, self._plot_x(event)
        if plan is None or not plan.axes or x is None:
            return
        at = nearest_x(plan, x)
        if at is None:
            return
        self._place_cursor(at, announce=False)
        self._choose(hits_at(plan, at), getattr(event, "y", None))

    def _choose(self, hits: list[Hit], y: Optional[float]) -> None:
        """Calls `On_Select` for the hit nearest the row `y` (the first when there is none)."""
        if not hits:
            return
        hit = hits[0] if y is None else min(hits, key=lambda h: abs(h.py - float(y)))
        handler = _held(_identity(self.inst).scope, "on_select")
        if callable(handler):
            handler(SimpleNamespace(series=hit.series, index=hit.index, name=hit.name, value=hit.value, x=hit.x))

    def close(self) -> None:
        if self.effect is not None:
            self.effect.dispose()
            self.effect = None
        self._hide_tip()
        self.view.timers.cancel(f"chart:{self.inst_id}")


#: How long the bars take to grow from the baseline the first time the chart is shown, and the gauge to move to a value (ms); under reduced motion both happen at once.
GROW_MS = 500
TWEEN_MS = 400
#: What the keys do in a bar chart. The keys are physical: the axes are not mirrored in a right-to-left layout. Along the category axis (Left and Right for bars that stand, Up and Down for bars that
#: lie) the next category is right or down; the other pair moves between the series of the category, the next series being right or down too.
_BAR_KEYS = {
    False: {"arrow_right": "next_category", "arrow_left": "prev_category", "arrow_down": "next_series", "arrow_up": "prev_series", "home": "first", "end": "last"},
    True: {"arrow_down": "next_category", "arrow_up": "prev_category", "arrow_right": "next_series", "arrow_left": "prev_series", "home": "first", "end": "last"},
}


class _BarChart(_Chart):
    """What one BarChart keeps between builds: the series and categories read, the plan, the bar under the pointer or the keys (`cursor`, `(series, category)`) and its tooltip."""

    def __init__(self, view: Any, inst_id: str, widget: str) -> None:
        super().__init__(view, inst_id, widget)
        self.categories: list[str] = []
        self.cursor: Optional[tuple[int, int]] = None
        self._reset_drawn()

    def _reset_drawn(self) -> None:
        self.drawn = SimpleNamespace(grid=None, axes=None, bars=[], values=[], x_labels=[], y_labels=[], cursor=None, anchor=None, legend=[])

    def _follow(self) -> None:
        inst = self.inst
        p = SimpleNamespace(**{name: self._param(name) for name in ("least", "most", "grid", "legend", "animate", "unit", "density", "mode", "orientation", "gap", "values")})
        p.size = (float(inst.state["w"].get() or 0.0), float(inst.state["h"].get() or 0.0))
        self.lines, self.categories = read_bars(self._param("series"), self._param("categories"))
        self.params = p
        self.view.timers.after(0, self.refresh, f"chart:{self.inst_id}")

    def _make_plan(self, width: float, height: float, m: Metrics, measure: Callable[[str], tuple[float, float]]) -> Any:
        p = self.params
        gap = _float(p.gap)
        return plan_bars(self.lines, self.categories, width, height, m, measure, y_min=_float(p.least), y_max=_float(p.most), mode=str(p.mode or "GROUPED").lower(),
                         horizontal=str(p.orientation or "VERTICAL").upper() == "HORIZONTAL", gap=0.2 if gap is None else _clamp(gap, 0.0, 0.9), values=bool(p.values))

    def _swatch(self, m: Metrics, color: Any, position: int) -> Any:
        """The mark of a series in the legend: a square with the outline the bars have."""
        scheme = self.view._scheme or tokens.BASELINE
        return self.view.window.create("box", width=m.swatch, height=m.swatch, corner_radius=2.0, fill=tuple(color), stroke_color=tuple(scheme["outline"]), stroke_width=m.grid, hit_testable=False,
                                       a11y_hidden=True)

    def _paint(self, plan: BarPlan, colors: list[Any], scheme: Mapping[str, Any], m: Metrics, font: Mapping[str, Any], measure: Callable[[str], tuple[float, float]], grid: bool) -> list[Any]:  # type: ignore[override]
        create = self.view.window.create
        self._reset_drawn()
        d = self.drawn
        nodes: list[Any] = []
        area, w, h, n = plan.area, plan.width, plan.height, charts._n

        def path(data: str, **style: Any) -> Any:
            return create("path", data=data, view_box=(0.0, 0.0, w, h), position="absolute", x=0.0, y=0.0, width=w, height=h, fill=_CLEAR, hit_testable=False, a11y_hidden=True, **style)
        if grid and plan.value_ticks:
            data = "".join((f"M{n(pixel)} {n(area.y)}V{n(area.bottom)}" if plan.horizontal else f"M{n(area.x)} {n(pixel)}H{n(area.right)}") for pixel, _ in plan.value_ticks)
            d.grid = path(data, stroke_color=tuple(scheme["outline_variant"]), stroke_width=m.grid)
            nodes.append(d.grid)
        d.axes = path(f"M{n(area.x)} {n(area.y)}V{n(area.bottom)}H{n(area.right)}", stroke_color=tuple(scheme["outline"]), stroke_width=m.grid)
        nodes.append(d.axes)
        outline = tuple(scheme["outline"])
        for bar in plan.bars:
            d.bars.append(create("box", position="absolute", x=bar.x, y=bar.y, width=bar.w, height=bar.h, corner_radius=min(2.0, bar.w / 2, bar.h / 2), fill=tuple(colors[bar.series]),
                                 stroke_color=outline, stroke_width=m.grid, hit_testable=False, a11y_hidden=True))
        nodes.extend(d.bars)
        value_font = {**font, "font_size": m.tick}
        for k, (x, y, text, inside) in plan.labels.items():
            d.values.append(create("text", text=text, position="absolute", x=x, y=y, fill=tuple(scheme["surface" if inside else "on_surface"]), hit_testable=False, a11y_hidden=True, **value_font))
        nodes.extend(d.values)
        ink = tuple(scheme["on_surface_variant"])
        for pixel, text in plan.value_ticks:
            label_w, label_h = measure(text)
            if plan.horizontal:
                d.x_labels.append(create("text", text=text, position="absolute", x=_clamp(pixel - label_w / 2, 0.0, max(0.0, w - label_w)), y=area.bottom + m.gap, fill=ink, hit_testable=False,
                                         a11y_hidden=True, **font))
            else:
                d.y_labels.append(create("text", text=text, position="absolute", x=area.x - m.gap - label_w, y=pixel - label_h / 2, fill=ink, hit_testable=False, a11y_hidden=True, **font))
        for pixel, text in plan.category_ticks:
            label_w, label_h = measure(text)
            if plan.horizontal:
                d.y_labels.append(create("text", text=text, position="absolute", x=area.x - m.gap - label_w, y=pixel - label_h / 2, fill=ink, hit_testable=False, a11y_hidden=True, **font))
            else:
                d.x_labels.append(create("text", text=text, position="absolute", x=_clamp(pixel - label_w / 2, 0.0, max(0.0, w - label_w)), y=area.bottom + m.gap, fill=ink, hit_testable=False,
                                         a11y_hidden=True, **font))
        nodes.extend(d.y_labels + d.x_labels)
        d.cursor = create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, corner_radius=2.0, stroke_color=tuple(scheme["on_surface"]), stroke_width=2.0, visible=False,
                          hit_testable=False, a11y_hidden=True)
        d.anchor = create("box", position="absolute", x=0.0, y=0.0, width=1.0, height=1.0, visible=False, hit_testable=False, a11y_hidden=True)
        nodes.extend([d.cursor, d.anchor])
        return nodes

    def _start_draw_in(self, p: Any) -> None:
        """The first time the chart is shown with a size, each bar grows from the baseline of the value axis; at once under reduced motion."""
        if self.animated:
            return
        self.animated = True
        plan = self.plan
        ms = motion.duration(self.view.window, GROW_MS)
        if plan is None or p.animate is False or not ms:
            return
        easing = Theme.easing("emphasized_decelerate")
        for node, bar in zip(self.drawn.bars, plan.bars):
            if plan.horizontal:
                node.set(x=plan.baseline, width=0.0)
                node.animate("x", bar.x, ms, easing=easing)
                node.animate("width", bar.w, ms, easing=easing)
            else:
                node.set(y=plan.baseline, height=0.0)
                node.animate("y", bar.y, ms, easing=easing)
                node.animate("height", bar.h, ms, easing=easing)
        for node in self.drawn.values:
            node.set(opacity=0.0)
            node.animate("opacity", 1.0, ms, easing=easing)

    # -- the cursor and its tooltip -----------------------------------------------------------------------------------------------

    def _restore_cursor(self) -> None:
        plan = self.plan
        if self.cursor is not None and plan is not None and self.cursor in plan.index:
            self._place_bar(self.cursor, announce=False)
        elif self.cursor is not None:
            self._clear_cursor()

    def _place_bar(self, key: tuple[int, int], announce: bool) -> None:
        plan, d = self.plan, self.drawn
        if plan is None or d.cursor is None or key not in plan.index:
            return
        bar = plan.bars[plan.index[key]]
        d.cursor.set(x=bar.x - 1.0, y=bar.y - 1.0, width=bar.w + 2.0, height=bar.h + 2.0, visible=True)
        anchor_x, anchor_y = plan.anchor(bar)
        d.anchor.set(x=anchor_x, y=anchor_y, visible=True)
        self.cursor = key
        line, category = plan.lines[bar.series], plan.categories[bar.category]
        value = self._value_text(bar.value)
        self._hide_tip()
        self._open_tip([category, T("{name}: {value}", name=line.name, value=value)])
        if announce:
            self.inst.state["said"].set(T("{name}: {value} at {x}", name=line.name, value=value, x=category))

    def _clear_cursor(self) -> None:
        self.cursor = None
        self._hide_tip()
        for node in (self.drawn.cursor, self.drawn.anchor):
            if node is not None:
                node.set(visible=False)

    # -- events -------------------------------------------------------------------------------------------------------------------

    def moved(self, event: Any) -> None:
        self.hovering = True
        plan, x, y = self.plan, self._plot_x(event), getattr(event, "y", None)
        if plan is None or x is None or y is None:
            return
        found = bar_at(plan, x, float(y))
        if found is None:
            if not self.focused:
                self._clear_cursor()
            return
        bar = plan.bars[found]
        if (bar.series, bar.category) != self.cursor:
            self._place_bar((bar.series, bar.category), announce=False)

    def key_down(self, event: Any) -> None:
        plan = self.plan
        if event.target != self.node or plan is None or event.ctrl or event.alt or event.meta:
            return
        key = str(event.key)
        if key == "escape":
            if self.cursor is not None:
                self._clear_cursor()
                event.stop()
            return
        if key in ("enter", "space") and self.cursor is not None:
            self._choose(self.cursor)
            event.stop()
            return
        move = _BAR_KEYS[plan.horizontal].get(key)
        target = None if move is None else bar_walk(plan, self.cursor, move)
        if target is None:
            return
        self._place_bar(target, announce=True)
        event.stop()

    def clicked(self, event: Any) -> None:
        """A click chooses the bar nearest it. (A click with no position is the engine's activation by Enter or Space, which `key_down` has taken.)"""
        plan, x, y = self.plan, self._plot_x(event), getattr(event, "y", None)
        if plan is None or x is None or y is None:
            return
        found = bar_at(plan, x, float(y))
        if found is not None:
            bar = plan.bars[found]
            self._place_bar((bar.series, bar.category), announce=False)
            self._choose((bar.series, bar.category))

    def _choose(self, key: tuple[int, int]) -> None:  # type: ignore[override]
        plan = self.plan
        handler = _held(_identity(self.inst).scope, "on_select")
        if plan is None or key not in plan.index or not callable(handler):
            return
        bar = plan.bars[plan.index[key]]
        line = plan.lines[bar.series]
        handler(SimpleNamespace(series=line.index, index=bar.category, name=line.name, value=bar.value, category=plan.categories[bar.category]))


class _Gauge(_Chart):
    """What one Gauge keeps between builds: the dial drawn and the fraction of it that is on the screen, so a new value moves from where the last one was."""

    def __init__(self, view: Any, inst_id: str, widget: str) -> None:
        super().__init__(view, inst_id, widget)
        self.shown = 0.0
        self._reset_drawn()

    def _reset_drawn(self) -> None:
        self.drawn = SimpleNamespace(track=[], arc=None, value=None, caption=None, ends=[])

    def _follow(self) -> None:
        inst = self.inst
        p = SimpleNamespace(**{name: self._param(name) for name in ("value", "least", "most", "zones", "unit", "label", "animate", "density")})
        p.size = (float(inst.state["w"].get() or 0.0), float(inst.state["h"].get() or 0.0))
        p.zones = read_zones(p.zones)
        least, most = _float(p.least), _float(p.most)
        if least is not None and most is not None and not most > least:
            raise ValueError(f"Most ({most}) must be above Least ({least})")
        self.params = p
        self.view.timers.after(0, self.refresh, f"chart:{self.inst_id}")

    def refresh(self) -> None:
        """Draws the dial again from what the view says now, and moves the arc from the fraction it showed to the new one."""
        inst, view = self.inst, self.view
        if inst is None or inst.disposed or view.handle.closed or inst.id not in view._built.nodes:
            return
        plot = view._built.nodes.get(f"{inst.id}.plot")
        if plot is None:
            return
        p = self.params
        width, height = p.size
        scheme = view._scheme or tokens.BASELINE
        level = p.density if p.density in tokens.DENSITY_LEVELS else "default"
        m = metrics_for(level)
        font = {**view._tip_text("label_small"), "font_size": m.tick}
        host = self._ensure(plot, "host", (max(width, 0.0), max(height, 0.0)))
        self.plot = plot
        old = host.children()
        least, most = _float(p.least), _float(p.most)
        plan = None
        if width > 0 and height > 0:
            plan = plan_gauge(_float(p.value), 0.0 if least is None else least, 100.0 if most is None else most, p.zones, p.unit, width, height, m,
                              tokens.density_token(level, "gauge_thickness"), self._measure(font))
        self.plan = plan
        nodes = self._paint(plan, scheme, font, p) if plan is not None else []
        if plan is None:
            self._reset_drawn()
        host.set_children(nodes)
        for gone in old:
            gone.destroy()
        if plan is not None:
            self._move(plan.geometry.fraction, p)

    def _paint(self, plan: GaugePlan, scheme: Mapping[str, Any], font: Mapping[str, Any], p: Any) -> list[Any]:  # type: ignore[override]
        create = self.view.window.create
        self._reset_drawn()
        d = self.drawn
        w, h = plan.width, plan.height
        roles = dict(scheme)

        def stroke(color: Any, **extra: Any) -> Any:
            return create("path", data=plan.geometry.arc, view_box=(0.0, 0.0, w, h), position="absolute", x=0.0, y=0.0, width=w, height=h, fill=_CLEAR, stroke_color=tuple(color),
                          stroke_width=plan.thickness, stroke_cap="butt", hit_testable=False, a11y_hidden=True, **extra)
        nodes: list[Any] = []
        if plan.zones:
            for start, end, color in plan.zones:
                r, g, b, _ = tokens.resolve_color(color, roles)
                d.track.append(stroke((r, g, b, 72), trim_start=start, trim_end=end))
        else:
            d.track.append(stroke(scheme["outline_variant"], trim_start=0.0, trim_end=1.0))
        d.arc = stroke(tokens.resolve_color(plan.color, roles), trim_start=0.0, trim_end=plan.geometry.fraction)
        nodes.extend([*d.track, d.arc])
        inner = 1.8 * (plan.radius - plan.thickness)
        size = max(12.0, plan.radius * 0.42)
        value_font = {**self.view._tip_text("headline_small"), "font_size": size}
        value_w, value_h = self._measure(value_font)(plan.value_text)
        while value_w > inner and size > 10.0:
            size *= 0.9
            value_font = {**value_font, "font_size": size}
            value_w, value_h = self._measure(value_font)(plan.value_text)
        caption = str(p.label) if p.label else ""
        caption_font = {**self.view._tip_text("label_medium")}
        caption_w, caption_h = self._measure(caption_font)(caption) if caption else (0.0, 0.0)
        top = plan.cy - (value_h + (caption_h + 2.0 if caption else 0.0)) / 2
        d.value = create("text", text=plan.value_text, position="absolute", x=plan.cx - value_w / 2, y=top, fill=tuple(scheme["on_surface"]), hit_testable=False, a11y_hidden=True, **value_font)
        nodes.append(d.value)
        if caption:
            d.caption = create("text", text=caption, position="absolute", x=plan.cx - caption_w / 2, y=top + value_h + 2.0, fill=tuple(scheme["on_surface_variant"]), hit_testable=False,
                               a11y_hidden=True, **caption_font)
            nodes.append(d.caption)
        measure = self._measure(font)
        for (x, _), text in zip(plan.ends, (plan.min_text, plan.max_text)):
            label_w, _ = measure(text)
            d.ends.append(create("text", text=text, position="absolute", x=_clamp(x - label_w / 2, 0.0, max(0.0, w - label_w)), y=plan.cy + plan.radius * _BELOW + 2.0,
                                 fill=tuple(scheme["on_surface_variant"]), hit_testable=False, a11y_hidden=True, **font))
        nodes.extend(d.ends)
        return nodes

    def _move(self, target: float, p: Any) -> None:
        """The arc goes from the fraction it showed (nothing, the first time) to `target`; at once under reduced motion and with `Animate: false`."""
        arc = self.drawn.arc
        start, self.shown, first = self.shown, target, not self.animated
        self.animated = True
        ms = 0 if p.animate is False else motion.duration(self.view.window, TWEEN_MS)
        if first:
            start = 0.0
        if not ms or start == target:
            return
        arc.set(trim_end=start)
        arc.animate("trim_end", target, ms, easing=Theme.easing("standard"))


_CLASSES: dict[str, Callable[[Any, str, str], _Chart]] = {"line": _Chart, "sparkline": _Chart, "bar": _BarChart, "gauge": _Gauge}


def wire(view: Any) -> None:
    """After each build, for every LineChart and Sparkline: follows what it says (data, options, size) and draws it, and hears the pointer and the keys of a LineChart."""
    held = _controllers(view)
    live = set()
    for inst in _charts(view):
        live.add(inst.id)
        ctl = held.get(inst.id)
        if ctl is None:
            ctl = held[inst.id] = _CLASSES[WIDGETS[_identity(inst).widget]](view, inst.id, _identity(inst).widget)
        ctl.inst, ctl.node = inst, view._built.outer[inst.id]
        plot, legend = view._built.nodes.get(f"{inst.id}.plot"), view._built.nodes.get(f"{inst.id}.legend")
        rebuilt = plot is not ctl.plot and plot is not None
        ctl.plot, ctl.legend = plot, legend
        if ctl.interactive and plot is not None:
            for node, event, fn in ((plot, "pointer_move", ctl.moved), (plot, "pointer_leave", ctl.left), (plot, "click", ctl.clicked), (ctl.node, "key_down", ctl.key_down),
                                    (ctl.node, "focus", ctl.focus_in), (ctl.node, "unfocus", ctl.focus_out)):
                view._handler_undos.append(view._listen(node, event, fn))
        if ctl.effect is None:
            ctl.effect = Effect(ctl._follow)
        elif rebuilt or (ctl.host is not None and ctl.host.parent() != plot) or (legend is not None and (ctl.legend_host is None or ctl.legend_host.parent() != legend)):
            view.timers.after(0, ctl.refresh, f"chart:{inst.id}")
    for gone in [i for i in held if i not in live]:
        held.pop(gone).close()


def close(view: Any) -> None:
    """Drops what each chart keeps (the view is closing)."""
    for ctl in _controllers(view).values():
        ctl.close()
    _controllers(view).clear()


def retheme(view: Any) -> None:
    """The scheme changed: draws each chart again in the new colors."""
    for ctl in _controllers(view).values():
        view.timers.after(0, ctl.refresh, f"chart:{ctl.inst_id}")


def _float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _whole(value: Any, default: int) -> int:
    number = _float(value)
    return default if number is None or number < 4 else int(number)
