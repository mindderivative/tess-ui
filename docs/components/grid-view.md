# Grid view

*Beyond MD3*

## In Material Design 3

Material Design 3 has no grid view for a collection of tiles that the user moves through and chooses from (its image list and card grids are layouts). The model is the WAI-ARIA grid pattern in two directions.

## In Tesserae

`GridView` is a view Tesserae ships (`GridView_View.tdl`, `GridView_Stylesheet.tdl`; the rules are in `tess_ui/gridview.py`). `Items` is a list of records `{label}` with optionally `icon`, `image`, `caption`; a tile is
`Min_Tile_Width` dp wide or more and `Tile_Height` tall with `Gap` between tiles; the tiles of a row are as many as fit the width (or `Columns`) and share it. The body is the engine's virtual list of rows of tiles, so only
the rows in view and 3 past each edge are built (more than 100 tiles is virtual unless `Virtual` says otherwise). Selection (`Selection_Mode`, `Selected` by the `Item_Key` field, `On_Selection_Change`) uses the
`DataTable`'s rules. The grid is one Tab stop with a current tile: Left and Right (swapped in right to left), Up and Down, Home and End (Ctrl: of the grid), Page Up and Page Down, Enter activates (`On_Activate`),
Space chooses, Ctrl+A chooses all, Shift extends. A screen reader hears a `grid` of `row`s of `gridcell`s with each tile's label, caption, `selected` and place. `Group_By` (a field of the records) puts each run of records with the same text under a
heading row that spans the width (a `row` with a `rowheader`; not counted in the tile places); the arrows skip headings. A tile of your own is the call's children written with `Slot: tile`, which read `item` and `index`, and a heading of
your own is the children written with `Slot: header`, which read `heading`. The full spec is in the guide page.

Not built: tiles of different sizes, sticky or folding headings, drag to reorder.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `GridView { ... }`. A file of the same name in your project replaces it.

### `GridView`

