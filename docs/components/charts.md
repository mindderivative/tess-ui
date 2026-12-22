# Charts

*Beyond MD3*

## In Material Design 3

Material Design 3 has no data visualization component; its guidance for charts is a set of principles (clear axes, text alternatives, color that is never the only cue). `LineChart`, `BarChart`, `Gauge` and `Sparkline` follow them. A line chart compares one or more
series over an axis, with the area under the lines when the amount matters; a bar chart compares amounts across categories, side by side or stacked; a gauge shows one reading against a range; a sparkline is a line the size of a word, for a row of a table or a card, where the shape of the trend matters and the values do not.

## In Tesserae

All four are views Tesserae ships (`LineChart_View.tdl`, `LineChart_Stylesheet.tdl`, `BarChart_View.tdl`, `BarChart_Stylesheet.tdl`, `Gauge_View.tdl`, `Sparkline_View.tdl`; the drawing, the pointer and the keys are in `tess_ui/chart_controls.py`) over the geometry of `tess_ui.charts` (see the Charts guide). The view
is a box with a `plot` node that measures itself; after each build and whenever the data, an option or the size changes, the chart reads the size and then draws, in one frame, `path` nodes for the grid, the axes, the lines, the areas and the markers,
`text` nodes for the tick labels and `box` nodes for the crosshair and its dots. The legend is a wrapping row of swatches and names under the plot; the title is a `Text` above it.

`Series` is a list of `{name, values}` with an optional `x` (one number or ISO date for each value: dates make a time axis that ticks at days, weeks, months or years; without `x` the place of the value is used, and `X_Labels` can name the places) and an optional
`color` (a theme role or a color). A `None` or NaN value is a gap and breaks the line. The y axis is rounded out to ticks of 1, 2 or 5 times a power of ten, an area includes zero, and `Least` and `Most` fix a side (the names `Min` and `Max` are reserved in an
expression). The lines take the theme's palette (`charts.palette`: at least 3:1 against `surface` in light and dark) and a dash and a marker shape per series, so color is never the only cue; the grid is `outline_variant`, the axes `outline`, the labels `on_surface_variant`.
Line widths, the tick text size and the padding round the plot follow the density (`chart_*` and `spark_*` tokens: 2, 2 and 1.5 dp lines at the default, compact and dense levels).

A series longer than `Max_Points` (2000) is reduced to the lowest and highest point of each pixel column of the plot, so a peak is never lost and the drawing stays fast; the hover and the keys still find the real points. `Smooth` draws monotone curves that never overshoot
the data. The first time a chart shows, the lines draw themselves in over 700 ms (`trim_end`) and the areas and markers fade in; new data is drawn as it is, `Animate: false` and the OS's reduced motion setting draw at once.

