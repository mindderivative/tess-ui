# Data table

*Beyond MD3*

## In Material Design 3

Material Design 3 has no data table (the Material 2 one is gone from the current guidance). The model is the WAI-ARIA grid pattern: records as rows and fields as columns under a header row, with sortable and resizable
columns, optional row selection, a header that stays in view, rows that are built only where they show, and grid keyboard navigation.

## In Tesserae

`DataTable` is a view Tesserae ships (`DataTable_View.tdl`, `DataTable_Stylesheet.tdl`; the rules are in `tess_ui/datatable.py`). `Columns` is a list of `{key, title, width, min_width, align, sortable, resizable}`
(lowercase keys; `align` is `START` or `END`, so numbers end-align together with their header; `width` is 160 when left out, and a last column that gives none takes the room that is left) and `Rows` a list of dicts: the
cell of a column is the field of its `key`, and `icons: {key: icon}` in a record puts an icon before that cell's text. A row is named by its `Row_Key` field (its place in the list when a record has none). The table
holds no data and does no sorting. It holds the sort (`Sort_Column`, `Sort_Direction`, both two-way), draws the indicator (an arrow that turns over for descending, shown on the sorted column and as a preview on hover or
keyboard focus) and calls `On_Sort` once with `event.column` and `event.direction`; a press on a sortable header, or Enter, cycles none, ascending, descending, none, and a press on another column starts at ascending. The host
supplies the rows in the new order.

`Selection_Mode` is `NONE`, `SINGLE` or `MULTIPLE` (a checkbox column first, with a select-all checkbox that is mixed while some rows are chosen). `Selected` is the list of chosen row keys, two-way, kept when the rows
change and a key no row has stays in it; a select-all of 100000 rows builds no extra rows. The rules are the Selection pattern's: a press chooses the row, Ctrl toggles it, Shift chooses the range from the anchor, Ctrl and
Shift add the range; Space toggles (`SINGLE`: chooses), Ctrl+A chooses every row, Shift with an arrow, Home, End or a page key extends the range, and a header press never chooses a row. `On_Selection_Change` carries
`{selection, count, reason, detail, anchor}`; `On_Activate` (Enter, or a double press) `{key, index, row}`. A change the user makes is announced once as "4 selected" after 300 ms, and a sort as "Sorted by Name, ascending";
a change from code says nothing.

