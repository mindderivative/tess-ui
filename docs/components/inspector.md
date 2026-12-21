# Inspector

*Windows and docking*

## In Material Design 3

Material Design 3 has no developer tool. This is the panel of the toolkit's own inspector (browser developer tools are the nearest idea): the node tree of a running window, what is known of the node chosen in it, a search, a pick mode and a damage overlay. It is for the person writing an app, not for its users.

## In Tesserae

`Inspector` is a view Tesserae ships (`Inspector_View.tdl`, `Inspector_Stylesheet.tdl`; the data and the overlays are in `tess_ui/inspector.py` and `tess_ui/inspector_panel.py`). `app.run(inspector=True)`, `TESS_UI_INSPECTOR=1` or `app.enable_inspector()` opens it in a window beside the app, served by `InspectorViewModel`; Ctrl+Shift+I (the action `toggle_inspector`) shows and hides that window. The view shows what its host gives it and reads no engine itself: `Nodes` are the rows of a `Tree` (`{value, label}` and optionally `children`), `Selected` and `Expanded` are its two-way state, `Query` is the search field, `Pick` and `Damage` are two checkboxes, `Detail` is the facts of the chosen node (`{label, value}`), `Status` a line under the tree and `On_Refresh` what the Refresh button calls.

The root has `Inspector_Hidden: true`, the key that keeps a node and what is under it out of the inspector's tree, search and pick. Choosing a row outlines the node on the inspected window; `Pick` makes a click on that window choose the node under the pointer (the app does not hear the click) and ends pick mode; `Damage` outlines what each frame redrew for 300 ms. The panel is read when it opens and when Refresh is pressed or a search changes, not on every frame; the tree is built whole, not row by row as branches open.

Not built: a tree that follows the window as it changes, editing a property, the Inspector docked inside the app's own window, and the shortcut while the panel has the focus (it is listened for in the inspected window).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Inspector { ... }`. A file of the same name in your project replaces it.

### `Inspector`

The panel of the developer inspector (`tess_ui.inspector_panel`; the guide page The Inspector): a search field and a Refresh button, the `Pick` and `Damage` toggles, a tree of the inspected window's nodes, and what is known of the node chosen in it. The panel shows what its host gives it (`InspectorViewModel` does, for `app.run(inspector=True)`); it reads no engine itself. `Nodes` is the tree's rows, {value, label} and optionally {children}, as `Tree` takes them, and `Detail` the chosen node's facts, each {label, value}. `Query`, `Pick` and `Damage` are two-way. The root has `Inspector_Hidden`, so a view that shows this panel in the window it inspects does not see itself.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Nodes` | `list` | `[]` | The tree's rows: {value, label} and optionally {children}, the children being the same shape. |
| `Expanded` | `list` | `[]` | The values of the branches that are open. Two-way: give it a bare reference and the view writes it back. |
| `Selected` | `any` |  | The value of the chosen row. Two-way: give it a bare reference and the view writes it back. |
| `Query` | `str` |  | What is typed in the search field. The host filters `Nodes` by it. Two-way: give it a bare reference and the view writes it back. |
| `Pick` | `bool` | `false` | Whether pick mode is on: a click on the inspected window chooses the node under the pointer. Two-way: give it a bare reference and the view writes it back. |
| `Damage` | `bool` | `false` | Whether the inspected window outlines what each frame redrew. Two-way: give it a bare reference and the view writes it back. |
| `Detail` | `list` | `[]` | What is known of the chosen node, each {label, value}. |
| `Status` | `str` |  | A line under the tree: how many nodes it shows. |
| `On_Refresh` | `handler` |  | Called when the Refresh button is pressed: the host reads the window's tree again. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `toolbar` (Container), `find` (TextField), `refresh` (Button), `modes` (Container), `pick` (Checkbox), `damage` (Checkbox), `tree_scroll` (ScrollView), `tree` (Tree), `status` (Text), `detail` (Container), `fact` (Container), `fact_label` (Text), `fact_value` (Text).

Its look is in [`Inspector_Stylesheet.tdl`](../stylesheets/inspector/inspector.md).

## Using it

```tdl
Container {
  Name: panel
  Style { Width: 420, Height: 640 }
  Children {
    Inspector {
      Name: inspector
      Nodes: <| nodes |>
      Selected: <| selected |>
      Query: <| query |>
      Pick: <| pick |>
      Damage: <| damage |>
      Detail: <| detail |>
      On_Refresh: refresh
    }
  }
}
```

## Using it in Python

```python
if app.inspector.available:  # an engine that can be inspected
    panel = app.enable_inspector()  # what app.run(inspector=True) does first
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Inspector_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Inspector
    Part: detail
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Inspector](../guide/inspector.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