The chart is an `img` named by `Label`, or by a sentence made from the data (`Line chart, 2 series. CPU rises from 12 to 61 percent.`, in the app's language) and described by `Description`; the sparkline likewise. Hover or focus: the pointer over the plot, or Left and Right on the
focused chart (Home and End go to the first and last point), put a crosshair on the nearest point and open a tooltip (the toolkit's own layer) listing each series' value there with `Unit`; Escape hides it. A series with a gap at the cursor says nothing. The focused point is announced
politely (`CPU: 42 at 12:00`). `On_Select` is called with `event.series`, `event.index`, `event.name`, `event.value` and `event.x` for a click and for Enter on the focused chart. The plot is physical: in a right-to-left layout the axis still runs left to right and Left is always toward the start;
the title and the legend follow the layout direction.

`BarChart` draws `Series` (`{name, values}` and an optional `color`, one value for each of the `Categories`; a gap has no bar) as bars on the same value axis: `Mode` GROUPED puts the series of a category side by side and STACKED piles them (positive values up from zero,
negative ones down), `Orientation` VERTICAL stands them on the category axis and HORIZONTAL lays them along it with the first category at the top. The value axis includes zero and is rounded out to ticks unless `Least` and `Most` fix a side; `Gap` is the empty share of a category's band;
`Values` writes each bar's value (outside a grouped bar, inside a stacked one that is big enough). Each bar has a thin `outline` and the legend lists the series in drawing order, so color is never the only cue. The first time the chart shows the bars grow from the baseline over 500 ms
(`Animate`; at once under reduced motion). Hover puts a ring round the bar nearest the pointer and opens a tooltip with the category and the bar's value; with the chart focused the arrows walk the bars (Left and Right along the categories of a vertical chart, Up and Down along those
of a horizontal one, the other pair between the series of a category; Home and End go to the first and last category; the keys are physical in a right-to-left layout too), Escape hides the ring and the bar is announced politely (`Sales: 40 at Q1`). `On_Select` gets `event.series`,
`event.index` (the category's place), `event.name`, `event.value` and `event.category`.

`Gauge` shows `Value` on a three-quarter dial from `Least` to `Most`: a stroked arc whose length is the value, the value and `Unit` written in the middle, `Label` under them and the two ends of the range under the arc. `Zones` is a list of `{upto, color}`; the arc takes the color of the zone
the value is in (the first whose `upto` is at or above it) and the track shows the zones faintly. The arc moves from its last value to each new one over 400 ms, drawn in from nothing the first time (`Animate`; at once under reduced motion). It is not interactive: for a screen reader it is a
progress bar (the engine has no meter role) with the value, `Least`, `Most` and the value as text, named by `Label` or a sentence made of the value.

`Show_Table: true` on a `LineChart` or a `BarChart` adds the same data as a `DataTable` under the plot, the accessible alternative to the picture: the x (or the category) and one column of numbers for each series, a row for each x, an empty cell for a gap; it shows up to 6 rows
and scrolls. The chart's default height grows by the table's; with a `Height` of its own the table takes its share of it.

Not built: pie and donut charts, scatter, zoom and pan (put the chart in a `Viewport`), a second value axis, a log scale, streaming helpers beyond the point cap, and a tooltip with a color key.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `LineChart { ... }`. A file of the same name in your project replaces it.

### `LineChart`

A line chart (a Tesserae component, not Material 3): one or more series drawn as lines, optionally with the area under them and a marker at each point, over y and x axes with tick labels, a grid and a legend. `Series` is a list of `{Name, Values}` and optionally `X` (numbers, or ISO dates for a time axis, one per value; the place of the value when left out) and `Color` (a theme role or a color; the palette of the theme otherwise, and a dash and a marker shape per series so color is never the only cue). A `None` or NaN value is a gap that breaks the line. The y axis is rounded out to nice ticks unless `Least` or `Most` fixes a side; `X_Labels` names the places of an axis with no `X` (`12:00`, `Mon`), a date axis ticks at days, weeks, months or years. At most `Max_Points` points are drawn for a series (a long one keeps its peaks and dips for the pixel width of the plot); `Smooth` rounds the line without overshooting the data. The first time the chart shows, the lines draw themselves in (`Animate`), at once under reduced motion. Hover or focus shows a crosshair and a tooltip with the nearest value of each series; while the chart has the focus Left and Right move the point (physical: the plot is not mirrored in a right-to-left layout), Home and End go to the first and last point and Escape hides it, and the point is announced politely (`CPU: 42 at 12:00`). `On_Select` runs on a click, or Enter on the focused chart, with `event.series`, `event.index`, `event.name`, `event.value` and `event.x`. The chart is an `img` named by `Label` (else a sentence made of the data: `Line chart, 2 series. CPU rises from 12 to 80 percent.`) and described by `Description`. `Show_Table` adds the same data as a data table under the chart, the accessible alternative to the picture. The title and the legend follow the layout direction; the plot does not.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Series` | `list` | `[]` | The lines, each {name, values} and optionally {x, color}: `Values` are numbers (None or NaN is a gap), `X` one number or ISO date (2026-03-01) for each value (dates make a time axis; without `X` the place of the value is used), `Color` a theme role or a color. |
| `Least` | `float` |  | The lowest value on the y axis. Left out, it is the data's lowest (or 0 for an area) rounded down to a tick. |
| `Most` | `float` |  | The highest value on the y axis. Left out, it is the data's highest rounded up to a tick. |
| `X_Labels` | `list` |  | Text for the places of an axis with no `X`: the first label is at place 0. As many ticks are labeled as fit. |
| `Area` | `bool` | `false` | Fill the area between each line and zero (the axis's edge when zero is out of range) at 22 percent of the line's color. |
| `Markers` | `bool` | `false` | Draw a marker (a circle, a square, a triangle, a diamond or a cross, by series) at each point. |
| `Grid` | `bool` | `true` | Horizontal grid lines at the y ticks. |
| `Legend` | `none` or `bottom` | `bottom` | Where the legend (a swatch and the name of each series) goes: below the plot, or nowhere. |
| `Smooth` | `bool` | `false` | Round the lines with monotone curves that never overshoot the data. |
| `Animate` | `bool` | `true` | Draw the lines in the first time the chart shows. Never under reduced motion. |
| `Max_Points` | `int`, 4 or more | `2000` | The most points drawn for one series; a longer one is reduced to the lowest and highest point of each pixel column. |
| `Unit` | `str` |  | A word after each value in the tooltip, the announcement and the description (percent). |
| `Title` | `str` |  | A heading above the plot. |
| `Label` | `str` |  | The accessible name. Left out, a sentence made of the data. |
| `Description` | `str` |  | The accessible description. Left out, the sentence made of the data when a Label names the chart. |
| `Show_Table` | `bool` | `false` | Show the same data as a data table under the chart (the accessible alternative to the picture): the x or the place, then a column of numbers for each series. Give the chart room for it: with a `Height` of its own the table takes its share. |
| `On_Select` | `handler` |  | Called when a point is chosen by a click or by Enter on the focused chart, with `event.series` (its place in Series), `event.index` (its place in values), `event.name`, `event.value` and `event.x`. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `title` (Text), `plot` (Container), `legend` (Container), `table` (DataTable), `status` (Container).

Its look is in [`LineChart_Stylesheet.tdl`](../stylesheets/charts/line-chart.md).

### `BarChart`

A bar chart (a Tesserae component, not Material 3): one or more series drawn as bars over a category axis and a value axis with tick labels, a grid and a legend. `Series` is a list of `{Name, Values}` and optionally `Color` (a theme role or a color; the palette of the theme otherwise), with one value for each of the `Categories` (a `None` or NaN value is a gap with no bar). `Mode` is GROUPED (the series side by side in each category) or STACKED (piled up: positive values up from zero, negative ones down); `Orientation` is VERTICAL (bars stand, the categories run left to right) or HORIZONTAL (bars lie, the first category at the top). The value axis includes zero and is rounded out to nice ticks unless `Least` or `Most` fixes a side. Bars have a thin outline and the legend names the series in the order the bars are drawn, so color is never the only cue; `Values` writes each bar's value. The first time the chart shows, the bars grow from the baseline (`Animate`), at once under reduced motion. Hover or focus shows a ring round the bar and a tooltip with the category and the bar's value; while the chart has the focus the arrows walk the bars (Left and Right along the categories of a vertical chart, Up and Down along those of a horizontal one, and the other pair between the series of a category; Home and End go to the first and last category; the keys are physical: the axes are not mirrored in a right-to-left layout), Escape hides the ring, and the bar is announced politely (`Sales: 40 at Jan`). `On_Select` runs on a click, or Enter on the focused chart, with `event.series`, `event.index` (the category's place), `event.name`, `event.value` and `event.category`. The chart is an `img` named by `Label` (else a sentence made of the data) and described by `Description`. `Show_Table` adds the same data as a data table under the chart, the accessible alternative to the picture. The title and the legend follow the layout direction; the plot does not.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Series` | `list` | `[]` | The bars, each {name, values} and optionally {color}: `Values` has a number for each category (None or NaN is a gap with no bar), `Color` is a theme role or a color. |
| `Categories` | `list` |  | The names of the categories, in order. A category with no name is called by its place, counted from 1. |
| `Mode` | `GROUPED` or `STACKED` | `GROUPED` | GROUPED puts the series of a category side by side; STACKED piles them up (positive values up from zero, negative ones down). |
| `Orientation` | `VERTICAL` or `HORIZONTAL` | `VERTICAL` | VERTICAL: bars stand and the categories run left to right. HORIZONTAL: bars lie, the first category at the top. |
| `Least` | `float` |  | The lowest value on the value axis. Left out, it is the lowest bar (or zero) rounded down to a tick. |
| `Most` | `float` |  | The highest value on the value axis. Left out, it is the highest bar (or zero) rounded up to a tick. |
| `Grid` | `bool` | `true` | Grid lines at the value ticks. |
| `Legend` | `none` or `bottom` | `bottom` | Where the legend (a swatch and the name of each series) goes: below the plot, or nowhere. |
| `Gap` | `float`, 0 to 0.9 | `0.2` | The share of a category's band left empty between groups of bars, from 0 to 0.9. |
| `Values` | `bool` | `false` | Write each bar's value: outside the bar when grouped, inside it when stacked (left out of a bar that is too small). |
| `Animate` | `bool` | `true` | Grow the bars from the baseline the first time the chart shows. Never under reduced motion. |
| `Unit` | `str` |  | A word after each value in the tooltip, the announcement and the description (percent). |
| `Title` | `str` |  | A heading above the plot. |
| `Label` | `str` |  | The accessible name. Left out, a sentence made of the data. |
| `Description` | `str` |  | The accessible description. Left out, the sentence made of the data when a Label names the chart. |
| `Show_Table` | `bool` | `false` | Show the same data as a data table under the chart (the accessible alternative to the picture): the category, then a column of numbers for each series. Give the chart room for it: with a `Height` of its own the table takes its share. |
| `On_Select` | `handler` |  | Called when a bar is chosen by a click or by Enter on the focused chart, with `event.series` (its place in Series), `event.index` (the place of its category), `event.name`, `event.value` and `event.category`. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `title` (Text), `plot` (Container), `legend` (Container), `table` (DataTable), `status` (Container).

Its look is in [`BarChart_Stylesheet.tdl`](../stylesheets/charts/bar-chart.md).

### `Gauge`

A gauge (a Tesserae component, not Material 3): one value on a three-quarter dial between `Least` and `Most`, drawn as an arc with the value written in its middle and the two ends of the range under it, to show a reading such as a load or a level. `Zones` color the dial by range: a list of `{upto, Color}` (`Color` a theme role or a color), each zone running from the one before it up to its `upto` and the last one to `Most`; the arc takes the color of the zone the value is in and the track shows the zones faintly (`primary` and a plain track with no zones). `Label` is written under the value and names the gauge for a screen reader, `Unit` follows the value. The arc moves to each new value (`Animate`), at once under reduced motion. It is not interactive: it is a progress bar for a screen reader (the engine has no meter role) with the value, `Least`, `Most` and the value as text (`72 percent`), named by `Label` (else a sentence made of the value: `Gauge, 1 series. Value is at 72 percent.`) and described by `Description`. The default size is 160 by 140 dp at the default density (136 by 120 compact, 112 by 100 dense); a `Style` on the call sets another. The arc, the zones and the texts are drawn by the gauge from the theme; there is no stylesheet.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Value` | `float` | `0` | The reading. A value outside `Least` and `Most` fills or empties the arc and is still written as it is; None counts as `Least` and is written as a dash. |
| `Least` | `float` | `0` | The value at the start of the dial. |
| `Most` | `float` | `100` | The value at the end of the dial; it must be above `Least`. |
| `Zones` | `list` | `[]` | The colored ranges, each {upto, color}: the zone a value is in is the first whose `upto` is at or above it (the last for a value above them all). `Color` is a theme role or a color. |
| `Unit` | `str` |  | A word after the value, in the middle of the dial and in the description (percent). |
| `Label` | `str` |  | Written under the value, and the accessible name. Left out, a sentence made of the value. |
| `Description` | `str` |  | The accessible description. Left out, the sentence made of the value when a Label names the gauge. |
| `Animate` | `bool` | `true` | Move the arc from its last value to each new one (from empty the first time). Never under reduced motion. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `plot` (Container).

### `Sparkline`

A sparkline (a Tesserae component, not Material 3): a small line, or an area, of a list of numbers with no axes or labels, and a dot on the last value, to sit in a row of a table or a card. `Values` are numbers (None or NaN is a gap); the line is scaled between the lowest and the highest value, or `Least` and `Most` when given. `Color` is a theme role or a color (`primary`), `Area` fills under the line and `Smooth` rounds it. The line draws itself in the first time it shows (`Animate`), at once under reduced motion. It is not interactive: it is an `img` named by `Label` (else a sentence made of the data: `Sparkline, 1 series. Values rises from 12 to 80.`) and described by `Description`. The default size is 120 by 32 dp at the default density (96 by 28 compact, 80 by 24 dense); a `Style` on the call sets another. The line, the area and the dot are drawn by the sparkline from `Color`; there is no stylesheet.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Values` | `list` | `[]` | The numbers drawn; None or NaN is a gap that breaks the line. |
| `Least` | `float` |  | The value at the bottom edge. Left out, the lowest value. |
| `Most` | `float` |  | The value at the top edge. Left out, the highest value. |
| `Color` | `str` | `primary` | A theme role or a color for the line, the area and the dot. |
| `Area` | `bool` | `false` | Fill the area between the line and zero (the bottom edge when zero is out of range) at 22 percent of the color. |
| `Smooth` | `bool` | `false` | Round the line with monotone curves that never overshoot the data. |
| `Animate` | `bool` | `true` | Draw the line in the first time it shows. Never under reduced motion. |
| `Max_Points` | `int`, 4 or more | `2000` | The most points drawn; a longer series is reduced to the lowest and highest point of each pixel column. |
| `Unit` | `str` |  | A word after each value in the description (percent). |
| `Label` | `str` |  | The accessible name. Left out, a sentence made of the data. |
| `Description` | `str` |  | The accessible description. Left out, the sentence made of the data when a Label names the sparkline. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `plot` (Container).

## Using it

```tdl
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
    BarChart {
      Name: sales
      Title: Sales by quarter
      Unit: thousand
      Series: <| [{'name': 'North', 'values': [12, 18, 9, 22]}, {'name': 'South', 'values': [8, 11, 15, 10]}] |>
      Categories: <| ['Q1', 'Q2', 'Q3', 'Q4'] |>
      Mode: STACKED
      Values: true
      Show_Table: true
      On_Select: "inspect(event.series, event.index)"
    }
    Gauge { Name: load, Value: 72, Unit: percent, Label: CPU, Zones: <| [{'upto': 60, 'color': 'primary'}, {'upto': 85, 'color': 'tertiary'}, {'upto': 100, 'color': 'error'}] |> }
    Container {
      Name: trend
      Style { Flex_Direction: horizontal, Gap: 8, Align_Content: left }
      Children {
        Text { Text: Requests }
        Sparkline { Values: <| [3, 5, 4, 9, 2, 7, 6] |>, Area: true, Label: Requests per minute }
      }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# LineChart_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: LineChart
    Part: title
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Charts](../guide/charts.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
