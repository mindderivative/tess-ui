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
engine has no `treegrid` role yet; `grid` with these row properties is the closest it can say. With `Row_Position: true` each row is also described "Row k of N" (see [Tree table](../components/tree-table.md#row-k-of-n)).

**Large trees.** The body is a virtual list (more than 100 rows that show, unless `Virtual` says otherwise): with 10000 nodes all open, 17 rows are built on a 300 dp table. A table that grows past 100 rows drops the rows out of view and builds none; one that comes back down to 100 rows or fewer builds the rows it did not have once (about 2 ms a row), and nothing else is built again. Setting `Virtual` to `true` or `false` keeps the mode from changing with the row count. Opening or closing a branch costs the rows that show,
not the nodes. The rows of each list of siblings are kept while the list, the open state of the branches in it and the tree column are the same, so opening or closing one branch, or replacing one node, makes only the
lists down to it again and reuses the rest. Changing a node or a list in place shows at once, as it did: the table checks the lists that show against a copy it keeps of them, so what you change is never missed. Replacing is only quicker, as the lists that did not
change are not checked and made again: copy the node and the lists that hold it down from the top (`[*nodes[:i], {**nodes[i], "size": "2 KB"}, *nodes[i + 1:]]` at each level).

**Translation.** The table has no text of its own beyond the `DataTable`'s, except what a movable one says (below), which is in the toolkit's catalog.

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

## Moving rows

`Movable: true` lets a person move one row before, after or into another, by pointer or keyboard. The table never changes `Nodes`: it calls `On_Move`, and the app moves the node. Without `Movable` nothing changes.

```text
TreeTable {
  Columns: <| columns |>
  Nodes: <| nodes |>
  Expanded: <| open |>
  Movable: true
  On_Move: "move_file(event)"
}
```

A node may say `movable: false` (it cannot be picked up) and `accepts_children` (`true`: rows may be dropped into it though it has no children, as for an empty folder; `false`: nothing may be dropped into it). Left out,
a row accepts children when it is a branch. A `disabled` node cannot be moved or dropped into; rows may still go before and after it. A row may always be reordered among its own siblings, whatever its parent accepts.
A disabled table does nothing. One row moves, also when several are selected. A plain [`Tree`](../components/trees.md) takes `Movable` and `On_Move` too, with the same event.

| `event` field | Meaning |
| --- | --- |
| `source` | The value of the moved node. |
| `source_path` | The values from the top level down to the node, itself last, as before the move. |
| `parent` | The value of the new parent, `None` for the top level. |
| `parent_path` | The values down to the new parent, itself last; `[]` for the top level. |
| `index` | The place among the new parent's children once the node is taken out, so `children.insert(index, node)` is right. `None`: the app chooses (a lazy parent not loaded, or a sorted table). |
| `from_parent`, `from_index` | Where it was. |
| `position` | `before`, `after` or `into`: what the person aimed at. |
| `reason` | `pointer` or `keyboard`. |

A move that changes nothing calls nothing. An app that moves the node:

```python
    def move_file(self, event):
        nodes = copy.deepcopy(self.nodes.get())  # replace the lists, do not change them in place

        def children_of(path):
            held = nodes
            for value in path:
                held = next(n for n in held if n["value"] == value).setdefault("children", [])
            return held

        old = children_of(event.source_path[:-1])
        node = old.pop(event.from_index)
        new = children_of(event.parent_path)
        new.insert(len(new) if event.index is None else event.index, node)
        self.nodes.set(nodes)
```

To refuse, do not change `Nodes`. To say why, call `event.refuse("A file of that name is there.")`: the table says that text. After the handler the table looks for the node under `parent`: found, it says the move and the
cursor follows; not found, it says nothing, so an app that moves later (it asks a server first) announces its own failure.

**Where a drop goes.** The pointer's `y` picks the row, `x` picks the level.

| Target row | Top part | Middle | Bottom part |
| --- | --- | --- | --- |
| Accepts children | before (top quarter) | into (middle half) | after (bottom quarter) |
| Does not | before (top half) | | after (bottom half) |

Into a branch appends. After an open branch that shows children means before its first child. The gap after the last row of a subtree is several places (after that row, after its parent, and so on): each indent width
toward the start side is one level up (the start side is the right in right to left). Below the last row is the end of the top level, or a deeper level picked the same way. A line, indented to the level, or an outline on
the row (into) shows where; nothing shows where the drop would not move the row, and over a place that is not allowed (itself or under itself, among them) the ghost dims and the pointer is `not_allowed`. While
`Sort_Column` is set the order of siblings is the sort's: only `into` and the top level are offered, with `index` `None`.

A press that moves 4 dp picks the row up (not on the chevron, a checkbox or the header). The body scrolls near its top and bottom edge. Resting 700 ms in the `into` part of a closed branch opens it (a lazy one calls
`On_Load`); it stays open. Escape, a lost capture or the row leaving the nodes ends the drag with nothing moved.

**Keyboard**, on any cell of a body row (in right to left Left and Right swap):

| Keys | Move |
| --- | --- |
| Alt+Up, Alt+Down | Before the previous sibling, after the next one. Nothing while sorted. |
| Alt+Right | Into the previous sibling, at its end; a closed one is opened so the row stays in sight. |
| Alt+Left | Out one level, to just after the old parent. |

Where there is nowhere to go the table says "Already first", "Already last", "Cannot move in", "Already at the top level", "Cannot be moved" or "Cannot move there". The table takes these keys first, so with the cursor on
a body row an app's Alt+Left and Alt+Right (back and forward) do not also run; on the header row they do. A desktop or compositor may keep some Alt and arrow chords for itself (not tried).

**Accessibility.** The grid's description says "Alt and arrow keys move a row". `Window.announce` says "Picked up {name}", "Move canceled", "Moved {name} into {parent}, position {position} of {count}" (or "to the top
level"; without a place when `index` is `None`), the refusals above and the app's text. The cursor goes to the moved row and scrolls to it; dropped by pointer into a closed branch, it goes to that branch. `Selected` and
`Expanded` hold values, so a moved node stays chosen and open. There is no command in the table for people who cannot drag (WCAG 2.5.7): offer "Move to…" in your app.

Not checked with a real pointer, a real window, touch or a screen reader.

## Not built

A "Move to…" command (the app's to offer), dragging several rows at once, dragging between two tables, custom accessibility actions on a row, and a `treegrid` role (the engine's). Tiles are the separate
[Grid View](grid-view.md).
