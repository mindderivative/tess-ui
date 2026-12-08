# Skeleton

*Beyond MD3*

## In Material Design 3

Material Design 3 has no skeleton (its loading guidance is the progress indicator). This is a still placeholder drawn in the bounds of content that is loading: gray bars for text, a block, a circle, rows of a list or rows of a table,
replaced in place when the content arrives, so the layout does not jump. It is for a region of known shape that waits 200 ms to about 3 s; use a progress indicator when the share done is known, and the button's own spinner for a button action.

## In Tesserae

`Skeleton` is a view Tesserae ships (`Skeleton_View.tdl`, `Skeleton_Stylesheet.tdl`; the rules are in `tess_ui/skeleton.py`). It is also the region that waits: its children are the content, and `Loading` says whether the content is on its way.
`Variant` is `TEXT` (the default), `BLOCK`, `CIRCLE`, `ROW` or `TABLE`; any other value is an error.

`TEXT` draws `Lines` bars (3 by default, at least 1) on line boxes of 20, 20 and 18 dp at default, compact and dense, stacked with no gap: the bar is the line box less 8 dp (12, 12 and 10), so `Lines` bars are as tall as that many lines of
text. Every bar fills `Width` but the last, which is 60 percent of it (with one line, 100 percent). `BLOCK` is a rectangle of `Width` by `Height` (the control height of the density when `Height` is left out) with the corner radius
`Corner_Radius`, a shape token (`small` by default). `CIRCLE` is a disc of `Height`, else `Width`, else the avatar size of the density (40, 32 and 24 dp). `ROW` draws `Count` rows (3 by default) of a two-line list item, 60, 48 and 40 dp high: a circle,
a headline bar at 60 percent and a supporting bar at 40 percent of the text column. `TABLE` draws `Count` rows of the data table's row height (40, 32 and 24 dp), one bar in each of `Columns` (the widths in dp, comma separated, as the table
has them; a column of 0 or less takes an equal share of the rest; three equal columns when left out) at 70 percent of the cell's content width, with the 1 dp `outline_variant` divider under each row. The table's header is not part of it.
`Width` and `Height` take dp or a percentage of the region; a bar is never narrower than 24 dp, and shapes are clipped to the region (nothing wraps or scrolls). Every shape is `surface_container_highest` with no border and no
elevation; in high contrast each also has a 1 dp `outline` border.

The wait follows the Loading States rules. While `Loading` is true the region is `busy` at once and nothing is drawn; 200 ms later the shapes appear in one frame (no fade) and the region says "Loading" once, politely; they stay at
least 400 ms, so a wait that ends at 250 ms still shows them until 600 ms. A wait that ends before 200 ms draws nothing. When `Loading` goes false the shapes go, the children take their bounds and `busy` is cleared in the same frame,
and the skeleton says nothing: what replaces it (the content, an error or an empty state) is the host's. A refresh during the minimum goes on with the same wait and says nothing again. If the focus was inside the content that the skeleton
replaced, it is on the region afterwards (the region can take the focus by code but is not a Tab stop).

The skeleton never moves: no shimmer, wave, pulse or fade, at any motion preference. Its shapes are hidden from assistive technology, take no focus, no keys and no pointer (a press passes to what is under them), and are never told apart from
the content by color alone: the state is `busy` and the "Loading" announcement. Give the call its own role and name (`A11y { Role: region, Label: Files }`); the skeleton keeps them. It holds no spinner, and does not nest.

