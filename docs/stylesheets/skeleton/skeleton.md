# Skeleton_Stylesheet.tdl

The look of Skeleton (the Skeleton note): every shape is `surface_container_highest`, still, with no border outside high contrast (the view draws a 1 dp `outline` one then) and no elevation. A bar is the line box of the density minus 8 dp high (12, 12 and 10 dp) and has the `extra_small` corner, never narrower than 24 dp; a circle is the avatar size of the density (40, 32 and 24 dp), `full`. A row is 60, 48 and 40 dp high with the padding and gap of a list item; a table row is as high as a data table row, with a 1 dp `outline_variant` divider under it and a cell padded as the table pads it.

The look of [`Skeleton`](../../components/skeleton.md) (in [Skeleton](../../components/skeleton.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Skeleton
Tesserae: "0.6"
---
# The look of Skeleton (the Skeleton note): every shape is `surface_container_highest`, still, with no border outside high contrast (the view draws a 1 dp `outline` one then) and no elevation. A bar is the line box
# of the density minus 8 dp high (12, 12 and 10 dp) and has the `extra_small` corner, never narrower than 24 dp; a circle is the avatar size of the density (40, 32 and 24 dp), `full`. A row is 60, 48 and 40 dp high with
# the padding and gap of a list item; a table row is as high as a data table row, with a 1 dp `outline_variant` divider under it and a cell padded as the table pads it.
Styles {
  Rule { Widget: Skeleton, Part: bar, Style { Height: <| density_token(density or 'default', 'skeleton_bar') |>, Min_Width: 24, Corner_Radius: extra_small, Background: surface_container_highest, Border_Color: outline } }
  Rule { Widget: Skeleton, Part: line, Style { Height: <| density_token(density or 'default', 'skeleton_line') |>, Align_Content: left } }
  Rule { Widget: Skeleton, Part: block, Style { Background: surface_container_highest, Border_Color: outline } }
  Rule { Widget: Skeleton, Part: disc, Style { Corner_Radius: full, Background: surface_container_highest, Border_Color: outline } }
  Rule {
    Widget: Skeleton
    Part: row
    Style {
      Height: <| density_token(density or 'default', 'skeleton_row') |>
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
      Padding: <| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default', 'row_padding_x'), 'top': density_token(density or 'default', 'skeleton_row_pad_y'), 'bottom': density_token(density or 'default', 'skeleton_row_pad_y')} |>
    }
  }
  Rule {
    Widget: Skeleton
    Part: avatar
    Style {
      Width: <| density_token(density or 'default', 'skeleton_circle') |>
      Height: <| density_token(density or 'default', 'skeleton_circle') |>
      Corner_Radius: full
      Background: surface_container_highest
      Border_Color: outline
    }
  }
  Rule { Widget: Skeleton, Part: headline_box, Style { Height: <| density_token(density or 'default', 'skeleton_row_headline_box') |> } }
  Rule { Widget: Skeleton, Part: supporting_box, Style { Height: <| density_token(density or 'default', 'skeleton_row_supporting_box') |> } }
  Rule { Widget: Skeleton, Part: headline, Style { Height: <| density_token(density or 'default', 'skeleton_row_headline_box') - 8 |>, Min_Width: 24, Corner_Radius: extra_small, Background: surface_container_highest, Border_Color: outline } }
  Rule { Widget: Skeleton, Part: supporting, Style { Height: <| density_token(density or 'default', 'skeleton_row_supporting_box') - 8 |>, Min_Width: 24, Corner_Radius: extra_small, Background: surface_container_highest, Border_Color: outline } }
  Rule { Widget: Skeleton, Part: trow, Style { Height: <| density_token(density or 'default', 'row_height') |> } }
  Rule {
    Widget: Skeleton
    Part: tcell
    Style {
      Height: <| density_token(density or 'default', 'row_height') |>
      Padding: <| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default', 'row_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule { Widget: Skeleton, Part: tbar, Style { Height: <| density_token(density or 'default', 'skeleton_bar') |>, Min_Width: 24, Corner_Radius: extra_small, Background: surface_container_highest, Border_Color: outline } }
  Rule { Widget: Skeleton, Part: divider, Style { Background: outline_variant } }
  Rule { Widget: Skeleton, Part: said, Style { Foreground: on_surface } }
}
```

## How it reaches the view

Each rule names `Widget: Skeleton` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `bar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_bar') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Corner_Radius` | `extra_small` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `line` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_line') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Align_Content` | `left` | Where its children sit: `top_left`, `Top`, `top_right`, `Left`, `center`, `Right`, `bottom_left`, `Bottom` or `bottom_right`. Not set, they fill the space across the layout. |

### `block` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `disc` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `row` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_row') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default'…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `avatar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'skeleton_circle') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_circle') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `headline_box` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_row_headline_box') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `supporting_box` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_row_supporting_box') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `headline` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_row_headline_box') - 8 \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Corner_Radius` | `extra_small` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `supporting` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_row_supporting_box') - 8 \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Corner_Radius` | `extra_small` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `trow` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'row_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |

### `tcell` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'row_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default'…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `tbar` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'skeleton_bar') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Min_Width` | `24` | The least width it can take. |
| always | `Corner_Radius` | `extra_small` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Background` | `surface_container_highest` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Border_Color` | `outline` | The color of its border: a color or a gradient. |

### `divider` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `outline_variant` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `said` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Skeleton
    Part: bar
    Style { Background: tertiary }
  }
}
```
