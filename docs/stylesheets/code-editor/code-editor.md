# CodeEditor_Stylesheet.tdl

The look of CodeEditor: the editor surface is `surface` with 8 pixel corners and 8 pixels of padding around the text, in the type role the view is given.

The look of [`CodeEditor`](../../components/code-editor.md) (in [Code editor](../../components/code-editor.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: CodeEditor
Tesserae: "0.6"
---
# The look of CodeEditor: the editor surface is `surface` with 8 pixel corners and 8 pixels of padding around the text, in the type role the view is given.
Styles {
  Rule { Widget: CodeEditor, Part: editor, Style { Background: surface, Corner_Radius: 8, Padding: 8 } }
}
```

## How it reaches the view

Each rule names `Widget: CodeEditor` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `editor` (TextInput)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |
| always | `Corner_Radius` | `8` | Pixels, or a shape token (`none` to `extra_large`, or `full` for a pill or circle). Per corner: a list `[top_left, top_right, bottom_right, bottom_left]`, or a mapping of corners and edges (`Top`, `Right`, `Bottom`, `Left`) with the rest square. |
| always | `Padding` | `8` | Space inside it: one number, or `{Left, Right, Top, Bottom}`. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: CodeEditor
    Part: editor
    Style { Background: tertiary }
  }
}
```
