# BarChart_Stylesheet.tdl

The look of BarChart: the title is `on_surface` in the `title_small` role. The plot is drawn by the chart itself from the theme: the axis and the outline of each bar `outline`, the grid `outline_variant`, the tick labels and the legend names `on_surface_variant`, the bars from the theme's chart palette, and the tooltip `inverse_surface` with `inverse_on_surface` text. Line widths, tick text size and the padding round the plot follow the density (`chart_*` tokens).

The look of [`BarChart`](../../components/charts.md) (in [Charts](../../components/charts.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: BarChart
Tesserae: "0.6"
---
# The look of BarChart: the title is `on_surface` in the `title_small` role. The plot is drawn by the chart itself from the theme: the axis and the outline of each bar `outline`, the grid `outline_variant`, the tick labels and the legend names
# `on_surface_variant`, the bars from the theme's chart palette, and the tooltip `inverse_surface` with `inverse_on_surface` text. Line widths, tick text size and the padding round the plot follow the density (`chart_*` tokens).
Styles {
  Rule { Widget: BarChart, Part: title, Style { Foreground: on_surface } }
}
```

## How it reaches the view

Each rule names `Widget: BarChart` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `title` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: BarChart
    Part: title
    Style { Foreground: tertiary }
  }
}
```