Not built: a right-to-left layout (the toolkit has none yet), the "Still loading" text and Cancel after 10 seconds (the host adds them, as the spec says), a check that an engine-side screen reader says "Loading" once (tested as the one change of the live region's text), and the text line box of the density: the real text roles at default and compact are 16/24 and 14/20 in the toolkit
today while the skeleton follows the spec's 20 dp line, so a region filled with `body_large` text at default density is 4 dp taller per line than its skeleton (use `body_medium`).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Skeleton { ... }`. A file of the same name in your project replaces it.

### `Skeleton`

A still placeholder in the bounds of content that is loading (not Material 3 itself, which has none): gray bars for text, a block, a circle, rows of a list or rows of a table, in `surface_container_highest`. The skeleton is also the region that waits: `Loading` (true while the content is on its way) makes the region `Busy` at once, nothing is drawn for 200 ms, then the shapes appear (with one polite "Loading") and stay at least 400 ms; when `Loading` goes false the shapes are removed and the children, the content, take their bounds in the same frame. If the focus was in that content it moves to the region. The shapes never move (no shimmer, no pulse, no fade), take no focus and no pointer, and are hidden from assistive technology. A skeleton is for a region of known shape and a wait of 200 ms to about 3 s. `Variant` TEXT: `Lines` bars one line box high, every one the width of the skeleton but the last (60 percent), `block`: a rectangle `Width` by `Height` with the corner radius of the content, CIRCLE: a disc of `Height` (else `Width`), ROW: `Count` rows of a two-line list item (a circle and a bar at 60 percent and one at 40 percent), TABLE: `Count` rows of a data table row, a bar of 70 percent in each of `Columns` (dp numbers, comma separated), with the divider; the header of the table is not part of it. In high contrast each shape has a 1 dp `outline` border.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Variant` | `TEXT` or `BLOCK` or `CIRCLE` or `ROW` or `TABLE` | `TEXT` | What the skeleton stands for: TEXT (bars), BLOCK (a rectangle), CIRCLE (an avatar or an icon), ROW (two-line list rows) or TABLE (data table rows). |
| `Lines` | `int` | `3` | How many bars a TEXT skeleton has (1 or more; less counts as 1). The last is 60 percent as wide as the others. |
| `Count` | `int` | `3` | How many rows a ROW or TABLE skeleton has (1 or more; less counts as 1). |
| `Width` | `length` | `100%` | How wide the skeleton is: dp or a percentage of the region. |
| `Height` | `length` |  | How tall a BLOCK is (the control height of the density when not given) and how wide a CIRCLE is (its avatar size when neither Height nor Width is given). dp or a percentage. |
| `Columns` | `str` |  | The column widths of a TABLE in dp, comma separated, as the data table has them (0 or less takes an equal share of the rest). Three equal columns when not given. |
| `Corner_Radius` | `none` or `extra_small` or `small` or `medium` or `large` or `extra_large` or `full` | `small` | The shape token of a BLOCK: the corner radius of the content it stands for. |
| `Loading` | `bool` | `true` | Whether the content is on its way: true shows the skeleton after 200 ms (for at least 400 ms) and hides the children; false shows the children. |

Children go in the default slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `content` (Container), `shapes` (Container), `text` (Container), `line` (Container), `bar` (Container), `block` (Container), `disc` (Container), `rows` (Container), `row` (Container), `avatar` (Container), `texts` (Container), `headline_box` (Container), `headline` (Container), `supporting_box` (Container), `supporting` (Container), `table` (Container), `trow` (Container), `tcell` (Container), `tbar` (Container), `divider` (Container), `announce` (Container), `said` (Text).

Its look is in [`Skeleton_Stylesheet.tdl`](../stylesheets/skeleton/skeleton.md).

## Using it

```tdl
Container {
  Name: page
  Style { Flex_Direction: vertical, Gap: 12, Width: 480 }
  Children {
    Skeleton {
      Lines: 4
      Loading: <| loading |>
      Children {
        Text { Text: <| article |>, Typography_Role: body_medium }
      }
    }
    Skeleton {
      Variant: ROW
      Count: 5
      Loading: <| loading |>
      A11y { Role: list, Label: Files }
      Children {
        For file In <| files |> Key <| file['id'] |> {
          Text { Text: <| file['name'] |> }
        }
      }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Skeleton_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Skeleton
    Part: bar
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Bindings](../guide/bindings.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
