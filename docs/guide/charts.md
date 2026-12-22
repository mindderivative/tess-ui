# Charts

Charts are made of two layers. `tess_ui.charts` is the core the charts are built on: the arithmetic of ticks, scales and shapes, with no window and no engine. The shipped views `LineChart` and `Sparkline` draw
with it. Everything in the core is a plain function of its input, so an app can also use it to draw its own plot with `path` and `box` nodes, and a test can check a chart's numbers without a window.

## Line charts

```tdl
---
TDL: 0.2
Name: load
Tesserae: "0.6"
---
Container {
  Name: load
  Style { Flex_Direction: vertical, Gap: 12, Width: 480 }
  Children {
    LineChart {
      Name: cpu
      Title: Server load
      Unit: percent
      Series: <| [{'name': 'CPU', 'values': [12, 40, None, 30, 80, 55]}, {'name': 'Memory', 'values': [20, 25, 30, 35, 40, 45]}] |>
      X_Labels: <| ['00:00', '01:00', '02:00', '03:00', '04:00', '05:00'] |>
      Markers: true
      On_Select: "inspect(event.series, event.index)"
      Style { Height: 220 }
    }
  }
}
```

`Series` is a list of `{name, values}` with an optional `x` and `color`; bind it to a Signal and the chart draws again, in one frame, when the list is replaced. A value of `None` or NaN is a gap and breaks the line.

| Param | Meaning |
|-------|---------|
| `Series` | The lines. `x` is one number or ISO date (`2026-03-01`) for each value: dates make a time axis (ticks at days, weeks, months or years), numbers a number axis, and no `x` the place of the value. `color` is a theme role or a color. |
| `Least`, `Most` | Fix the lowest or highest value of the y axis (`Min` and `Max` are reserved names in expressions). Left out, the axis is rounded out to ticks of 1, 2 or 5 times a power of ten; an area always includes zero. |
| `X_Labels` | Text for the places of an axis with no `x` (`12:00`, `Mon`); as many as fit are shown. |
| `Area`, `Markers`, `Smooth` | The area under each line at 22 percent of its color; a marker at each point (a circle, square, triangle, diamond or cross by series); monotone curves that never overshoot the data. |
| `Grid`, `Legend` | Horizontal grid lines (on); the legend under the plot (`bottom`, or `none`). |
| `Max_Points` | The most points drawn for a series (2000). A longer one is reduced, for the pixel width of the plot, to the lowest and highest point of each column, so no peak is lost. |
| `Animate` | The lines draw themselves in the first time the chart shows. Never under the OS's reduced motion setting; new data is drawn as it is. |
| `Unit`, `Title`, `Label`, `Description` | A word after each value; a heading; the accessible name and description. |
| `On_Select` | Called with `event.series`, `event.index`, `event.name`, `event.value` and `event.x` when a point is clicked or Enter is pressed on the focused chart. |

The lines take their colors from `palette(scheme)`, so they follow the theme, and a dash and a marker shape per series, so color is never the only cue; an explicit `color` wins. The grid is `outline_variant`, the axes `outline` and the labels
`on_surface_variant`. Line widths, the tick text size and the padding round the plot follow the density.

Hover or focus: the pointer over the plot puts a crosshair on the point nearest it and opens a tooltip with each series' value there. While the chart has the focus, Left and Right move the point, Home and End go to the first and last one, and Escape hides
it; the point is announced politely (`CPU: 42 at 12:00`). A series that has a gap where the cursor is says nothing. The plot is physical: in a right-to-left layout the axis still runs left to right and Left is always toward the start of the axis;
the title and the legend follow the layout direction.

The chart is an `img`. Its name is `Label`, or a sentence made from the data (`Line chart, 2 series. CPU rises from 12 to 61 percent.`, in the app's language); `Description` describes it, and when a `Label` names it the sentence is the description.

## Sparklines

```tdl
---
TDL: 0.2
Name: trend
Tesserae: "0.6"
---
Container {
  Name: trend
  Style { Flex_Direction: horizontal, Gap: 8, Align_Content: left }
  Children {
    Text { Text: Requests }
    Sparkline { Values: <| [3, 5, 4, 9, 2, 7, 6] |>, Area: true, Label: Requests per minute }
  }
}
```

A `Sparkline` is a line of `Values` with no axes or labels and a dot on the last value, 120 by 32 dp at the default density (a `Style` sets another size). It is scaled between the lowest and the highest value, or `Least` and `Most`; `Color` is a theme role or a color
(`primary`), and `Area`, `Smooth`, `Animate`, `Max_Points`, `Unit`, `Label` and `Description` are as for the line chart. It is not interactive.

## The geometry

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

## Not built yet

Bars, a gauge and the data table alternative to a chart are not built; `ChartGeometry.bar_rects` and `gauge_arc` are the geometry they will use.
