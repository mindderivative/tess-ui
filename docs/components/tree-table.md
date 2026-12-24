# Tree table

*Beyond MD3*

## In Material Design 3

Material Design 3 has neither a data table nor a tree-table. The model is the WAI-ARIA treegrid pattern: the rows of a grid that open to show their children, one level inside the next, with a cell for each column.

## In Tesserae

**The spec.** `TreeTable` is a tree with columns, made from the two parts Tesserae already has: the rows are the `Tree`'s (the same flattening: each open branch's children follow it, nothing under a closed branch is
visited) and the table is the `DataTable` (its columns, sort, resize, selection, grid keys and virtual rows are used as they are; there is no third model). Nothing is built for it in the engine.

*Declared.* `TreeTable { Columns: <| columns |>, Nodes: <| nodes |>, Expanded: <| open |> }`. `Columns` is the `DataTable`'s list `{key, title, width, min_width, align, sortable, resizable}`. `Nodes` is a list of
`{value}` with the field of each column (`{value: "docs", name: "Docs", size: "", modified: "Today"}`) and optionally `{label, icon, children, lazy, loading, disabled}`, the children being the same shape; `label` is what the
tree column says when the node has no field of its key. `Tree_Column` names the column that holds the indent, the chevron and the icon (the first column when left out). A row is named by its `value`.

*Expanding.* `Expanded` is the list of values of the open branches, two-way, as for a `Tree`. A press on a branch's chevron opens or closes it and chooses nothing; a closed branch's children are not walked, so the work and
the built rows follow the rows that show, never the nodes there are. Each level is indented by the density's tree indent (20, 16 and 12 dp) after the cell's padding, then the chevron's box (24, 20 and 16 dp), and the
chevron turns a quarter when the branch is open. The icon of the node comes after it.

*Lazy children.* A node with `lazy: true` and no `children` is a branch. When the user opens it, the table writes its value to `Opened` and calls `On_Load` (once for each opening of a branch that still has no children);
the app sets the node's `loading: true` (a progress ring takes the chevron's place and the row is busy), loads, then gives the node `children` (or clears `lazy`) and clears `loading`: the same contract as `Tree`.

*Columns, sorting and resizing* are the `DataTable`'s: the table holds `Sort_Column` and `Sort_Direction` (two-way), draws the indicator and calls `On_Sort`; it sorts nothing. For a tree the host sorts the
siblings of each level and gives the nodes back, so children always stay with their parent. `On_Column_Resize`, `Selection_Mode`, `Selected`, `On_Selection_Change` and `On_Activate` are as for `DataTable`; `Selected` holds
the values of the chosen rows and a chosen row inside a branch that closes stays chosen.

*Keyboard.* The table is one Tab stop with a current cell, with all the `DataTable` keys. On the cell of the tree column, Right opens a closed branch and, on an open branch, goes to its first child; Left closes an open
branch and, on a leaf or a closed branch below the top, goes to the parent row. On another column, and with Ctrl or Shift, the arrows move one cell or extend the selection as in a `DataTable`. The two arrows swap in a
right-to-left tree (`direction.step_key`: Left opens and goes to the first child, Right closes and goes to the parent) and the chevron mirrors. Enter activates the row.

*Accessibility.* The grid is a `grid` (the engine has no `treegrid` role; the toolkit asks for one when it has it) named by `Label`; each row is a `row` of `gridcell`s that says its `level` (from 1), whether it is
`expanded` (a branch only), `busy` while its children load, and its place among its siblings (`pos_in_set` of `set_size`), as a `Tree`'s rows do. Nothing is announced beyond that, and the table has no text of its own
to translate beyond the `DataTable`'s.

*Large trees.* The rows that show are a virtual list, as for `DataTable` (more than 100 rows that show is virtual unless `Virtual` says otherwise): a tree of 10000 nodes all open builds the rows in view and 10 past each
edge (17 rows on a 300 dp table), and the change of one branch walks only the rows that show.

## Row k of N

`pos_in_set` and `set_size` count a row's siblings ("2 of 7"). With `Row_Position: true` each built row also has the description `Row {k} of {n}`: its place among all the rows that show (disabled ones count; the header
row is not counted), whether or not they are built, in the app's language. As for a [`Tree`](trees.md#row-k-of-n), a screen reader that speaks descriptions then says both places, so it is off by default. A row that is
not asked to say it has no description. When the number of rows changes, every built row is described again: cheap for a virtual table, more work with `Virtual: false` and many rows.

Not checked with a screen reader: whether it speaks the description on each arrow move, or again after Right and Left.

The rules are in `tess_ui/treetable.py` (the records), and the tree keys in `tess_ui/datatable.py`.

Not built: a tree-table with no first column indent (the chevron is always in the tree column), and a `treegrid` role for the engine.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `TreeTable { ... }`. A file of the same name in your project replaces it.

### `TreeTable`

