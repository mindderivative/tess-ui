# CommandPalette_Stylesheet.tdl

The look of CommandPalette (ux spec Command Palette): a `surface_container_high` container with 28 dp corners at elevation 3 and 8 dp of padding, a borderless field (40, 32 and 28 dp high) with a search glass, a 1 dp `outline_variant` divider, and rows of 40, 32 and 24 dp (60, 48 and 40 with a reason line) with 4 dp corners; the title and the field are `on_surface`, every other text `on_surface_variant`. The active row is the `on_surface` state layer at 10 percent. The sizes of the container (width, top edge, height) come from the mind, which knows the window.

The look of [`CommandPalette`](../../components/command-palette.md) (in [Command palette](../../components/command-palette.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: CommandPalette
Tesserae: "0.6"
---
# The look of CommandPalette (ux spec Command Palette): a `surface_container_high` container with 28 dp corners at elevation 3 and 8 dp of padding, a borderless field (40, 32 and 28 dp high) with a search glass,
# a 1 dp `outline_variant` divider, and rows of 40, 32 and 24 dp (60, 48 and 40 with a reason line) with 4 dp corners; the title and the field are `on_surface`, every other text `on_surface_variant`.
# The active row is the `on_surface` state layer at 10 percent. The sizes of the container (width, top edge, height) come from the mind, which knows the window.
Styles {
  Rule {
    Widget: CommandPalette
    Part: surface
    Style {
      Background: surface_container_high
      Corner_Radius: 28
      Elevation: 3
      Padding: 8
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
    }
  }
  Rule {
    Widget: CommandPalette
    Part: field_row
    Style {
      Height: <| density_token(density or 'default', 'control_height') |>
      Gap: <| density_token(density or 'default', 'icon_label_gap') |>
      Padding: <| {'left': density_token(density or 'default', 'field_padding_x'), 'right': density_token(density or 'default', 'field_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule {
    Widget: CommandPalette
    Part: glass
    Style { Width: <| density_token(density or 'default', 'icon_button_icon') |>, Height: <| density_token(density or 'default', 'icon_button_icon') |>, Foreground: on_surface_variant }
  }
  Rule { Widget: CommandPalette, Part: input, Style { Flex: fill, Min_Height: 24, Foreground: on_surface, Background: transparent } }
  Rule { Widget: CommandPalette, Part: divider, Style { Height: 1, Background: outline_variant } }
  Rule {
    Widget: CommandPalette
    Part: item
    Style {
      Corner_Radius: 4
      Padding: <| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default', 'row_padding_x'), 'top': 0, 'bottom': 0} |>
    }
  }
  Rule { Widget: CommandPalette, Part: body, Style { Gap: <| density_token(density or 'default', 'icon_label_gap') |> } }
  Rule { Widget: CommandPalette, Part: header, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: lead_icon, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: title, Style { Foreground: on_surface } }
  Rule { Widget: CommandPalette, Part: reason, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: group, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: shortcut, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: live, Style { Foreground: on_surface_variant } }
  Rule { Widget: CommandPalette, Part: empty, Style { Foreground: on_surface_variant, Padding: <| {'left': 16, 'right': 16, 'top': 12, 'bottom': 12} |> } }
}
```

## How it reaches the view

Each rule names `Widget: CommandPalette` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `surface` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface_container_high` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `28` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Elevation` | `3` | A shadow level, 0 to 5. |
| always | `Padding` | `8` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |

### `field_row` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `<\| density_token(density or 'default', 'control_height') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'field_padding_x'), 'right': density_token(density or 'defaul…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `glass` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Width` | `<\| density_token(density or 'default', 'icon_button_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Height` | `<\| density_token(density or 'default', 'icon_button_icon') \|>` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `input` (TextInput)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Flex` | `fill` | How it takes room in its parent: `none` (the default) is as big as its content and never squeezed, `expand_horizontal` and `expand_vertical` take the room left over in that direction, `fill` both. |
| always | `Min_Height` | `24` | The least height it can take. |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Background` | `transparent` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `divider` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Height` | `1` | Pixels, `auto` (its content's size, or stretched), `fit-content`, a percentage of the parent such as `50%`, or a sum such as `calc(100% - 16)` or `100% - 16` (a space each side of `+` and `-`; `16px` may be written inside a sum). |
| always | `Background` | `outline_variant` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

### `item` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `4` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Padding` | `<\| {'left': density_token(density or 'default', 'row_padding_x'), 'right': density_token(density or 'default'…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

### `body` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Gap` | `<\| density_token(density or 'default', 'icon_label_gap') \|>` | Space between its children. |

### `header` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `lead_icon` (Icon)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `title` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `reason` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `group` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `shortcut` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `live` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `empty` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `on_surface_variant` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |
| always | `Padding` | `<\| {'left': 16, 'right': 16, 'top': 12, 'bottom': 12} \|>` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: CommandPalette
    Part: surface
    Style { Background: tertiary }
  }
}
```
