# Grid views

A `GridView` is a collection of tiles that wraps to the width it has: files as icons, photos, cards. It is built from parts Tesserae already has, the engine's virtual list (one axis) for the rows of tiles and the
[`DataTable`](../components/data-table.md)'s selection rules and grid keys; it is not a new model. This page is the spec and an example; the parameters are in [Grid view](../components/grid-view.md).

## The spec

**Declared.** `GridView { Items: <| items |>, Min_Tile_Width: 140, Tile_Height: 120 }`. `Items` is a list of records `{label}` with optionally `icon`, `image` (the path of a picture), `caption` and any fields the host wants back.
A tile is `Min_Tile_Width` dp wide or more and `Tile_Height` tall, `Gap` dp from the next across and down. The tile is drawn by the view: the picture (or the icon) over the label and the caption, unless you give a tile of your own ([Tile template](#tile-template)); the record is what `On_Activate` gives back.

**Tile template.** A tile of your own is the children of the call written for the `tile` slot, the way a view's children go into a `Slot` (see [views calling views](view-language.md#views-calling-views)); the slot is inside the grid's loop over the items, and it **gives** the
loop's `item` (the record) and `index` (its place in the whole list) to what you wrote, so the content reads them as if it were written in the loop:

```text
GridView {
  Items: <| photos |>
  Children {
    PhotoCard { Slot: tile, Photo: <| item |>, Number: <| index + 1 |> }
  }
}
```

The grid keeps the cell: the tile's size, its chosen look, its hover layer and focus ring, its press, and the `gridcell` with its label (still the record's `label`), caption, `selected` and place; the template draws what is inside. A template may
be one node or a call of a view of your own (`PhotoCard` above), which is how a row is written elsewhere in the toolkit: a view called with the record for each item. The content follows the item: a tile whose key stays is kept and its
content reads the new record. With no children for `tile`, the default picture, icon, label and caption show. There is no other template model: it is the one way of passing children to a view. What is new is on the view language page: a `Slot`
may `Give` names of the loop it sits in (`Slot { Name: tile, Give: [index, item] }`) and may hold fallback children for when the caller wrote none.

**Groups.** `Group_By: day` names a field of the records: each run of records with the same text in that field is a group, under a heading of that text. The records stay one list in the order you give (the grid does not sort or merge), so a
value that comes back later is a new group, and a record with no text in the field has no heading (those at the start of the list come before the first heading). `Selected`, `Item_Key`, the places and the events are the records' and do not
change. A heading is a row of the list with no tile in it; it spans the whole width and is as tall as a row of tiles (`Tile_Height` and `Gap`), because the engine's virtual list has rows of one height, so the heading text sits at the
foot of that row and a small `Tile_Height` makes a compact grid. The tiles of each group are cut into rows of their own, so the last row of a group may be short. A heading of your own is the children written for the `header` slot, which
read `heading` (its text); the row is still named by that text for a screen reader. Headings do not stay at the top while their group scrolls (sticky headings are not built). `Group_By` is the one parameter that changes the rows; a
change of the field in a record, in place or by a new list, remakes the headings. The tiles in a row are as many as fit the measured width (`floor((width + gap) / (min tile width + gap))`, at least one), and share the width, so a row is full. `Columns` fixes the count when it is not 0. A change of
width remakes the rows, never the tiles of rows that are not in view.

**Selection.** `Selection_Mode` `NONE`, `SINGLE` or `MULTIPLE`; `Selected` is the list of chosen keys (two-way), a key being the record's `Item_Key` field (its place in the list when it has none); a key no tile has now stays in the
list. The rules are the `DataTable`'s, taken from it (not copied): a press chooses a tile, Ctrl toggles it, Shift chooses the range from the anchor in the order of the items, Ctrl and Shift add the range. `On_Selection_Change`
carries `{selection, count, reason, detail, anchor}`; a change the user makes is announced once as "4 selected".

**Keyboard.** One Tab stop with a current tile. Left and Right move to the previous and next tile (swapped in a right-to-left grid by `direction.step_key`, so Left is "forward" there), Up and Down to the tile above and below;
Down from a row above a shorter last row goes to the last tile; the arrows stop at the ends. Home and End go to the ends of the row of tiles (a row ends where its group does), with Ctrl to the ends of the whole grid; Page Up and Page Down move a viewport less 10 percent,
in whole rows, keeping the column. Enter activates (`On_Activate` with `{key, index, item}`, also on a double press), Space chooses or toggles, Ctrl+A chooses every tile (`MULTIPLE`), and Shift with a movement chooses the range.
Moving scrolls the tile's row into view by the least distance. With groups the arrows skip the headings, which take no focus: Left and Right go from tile to tile through the groups, Up and Down keep the column and stop at the last tile of a row
that is short (a group's last row), whichever group it is in, and a page is that many rows of tiles.

**Reordering.** `Reorderable: true` and `On_Reorder: "move_photo(event.from_index, event.to_index)"`, the same parameters and the same event as `Tabs` and `ChipGroup`: `event` is `{from_index, to_index, reason}`, `reason` being `pointer` or
`keyboard`. The places are **tiles' places in `Items`**, never rows of the list (a heading is a row and has no place): `to_index` is where the tile ends up once it is taken out and put back, as in the other components.
The grid never changes `Items`: it calls the handler and the ViewModel moves the record. A grid with no `On_Reorder` moves nothing and says nothing. A move that would leave the tile where it is calls nothing.

*The pointer.* A press on a tile, then moving 4 dp or more, picks it up (a press on a heading or between tiles does not; neither does a press on a `Drag_Source` in the tile, which is that source's drag). The grid captures the
pointer, a ghost of the tile follows it, a 2 dp `primary` line shows the gap the tile would go to (none where a drop would not move it), and the list scrolls while the pointer is within 24 dp of its top or bottom edge. Letting
go moves the tile, and Escape or a lost capture ends the drag with nothing moved. A drag does not choose the tile and the release that ends it is not a press.

*The drop math.* The engine's own reorder events find a gap inside one wrapping line; a grid is a virtual list of rows of tiles that are mostly not built, so the toolkit works the gap out from the pointer and the sizes it has
(`gridview.drop_at`, a function of numbers with no window). The row of the list is `floor((pointer_y - top + scroll) / row_height)`, the row height being `Tile_Height + Gap`; a row before the first or after the last is the first or last row of
tiles, and a heading stands for the first row of tiles of its group. The column is the number of tiles in that row whose middle the pointer is past, `ceil((x - tile_width / 2) / (tile_width + gap))` counted from the start edge, clamped to the
row, where `x` is the distance from the grid's left edge (from its **right** edge in a right-to-left grid, so the rows, the gaps and the line all mirror), and `tile_width` is what the row measures (`tile_width`). The gap is then the
place of the first tile of that row plus the column, 0 to the number of tiles; `to_index` is that gap taken through `drag.move_target` (the gaps right before and right after the tile are no move). Nothing here reads the tiles that are
built: the scroll is read from the list and a drop 5000 tiles down is as exact as one in view.

*Groups.* With `Group_By` a tile is moved **inside its group only**. The toolkit does not change a record's field, so a tile that crossed into another group would be in a place the list says is the other group's only until the app
did something the grid cannot know of: so a gap outside the tile's group is the nearest end of its own group (a pointer over another group puts the tile at the end or the start of its own, and over a heading of another group the same),
and Alt+arrow that would leave the group does nothing. A group of one tile cannot move. Without `Group_By` there is no limit and the grid is one list. To move a tile to another group the app edits the record (a menu, a drop on a target of its own).

*The keyboard.* Alt with an arrow on the current tile (not Ctrl, not Shift): Left and Right move it one place (swapped in right to left by `direction.step_key`, so Alt+Left moves it forward there, as it does in `Tabs`), Up and Down move it a whole row of
tiles, to the same column or, into a short last row, to its last tile. Nothing happens at the ends and at the edge of a group. The grid then calls `On_Reorder` with `reason: keyboard`, the current tile becomes the one that moved
(when the app has moved it in `Items`) and its row is scrolled into view, and a live region says `Moved to position N of M` (N being the new place counted from 1, M the number of tiles; the message the other components say). Without `Reorderable`
Alt and an arrow move the current tile as an arrow does.

*The remembered rows.* The cut of `Items` into rows is remembered while the list holds the same items in the same places; the app's reorder, in place or by a new list, changes the places, so the rows are cut again on the next use. The check is kept as it
was, and the groups' check also compares each record's `Group_By` field. The only addition is that each remembered row of tiles also says where its group starts and ends, which the groups rule above reads.

**Public behavior.** `Reorderable` (default `false`) and `On_Reorder` are new parameters of `GridView`; a grid that does not set them is as before: no listener is added to it and no tile moves by Alt+arrow. With `Reorderable: true` Alt with an arrow no longer moves the current tile, it
moves the tile itself (it did the same as the arrow before, the Alt being ignored). The built-in action `grid_key` takes an optional fourth argument, `alt`; a view of your own that calls it with three keeps working. `tess_ui.gridview` gains `Layout.shift`, `Layout.span_of` and
the rest of the row arithmetic, `drop_at`, `tile_at`, `gap_x`, `Drop` and `reorder`; `Layout` may be made with five lists of lines instead of three (what `Layout.of` gives). The pinned engine is enough: the drag uses the pointer events and capture `Tabs` use and no `reorder_*` event of
the engine, so there is nothing to detect and a grid without `Reorderable` is untouched.

**Accessibility.** The grid is a `grid` named by `Label`, with a `row` for each row of tiles and a `gridcell` for each tile that says its label, its caption as the description, whether it is `selected`, and its place in the whole
collection (`pos_in_set` of `set_size`). The grid names the current tile (`active_descendant`), so a tile whose row is not built can still be current. The engine has no tile or `listbox` grid role that is two-dimensional;
`grid` is the closest. The rows are the view's layout, so a screen reader hears them as rows of the grid. A heading is a `row` holding one `rowheader` named by the heading text; it is not counted in `set_size`
or `pos_in_set`, which stay the tile counts of the whole collection, so a reader does not hear a wrong total. The engine has no group or section role in a grid, so the headings are rows of the one grid rather than named groups of it; how a screen
reader speaks them is UNVERIFIED.

**Large collections.** The body is a virtual list of rows (more than 100 tiles is virtual unless `Virtual` says otherwise), 3 rows past each edge: a grid of 10000 tiles three to a row builds 18 tiles. A grid that grows past 100 tiles drops the rows out of view and builds none; one that comes back down to 100 or fewer builds the rows it did not have once, and nothing else is built again. Setting `Virtual` keeps the mode from changing with the count. The cut into rows is
remembered while the list and the width are the same; a change of width that leaves the tiles in a row as they were does nothing, and a new list is cut once, however many rows the view asks for. A tile changed in place shows at once too; the list is only checked against a copy of its tiles, so replacing the list is not needed. The last four lists asked for are remembered each, so two grids on one screen (or a grid and a table) do not make each other's rows and keys again; the keys of the items are checked against the `Item_Key` field of each item on every use, so an item added, removed, moved or re-keyed in place is seen.

**Right to left.** Left and Right swap as before, the rows start at the right, and a heading's text sits at the start edge. Up and Down keep the column counted from the start edge, in each group.

**Cost.** Without `Group_By` nothing changes: the rows are cut as before and the arrows are arithmetic. With it the cut and where each row of tiles starts are remembered, together with the field of every record, while the list, the width and
the fields are the same; each use compares them (one pass over the list), and a change of any field, a replaced record or a new list cuts again. A grid of 10000 tiles in groups of 50 builds 15 tiles, as a plain one builds 18.

**Translation.** None beyond "Items" (the default name), "No items" and "4 selected", which the `DataTable` has.

## Example

```text
GridView {
  Label: Photos
  Items: <| photos |>
  Item_Key: id
  Min_Tile_Width: 140
  Tile_Height: 140
  Selection_Mode: MULTIPLE
  Selected: <| chosen |>
  On_Activate: "open_photo(event.key)"
  Style { Height: 400 }
}
```

```python
class Photos(ViewModel):
    views = "photos"

    def __init__(self):
        super().__init__()
        self.photos = Signal([{"id": "a", "label": "Beach.jpg", "image": "/home/me/Pictures/Beach.jpg", "caption": "2 MB"},
                              {"id": "b", "label": "Notes.txt", "icon": "description"}])
        self.chosen = Signal([])
```

Reorderable:

```text
GridView {
  Label: Photos
  Items: <| photos |>
  Reorderable: true
  On_Reorder: "move_photo(event.from_index, event.to_index)"
}
```

```python
def move_photo(self, from_index, to_index):
    photos = list(self.photos.get())
    photos.insert(to_index, photos.pop(from_index))
    self.photos.set(photos)
```

Tiles of your own and groups:

```text
GridView {
  Label: Photos
  Items: <| photos |>
  Group_By: month
  Selection_Mode: SINGLE
  Children {
    PhotoCard { Slot: tile, Photo: <| item |> }
    Text { Slot: header, Text: <| heading |>, Typography_Role: title_medium, Style { Foreground: primary } }
  }
}
```

## Not built

Tiles of different sizes, sticky headings, groups that fold, moving a tile into another group (the app does that by editing the record), moving several chosen tiles at once, a dimmed tile where the dragged one was, an animation of the others making room (nothing animates, so reduced motion has
nothing to turn off), and a drag by touch with a long press (the drag is the pointer's: how a finger behaves on a scrolling grid is UNVERIFIED). A native two-dimensional virtual grid in the engine would suit very wide tiles. UNVERIFIED in a real window: that a pointer drag across rows lands where the arithmetic says (it is
tested with the pointer events the engine sends in a headless window and with the pure function, not with a pointer on a screen), the autoscroll's speed, the drop line's look in right to left, the click that follows a drag on a real pointer, and what a screen reader says for `Moved to position N of M` and for the grid after the list changed. How the scroll feels with a wheel or a touch pan on a real window is UNVERIFIED.
