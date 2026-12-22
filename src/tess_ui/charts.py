"""The core of the charts, with no window and no engine: nice ticks, scales and the plot area, the geometry of lines, areas, bars and gauges as SVG path data and
rectangles, point decimation for long series, the generated description of a chart, and the series palette.

Everything here is a pure function of its input, so a chart's numbers can be tested without drawing. Pixel coordinates grow right and down, as in the engine.
A gap in a series is `None` or NaN: a line breaks there and a bar is left out."""

from __future__ import annotations

import datetime
import math
from bisect import bisect_left
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, NamedTuple

from .i18n import translate

__all__ = [
    "nice_ticks", "format_tick", "time_ticks", "Scale", "PlotArea", "ChartGeometry", "Bar", "Gauge", "decimate", "gap_runs", "describe", "palette", "series_style",
]

_min, _max = min, max

_STEPS = (1, 2, 5)


def _is_gap(v: Any) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _finite(v: Any, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"{what} must be a number, not {v!r}")
    if not math.isfinite(v):
        raise ValueError(f"{what} must be finite, not {v!r}")
    return float(v)


# -- ticks ---------------------------------------------------------------------------------------------------------------------


def _decimal(v: float) -> Decimal:
    return Decimal(repr(v))


def nice_ticks(lo: float, hi: float, target: int = 5) -> tuple[list[float], float, float, float]:
    """`(tick_values, nice_lo, nice_hi, step)` for the range `lo` to `hi`: steps of 1, 2 or 5 times a power of ten, with about `target` ticks, the first at or below `lo`
    and the last at or above `hi`. The values are the nearest doubles of exact decimals (`0.3`, not `0.30000000000000004`). Inverted bounds are swapped, equal bounds are
    widened around the value, and NaN or infinity raises `ValueError`."""
    lo, hi = _finite(lo, "lo"), _finite(hi, "hi")
    if isinstance(target, bool) or not isinstance(target, int) or target < 2:
        raise ValueError(f"target must be an integer of at least 2, not {target!r}")
    if lo > hi:
        lo, hi = hi, lo
    if lo == hi:
        if lo == 0:
            lo, hi = -1.0, 1.0
        else:
            pad = abs(lo) * 0.1
            lo, hi = lo - pad, hi + pad
    dlo, dhi = _decimal(lo), _decimal(hi)
    span = dhi - dlo
    exp0 = (span / (target - 1)).adjusted()
    best = None
    for exp in range(exp0 - 1, exp0 + 2):
        for mant in _STEPS:
            step = Decimal(mant).scaleb(exp)
            klo = int((dlo / step).to_integral_value(rounding="ROUND_FLOOR"))
            khi = int((dhi / step).to_integral_value(rounding="ROUND_CEILING"))
            count = khi - klo + 1
            key = (abs(count - target), (khi - klo) * step)
            if best is None or key < best[0]:
                best = (key, step, klo, khi)
    assert best is not None
    _, step, klo, khi = best
    values = [float(step * k) for k in range(klo, khi + 1)]
    return values, values[0], values[-1], float(step)


def format_tick(value: float, step: float) -> str:
    """The text of a tick: `value` with as many decimals as `step` needs (step 0.5 gives `2.5`, step 20 gives `40`), grouped by thousands."""
    from .tel import _format_number
    value = _finite(value, "value")
    exponent = _decimal(_finite(step, "step")).normalize().as_tuple().exponent
    decimals = max(0, -int(exponent))
    text = _format_number(value, decimals)
    if text.startswith("-") and not any(c in "123456789" for c in text):
        text = text[1:]
    return text


def _day_number(v: Any) -> int:
    if isinstance(v, str):
        try:
            return datetime.date.fromisoformat(v).toordinal() - _EPOCH
        except ValueError:
            raise ValueError(f"{v!r} is not a date written year-month-day (2026-10-09)") from None
    return int(math.floor(_finite(v, "day")))


_EPOCH = datetime.date(1970, 1, 1).toordinal()
_TIME_STEPS = [("day", 1), ("day", 2), ("day", 7), ("day", 14), ("month", 1), ("month", 3), ("month", 6), ("year", 1), ("year", 2), ("year", 5)]


