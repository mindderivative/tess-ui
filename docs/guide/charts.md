# Charts

Charts are made of two layers. `tess_ui.charts` is the core the charts are built on: the arithmetic of ticks, scales and shapes, with no window and no engine. The shipped views `LineChart`, `BarChart`, `Gauge` and `Sparkline` draw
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

`Show_Table: true` adds the same data as a data table under the chart; see [The table alternative](#the-table-alternative).

## Bar charts

```tdl
---
TDL: 0.2
Name: sales
Tesserae: "0.6"
---
Container {
  Name: sales
  Style { Flex_Direction: vertical, Gap: 12, Width: 480 }
  Children {
    BarChart {
      Name: quarters
      Title: Sales by quarter
      Unit: thousand
      Series: <| [{'name': 'North', 'values': [12, 18, 9, 22]}, {'name': 'South', 'values': [8, 11, 15, 10]}] |>
      Categories: <| ['Q1', 'Q2', 'Q3', 'Q4'] |>
      Mode: STACKED
      Values: true
      On_Select: "inspect(event.series, event.index)"
      Style { Height: 240 }
    }
  }
}
```

`Series` is a list of `{name, values}` with an optional `color`; `values` has one number for each of the `Categories` (a `None` or NaN value is a gap with no bar, and a category with no name is called by its place, counted from 1).

| Param | Meaning |
|-------|---------|
| `Series`, `Categories` | The bars and the names of the categories. |
| `Mode` | `GROUPED` puts the series of a category side by side; `STACKED` piles them: positive values up from zero, negative ones down. |
| `Orientation` | `VERTICAL`: bars stand and the categories run left to right. `HORIZONTAL`: bars lie and the first category is at the top. |
| `Least`, `Most` | Fix the lowest or highest value of the value axis. Left out, the axis includes zero and is rounded out to ticks of 1, 2 or 5 times a power of ten. |
| `Gap` | The share of a category's band left empty between groups (0.2; 0 to 0.9). |
| `Values` | Write each bar's value: outside a grouped bar, inside a stacked one (left out of a bar too small for it). |
| `Grid`, `Legend`, `Animate` | Grid lines at the value ticks (on); the legend under the plot (`bottom`, or `none`); bars growing from the baseline the first time the chart shows (never under reduced motion). |
| `Unit`, `Title`, `Label`, `Description`, `Show_Table` | As for the line chart. |
| `On_Select` | Called with `event.series`, `event.index` (the category's place), `event.name`, `event.value` and `event.category` when a bar is clicked or Enter is pressed on the focused chart. |

The bars take their colors from `palette(scheme)` and have a thin `outline`; the legend lists the series in the order the bars are drawn, so color is never the only cue. Hover puts a ring round the bar nearest the pointer, in the category it is over, and opens a tooltip with
the category and the bar's value. While the chart has the focus the arrows walk the bars: Left and Right go to the previous and next category of a vertical chart (Up and Down in a horizontal one), and the other pair goes to the previous and next series of the category; a category where
the series has no bar is skipped to the nearest series that has one. Home and End go to the first and last category and Escape hides the ring; the bar is announced politely (`North: 12 at Q1`). The keys are physical: the axes are not mirrored in a right-to-left layout.

## Gauges

```tdl
---
TDL: 0.2
Name: load
Tesserae: "0.6"
---
Container {
  Name: load
  Style { Flex_Direction: horizontal, Gap: 12 }
  Children {
    Gauge {
      Name: cpu
      Value: 72
      Unit: percent
      Label: CPU
      Zones: <| [{'upto': 60, 'color': 'primary'}, {'upto': 85, 'color': 'tertiary'}, {'upto': 100, 'color': 'error'}] |>
    }
  }
}
```

A `Gauge` shows `Value` on a three-quarter dial from `Least` (0) to `Most` (100, above `Least`): an arc as long as the value, the value and `Unit` in the middle, `Label` under them and the two ends of the range under the arc. `Zones` color the dial by range: each is `{upto, color}`
(`color` a theme role or a color), a value is in the first zone whose `upto` is at or above it (the last one for a value above them all), the arc takes that zone's color and the track shows the zones faintly; with no zones the arc is `primary`. The arc moves from its last value to each
new one (from empty the first time) unless `Animate` is off or motion is reduced. It is 160 by 140 dp at the default density (136 by 120 compact, 112 by 100 dense); a `Style` on the call sets another size and the dial takes the biggest circle that fits. A gauge is not interactive. For
a screen reader it is a progress bar (the engine has no meter role) with the value (held inside `Least` and `Most`), the range and the value as text (`72 percent`), named by `Label` or by a sentence made of the value (`Gauge, 1 series. Value is at 72 percent.`), and described by `Description`.

## The table alternative

`Show_Table: true` on a `LineChart` or a `BarChart` shows the chart's data as a [data table](../components/data-table.md) under the plot, for people who read numbers better than shapes and for screen readers: the first column is the x (a date, a number, the label or the place) or the
category, then one column of numbers for each series, named for it and the `Unit`; there is a row for each x or category and an empty cell where a series has a gap. The numbers are written as `format_number` does. The table shows its header and up to six rows and scrolls; the chart is taller by
that much, unless it has a `Height` of its own, in which case the table takes its share of it. `tess_ui.chart_controls.table_columns` and `table_rows` give the same columns and rows to an app that wants its own table.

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
| `bar_rects(values, categories, scales, mode="grouped", gap=0.2, orientation="vertical")` | `Bar` tuples (series, category, x, y, w, h, value). `mode` is `grouped` or `stacked`. Vertical bars stand on the x axis (the x scale is the categories, the y scale the heights); horizontal bars lie along the y axis (the y scale is the categories, the first at the top, and the x scale the lengths). Positive values go out from zero and negative ones the other way. |
| `gauge_arc(value, min, max, start_deg, end_deg, radius, thickness, cx=0, cy=0)` | `Gauge`: path data of the track and of the fill, the angle (0 at the top, clockwise), the fraction, the needle line and `arc`, the open path along the middle of the thickness that a gauge strokes and trims to the fraction. |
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
