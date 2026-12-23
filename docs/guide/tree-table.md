# Tree tables

A `TreeTable` is a tree with columns: the rows of a grid that open to show their children, one cell for each column (a file browser with Name, Size and Modified, an outline with owner and status). It is built from the two parts Tesserae
already has, the rows of a [`Tree`](../components/trees.md) and the grid of a [`DataTable`](../components/data-table.md); it is not a third model. This page is the spec and a worked example; the parameters are in
[Tree table](../components/tree-table.md).

## The spec

**Declared.** `TreeTable { Columns: <| columns |>, Nodes: <| nodes |>, Expanded: <| open |> }`. `Columns` is the `DataTable`'s: `{key, title, width, min_width, align, sortable, resizable}`. A node is `{value}` with the
field of each column, and optionally `{label, icon, children, lazy, loading, disabled}`; `Tree_Column` is the column that holds the indent, chevron and icon (the first one when left out) and says the node's `label` when the
node has no field of that key. Rows are named by `value`.

**Reuse.** The rows that show are `Tree`'s (`tel._tree_rows`); the grid is `DataTable`'s, so columns, sorting, resizing, selection, the grid keys, `Loading` and `Empty_Text` work as they do there. `DataTable` gained one
parameter, `Tree_Column`, and one handler, `On_Toggle`; with them its rows may carry `tree: {level, branch, open, parent, set_size, pos_in_set, loading}` and the cell of that column draws an indent and a chevron. Use `TreeTable`,
which makes the rows, and not `DataTable` with those, which is its hook.

**Expanding.** `Expanded` is the values of the open branches (two-way). A press on the chevron opens or closes and chooses nothing; Right and Left do the same from the keyboard. Only open branches are walked.

**Lazy children.** A node `lazy: true` with no `children` is a branch. Opening it writes its value to `Opened` and calls `On_Load`; the app sets `loading: true` on the node (a ring replaces the chevron, the row is busy),
loads, then sets `children` and clears `loading`.

**Sorting and resizing.** The `DataTable`'s: the table holds `Sort_Column` and `Sort_Direction`, draws the arrow and calls `On_Sort`; the host sorts the siblings of every level and gives back the nodes, so children stay with
their parent. A column is resized by its edge or by Ctrl+Left and Ctrl+Right on its header cell.

**Selection.** `Selection_Mode` `NONE`, `SINGLE` or `MULTIPLE`; `Selected` holds the values of the chosen rows. A chosen row inside a branch that closes stays chosen (it is not in the rows that show, and the key stays).
Shift ranges run over the rows that show.

**Keyboard.** One Tab stop with a current cell; the `DataTable` keys apply. On the cell of the tree column: Right opens a closed branch, and on an open one goes to its first child; Left closes an open branch, and on a leaf or a
closed branch below the top goes to its parent. Everywhere else the arrows move by cell. In right to left the two swap (`direction.step_key`) and the chevron mirrors.

**Accessibility.** The grid is a `grid` named by `Label`, a `row` of `gridcell`s for each node saying its `level` (from 1), `expanded` for a branch, `busy` while it loads, and `pos_in_set` of `set_size` among its siblings. The
engine has no `treegrid` role yet; `grid` with these row properties is the closest it can say.

**Large trees.** The body is a virtual list (more than 100 rows that show, unless `Virtual` says otherwise): with 10000 nodes all open, 17 rows are built on a 300 dp table. A table that grows past 100 rows drops the rows out of view and builds none; one that comes back down to 100 rows or fewer builds the rows it did not have once (about 2 ms a row), and nothing else is built again. Setting `Virtual` to `true` or `false` keeps the mode from changing with the row count. Opening or closing a branch costs the rows that show,
not the nodes. The rows of each list of siblings are kept while the list, the open state of the branches in it and the tree column are the same, so opening or closing one branch, or replacing one node, makes only the
lists down to it again and reuses the rest. Changing a node or a list in place shows at once, as it did: the table checks the lists that show against a copy it keeps of them, so what you change is never missed. Replacing is only quicker, as the lists that did not
change are not checked and made again: copy the node and the lists that hold it down from the top (`[*nodes[:i], {**nodes[i], "size": "2 KB"}, *nodes[i + 1:]]` at each level).

**Translation.** None: the table has no text of its own beyond the `DataTable`'s.

## Example

```text
TreeTable {
  Label: Files
  Columns: <| columns |>
  Nodes: <| nodes |>
  Expanded: <| open |>
  Opened: <| opening |>
  Selection_Mode: SINGLE
  Selected: <| chosen |>
  On_Load: "load_children()"
  Style { Height: 320 }
}
```

```python
class Files(ViewModel):
    views = "files"

    def __init__(self):
        super().__init__()
        self.columns = Signal([{"key": "name", "title": "Name", "width": 260, "sortable": True},
                               {"key": "size", "title": "Size", "width": 100, "align": "END"}])
        self.nodes = Signal([
            {"value": "docs", "name": "Docs", "size": "", "icon": "folder", "children": [{"value": "a", "name": "Notes.txt", "size": "2 KB"}]},
            {"value": "pics", "name": "Pictures", "size": "", "icon": "folder", "lazy": True},
        ])
        self.open = Signal([])
        self.opening = Signal("")
        self.chosen = Signal([])

    def load_children(self):
        value = self.opening.get()  # the branch that has just opened
        ...  # set loading: true on that node, load, then give it children
```

## Not built

Dragging a row to another parent (there is a [spec](../design/tree-table-reparent.md)), a `treegrid` role (the engine's), and the tile grid view (the next step of UI-16).
