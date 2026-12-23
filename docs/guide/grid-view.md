# Grid views

A `GridView` is a collection of tiles that wraps to the width it has: files as icons, photos, cards. It is built from parts Tesserae already has, the engine's virtual list (one axis) for the rows of tiles and the
[`DataTable`](../components/data-table.md)'s selection rules and grid keys; it is not a new model. This page is the spec and an example; the parameters are in [Grid view](../components/grid-view.md).

## The spec

**Declared.** `GridView { Items: <| items |>, Min_Tile_Width: 140, Tile_Height: 120 }`. `Items` is a list of records `{label}` with optionally `icon`, `image` (the path of a picture), `caption` and any fields the host wants back.
A tile is `Min_Tile_Width` dp wide or more and `Tile_Height` tall, `Gap` dp from the next across and down. The tile is drawn by the view: the picture (or the icon) over the label and the caption. A tile of your own design
is not built (there is no per-item template yet); the record is what `On_Activate` gives back, so a host can show more elsewhere.

**Columns.** The tiles in a row are as many as fit the measured width (`floor((width + gap) / (min tile width + gap))`, at least one), and share the width, so a row is full. `Columns` fixes the count when it is not 0. A change of
width remakes the rows, never the tiles of rows that are not in view.

**Selection.** `Selection_Mode` `NONE`, `SINGLE` or `MULTIPLE`; `Selected` is the list of chosen keys (two-way), a key being the record's `Item_Key` field (its place in the list when it has none); a key no tile has now stays in the
list. The rules are the `DataTable`'s, taken from it (not copied): a press chooses a tile, Ctrl toggles it, Shift chooses the range from the anchor in the order of the items, Ctrl and Shift add the range. `On_Selection_Change`
carries `{selection, count, reason, detail, anchor}`; a change the user makes is announced once as "4 selected".

**Keyboard.** One Tab stop with a current tile. Left and Right move to the previous and next tile (swapped in a right-to-left grid by `direction.step_key`, so Left is "forward" there), Up and Down to the tile above and below;
Down from a row above a shorter last row goes to the last tile; the arrows stop at the ends. Home and End go to the ends of the row, with Ctrl to the ends of the grid; Page Up and Page Down move a viewport less 10 percent,
in whole rows, keeping the column. Enter activates (`On_Activate` with `{key, index, item}`, also on a double press), Space chooses or toggles, Ctrl+A chooses every tile (`MULTIPLE`), and Shift with a movement chooses the range.
Moving scrolls the tile's row into view by the least distance.

**Accessibility.** The grid is a `grid` named by `Label`, with a `row` for each row of tiles and a `gridcell` for each tile that says its label, its caption as the description, whether it is `selected`, and its place in the whole
collection (`pos_in_set` of `set_size`). The grid names the current tile (`active_descendant`), so a tile whose row is not built can still be current. The engine has no tile or `listbox` grid role that is two-dimensional;
`grid` is the closest. The rows are the view's layout, so a screen reader hears them as rows of the grid.

**Large collections.** The body is a virtual list of rows (more than 100 tiles is virtual unless `Virtual` says otherwise), 3 rows past each edge: a grid of 10000 tiles three to a row builds 18 tiles. A grid that grows past 100 tiles drops the rows out of view and builds none; one that comes back down to 100 or fewer builds the rows it did not have once, and nothing else is built again. Setting `Virtual` keeps the mode from changing with the count. The cut into rows is
remembered while the list and the width are the same; a change of width that leaves the tiles in a row as they were does nothing, and a new list is cut once, however many rows the view asks for. A tile changed in place shows at once too; the list is only checked against a copy of its tiles, so replacing the list is not needed.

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

## Not built

A tile template of your own, tiles of different sizes, items grouped under headings, and drag to reorder; a native two-dimensional virtual grid in the engine would suit very wide tiles. How the scroll feels with a wheel or a
touch pan on a real window is UNVERIFIED.
