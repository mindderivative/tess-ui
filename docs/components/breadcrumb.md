# Breadcrumb

*Beyond MD3*

## In Material Design 3

Material Design 3 has no breadcrumb. This is a one-line trail of the places that lead to the current one, drawn from its text button and its menu.

## In Tesserae

`Breadcrumb` is a view Tesserae ships (`Breadcrumb_View.tdl`): each ancestor is a link, the last item is the current place, and a chevron icon (or the character `/` for `Variant: PATH`) stands between them.

`Items` is the trail, root first, each `{name, value}` (and optionally `{disabled: true}`). Choosing a link, by pointer, Enter or Space, writes the item's `Value` and its place in the list to `Index` and calls `On_Navigate`
once; the host rebuilds the trail. The current item is plain text in the prominent weight: it takes no pointer, is not a Tab stop and is the `listitem` that marks `current` as `page`. The links and the overflow item
are Tab stops, in trail order. A `PATH` trail whose first item is named `/` has no separator after it. `Max_Item_Width` (160) is the widest an item is: a longer label ends with an ellipsis and has a tooltip with the whole label.

When the trail does not fit its width, the first and the last item stay and an overflow item `…` after the first hides the items that follow it, one at a time, until the rest fits. It opens a menu of the hidden items
(Enter, Space, Down Arrow or a press), and choosing one calls `On_Navigate` like a link. If even those three do not fit, the last item truncates first and then the first, to a label of at least 48 pixels, and below
that the trail is clipped at its end edge. The widths are measured with the engine's own text measuring in the font each item is drawn in, once the trail has been laid out; a trail that has not been laid out yet (its
width is 0) shows whole, and where no window exists to measure with, an estimate of 0.55 em per character stands in for the measuring. The trail is as high as a button of the density (40, 32 or 28 pixels) and its items are padded 12 (8 at compact and dense) pixels.

After a choice the focus does not get lost: if the item that had it is the current item now, or the host removed it, it moves to the nearest link before it, and when there is none to the next control after the trail.
The trail is a `navigation` (named by `Label`, "Breadcrumb" if left out) with a `list`; the overflow item is a button named by `Overflow_Label` ("More items") and described by how many items it hides. Not built:
editing the path, drag and drop onto an item, a context menu on an item, a trail that mirrors in a right-to-left layout, and larger hit areas for touch.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Breadcrumb { ... }`. A file of the same name in your project replaces it.

### `Breadcrumb`

A one-line trail of the places that lead to the current one (a folder path, a settings path): each ancestor a link, the last item the current place (plain text, not a link, not a Tab stop). `Items` is a list of {name, value}, root first, and optionally {disabled}; a press (or Enter or Space) on a link writes the item's `Value` and its place in the list to `Value` and `Index`, then calls `On_Navigate`. When the trail does not fit its width the first and the last item stay and an overflow item "…" after the first hides the items that follow it, one at a time, until the rest fits; it opens a menu of the hidden ones. A label wider than `Max_Item_Width` ends with "…" and has a tooltip with the whole label. `Variant: PATH` separates with "/" and shows no separator after a root "/". The widths are measured: see `tess_ui/breadcrumb.py`. Role: navigation, with a list of listitems; a link is a `link`; the last item is the listitem with `Current: page`.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Items` | `list` | `[]` | The trail, root first: each {name, value} and optionally {disabled}. The last item is the current place. |
| `Variant` | `TRAIL` or `PATH` | `TRAIL` | TRAIL separates with a chevron icon; PATH with the character /, for file system paths. |
| `Label` | `str` |  | The trail's accessible name. Left out, it reads Breadcrumb, in the app's language. |
| `Max_Item_Width` | `float` | `160` | The widest an item is, in dp: a longer label ends with an ellipsis and has a tooltip. |
| `Overflow_Label` | `str` |  | The accessible name and tooltip of the overflow item. Left out, it reads More items, in the app's language. |
| `Value` | `any` |  | The value of the item last chosen, written before `On_Navigate` is called. Two-way: give it a bare reference and the view writes it back. |
| `Index` | `int` | `-1` | The place in `Items` of the item last chosen, from 0, written before `On_Navigate` is called. Two-way: give it a bare reference and the view writes it back. |
| `On_Navigate` | `handler` |  | Called once for each item the user chooses (`Value` and `Index` hold it). |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `trail` (Container), `entry` (Container), `separator_icon` (Icon), `separator_text` (Text), `link` (Container), `link_text` (Text), `current` (Container), `current_text` (Text), `more` (Container), `more_text` (Text), `menu` (Menu).

Its look is in [`Breadcrumb_Stylesheet.tdl`](../stylesheets/breadcrumb/breadcrumb.md).

## Using it

```tdl
Container {
  Name: page
  Style { Flex_Direction: vertical, Gap: 12, Width: 480, Height: 160 }
  Children {
    Breadcrumb {
      Items: <| trail |>
      Value: <| where |>
      Index: <| place |>
      On_Navigate: go_to
    }
    Breadcrumb {
      Variant: PATH
      Items: <| folders |>
      Value: <| where |>
      On_Navigate: open_folder
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Breadcrumb_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Breadcrumb
    Part: link_text
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
