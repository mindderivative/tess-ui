# Charts

`tess_ui.charts` is the core the charts are built on: the arithmetic of ticks, scales and shapes, with no window and no engine. **This release has the geometry layer and the
palette only; the chart views (line, area, bar, sparkline and gauge) come next.** Everything below is a plain function of its input, so an app can already use it to draw
its own plot with `path` and `box` nodes, and a test can check a chart's numbers without a window.

```python
from tess_ui.charts import ChartGeometry, PlotArea, nice_ticks, palette

ticks, lo, hi, step = nice_ticks(0, 87)           # [0, 20, 40, 60, 80, 100], 0, 100, 20
area = PlotArea.of(400, 200, padding=(40, 8, 8, 24))
sx, sy = area.scales((0, 6), (lo, hi))
points = ChartGeometry.line_points([12, 40, None, 30, 80, 55, 61], (sx, sy))
path = ChartGeometry.line_path_data(points)       # one move command per run: a gap breaks the line
```

## Ticks

`nice_ticks(lo, hi, target=5)` returns `(values, nice_lo, nice_hi, step)`. The step is 1, 2 or 5 times a power of ten, chosen so the count is nearest `target`; the values
are exact decimals (`0.3`, never `0.30000000000000004`) and run from at or below `lo` to at or above `hi`. Inverted bounds are swapped, equal bounds are widened around the
value, and NaN or infinity raises `ValueError`. `format_tick(value, step)` writes a tick with the decimals the step needs.

`time_ticks(lo, hi, target=5)` is the same for time: the bounds are ISO dates (`2026-03-01`) or day numbers (days since 1970-01-01), and the result is a list of
`(day_number, label)` for steps of 1, 2, 7 or 14 days (weeks start on a Monday), 1, 3 or 6 months, or whole years.

## Scales and the plot area

`Scale(domain_lo, domain_hi, range_lo, range_hi, inverted=False)` maps values to pixels with `to_pixel(value, clip=False)` and back with `from_pixel`; `inverted` is for the y
axis, where the larger value is the higher one. `PlotArea.of(width, height, padding)` is the rectangle left inside a chart box (`padding` is one number or
`(left, top, right, bottom)`), and `area.scales(x_domain, y_domain)` gives the x scale and the inverted y scale.

## Geometry

`ChartGeometry` has static methods; each result is deterministic and clipped to the plot.

| Method | Result |
|--------|--------|
| `line_points(values, scales, xs=None)` | Pixel points, `None` for a gap (`None` or NaN). A y outside the domain is clipped to the plot's edge; a point whose x is outside is left out. |
| `line_path_data(points, smooth=False)` | SVG path data; a gap starts a new `M`. `smooth` uses monotone curves that never overshoot the data. |
| `area_path_data(points, baseline, smooth=False)` | The filled shape down to a pixel row; each run is its own closed shape. |
| `bar_rects(values, categories, scales, mode="grouped", gap=0.2)` | `Bar` tuples (series, category, x, y, w, h, value). `mode` is `grouped` or `stacked`. |
| `gauge_arc(value, min, max, start_deg, end_deg, radius, thickness, cx=0, cy=0)` | `Gauge`: path data of the track and of the fill, the angle (0 at the top, clockwise), the fraction and the needle line. |
| `nearest_point(points, x)` | The index of the nearest point by binary search, or `None`. |

An empty series gives no points and no path; a single point is `M x y`.

## Long series

`decimate(xs, ys, columns)` keeps the first and last point and, for each of `columns` slices of the x range, the lowest and the highest point, in order, so peaks and dips
survive. The result has at most `2 * columns + 2` points; 100,000 points take a few milliseconds. It takes a series with no gaps: `gap_runs(xs, ys)` splits one at its gaps first.

## Description

`describe(kind, series, unit="")` writes what a screen reader should say: `Line chart, 1 series. CPU rises from 12 to 80 percent.` `kind` is `line`, `area`, `bar`, `sparkline`
or `gauge`, and `series` is a list of `{"name": ..., "values": [...]}`. The lowest and highest values are added when they are not the first and last. Every word goes through
[translation](translation.md), so a catalog for the locale translates the sentence.

## Colors

`palette(scheme, n=8)` makes `n` series colors from a color scheme (the dictionary of roles, for example `theme.roles`): the hue of `primary`, then hues a golden angle apart, on
alternating tones chosen for the scheme's `surface`. Every color is at least 3:1 against `surface`, in light and dark. No role was added to the theme.

`series_style(index)` gives a `dash` pattern and a `marker` shape that differ from series to series, so color is never the only cue.

## What comes next

The views that draw this (`LineChart`, `BarChart`, `Sparkline`, `Gauge`), with hover, keys and an accessible label built by `describe`, are the next releases.