A collection of tiles that wraps to the width it has (the WAI-ARIA grid pattern in two directions; Material 3 has no grid view): files as icons, pictures, cards. `Items` is a list of {label} and optionally {icon, image, caption, disabled} (lowercase keys; a record may carry other fields for the host). A tile is `Min_Tile_Width` dp wide or more, `Tile_Height` tall, with `Gap` between tiles: the tiles in a row are as many as fit (or `Columns` when it is not 0) and share the width. A tile is chosen by its key, the `Item_Key` field of the record (else its place in the list). `Selection_Mode` `SINGLE` chooses one tile, `MULTIPLE` the Shift and Ctrl rules of the Selection pattern; `Selected` is the list of chosen keys (two-way). The grid is one Tab stop with a current tile: Left and Right (swapped in right to left) move to the previous and next tile, Up and Down to the tile above and below (Down from a row above a short last row goes to the last tile), Home and End to the ends of the row (with Ctrl, of the grid), Page Up and Page Down a viewport, Enter activates the tile (`On_Activate` with `{Key, Index, Item}`, also on a double press), Space chooses or toggles it, Ctrl+A chooses every tile and Shift with a movement chooses the range. Only the rows of tiles in view and 3 past each edge are built (`Virtual`); give the grid a height. The rules are in `tess_ui/gridview.py`; the look is in GridView_Stylesheet.tdl. A tile of your own: children of the call written with `Slot: tile` replace what is inside a tile (the grid keeps its cell, its chosen look and its focus ring) and read `Item` and `Index`; `Group_By` puts the tiles under headings (a heading is a row of the list, as tall as a row of tiles, with no tile in it), and children with `Slot: header` replace a heading's text and read `Heading`. `Span_Field` names a field of the records whose number is how many columns a tile covers (packed in order, a tile that does not fit starts the next row; the rows stay one height).

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The accessible name of the grid: what the tiles are (Photos, Files). Left out, it reads Items, in the app's language. |
| `Items` | `list` | `[]` | The tiles, in order: each a dict with `Label` and optionally `Icon`, `image` (a picture's path), `Caption` and `Disabled`. |
| `Item_Key` | `str` | `id` | The field of a record that names the tile in `Selected`; the place of the tile in the list when a record has none. |
| `Min_Tile_Width` | `int` | `120` | The least width of a tile in dp: the tiles of a row share the width and are at least this wide. |
| `Tile_Height` | `int` | `120` | The height of a tile in dp. |
| `Gap` | `int` | `8` | The room between tiles, across and down, in dp. |
| `Columns` | `int` | `0` | The tiles in a row; 0 fits as many as the width allows. |
| `Group_By` | `str` |  | The field of a record whose text groups the tiles: each run of records with the same text is a group under a heading of that text (a record with no text in it has no heading). Left out, there are no groups. |
| `Span_Field` | `str` |  | The field of a record that says how many columns its tile covers: a whole number from 1 to the tiles in a row (more is the row, less than 1 and a record with none is 1). The tiles are packed in order: a tile that does not fit what is left of its row starts the next, and the room it leaves stays empty. A row is as tall as before. Left out, every tile covers one column. |
| `Selection_Mode` | `NONE` or `SINGLE` or `MULTIPLE` | `NONE` | NONE: no tile is chosen; SINGLE: one tile; MULTIPLE: the Shift and Ctrl rules. |
| `Selected` | `list` | `[]` | The keys of the chosen tiles. Two-way. A key no tile has now stays in it. Two-way: give it a bare reference and the view writes it back. |
| `Virtual` | `any` |  | Build only the rows of tiles in view and 3 past each edge. `true` or `false`, or left out: more than 100 tiles is virtual and fewer build every tile. |
| `Empty_Text` | `str` |  | Shown when there are no tiles. Left out, it reads No items, in the app's language. |
| `Reorderable` | `bool` | `false` | The user can move a tile: drag it (also to another row), or Alt with an arrow on the current tile (Left and Right one place, Up and Down a whole row of tiles; Left and Right are swapped in right to left). The grid never changes `Items`: it calls `On_Reorder`, and the ViewModel moves the tile. With `Group_By` a tile stays in its group. |
| `Disabled` | `bool` | `false` | The grid is dimmed to 38 percent and takes no focus. |
| `On_Selection_Change` | `handler` |  | Called when the user changes the chosen tiles, with `{Selection, Count, reason, Detail, Anchor}` as `event`; `reason` is `pointer` or `keyboard`, `Detail` is `select`, `Toggle`, `range`, `all` or `clear`. |
| `On_Reorder` | `handler` |  | Called when a tile is moved, with `{from_index, to_index, reason}` as `event` (places in `Items`, never rows; `to_index` is where the tile ends up; `reason` is `pointer` or `keyboard`): `On_Reorder: "move_photo(event.from_index, event.to_index)"`. |
| `On_Activate` | `handler` |  | Called when the user activates a tile (Enter, or a double press), with `{Key, Index, Item}` as `event`. |

Children go in the `header` slot, the `tile` slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `body` (VirtualList), `row` (Container), `heading` (Container), `heading_text` (Text), `tile` (Container), `picture` (Image), `tile_icon` (Icon), `label` (Text), `caption` (Text), `ring` (Container), `layer` (Container), `empty` (Container), `empty_text` (Text), `announce` (Container), `told` (Text).

Its look is in [`GridView_Stylesheet.tdl`](../stylesheets/grid-view/grid-view.md).

## Using it

```tdl
GridView {
  Label: Photos
  Items: <| photos |>
  Min_Tile_Width: 140
  Tile_Height: 140
  Selection_Mode: MULTIPLE
  Selected: <| chosen |>
  On_Activate: "open_photo(event.key)"
  Style { Height: 400 }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# GridView_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: GridView
    Part: tile_icon
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Grid View](../guide/grid-view.md)
- [Data Table](../components/data-table.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
