# Trees

*Containment*

## In Material Design 3

Material Design 3 has no tree view; this is MD3's list row, indented by depth, with a chevron on the rows
that open.

## In Tesserae

Views Tesserae ships: `Tree` (the whole tree from data), and `TreeNode` (one row, a branch with a chevron or a leaf). The rows are one flat list (`tree_rows(nodes, expanded)`):
the children of an open branch follow it.

The `Nodes` are rows, `{Value, Label}` and optionally `{Icon, children, Disabled, Selectable}`, where `children` is a list of the same shape. `Expanded` (the values of the open branches)
and `Selected` (the value of the chosen row) are two-way. Rows are 56 pixels tall, or 40 with `Compact`.

A row is indented 16 pixels plus 24 for each level, has a 24 pixel chevron that turns a quarter when its branch opens (a leaf keeps the room), an optional icon and a `body_large`
label; the chosen row is `secondary_container`. A press on a row's label chooses it and nothing else (a chosen branch keeps its state); a press on a branch's chevron opens or closes it without choosing it; a double press on a branch's label opens or closes it; Enter on a row chooses it and toggles a branch. A node can say `Selectable: false` (so can the whole `Tree`): a press on its label then opens or closes the branch and chooses nothing, as an accordion header does. One Tab stop; the up and down arrows move through the rows that show, Right
opens a branch and Left closes it, PageUp and PageDown move by a page, and typing the start of a label jumps to a row. A screen reader hears a tree whose items are flat rows with their level, their place among their siblings (`pos_in_set` of `set_size`)
and, for a branch, whether it is expanded: there is no group around the children of an open branch. `TreeNode` can be used alone for a custom tree. `Multiple: true` chooses several rows (the engine's rules: click chooses one, Ctrl+click toggles, Shift+click, Shift+Arrow and Shift+PageUp or PageDown choose a range, Space toggles, Ctrl+A chooses the rows that show); `Selection` holds the chosen values, two-way, and a chosen row inside a closed branch stays chosen; `On_Change` is called after each change to them, with `event.reason` (`pointer`, `keyboard`, `api`), `event.detail` (`select`, `toggle`, `range`, `all`, `clear`), `event.count`, `event.selection` and `event.anchor`. A branch can load its children when it first opens: a node that says `Lazy: true` and has no `Children` shows a chevron and counts as a closed branch. When the user opens it (a press on its chevron, Enter, Right, or `*` on its level) the tree writes its value to `Opened` and calls `On_Load`, once for each lazy branch that opens. The app then gives the node `Loading: true` (a small progress ring takes the chevron's place and a screen reader hears the row as busy), loads, replaces the node with one that has `Children` and no `Loading`, and the branch shows them; a node whose load found nothing loses `Lazy` and becomes a leaf. Closing a branch, a press that does not open it and a branch that already has children never call `On_Load`; a tree without `On_Load` opens a lazy branch and shows no children. `Movable: true` lets a person move one row before, after or into another, by pointer or keyboard, as in a `TreeTable`: the tree never changes `Nodes`, it calls `On_Move` with the same event, and the app moves the node or calls `event.refuse(text)`. A node may say `movable: false` and `accepts_children`. The drop zones, what is refused, opening a closed branch by resting on it and the announcements are those of [Moving rows](../guide/tree-table.md#moving-rows). What scrolls while the pointer is near its edge is the `ScrollView` around the tree (a `Tree` does not scroll itself). A press that moves 4 dp picks the row up (not on its chevron); with `Multiple` that press has already chosen the row, as any press does.

| Keys | Focus |
| --- | --- |
| Up, Down | The previous row that shows, the next one; past an end, the other end. |
| PageUp, PageDown | A page of rows up or down: the height the rows can be seen in (the `ScrollView` around the tree, else the window) less 10 percent, in rows, at least one, as in a `TreeTable`. It stops at the ends, and a disabled row is passed over. With Ctrl or Alt they do nothing. |
| Shift+PageUp, Shift+PageDown | With `Multiple`: the same move, choosing the rows from the range's start to the row reached. Without it they do nothing. |
| Home, End | The first row, the last. |
| Right, Left | Open a branch or go to its first child; close it or go to its parent. In right to left they swap. |

The row with the focus scrolls into view.

With `Movable: true`:

| Keys | Move |
| --- | --- |
| Alt+Up, Alt+Down | Before the previous sibling, after the next one. |
| Alt+Right | Into the previous sibling, at its end; a closed one is opened so the row stays in sight. |
| Alt+Left | Out one level, to just after the old parent. |

In right to left Left and Right swap. The focus goes to the moved row.

**Behavior change.** Only with `Movable: true`: Alt with an arrow on a row moves the row (without it, the arrow moved the focus, or opened or closed the branch, the Alt being ignored) and no longer reaches the app's Alt+Left and Alt+Right (back and forward).

Not checked with a real pointer, a real window, touch or a screen reader. Not built: a "Move to…" command (the app's to offer), dragging several rows at once, dragging between two trees and a context menu.

## Row k of N

`pos_in_set` and `set_size` count a row's siblings ("2 of 7"). With `Row_Position: true` each built row also has the description `Row {k} of {n}`: its place among all the rows that show (disabled ones count), whether or not
they are built, in the app's language. A screen reader that speaks descriptions then says both places, so it is off by default. When the number of rows changes, every built row is described again: cheap for a windowed tree, but with `Virtual: false` and 1000 rows, opening a branch took about four times as long headless. `TreeTable` has nothing of the kind. See the [design note](../design/tree-row-count.md).

Not checked with a screen reader: whether it speaks the description on each arrow move, or again after Right and Left. Not built: the row count on the tree node, and the same text on `TreeTable` rows.

## Large trees

A tree with more than 100 rows that show builds only the rows in view and 10 past each edge (`Virtual: true` or `false` forces it either way). "In view" is what the `ScrollView` around the tree shows, else the window;
the rows above and below that are not built are stood in for by space, so the scroll bar and the layout are as for every row. The row with the focus (or the chosen row) stays built. Put a large tree in a
`ScrollView`: without one, only the rows that fit the window are built. A change makes again only the lists it touched (`tel._tree_rows` remembers the rows of each list of siblings, as `TreeTable` does), so the cost
of a move or of opening a branch follows the rows in view, not the rows there are.

**Behavior change.** Only for a tree with more than 100 rows showing: a row far from what shows has no node, so `view.node(...)` cannot find it and a screen reader reads only the rows that are built (each still
says its place among all its siblings). The arrows, PageUp, PageDown, Home, End, type-ahead, Shift ranges, Ctrl+A, drag and Alt moves reach every row. `Virtual: false` builds them all, as before. Not tried with a real window, a wheel,
touch or a screen reader.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Tree { ... }`. A file of the same name in your project replaces it.

### `Tree`

A tree (the WAI-ARIA tree pattern in Material 3's list terms): rows that open to show their children, one level inside the next (the rows are one flat list: each open branch's children follow it, so a screen reader hears each row's level, `Pos_In_Set` and `Set_Size`, not nested groups). `Nodes` is a list of {value, label} and optionally {icon, children, disabled, lazy, loading}, the children being the same shape. `Expanded` is the list of values of the open branches and `Selected` the value of the chosen row; both are two-way. A press on a row chooses it and nothing else; a press on a branch's chevron opens or closes it (and does not choose it); a double press on a branch's label opens or closes it. A node (or the whole tree, `Selectable: false`) that is not selectable is not chosen by a press: a press on its label opens or closes it, as on an accordion's header. One Tab stop; the up and down arrows move through the rows that show, Right opens a branch and Left closes one, PageUp and PageDown move by a page, and typing the start of a label jumps to a row.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Nodes` | `list` | `[]` | The rows: {value, label} and optionally {icon, children, disabled, selectable}; children are the same shape. |
| `Expanded` | `list` | `[]` | The values of the branches that are open. Two-way: give it a bare reference and the view writes it back. |
| `Selected` | `any` |  | The value of the chosen row. Two-way: give it a bare reference and the view writes it back. |
| `Selection` | `list` | `[]` | With `Multiple`: the values of the chosen rows. Two-way. A chosen row inside a closed branch stays in it. Two-way: give it a bare reference and the view writes it back. |
| `Multiple` | `bool` | `false` | Choose several rows: click chooses one, Ctrl+click toggles, Shift+click and Shift+Arrow choose a range, Space toggles, Ctrl+A chooses every row that shows (AC-SLT-7). `Selected` then follows the last row pressed. |
| `Select_All_Key` | `bool` | `true` | With `Multiple`: whether Ctrl+A chooses every row that shows. |
| `On_Change` | `handler` |  | With `Multiple`: called after the chosen rows change, with `event.reason` (`pointer`, `keyboard` or `api`), `event.detail` (`select`, `Toggle`, `range`, `all` or `clear`), `event.count`, `event.selection` (the chosen values) and `event.anchor`. |
| `Selectable` | `bool` | `true` | Whether a press chooses a row. With `false` no row is chosen by a press and a press on a branch's label opens or closes it; a node can say `Selectable: false` for itself. |
| `Opened` | `any` |  | The value of the lazy branch that has just opened, written before `On_Load` is called. Two-way: give it a bare reference and the view writes it back. |
| `On_Load` | `handler` |  | Called when the user opens a lazy branch (a node with `lazy: true` and no children), once for each such branch (`*` can open several), with its value in `Opened`. The app sets the node's `Loading: true`, loads, then gives the node `children` (or clears `lazy` when there are none) and clears `Loading`. |
| `Compact` | `bool` | `false` | 40 pixel rows instead of 56. |
| `Row_Position` | `bool` | `false` | Describe each row to a screen reader as "Row k of N": its place among all the rows that show, beside its place among its siblings. Off by default, as a reader that speaks descriptions then says two places. |
| `Virtual` | `any` |  | Build only the rows in view (of the `ScrollView` around the tree, else of the window) and 10 more past each edge. `true` or `false`, or left out: more than 100 rows that show is virtual. |
| `Movable` | `bool` | `false` | Rows may be moved: dragged before, after or into another row, or moved with Alt and an arrow key. A node may say `Movable: false` (it cannot be picked up) or `accepts_children` (`true`: rows may be dropped into it though it has no children; `false`: nothing may be dropped into it). |
| `On_Move` | `handler` |  | With `Movable`: called when a person moves a row, with `event.source`, `event.source_path`, `event.parent`, `event.parent_path`, `event.index`, `event.from_parent`, `event.from_index`, `event.position` (`before`, `after` or `into`) and `event.reason` (`pointer` or `keyboard`). The app changes `Nodes` (the tree does not), or calls `event.refuse(text)`. |
| `Label` | `str` |  | The tree's accessible name: what the pane is (Files, Structure), not the word Tree (AC-TRE-01). Left out, it reads Tree, in the app's language. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `row` (TreeNode).

### `TreeNode`

One row of a tree: a leaf or a branch with a chevron that turns a quarter when it opens. 56 pixels tall (40 when `Compact`), indented 16 pixels plus 24 for each `Level`, with an optional 24 pixel icon and a `body_large` label; a selected row is `secondary_container`. A screen reader hears a tree item at level `level + 1`, "`Pos_In_Set` of `Set_Size`" among its siblings, a branch saying whether it is expanded; a branch whose children are loading shows a progress ring instead of the chevron and is busy. It is pressable; `Handlers: {On_Click: ...}` on the call is what a press does. `Tree` puts the rows together.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Label` | `str` |  | The row's text. |
| `Icon` | `str` |  | A leading icon. |
| `Level` | `int` | `0` | How deep it is: 0 for the top. |
| `Set_Size` | `int` | `0` | How many siblings the row has (itself included): a screen reader says "3 of 7". 0 leaves it unsaid. |
| `Pos_In_Set` | `int` | `0` | Which of its siblings the row is, from 1. 0 leaves it unsaid. |
| `Position_Text` | `str` |  | What a screen reader is told about the row besides its name: its description. A `Tree` with `Row_Position` fills it with "Row k of N". Empty: none (a tooltip then describes the row). |
| `Branch` | `bool` | `false` | It has children: a chevron shows. |
| `Expanded` | `bool` | `false` | For a branch: whether its children show. |
| `Loading` | `bool` | `false` | For a branch: its children are being loaded; a small progress ring takes the chevron's place and a screen reader hears the row as busy. |
| `Selected` | `bool` | `false` | Whether this is the chosen row. |
| `Selectable` | `bool` | `true` | Whether a press can choose the row (`false`: the label only opens or closes a branch). |
| `Compact` | `bool` | `false` | A 40 pixel row instead of 56 at density `default`. |
| `Selection_Key` | `any` |  | What names the row in a `Tree`'s `Selection`; the tree sets it. |
| `Disabled` | `bool` | `false` | Dimmed and not pressable. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `loader` (Container), `spinner` (CircularProgress), `chevron` (Icon), `chevron_space` (Container), `icon` (Icon), `label` (Text).

Its look is in [`TreeNode_Stylesheet.tdl`](../stylesheets/trees/tree-node.md).

## Using it

```tdl
Container {
  Name: files
  Style { Width: 360, Height: 420 }
  Children {
    Tree {
      Expanded: <| open |>
      Selected: <| current |>
      Nodes {
        Item {
          Value: docs
          Label: Documents
          Icon: folder
          Children {
            Item { Value: a, Label: Letter }
            Item { Value: b, Label: Reports, Children { Item { Value: q, Label: Q1 } } }
          }
        }
        Item { Value: readme, Label: Readme, Icon: file }
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import tree_node

folder = tree_node(app.window, "src", depth=0, expanded=True)
file = tree_node(app.window, "app.py", depth=1, leaf=True)
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# TreeNode_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: TreeNode
    Part: chevron
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
