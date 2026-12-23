# Design: dragging a Tree Table row to another parent

Status: built; how to use it is in [Tree tables](../guide/tree-table.md#moving-rows). The open questions were answered: one row per move, no built-in "Move to…" command, hover-opened branches stay open, the plain `Tree` later (now built the same way: `tess_ui/treeviewdrag.py`; see [Trees](../components/trees.md)).
The note below is as written before it was built. It covers moving one row before, after or into another, by pointer and by
keyboard. A move among the same siblings is part of it.

Three kinds of statement are marked:

- A fact about this repository or the engine stubs was read there. The engine stubs read are those of the `tesserae-engine` release that `pyproject.toml` pins ("pinned") and of the newer development wheel at hand ("dev").
- A choice is a proposal of this note.
- **UNVERIFIED** means it needs a real window, a real pointer or a screen reader. Nothing here was run.

## Facts on main

- `TreeTable` is a view over `DataTable`. `treetable.rows_of` makes the flat records of the rows that show, each with `tree: {level, branch, open, parent, set_size, pos_in_set, loading}`; a row is named by its `value`.
- The body is a virtual list of rows of one height, so only some rows are built.
- A node is a branch when it has a non-empty `children` or is `lazy` with none. A folder whose `children` is `[]` is a leaf.
- The table's cursor is `cur_row`, a place in the rows that show, not a row's key. `Selected` and `Expanded` hold values.
- `table_key` is given `step_key` (Left and Right already swapped in right to left), `ctrl` and `shift`, not `alt`: Alt with an arrow moves the cursor as the arrow does.
- `tess_ui.drag` has the drag session, the ghost, the 2 dp drop line, the drop outline and the edge-scroll arithmetic. It needs no window.
- `GridView` reorder does **not** use the engine's `reorder` events. It runs its own `DragSession` and works the gap out from the pointer, the row height and the scroll, because the rows that are not built have no
  rectangle. This design does the same.
- The engine's reorder (dev only; the pinned stubs do not have it) is for the children of a box, container or scroll view, not of a virtual list. It reports a place in one list and has no "into a row". It cannot do this.
- The pinned engine has `Window.announce(text, politeness)`, pointer capture and `long_press`. It has no `treegrid` role.
- `a11y.ACTIONS`, the actions assistive technology can ask of a node, is a fixed set with no move action.

## API

```text
TreeTable {
  Columns: <| columns |>
  Nodes: <| nodes |>
  Expanded: <| open |>
  Movable: true
  On_Move: "move_file(event)"
}
```

- `Movable` (bool, default `false`). Without it nothing changes: no listener, no new keys.
- `On_Move` (handler). The app owns the data: the table never changes `Nodes`.
- A node may say `movable: false` (it cannot be picked up) and `accepts_children` (`true`: rows may be dropped into it though it has no children, as for an empty folder; `false`: nothing may be dropped into it).
  Left out, a row accepts children when it is a branch.
- A `disabled` node cannot be moved or dropped into. Rows may still go before and after it. A disabled table does nothing.

`On_Move` is also the view language's name for a pointer move on a widget. `On_Reorder` is such a name too and works as a view's own handler, so this should; the first slice has a test for it, and the name falls
back to `On_Row_Move` if it does not.

### The event

| Field | Meaning |
| --- | --- |
| `source` | The value of the moved node. |
| `source_path` | The values from the top level down to the node, itself last, as it was before the move. |
| `parent` | The value of the new parent, `None` for the top level. |
| `parent_path` | The values from the top level down to the new parent, itself last; `[]` for the top level. |
| `index` | The place among the new parent's children **once the node is taken out**, so `children.insert(index, node)` is right. `None`: the app chooses (a lazy parent not loaded yet, or a sorted table). |
| `from_parent`, `from_index` | Where it was. |
| `position` | `before`, `after` or `into`: what the person aimed at. |
| `reason` | `pointer` or `keyboard`. |

A move that changes nothing calls nothing. Both paths are lists of values, so an app can walk its own data without searching it.

### Refusing

The app refuses by not changing `Nodes`. To say why, it calls `event.refuse("A file of that name is there.")`, and the table announces that text. After the handler returns the table looks for the node under
`parent`: found, it announces the move and the cursor follows; not found, it announces nothing of its own. An app that moves later (it asks a server first) is therefore not told "Not moved" by mistake; it announces
its own failure.

The static rules (`movable`, `accepts_children`, `disabled`, cycles) show while dragging. A rule the app knows only at drop time (a name clash, permissions on a server) shows only as the refusal.

## Where a drop goes

The pointer's `y` gives the row: `floor((y - top + scroll) / row_height)`, from the records, so rows that are not built are found too.

| Target row | Top part | Middle | Bottom part |
| --- | --- | --- | --- |
| Accepts children | before (top quarter) | into (middle half) | after (bottom quarter) |
| Does not | before (top half) | | after (bottom half) |

- **Into** an open or closed branch appends: `index` is the number of children. Into a lazy branch not loaded, `index` is `None`. A `loading` branch takes nothing.
- **After an open branch that shows children** means before its first child (`into`, index 0): that is where the line is drawn.
- **The gap after the last row of a subtree** is several places (after that row, after its parent, and so on up). The pointer's `x` picks the level: each indent width to the start side is one level up, never above the
  level of the row below the gap. In right to left the start side is the right.
- Below the last row: the end of the top level, or a deeper level picked by `x` as above. An empty table takes index 0 at the top.
- The line is drawn at the gap, indented to the level it would have. `into` is an outline on the target row.
- A place that would not move the node shows nothing.

**Sorted.** While `Sort_Column` is set the order of siblings is the sort's, so only `into` and the top level are offered, with `index` `None`; Alt with Up or Down does nothing.

## Cycles

A node cannot go into itself or anything under it. The new parent is refused when the source is in its path, which covers `before` and `after` a row of the source's own subtree. The check walks the parent chain in
the records, so it costs the depth, not the size of the subtree. It runs on every pointer move and again at the drop against the rows as they are then. Over a refused place there is no line, the ghost dims and the
cursor says `not_allowed`, as for a refusing `Drop_Target`.

## Pointer

- A press on a row and a move of `DRAG_START_PX` picks it up. A press on a chevron, a checkbox or the header does not. A `Drag_Source` in a cell is nearer and takes the press.
- A `DragSession` of kind `tree-row`. The grid captures the pointer (not the row, which may scroll away and be dropped by the virtual list). The row shows the dragged state; a ghost with the tree column's text follows.
- Within 24 dp of the top or bottom edge the body scrolls (`drag.edge_step`), then the target is found again.
- Escape, a lost capture, or the source leaving `Nodes` during the drag ends it with nothing moved.
- The release after a drag is not a click: it chooses nothing and does not count towards a double press.
- One row moves, the one pressed, also when several are selected.

### Open on hover

Resting in the `into` part of a closed branch that accepts the node for 700 ms opens it (`Expanded` is written; a lazy one also writes `Opened` and calls `On_Load`). Leaving the row before then cancels the timer.
A branch opened this way stays open after the drag. Rows move when it opens, so the target is found again. A branch in the source's subtree never opens.

## Keyboard

With `Movable`, on any cell of a body row:

| Keys | Move |
| --- | --- |
| Alt+Up, Alt+Down | Before the previous sibling, after the next one. |
| Alt+Right | Into the previous sibling, at its end; that sibling is opened so the row stays in sight. |
| Alt+Left | Out one level, to just after the old parent. |

In right to left Alt+Left and Alt+Right swap, through `step_key`. Where there is nowhere to go (the first sibling with Alt+Up, no previous sibling or one that takes nothing with Alt+Right, the top level with
Alt+Left) nothing is called and the table says "Already first", "Already last", "Cannot move in" or "Already at the top level". Repeating the keys reaches any place in the tree, so no pick-up mode is needed.

`table_key` gains an optional fourth argument, `alt`, as `grid_key` has; a view of one's own that calls it with three keeps working. **Behavior change:** only with `Movable`, Alt with an arrow moves the row instead of
the cursor.

Keys are not a single-pointer alternative to dragging (WCAG 2.5.7 asks for one). A "Move to…" command is the app's to offer; see the open questions.

## Cursor, selection and open state after a move

- The cursor goes to the moved row (found by value) and scrolls it into view. Dropped into a closed branch, the cursor goes to that branch and the announcement says where the row went. Without this step `cur_row`,
  a place, would be left on another row.
- `Selected` and `Expanded` hold values, so the node and its subtree stay chosen and open where they land.
- A parent that lost its last child is a leaf; its value left in `Expanded` does no harm.

## Accessibility

The engine has no `aria-grabbed` (ARIA has deprecated it), and there is no drag mode to describe. The table speaks with `Window.announce`:

- "Picked up {name}" when a pointer drag starts; "Move canceled" when it is canceled. Nothing for each target passed over.
- "Moved {name} into {parent}, position {position} of {count}" or "Moved {name} to the top level, position {position} of {count}" after a move that took.
- Without a place (`index` `None`): "Moved {name} into {parent}".
- The refusals above, or the app's text.

With `Movable` the grid's description says "Alt and arrow keys move a row". The rows keep their `level`, `pos_in_set` and `set_size`, which follow the new place. All text is in the toolkit's catalog. There is no
`treegrid` role, as today.

## Caches

`rows_of` keeps the records of each sibling list, keyed on the list's identity and checked against its place (level, parent), its nodes, their children and the open state. Two bugs there were fixed before: a node
changed in place showing a stale row, and row keys not following in-place edits. A move is the hardest case for them, so it is tested directly:

- The moved subtree's lists are the same objects at a new level and parent: they must be made again (the level and parent check does this).
- A list changed in place (one loses a node, another gains it) and a list replaced by a copy, each compared with `rows_of` on a deep copy of the result (a cold build).
- A leaf that gains a `children` key and a branch that loses its last child.
- Moving back and forth (undo), where an older entry for a list is still remembered.
- `datatable`'s remembered keys and places after a move.

The guide's example replaces the lists from the top down to each change, and tells why.

## Performance

A pointer move must not walk the tree. It reads the row from the records list by arithmetic, the siblings' place from `tree`, and the parent chain through a `{value: place}` map made once for each records list. That
is the depth of the row, whatever the number of nodes. A move itself costs what an edit costs now: the lists from the top down to the two parents are made again. With 10000 nodes in one flat list that is the whole
list; the test measures it against `timed_against_workload`, as the other large-tree tests do, and no number is claimed here.

## What is built where

| Part | File | Needs the engine |
| --- | --- | --- |
| Pure rules: target from a position, keyboard moves, cycles, the event | `tess_ui/treemove.py` (new) | No |
| Pointer drag, hover timer, edge scroll | `tess_ui/treedrag.py` (new), on `tess_ui.drag` | No (pointer events and capture, as `GridView` uses) |
| `Movable`, `On_Move`, `alt` | `TreeTable_View.tdl`, `DataTable_View.tdl`, `datatable.py` | No |
| Announcements | `Window.announce` | No (pinned) |

**No engine request blocks this.** Two would improve it, neither is asked by this note:

- A `treegrid` role (already wanted for the table as it is).
- Custom accessibility actions on a node, so that a screen reader can offer "Move up" and the rest on the row itself.

## Tests

All run in CI with no window on screen (`App` headless, `simulate`, the window's clock).

- Without a window at all: each row of the drop table, the level picked by `x` (and in right to left), no-op moves, `index` with the source taken out, cycles, `movable`, `accepts_children`, `disabled`, sorted, lazy,
  each keyboard move and its ends.
- The view: the event of a simulated pointer drag and of each key, the cursor and scroll after a move, a refusal and its text, announcements, Escape, no click after a drag, a virtual tree dragged past what is built,
  opening on hover (advance well short of 700 ms and then well past it, never to the edge), the `On_Move` name.
- Caches: the list above, in `tests/test_rows_cache.py`.
- Right to left in the view needs the dev engine, so the new test file joins that job's list in `ci.yml`.

## Slices

1. `treemove.py`, `Movable`, `On_Move`, the keys, cursor follow, announcements, cache tests, docs.
2. The pointer drag with the line, outline and edge scroll.
3. Opening on hover.

Each slice updates `docs/guide/tree-table.md`, the generated pages and schema (`tools/generate_{component_docs,schema,tdl_docs}.py`), the message catalog and `docs/changelog.md`.

## Risks

- An app may bind Alt+Left or Alt+Right itself (back and forward in a file browser). Which of the two hears the key first must be tested and written in the docs. **UNVERIFIED**.
- A desktop or compositor may take some Alt and arrow chords for itself. **UNVERIFIED**.
- A touch drag and a scroll start the same way. **UNVERIFIED**; if they clash, touch needs `long_press` to pick up.
- The quarter and half zones, the indent as a level picker and 700 ms are guesses. **UNVERIFIED**: how any of it feels with a real pointer, on a dense table above all.
- **UNVERIFIED**: the ghost and line over a real window, what a screen reader says, and the release after a drag on a real pointer (also unverified for `GridView`).

## Open questions

1. Is one row per move enough, or should a drag of a selected row take the whole selection? Recommended: one row first.
2. Should the table offer "Move to…" itself (a context menu and a picker of folders), for people who cannot drag? Recommended: not in these slices; show it in the docs as an app command.
3. Should branches opened by hovering close again when the drop lands elsewhere? Recommended: leave them open.
4. Should the plain `Tree` get the same? The rules would fit it. Recommended: after this.
