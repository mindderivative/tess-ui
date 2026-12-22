# DataTable_Stylesheet.tdl

The look of DataTable (the Data Table note): the header and the rows are as tall as a control row (40, 32 and 24 dp at default, compact and dense), a cell is padded 12, 8 and 4 dp at each side, and an icon is 8 (4 at dense) before the text. The header is `surface_container` with `on_surface_variant` titles (`on_surface` on the sorted column), a 1 dp `outline_variant` divider under it and between its cells; a row is `surface` with a 1 dp `outline_variant` divider under it; a chosen row is `secondary_container` (`surface_container_highest` while the table has not the focus) with a `primary` bar at its start, 3 dp wide (2 at dense). The cell with the keyboard focus has a 2 dp `secondary` ring drawn inside it and a 10 percent layer. The line of a resize handle is `outline`, dim at rest.

The look of [`DataTable`](../../components/data-table.md) (in [Data table](../../components/data-table.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: DataTable
Tesserae: "0.6"
---
# The look of DataTable (the Data Table note): the header and the rows are as tall as a control row (40, 32 and 24 dp at default, compact and dense), a cell is padded 12, 8 and 4 dp at each side, and an icon is
# 8 (4 at dense) before the text. The header is `surface_container` with `on_surface_variant` titles (`on_surface` on the sorted column), a 1 dp `outline_variant` divider under it and between its cells; a row is
# `surface` with a 1 dp `outline_variant` divider under it; a chosen row is `secondary_container` (`surface_container_highest` while the table has not the focus) with a `primary` bar at its start, 3 dp wide (2 at
# dense). The cell with the keyboard focus has a 2 dp `secondary` ring drawn inside it and a 10 percent layer. The line of a resize handle is `outline`, dim at rest.
Styles {
  Rule { Widget: DataTable, Part: header, Style { Background: surface_container } }
  Rule {
    Widget: DataTable
    Part: hcell
    Style {
      Height: <| density_token(density or 'default', 'row_height') |>
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
      Clip_Children: true
    }
  }
  Rule {
    Widget: DataTable
    Part: cell
    Style {
      Height: <| density_token(density or 'default', 'row_height') |>
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
      Clip_Children: true
    }
  }
  Rule { Widget: DataTable, Part: hring, Style { Border_Width: 2, Border_Color: secondary, Background: 'on_surface@10%' } }
  Rule { Widget: DataTable, Part: sort_lead, Style { Width: <| density_token(density or 'default', 'table_sort_icon') |>, Height: <| density_token(density or 'default', 'table_sort_icon') |> } }
  Rule { Widget: DataTable, Part: sort_trail, Style { Width: <| density_token(density or 'default', 'table_sort_icon') |>, Height: <| density_token(density or 'default', 'table_sort_icon') |> } }
  Rule { Widget: DataTable, Part: cell_icon, Style { Width: <| density_token(density or 'default', 'table_cell_icon') |>, Height: <| density_token(density or 'default', 'table_cell_icon') |> } }
  Rule { Widget: DataTable, Part: tree_chevron, Style { Width: <| density_token(density or 'default', 'chevron_box') |>, Height: <| density_token(density or 'default', 'chevron_box') |>, Foreground: on_surface_variant } }
  Rule { Widget: DataTable, Part: tree_spinner, Style { Width: 16, Height: 16 } }
  Rule { Widget: DataTable, Part: ring, Style { Border_Width: 2, Border_Color: secondary, Background: 'on_surface@10%' } }
  Rule { Widget: DataTable, Part: bar, Style { Width: <| density_token(density or 'default', 'table_select_bar') |>, Background: primary } }
  Rule { Widget: DataTable, Part: divider, Style { Background: outline_variant } }
  Rule { Widget: DataTable, Part: empty_text, Style { Foreground: on_surface_variant } }
}
```

## How it reaches the view

Each rule names `Widget: DataTable` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `header` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `hcell` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'row_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |
| always | `Clip_Children` | `true` | Whether children are cut off at its edge. |

### `cell` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'row_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |
| always | `Clip_Children` | `true` | Whether children are cut off at its edge. |

### `hring` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Border_Width` | `2` | The width of its border, in pixels. |
| always | `Border_Color` | `secondary` | The color of its border: a color or a gradient. |
| always | `Background` | `"on_surface@10%"` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `sort_lead` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'table_sort_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'table_sort_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `sort_trail` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'table_sort_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'table_sort_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `cell_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'table_cell_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'table_cell_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `tree_chevron` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'chevron_box') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'chevron_box') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `tree_spinner` (CircularProgress)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `16` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `16` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `ring` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Border_Width` | `2` | The width of its border, in pixels. |
| always | `Border_Color` | `secondary` | The color of its border: a color or a gradient. |
| always | `Background` | `"on_surface@10%"` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `bar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'table_select_bar') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Background` | `primary` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `divider` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `outline_variant` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `empty_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: DataTable
    Part: header
    Style { Background: tertiary }
  }
}
```
