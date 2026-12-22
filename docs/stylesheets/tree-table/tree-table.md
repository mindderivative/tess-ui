# TreeTable_Stylesheet.tdl

The look of TreeTable is the look of the DataTable it holds (DataTable_Stylesheet.tdl): the rows, header, indent (20, 16 and 12 dp for each level at default, compact and dense) and the 24, 20 and 16 dp chevron.

The look of [`TreeTable`](../../components/tree-table.md) (in [Tree table](../../components/tree-table.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: TreeTable
Tesserae: "0.6"
---
# The look of TreeTable is the look of the DataTable it holds (DataTable_Stylesheet.tdl): the rows, header, indent (20, 16 and 12 dp for each level at default, compact and dense) and the 24, 20 and 16 dp chevron.
Styles {
  Rule { Widget: TreeTable, Part: table, Style { Background: surface } }
}
```

## How it reaches the view

Each rule names `Widget: TreeTable` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `table` (DataTable)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Background` | `surface` | Its fill: a theme role such as `surface`, `#RRGGBB`, any CSS color, or a gradient such as `linear-gradient(90deg, primary, tertiary)`. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: TreeTable
    Part: table
    Style { Background: tertiary }
  }
}
```
