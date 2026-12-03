# KeyChordField_Stylesheet.tdl

The look of KeyChordField: the record button is the outlined Button of the spec (Button.md): as tall as the field beside it (40, 32 or 28 by density), a full (pill) corner, a 1 pixel `outline` border, the label and the icon in `primary`, the padding of a button with a leading icon (16 and 24, 12 and 16, 8 and 12 by density), and `primary_container` while it is recording. It has the state layer, ripple and focus ring of any pressable node, and a disabled one fades to 38%.

The look of [`KeyChordField`](../../components/key-chord-fields.md) (in [Key chord field](../../components/key-chord-fields.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: KeyChordField
Tesserae: "0.6"
---
# The look of KeyChordField: the record button is the outlined Button of the spec (Button.md): as tall as the field beside it (40, 32 or 28 by density), a full (pill) corner, a 1 pixel `outline`
# border, the label and the icon in `primary`, the padding of a button with a leading icon (16 and 24, 12 and 16, 8 and 12 by density), and `primary_container` while it is recording. It has the state layer, ripple and
# focus ring of any pressable node, and a disabled one fades to 38%.
Styles {
  Rule {
    Widget: KeyChordField
    Part: record
    Style { Corner_Radius: full, Border_Width: 1, Border_Color: outline, Padding: <| {'left': 16 if density in ('', 'default') else (12 if density == 'compact' else 8), 'right': 24 if density in ('', 'default') else (16 if density == 'compact' else 12), 'top': 0, 'bottom': 0} |> }
  }
}
```

## How it reaches the view

Each rule names `Widget: KeyChordField` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `record` (Container)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Corner_Radius` | `full` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Border_Width` | `1` | The width of its border, in pixels. |
| always | `Border_Color` | `outline` | The colour of its border: a colour or a gradient. |
| always | `Padding` | `<\| {'left': 16 if density in ('', 'default') else (12 if density == 'compact' else 8), 'right': 24 if density…` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: KeyChordField
    Part: record
    Style { Corner_Radius: tertiary }
  }
}
```