A tree with columns (the WAI-ARIA treegrid pattern, drawn by the same code as `DataTable`; Material 3 has no tree-table): rows that open to show their children, one cell for each column. `Columns`, `Selection_Mode`, `Selected`, `sort_*`, `Virtual`, `Loading`, `Empty_Text` and the handlers `On_Sort`, `On_Selection_Change`, `On_Activate` and `On_Column_Resize` are the table's. `Nodes` is a list of {value} with the field of each column (`{Value: "docs", Name: "Docs", Size: "", Modified: "Today"}`) and optionally {label, icon, children, lazy, loading}, the children being the same shape; `Label` is what the `Tree_Column` (the first column when left out) says when the node has no field of that key. `Expanded` is the list of values of the open branches (two-way). The cell of the tree column has an indent for the level, a chevron on a branch (a progress ring while it loads) and an icon; a press on the chevron opens or closes the branch and chooses nothing; Right opens a closed branch and, on an open one, goes to its first child, Left closes an open branch and, on a leaf or a closed branch below the top, goes to the parent (the two swap in right-to-left). A lazy branch (`lazy: true`, no children) calls `On_Load` with its value in `Opened` when it opens. Only the rows that show are built, and a table of more than 100 rows that show is virtual. The table does no sorting: the host sorts the siblings of each level, so children stay with their parent. The rules are in `tess_ui/treetable.py` and `tess_ui/datatable.py`.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The accessible name of the grid: what the rows are (Files, Accounts), not the word Table. Left out, it reads Table, in the app's language. |
| `Columns` | `list` | `[]` | The columns, left to right: each {key, title, width, min_width, align, sortable, resizable}, as for `DataTable`. |
| `Nodes` | `list` | `[]` | The tree: each node {value} with a field for the key of each column, optionally {label, icon, children, lazy, loading, disabled}; children are the same shape. |
| `Tree_Column` | `str` |  | The key of the column that holds the indent, chevron and icon. Left out, the first column. |
| `Expanded` | `list` | `[]` | The values of the branches that are open. Two-way. Two-way: give it a bare reference and the view writes it back. |
| `Opened` | `any` |  | The value of the lazy branch that has just opened, written before `On_Load` is called. Two-way: give it a bare reference and the view writes it back. |
| `Sort_Column` | `str` |  | The key of the sorted column, or empty. Two-way. Two-way: give it a bare reference and the view writes it back. |
| `Sort_Direction` | `NONE` or `ASCENDING` or `DESCENDING` | `NONE` | The direction of the sort. Two-way. Two-way: give it a bare reference and the view writes it back. |
| `Selection_Mode` | `NONE` or `SINGLE` or `MULTIPLE` | `NONE` | NONE: no row is chosen; SINGLE: one row; MULTIPLE: a checkbox column and the Shift and Ctrl rules. |
| `Selected` | `list` | `[]` | The values of the chosen rows. Two-way. A chosen row inside a closed branch stays in it. Two-way: give it a bare reference and the view writes it back. |
| `Row_Position` | `bool` | `false` | Describe each row to a screen reader as "Row k of N": its place among all the rows that show, beside its place among its siblings. Off by default, as a reader that speaks descriptions then says two places. |
| `Virtual` | `any` |  | Build only the rows in view and 10 more past each edge. `true` or `false`, or left out: more than 100 rows that show is virtual. |
| `Empty_Text` | `str` |  | Shown in the body when there are no rows; the header stays. Left out, it reads No items, in the app's language. |
| `Loading` | `bool` | `false` | The nodes are on their way: the grid says it is busy at once and shows a progress bar after 200 ms. |
| `Disabled` | `bool` | `false` | The table is dimmed to 38 percent and takes no focus. |
| `Movable` | `bool` | `false` | Rows may be moved: dragged before, after or into another row, or moved with Alt and an arrow key. A node may say `Movable: false` (it cannot be picked up) or `accepts_children` (`true`: rows may be dropped into it though it has no children; `false`: nothing may be dropped into it). |
| `On_Move` | `handler` |  | Called when the user moves a row, with `{source, source_path, parent, parent_path, Index, from_parent, from_index, Position, reason}` as `event`. The app owns the data and changes `Nodes`; `event.refuse(text)` says why it did not. |
| `On_Load` | `handler` |  | Called when the user opens a lazy branch, with its value in `Opened`. The app sets the node's `Loading: true`, loads, then gives the node `children` (or clears `lazy`) and clears `Loading`. |
| `On_Sort` | `handler` |  | Called when the user changes the sort, once, with `event.column` and `event.direction`. The host supplies the nodes with each level in the new order. |
| `On_Selection_Change` | `handler` |  | Called when the user changes the chosen rows, with `{Selection, Count, reason, Detail, Anchor}` as `event`. |
| `On_Activate` | `handler` |  | Called when the user activates a row (Enter, or a double press), with `{Key, Index, Row}` as `event`. |
| `On_Column_Resize` | `handler` |  | Called once when the user finishes resizing a column, with `{column, Width}` as `event`. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `table` (DataTable).

Its look is in [`TreeTable_Stylesheet.tdl`](../stylesheets/tree-table/tree-table.md).

## Using it

```tdl
Container {
  Name: files
  Style { Flex_Direction: vertical, Width: 640, Height: 360 }
  Children {
    TreeTable {
      Label: Files
      Columns: <| columns |>
      Nodes: <| nodes |>
      Expanded: <| open |>
      Opened: <| opening |>
      Selection_Mode: SINGLE
      Selected: <| chosen |>
      On_Load: "load_children()"
      On_Sort: "resort(event)"
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# TreeTable_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: TreeTable
    Part: table
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Tree Table](../guide/tree-table.md)
- [Data Table](../components/data-table.md)
- [Trees](../components/trees.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