The grid is one Tab stop with a current cell (the grid takes the focus and names the cell, `active_descendant`, so a row that is not built can still be the current one): the arrows move one cell without wrapping,
Home and End go to the ends of the row (with Ctrl, of the grid), Page Up and Page Down move a viewport less 10 percent, and moving scrolls the cell into view by the least distance. Dragging the 4 dp region at a header cell's end
edge resizes the column (the cursor is `col_resize`, the width never goes under the column's minimum, `On_Column_Resize` is called once on release with `{column, width}`), and so does Ctrl+Left or Ctrl+Right on a header
cell, 8 dp at a time. Header and rows are 40, 32 and 24 dp tall at default, compact and dense, with 12, 8 and 4 dp of padding; the header is `surface_container`, the chosen row `secondary_container` with a `primary` bar at its start
(`surface_container_highest` while the table has not the focus), and the cell with the focus has a 2 dp ring inside it. A cell or title that does not fit ends with an ellipsis and has a tooltip with its whole text. Give the
table a height: the header stays at the top and the rows scroll. `Virtual: true` builds only the rows in view and 10 more past each edge; without it every row is built. `Loading` sets the grid busy at once and shows a bar after
200 ms; with no rows the header stays and `Empty_Text` is centered in the body.

A screen reader hears a `grid` named by `Label` with a `row` of `columnheader`s and a `row` of `gridcell`s for each record (`set_size` and `pos_in_set` are the real row count and place, also for rows that are not built);
the sorted header's description says "sorted ascending" or "sorted descending" (the engine has no sort property), chosen rows say `selected`, and each row checkbox is named "Select" and the row's first column.

Not built: the grid does not say it is multiselectable (the engine sets that only for its own selection), the tooltip of a truncated cell shows after a rest of the pointer and not at once on keyboard focus (the cell with the
focus is state of the grid, not a node that holds it), a vertical scroll bar is at the end of the columns, not of the window, when the columns are wider than the table (the two-axis virtual list the spec asks for does not
exist yet), a touch context with 48 dp rows and a 48 dp resize region, a pressed state layer on a row or header (hover and the focus ring are drawn), column reorder, hiding, frozen columns, multi-column sort, editable cells,
grouping, row expansion and a context menu (the spec leaves them out), and the pixel and contrast checks across the schemes (tested as roles and ratios, not as renders).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `DataTable { ... }`. A file of the same name in your project replaces it.

### `DataTable`

Records as rows and fields as columns under a header row (the WAI-ARIA grid pattern; Material 3 has no data table): sortable and resizable columns, optional row selection, a header that stays at the top, rows that are built only where they show (`Virtual`), and grid keyboard navigation. `Columns` is a list of {key, title, width, min_width, align, sortable, resizable} (lowercase keys; `align` is START or END, `Width` is 160 when left out and a last column with none takes the room that is left) and `Rows` a list of records (dicts): the cell of a column is the field of its `Key`, and `Icons: {Key: icon}` in a record puts an icon before that cell's text. A row is chosen by its key, the `Row_Key` field of the record (else its place in the list). The table holds no data and does no sorting: it holds the sort (`Sort_Column`, `Sort_Direction`), draws the indicator and calls `On_Sort` with `event.column` and `event.direction` (none, ascending, descending, none on each press of the same column); the host gives the rows in the new order. `Selected` is the list of chosen keys (two-way): `SINGLE` chooses one row, `MULTIPLE` adds a checkbox column and the Shift and Ctrl rules of the Selection pattern. The grid is one Tab stop with a current cell: the arrows move one cell, Home and End the ends of the row (with Ctrl, of the grid), Page Up and Page Down a viewport, Enter sorts a header cell and activates a row (`On_Activate` with `{Key, Index, Row}`, also on a double press), Space chooses or toggles the row, Ctrl+A chooses every row, Shift with an arrow, Home, End or a page key chooses the range, and Ctrl with Left or Right on a header cell changes the width of its column by 8 dp (`On_Column_Resize` with `{column, Width}`). Dragging the 4 dp edge of a header cell does the same, once on release. Give the table a height: the header stays and the rows scroll. The rules are in `tess_ui/datatable.py`; the look is in DataTable_Stylesheet.tdl. `Tree_Column` is what TreeTable.tdl sets to draw a tree: the rows are the rows that show, each with `tree: {level, branch, open, parent, set_size, pos_in_set, loading}`; the cell of that column gets an indent and a chevron, Right and Left on it open, close and go to the child or the parent, a press on the chevron calls `On_Toggle` with `{Key, Open, Index, Row}`, and a row says its level, whether it is expanded and its place among its siblings to a screen reader. Use `TreeTable`, not this, to make a tree-table.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The accessible name of the grid: what the records are (Files, Tasks), not the word Table. Left out, it reads Table, in the app's language. |
| `Columns` | `list` | `[]` | The columns, left to right: each {key, title, width, min_width, align, sortable, resizable}. |
| `Rows` | `list` | `[]` | The records, in the order to show: each a dict with a field for the key of each column; `Icons: {Key: icon}` adds an icon before a cell's text. |
| `Row_Key` | `str` | `id` | The field of a record that names the row in `Selected`; the place of the row in the list when a record has none. |
| `Sort_Column` | `str` |  | The key of the sorted column, or empty. Two-way: a press on a sortable header writes it. Two-way: give it a bare reference and the view writes it back. |
| `Sort_Direction` | `NONE` or `ASCENDING` or `DESCENDING` | `NONE` | The direction of the sort. Two-way. Two-way: give it a bare reference and the view writes it back. |
| `Selection_Mode` | `NONE` or `SINGLE` or `MULTIPLE` | `NONE` | NONE: no row is chosen; SINGLE: one row; MULTIPLE: a checkbox column and the Shift and Ctrl rules. |
| `Selected` | `list` | `[]` | The keys of the chosen rows. Two-way. A key no row has now stays in it. Two-way: give it a bare reference and the view writes it back. |
| `Virtual` | `any` |  | Build only the rows in view and 10 more past each edge; rows are one line tall either way. `true` or `false`, or left out: a table of more than 100 rows is virtual and a shorter one builds every row. |
| `Empty_Text` | `str` |  | Shown in the body when there are no rows; the header stays. Left out, it reads No items, in the app's language. |
| `Tree_Column` | `str` |  | The key of the column that holds a tree (indent, chevron, icon), for `TreeTable`: each row then has a `tree` record. Empty: a plain table. |
| `Movable` | `bool` | `false` | With `Tree_Column`, for `TreeTable`: rows may be moved to another parent by pointer or with Alt and an arrow key. |
| `Row_Position` | `bool` | `false` | With `Tree_Column`, for `TreeTable`: describe each row to a screen reader as "Row k of N": its place among all the rows. |
| `Tree_Nodes` | `list` | `[]` | For `TreeTable` with `Movable`: the nodes the rows were made from, read when a row is moved. |
| `On_Move` | `handler` |  | With `Movable`: called when the user moves a row. `TreeTable` passes its own `On_Move` here. |
| `Loading` | `bool` | `false` | The records are on their way: the grid says it is busy at once and shows a progress bar after 200 ms. |
| `Disabled` | `bool` | `false` | The table is dimmed to 38 percent and takes no focus. |
| `On_Sort` | `handler` |  | Called when the user changes the sort, once, with `event.column` and `event.direction`: `On_Sort: "sort_by(event)"`. The host supplies the rows in the new order. |
| `On_Selection_Change` | `handler` |  | Called when the user changes the chosen rows, with `{Selection, Count, reason, Detail, Anchor}` as `event`; `reason` is `pointer` or `keyboard`, `Detail` is `select`, `Toggle`, `range`, `all` or `clear`. |
| `On_Activate` | `handler` |  | Called when the user activates a row (Enter, or a double press), with `{Key, Index, Row}` as `event`. |
| `On_Toggle` | `handler` |  | With `Tree_Column`: called when the user opens or closes a branch (the chevron, Right or Left), with `{Key, Open, Index, Row}` as `event`; the host changes which branches are open. |
| `On_Column_Resize` | `handler` |  | Called once when the user finishes resizing a column (the pointer released, or a key), with `{column, Width}` as `event`. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `hscroll` (ScrollView), `sheet` (Container), `header` (Container), `hcell` (Container), `hlayer` (Container), `check_all` (Checkbox), `sort_lead` (Icon), `title` (Text), `sort_trail` (Icon), `hring` (Container), `hdivider` (Container), `handle` (Container), `handle_line` (Container), `hline` (Container), `body_box` (Container), `body` (VirtualList), `row` (Container), `cell` (Container), `check` (Checkbox), `tree_lead` (Container), `tree_spinner` (CircularProgress), `tree_chevron` (Icon), `cell_icon` (Icon), `text` (Text), `ring` (Container), `bar` (Container), `rlayer` (Container), `divider` (Container), `empty` (Container), `empty_text` (Text), `progress` (LinearProgress), `announce` (Container), `said` (Text), `told` (Text).

Its look is in [`DataTable_Stylesheet.tdl`](../stylesheets/data-table/data-table.md).

## Using it

```tdl
Container {
  Name: files
  Style { Flex_Direction: vertical, Width: 640, Height: 360 }
  Children {
    DataTable {
      Label: Files
      Columns: <| columns |>
      Rows: <| rows |>
      Row_Key: id
      Selection_Mode: MULTIPLE
      Selected: <| chosen |>
      Sort_Column: <| sort_by |>
      Sort_Direction: <| sort_direction |>
      On_Sort: "resort(event)"
      On_Activate: "open_file(event.key)"
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# DataTable_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: DataTable
    Part: header
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Bindings](../guide/bindings.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
