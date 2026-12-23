# GridView_Stylesheet.tdl

The look of GridView: a tile is `surface_container` with a 12 dp corner (a chosen one `secondary_container`, `surface_container_highest` while the grid has not the focus), a 24 dp `on_surface_variant` icon over its label, and the tile with the keyboard focus has a 2 dp `secondary` ring inside it and a 10 percent layer.

The look of [`GridView`](../../components/grid-view.md) (in [Grid view](../../components/grid-view.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: GridView
Tesserae: "0.6"
---
# The look of GridView: a tile is `surface_container` with a 12 dp corner (a chosen one `secondary_container`, `surface_container_highest` while the grid has not the focus), a 24 dp `on_surface_variant` icon over its label, and the tile with
# the keyboard focus has a 2 dp `secondary` ring inside it and a 10 percent layer.
Styles {
  Rule { Widget: GridView, Part: tile, Style { Corner_Radius: 12, Clip_Children: true, Padding: <| {'left': 8, 'right': 8, 'top': 8, 'bottom': 8} |> } }
  Rule { Widget: GridView, Part: tile_icon, Style { Width: 48, Height: 48, Foreground: on_surface_variant } }
  Rule { Widget: GridView, Part: label, Style { Foreground: on_surface } }
  Rule { Widget: GridView, Part: caption, Style { Foreground: on_surface_variant } }
  Rule { Widget: GridView, Part: ring, Style { Corner_Radius: 12, Border_Width: 2, Border_Color: secondary, Background: 'on_surface@10%' } }
  Rule { Widget: GridView, Part: heading_text, Style { Foreground: on_surface_variant } }
  Rule { Widget: GridView, Part: empty_text, Style { Foreground: on_surface_variant } }
}
```

## How it reaches the view

Each rule names `Widget: GridView` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `tile` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `12` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Clip_Children` | `true` | Whether children are cut off at its edge. |
| always | `Padding` | `<\| {'left': 8, 'right': 8, 'top': 8, 'bottom': 8} \|>` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `tile_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `48` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `48` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `label` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `caption` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `ring` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `12` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Border_Width` | `2` | The width of its border, in pixels. |
| always | `Border_Color` | `secondary` | The color of its border: a color or a gradient. |
| always | `Background` | `"on_surface@10%"` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `heading_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `empty_text` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: GridView
    Part: tile_icon
    Style { Foreground: tertiary }
  }
}
```