def _date_of(day: int) -> datetime.date:
    return datetime.date.fromordinal(day + _EPOCH)


def _time_candidates(first: int, last: int, unit: str, step: int) -> list[int]:
    out: list[int] = []
    if unit == "day":
        # Weeks start on a Monday (1970-01-05 is day 4); days align on the day number.
        offset = 4 if step % 7 == 0 else 0
        day = first + ((offset - first) % step)
        while day <= last:
            out.append(day)
            day += step
        return out
    d = _date_of(first)
    months = d.year * 12 + d.month - 1
    if unit == "month":
        months += (-months) % step
        if _date_of_month(months) < first:
            months += step
    else:
        year = d.year + ((-d.year) % step)
        months = year * 12
        if _date_of_month(months) < first:
            months += 12 * step
    stride = step if unit == "month" else 12 * step
    while True:
        if months // 12 > 9999:
            break
        day = _date_of_month(months)
        if day > last:
            break
        out.append(day)
        months += stride
    return out


def _date_of_month(months: int) -> int:
    return datetime.date(months // 12, months % 12 + 1, 1).toordinal() - _EPOCH


def time_ticks(lo: Any, hi: Any, target: int = 5) -> list[tuple[int, str]]:
    """Ticks for a time axis: `(day_number, label)` pairs inside `lo` to `hi`, each bound an ISO date (`2026-03-01`) or a day number (days since 1970-01-01). The step is
    1, 2, 7 or 14 days (weeks start on a Monday), 1, 3 or 6 months, or 1, 2, 5, 10, 20, 50... years, whichever gives the count nearest `target`. Labels are `year-month-day`,
    `year-month` or `year`. Inverted bounds are swapped; a bad date or NaN raises `ValueError`."""
    a, b = _day_number(lo), _day_number(hi)
    if a > b:
        a, b = b, a
    if isinstance(target, bool) or not isinstance(target, int) or target < 2:
        raise ValueError(f"target must be an integer of at least 2, not {target!r}")
    if not (_day_number("0001-01-01") <= a and b <= _day_number("9999-12-31")):
        raise ValueError("a time axis covers the years 1 to 9999")
    years = (b - a) / 365.25
    steps = list(_TIME_STEPS)
    scale = 10
    while scale <= max(10, years):
        steps += [("year", scale), ("year", 2 * scale), ("year", 5 * scale)]
        scale *= 10
    best: tuple[tuple[int, int], str, int, list[int]] | None = None
    for unit, step in steps:
        ticks = _time_candidates(a, b, unit, step)
        key = (abs(len(ticks) - target), -step if unit == "day" else 0)
        if ticks and (best is None or key < best[0]):
            best = (key, unit, step, ticks)
    if best is None:
        # Nothing aligned inside the range: the bounds themselves.
        ticks, unit = sorted({a, b}), "day"
    else:
        _, unit, _, ticks = best
    out = []
    for day in ticks:
        d = _date_of(day)
        out.append((day, f"{d.year:04d}" if unit == "year" else f"{d.year:04d}-{d.month:02d}" if unit == "month" else d.isoformat()))
    return out


# -- scales and the plot area ----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Scale:
    """A linear map from a data range to a pixel range: `Scale(0, 100, 10, 210)` puts 50 at pixel 110. With `inverted` the pixel range runs the other way, so for a
    y axis (`Scale(0, 100, top, bottom, inverted=True)`) the larger value is the higher one. A domain with equal ends maps every value to the middle."""

    domain_lo: float
    domain_hi: float
    range_lo: float
    range_hi: float
    inverted: bool = False

    def to_pixel(self, value: float, clip: bool = False) -> float:
        """The pixel of `value`; with `clip` the result stays inside the pixel range."""
        span = self.domain_hi - self.domain_lo
        t = 0.5 if span == 0 else (value - self.domain_lo) / span
        if clip:
            t = min(1.0, max(0.0, t))
        if self.inverted:
            t = 1.0 - t
        return self.range_lo + t * (self.range_hi - self.range_lo)

    def from_pixel(self, pixel: float) -> float:
        """The value at `pixel` (the inverse of `to_pixel` without clipping)."""
        extent = self.range_hi - self.range_lo
        t = 0.5 if extent == 0 else (pixel - self.range_lo) / extent
        if self.inverted:
            t = 1.0 - t
        return self.domain_lo + t * (self.domain_hi - self.domain_lo)

    @property
    def pixel_lo(self) -> float:
        """The smaller end of the pixel range."""
        return min(self.range_lo, self.range_hi)

    @property
    def pixel_hi(self) -> float:
        """The larger end of the pixel range."""
        return max(self.range_lo, self.range_hi)


@dataclass(frozen=True)
class PlotArea:
    """The rectangle inside a chart box that holds the plot: `PlotArea.of(400, 200, padding=(40, 8, 8, 24))` is `x=40, y=8, w=352, h=168`. `padding` is one number or
    `(left, top, right, bottom)`; the width and height never go below 0."""

    x: float
    y: float
    w: float
    h: float

    @classmethod
    def of(cls, width: float, height: float, padding: float | Sequence[float] = 0) -> PlotArea:
        """The plot area of a `width` by `height` box inside `padding`."""
        left, top, right, bottom = (padding,) * 4 if isinstance(padding, (int, float)) else tuple(padding)
        return cls(float(left), float(top), max(0.0, width - left - right), max(0.0, height - top - bottom))

    @property
    def right(self) -> float:
        """The x of the right edge."""
        return self.x + self.w

    @property
    def bottom(self) -> float:
        """The y of the bottom edge."""
        return self.y + self.h

    def scales(self, x_domain: tuple[float, float], y_domain: tuple[float, float]) -> tuple[Scale, Scale]:
        """`(x scale, y scale)` over this area; the y scale is inverted."""
        return Scale(x_domain[0], x_domain[1], self.x, self.right), Scale(y_domain[0], y_domain[1], self.y, self.bottom, inverted=True)


# -- geometry ------------------------------------------------------------------------------------------------------------------


def _n(v: float) -> str:
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class Bar(NamedTuple):
    """One bar: the series and the category (both indexes), its rectangle in pixels and the value it shows."""

    series: int
    category: int
    x: float
    y: float
    w: float
    h: float
    value: float


class Gauge(NamedTuple):
    """A gauge's geometry: `track` (the whole arc) and `fill` (from the start to the value, empty at the minimum) as path data of filled shapes, the value's `angle` in degrees
    (0 at the top, clockwise), its `fraction` of the range, the `needle` line `(x1, y1, x2, y2)` from the center to the middle of the arc's thickness, and `arc`, the open
    path along the middle of the thickness over the whole sweep: stroked as wide as the thickness and trimmed to a fraction, it draws the track or the fill, and the
    engine can animate the trim."""

    track: str
    fill: str
    angle: float
    fraction: float
    needle: tuple[float, float, float, float]
    arc: str


def gap_runs(xs: Sequence[float], ys: Sequence[Any]) -> list[tuple[list[float], list[float]]]:
    """Splits a series at its gaps (`None` or NaN in `ys`) into runs of points with values."""
    if len(xs) != len(ys):
        raise ValueError(f"xs has {len(xs)} values and ys has {len(ys)}")
    runs: list[tuple[list[float], list[float]]] = []
    cx: list[float] = []
    cy: list[float] = []
    for x, y in zip(xs, ys):
        if _is_gap(y):
            if cx:
                runs.append((cx, cy))
                cx, cy = [], []
        else:
            cx.append(x)
            cy.append(y)
    if cx:
        runs.append((cx, cy))
    return runs


def _runs_of(points: Sequence[Any]) -> list[list[tuple[float, float]]]:
    runs: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    for p in points:
        if p is None or _is_gap(p[0]) or _is_gap(p[1]):
            if current:
                runs.append(current)
                current = []
        else:
            current.append((p[0], p[1]))
    if current:
        runs.append(current)
    return runs


def _segments(run: list[tuple[float, float]], smooth: bool) -> str:
    """The `L` or `C` commands that follow the `M` of a run."""
    if len(run) < 2:
        return ""
    if smooth and len(run) > 2 and all(b[0] > a[0] for a, b in zip(run, run[1:])):
        n = len(run)
        dx = [run[i + 1][0] - run[i][0] for i in range(n - 1)]
        slope = [(run[i + 1][1] - run[i][1]) / dx[i] for i in range(n - 1)]
        m = [0.0] * n
        m[0], m[-1] = slope[0], slope[-1]
        for i in range(1, n - 1):
            if slope[i - 1] * slope[i] > 0:
                w1, w2 = 2 * dx[i] + dx[i - 1], dx[i] + 2 * dx[i - 1]
                m[i] = (w1 + w2) / (w1 / slope[i - 1] + w2 / slope[i])
        for i in range(n - 1):
            if slope[i] == 0:
                m[i] = m[i + 1] = 0.0
        out = []
        for i in range(n - 1):
            (x0, y0), (x1, y1) = run[i], run[i + 1]
            h = dx[i] / 3
            out.append(f"C{_n(x0 + h)} {_n(y0 + m[i] * h)} {_n(x1 - h)} {_n(y1 - m[i + 1] * h)} {_n(x1)} {_n(y1)}")
        return "".join(out)
    return "".join(f"L{_n(x)} {_n(y)}" for x, y in run[1:])


class ChartGeometry:
    """Data to pixels: the points of a line, the path data of lines and areas, the rectangles of bars, the arcs of a gauge and the nearest point to a pointer. Every
    method is static and deterministic; nothing is drawn."""

    @staticmethod
    def line_points(values: Sequence[Any], scales: tuple[Scale, Scale], xs: Sequence[float] | None = None) -> list[tuple[float, float] | None]:
        """The pixel points of a series: `values` against `xs` (the index when omitted). A gap value gives `None`; a point whose x lies outside the x scale's domain is left
        out; a y outside the domain is clipped to the plot's edge. An empty series gives `[]`."""
        sx, sy = scales
        if xs is not None and len(xs) != len(values):
            raise ValueError(f"xs has {len(xs)} values and the series has {len(values)}")
        lo, hi = sorted((sx.domain_lo, sx.domain_hi))
        out: list[tuple[float, float] | None] = []
        for i, v in enumerate(values):
            x = i if xs is None else xs[i]
            if _is_gap(v) or _is_gap(x) or not math.isfinite(v) or not math.isfinite(x):
                out.append(None)
            elif lo <= x <= hi:
                out.append((sx.to_pixel(x), sy.to_pixel(v, clip=True)))
        return out

    @staticmethod
    def line_path_data(points: Sequence[Any], smooth: bool = False) -> str:
        """SVG path data through `points`; each gap starts a new `M`. `smooth` joins runs of three or more points whose x increase with monotone cubic curves (no
        overshoot above or below the data). A single point is just `M x y`; no points give an empty string."""
        return "".join(f"M{_n(run[0][0])} {_n(run[0][1])}{_segments(run, smooth)}" for run in _runs_of(points))

    @staticmethod
    def area_path_data(points: Sequence[Any], baseline: float, smooth: bool = False) -> str:
        """SVG path data of the filled area between the line through `points` and the pixel row `baseline`; each run of points is its own closed shape."""
        parts = []
        for run in _runs_of(points):
            (x0, y0), (x1, _) = run[0], run[-1]
            parts.append(f"M{_n(x0)} {_n(baseline)}L{_n(x0)} {_n(y0)}{_segments(run, smooth)}L{_n(x1)} {_n(baseline)}Z")
        return "".join(parts)

    @staticmethod
    def bar_rects(values: Sequence[Sequence[Any]], categories: Sequence[Any], scales: tuple[Scale, Scale], mode: str = "grouped", gap: float = 0.2,
                  orientation: str = "vertical") -> list[Bar]:
        """The bars of `values` (one list per series, one value per category). The category axis's pixel range is split into one band per category and `gap` (0 to 1) is
        the share of a band left empty between groups. `grouped` puts the series side by side; `stacked` piles them, positive values out from zero and negative ones the
        other way. `vertical` bars stand on the x axis: the x scale is the category axis (left to right) and the y scale gives the heights. `horizontal` bars lie along
        the y axis: the y scale is the category axis (the first category at the smaller pixel, so at the top) and the x scale gives the lengths. The bars are clipped to the
        value scale's pixel range, and a gap value has no bar. Returns `Bar`s ordered by category, then series."""
        if mode not in ("grouped", "stacked"):
            raise ValueError(f"mode must be 'grouped' or 'stacked', not {mode!r}")
        if orientation not in ("vertical", "horizontal"):
            raise ValueError(f"orientation must be 'vertical' or 'horizontal', not {orientation!r}")
        if not 0 <= gap < 1:
            raise ValueError(f"gap must be at least 0 and below 1, not {gap!r}")
        horizontal = orientation == "horizontal"
        value_scale, category_scale = (scales[0], scales[1]) if horizontal else (scales[1], scales[0])
        n = len(categories)
        for row in values:
            if len(row) != n:
                raise ValueError(f"a series has {len(row)} values for {n} categories")
        if n == 0 or not values:
            return []
        c0 = category_scale.pixel_lo
        band = (category_scale.pixel_hi - c0) / n
        group = band * (1 - gap)
        low, high = value_scale.pixel_lo, value_scale.pixel_hi
        base = value_scale.to_pixel(0.0, clip=True)
        bars: list[Bar] = []
        for i in range(n):
            start = c0 + i * band + (band - group) / 2
            pos = neg = 0.0
            for s, row in enumerate(values):
                v = row[i]
                if _is_gap(v) or not math.isfinite(v):
                    continue
                if mode == "grouped":
                    thick = group / len(values)
                    at = start + s * thick
                    a, b = base, value_scale.to_pixel(v, clip=True)
                else:
                    thick, at = group, start
                    if v >= 0:
                        a, b = value_scale.to_pixel(pos, clip=True), value_scale.to_pixel(pos + v, clip=True)
                        pos += v
                    else:
                        a, b = value_scale.to_pixel(neg, clip=True), value_scale.to_pixel(neg + v, clip=True)
                        neg += v
                lo = min(max(min(a, b), low), high)
                extent = abs(b - a)
                bars.append(Bar(s, i, lo, at, extent, thick, v) if horizontal else Bar(s, i, at, lo, thick, extent, v))
        return bars

    @staticmethod
    def gauge_arc(value: float, min: float, max: float, start_deg: float, end_deg: float, radius: float, thickness: float, cx: float = 0.0, cy: float = 0.0) -> Gauge:
        """The arc of a gauge centered at `(cx, cy)` from `start_deg` to `end_deg` (0 degrees is the top, angles grow clockwise; a three-quarter dial is -135 to 135), its
        outer `radius` and `thickness`. `value` is clipped to `min`..`max`; a NaN value counts as `min`. The sweep stays under 360 degrees."""
        if not max > min:
            raise ValueError("max must be above min")
        if not (radius > 0 and 0 < thickness <= radius):
            raise ValueError("radius must be above 0 and thickness within 0 and the radius")
        span = end_deg - start_deg
        if abs(span) >= 360:
            span = math.copysign(359.99, span)
        t = 0.0 if _is_gap(value) else _min(1.0, _max(0.0, (value - min) / (max - min)))
        angle = start_deg + t * span
        inner = radius - thickness
        needle_r = radius - thickness / 2

        def at(r: float, deg: float) -> str:
            a = math.radians(deg)
            return f"{_n(cx + r * math.sin(a))} {_n(cy - r * math.cos(a))}"

        def sector(a0: float, a1: float) -> str:
            sweep = a1 - a0
            large = int(abs(sweep) > 180)
            direction = int(sweep > 0)
            parts = [f"M{at(radius, a0)}A{_n(radius)} {_n(radius)} 0 {large} {direction} {at(radius, a1)}"]
            if inner > 0:
                parts.append(f"L{at(inner, a1)}A{_n(inner)} {_n(inner)} 0 {large} {1 - direction} {at(inner, a0)}Z")
            else:
                parts.append(f"L{_n(cx)} {_n(cy)}Z")
            return "".join(parts)

        a = math.radians(angle)
        needle = (cx, cy, cx + needle_r * math.sin(a), cy - needle_r * math.cos(a))
        middle = f"M{at(needle_r, start_deg)}A{_n(needle_r)} {_n(needle_r)} 0 {int(abs(span) > 180)} {int(span > 0)} {at(needle_r, start_deg + span)}"
        return Gauge(sector(start_deg, start_deg + span), "" if t == 0 else sector(start_deg, angle), angle, t, needle, middle)

    @staticmethod
    def nearest_point(points: Sequence[Any], x: float) -> int | None:
        """The index of the point whose x is nearest to `x` (the earlier one on a tie), by binary search: `points` are `(x, y)` pairs in ascending x, with `None` for
        gaps (a gap is never returned). `None` when there is no point."""
        n = len(points)

        def valid(i: int) -> bool:
            return points[i] is not None

        def key(i: int) -> float:
            while i < n and not valid(i):
                i += 1
            return points[i][0] if i < n else math.inf

        idx = bisect_left(range(n), x, key=key)
        after = idx
        while after < n and not valid(after):
            after += 1
        before = idx - 1
        while before >= 0 and not valid(before):
            before -= 1
        if after >= n:
            return before if before >= 0 else None
        if before < 0:
            return after
        return before if x - points[before][0] <= points[after][0] - x else after


# -- decimation ----------------------------------------------------------------------------------------------------------------


def decimate(xs: Sequence[float], ys: Sequence[float], columns: int) -> tuple[list[float], list[float]]:
    """Reduces a long series to what shows at `columns` pixels of width: the first and last point and, in each of `columns` equal slices of the x range, the lowest
    and the highest point, kept in their original order, so no peak or dip is lost. The result has at most `2 * columns + 2` points. `xs` must not decrease and `ys`
    must have no gaps (`gap_runs` splits a series first). A series that is already short enough is returned as it is."""
    n = len(xs)
    if len(ys) != n:
        raise ValueError(f"xs has {n} values and ys has {len(ys)}")
    if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
        raise ValueError(f"columns must be a positive integer, not {columns!r}")
    if n <= 2 * columns + 2:
        return list(xs), list(ys)
    x0, x1 = xs[0], xs[-1]
    if not x1 >= x0:
        raise ValueError("xs must not decrease")
    if x1 == x0:
        return [xs[0], xs[-1]], [ys[0], ys[-1]]
    scale = columns / (x1 - x0)
    keep: list[int] = [0]
    last = columns - 1
    col = -1
    lo_i = hi_i = 0
    lo_v = hi_v = 0.0
    for i in range(n):
        y = ys[i]
        if y != y:
            raise ValueError("ys must have no gaps; split the series with gap_runs")
        c = int((xs[i] - x0) * scale)
        if c > last:
            c = last
        if c != col:
            if col >= 0:
                keep.extend(sorted({lo_i, hi_i}))
            col, lo_i, hi_i, lo_v, hi_v = c, i, i, y, y
        elif y < lo_v:
            lo_i, lo_v = i, y
        elif y > hi_v:
            hi_i, hi_v = i, y
    keep.extend(sorted({lo_i, hi_i}))
    keep.append(n - 1)
    # Each slice's pair is in index order and the slices are in x order; drop a repeat of the first or last point.
    out: list[int] = []
    prev = -1
    for i in keep:
        if i > prev:
            out.append(i)
            prev = i
    return [xs[i] for i in out], [ys[i] for i in out]


# -- description ---------------------------------------------------------------------------------------------------------------


def _number(v: float) -> str:
    from .tel import _format_number
    if v == round(v):
        return _format_number(v, 0)
    mag = math.floor(math.log10(abs(v)))
    return _format_number(v, min(6, max(0, 2 - mag)))


_KINDS = {"line": "Line chart", "area": "Area chart", "bar": "Bar chart", "sparkline": "Sparkline", "gauge": "Gauge"}


def _finite_numbers(raw: Sequence[Any]) -> list[float]:
    """The values of `raw` that are not gaps and are finite, as floats. A list of plain floats and whole numbers is checked with one `sum` instead of a test for each value."""
    if set(map(type, raw)) <= {float, int}:
        values = list(map(float, raw))
        if math.isfinite(sum(values)):
            return values
    return [float(v) for v in raw if not _is_gap(v) and math.isfinite(v)]


def describe(kind: str, series: Sequence[Mapping[str, Any]], unit: str = "", limit: int = 3) -> str:
    """A sentence or two a screen reader can say for a chart: `Line chart, 3 series. CPU rises from 12 to 80 percent.` `kind` is `line`, `area`, `bar`, `sparkline` or
    `gauge`; each entry of `series` is `{"name": ..., "values": [...]}` (gaps are ignored); `unit` is the word after the last value (`percent`). The first `limit` series
    are described, with the lowest and highest values when they are not the first and last. Every word goes through `i18n.translate`, so the text follows the locale."""
    if kind not in _KINDS:
        raise ValueError(f"unknown chart kind {kind!r}; use one of {', '.join(_KINDS)}")
    head_name = translate(_KINDS[kind])
    count = len(series)
    parts = [translate("{kind}, {n} series.", "{kind}, {n} series.", count, params={"kind": head_name})]
    for entry in list(series)[:max(0, limit)]:
        name = str(entry.get("name", ""))
        values = _finite_numbers(entry.get("values", ()))
        if not values:
            parts.append(translate("{name} has no data.", params={"name": name}))
            continue
        first, last, low, high = values[0], values[-1], min(values), max(values)
        params = {"name": name, "first": _number(first), "last": _number(last), "low": _number(low), "high": _number(high), "unit": unit}
        if kind == "gauge":
            parts.append(translate("{name} is at {last} {unit}.", params=params) if unit else translate("{name} is at {last}.", params=params))
            continue
        if kind == "bar" or len(values) == 1:
            sentence = translate("{name}: lowest {low}, highest {high}.", params=params)
        else:
            word = "{name} rises from {first} to {last}" if last > first else "{name} falls from {first} to {last}" if last < first else "{name} stays at {last}"
            sentence = translate(word + (" {unit}." if unit else "."), params=params)
            if low != first and low != last or high != first and high != last:
                sentence += " " + translate("{name}: lowest {low}, highest {high}.", params=params)
        parts.append(sentence)
    if count > limit:
        parts.append(translate("{n} more series not described.", params={"n": count - max(0, limit)}))
    return " ".join(parts)


# -- palette -------------------------------------------------------------------------------------------------------------------

_MARKERS = ("circle", "square", "triangle", "diamond", "cross")
_DASHES = ((), (6.0, 4.0), (2.0, 3.0), (8.0, 3.0, 2.0, 3.0))


def series_style(index: int) -> dict[str, Any]:
    """The line style of series `index` (0 and up), so color is never the only cue: `dash` is a dash pattern in pixels (`()` is solid) and `marker` is the shape of the
    point (`circle`, `square`, `triangle`, `diamond`, `cross`). The 20 combinations of the two cycles are all different."""
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError(f"index must be a non-negative integer, not {index!r}")
    return {"dash": _DASHES[index % len(_DASHES)], "marker": _MARKERS[index % len(_MARKERS)]}


def palette(scheme: Mapping[str, Sequence[int]], n: int = 8) -> list[tuple[int, int, int, int]]:
    """`n` series colors (`(r, g, b, 255)`) made from a color scheme: the hue of `primary` and then hues a golden angle apart, at the chroma of the scheme's
    primary, tertiary and secondary (at least 48), on alternating tones chosen for the scheme's `surface`: every color is at least 3:1 against it (light schemes use
    tones 40 and 50, dark ones 80 and 70). The list is the same for the same scheme."""
    from materialyoucolor.hct import Hct  # type: ignore[import-untyped]
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be a positive integer, not {n!r}")

    def hct(role: str) -> Any:
        c = scheme[role]
        return Hct.from_int(0xFF000000 | (c[0] << 16) | (c[1] << 8) | c[2])

    primary = hct("primary")
    chroma = max(48.0, primary.chroma, hct("tertiary").chroma, hct("secondary").chroma)
    dark = hct("surface").tone < 50
    tones = (80.0, 70.0) if dark else (40.0, 50.0)
    out = []
    for i in range(n):
        color = Hct.from_hct((primary.hue + i * 137.50776405) % 360, chroma, tones[i % 2])
        argb = color.to_int()
        out.append(((argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF, 255))
    return out
