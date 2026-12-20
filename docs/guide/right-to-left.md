# Right to Left

An app can be laid out for a language that runs from right to left (Arabic, Hebrew, Persian, Urdu and the like): a row starts at the right, the scrollbar is on the left,
and the sides that mean "where text starts" swap. This page says what is built, what needs a newer engine, and what is not built yet.

## What needs the engine

The layout itself belongs to the engine. An engine that has right-to-left support gives every node a `direction` and the logical sides below. An engine without it
**ignores** every key on this page that is marked "engine" (it never fails): the same view builds and looks as it does left to right. `direction()` and `app.direction`
still read what the app was told, so a view can choose its own pieces, but nothing lays out from the right until the engine can.

## The direction

`Direction` is `ltr`, `rtl` or `inherit`. It is a key of any node and a field of `Style` (the two are the same), so a stylesheet rule may give it too. The root of the tree
is `ltr`, and a node that says `inherit` (the default) takes its parent's, so one `Direction: rtl` near the top is enough. *(Engine.)*

```tdl
Container {
  Name: row
  Direction: rtl
  Style { Width: 300, Height: 40 }
  Children {
    Text { Name: first, Text: One }
    Text { Name: second, Text: Two }
  }
}
```

In `rtl` a horizontal row starts at its right edge and runs left, so `first` is at the right. A scroll view puts its scrollbar on the left. The engine does both; Tesserae adds
nothing to them. A node inside can say `Direction: ltr` to be laid out the other way again (a code sample, a phone number).

A `Direction` that is not `ltr`, `rtl` or `inherit` is an error that names the file and line.

## The window and the app

| Where | How |
| --- | --- |
| the window view's root | `Window { Direction: RTL }`: `LTR`, `RTL` or `AUTO`; live, so an edit of the file applies it |
| in Python | `App(direction="rtl")`; it wins over the window block, like the other window keys |
| while running | `app.set_direction("rtl")` |

The default is `LTR`: an app does not turn right to left by itself because it is run in an Arabic locale. `AUTO` (or `direction="auto"`) takes the direction of the
locale's language: the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set, read when the app is made (or when `set_direction("auto")` is called), is `rtl` for Arabic
(`ar`), Hebrew (`he`), Persian (`fa`), Urdu (`ur`), Pashto (`ps`), Sindhi (`sd`), Yiddish (`yi`), Dhivehi (`dv`) and Kurdish written in Arabic script (`ku_IQ@arab`), and `ltr`
for any other language, for `C` and `POSIX` and for no locale. The window's own `direction` follows the app's. *(The window's layout is the engine's.)*

A view reads the direction the app has, resolved to `ltr` or `rtl`:

```tdl
Text {
  Name: hint
  Text: <| 'Swipe from the right' if direction() == 'rtl' else 'Swipe from the left' |>
}
```

`direction()` is read when the view is built; `app.direction.get()` in a binding follows a later `set_direction`. Neither sees a `Direction` a single node gives itself.

## Sides that follow the direction

`Style` has logical sides next to `Padding`, `Margin` and the insets: `Padding_Start`, `Padding_End`, `Margin_Start`, `Margin_End`, `Inset_Start` and `Inset_End`. A start
side is the left in `ltr` and the right in `rtl`; an end side is the other one. A logical side wins over the physical side it lands on, whichever is written first
(`Padding { Left: 8 }` with `Padding_Start: 30` is 30 in `ltr`). *(Engine.)*

```tdl
Container {
  Name: card
  Direction: rtl
  Style { Width: 300, Height: 40, Padding_Start: 20, Padding_End: 5 }
  Children {
    Rect { Name: dot, Style { Width: 30, Height: 10, Background: primary } }
  }
}
```

## Pictures that point

An arrow or a chevron that points the way text runs must point the other way in `rtl`. `Mirror_In_Rtl: true` on an `Icon`, an `Image` or an `Svg` paints it flipped
left to right while its direction is `rtl`; layout does not change, and an up or down chevron looks the same either way. Two nested mirrors cancel. *(Engine.)*

```tdl
Icon { Name: next, Icon: chevron_right, Mirror_In_Rtl: true }
```

`IconButton` takes the same `Mirror_In_Rtl` and passes it to its icon. The shipped views already set it on the icons that point sideways:

| Icon | Where |
| --- | --- |
| the chevron between the parts of a trail | `Breadcrumb` |
| the chevron before a submenu | `MenuItem` |
| the chevron that opens a tree branch (it turns to point down when open) | `TreeNode` |
| the back arrow | `SearchBar`, `SideSheetPanel` |
| back and forward, and the chevron between folders of the path | `FileDialog` |
| previous and next page | `Pagination` |
| previous and next month | `DatePicker`, `DateRangePicker` |

These do **not** mirror, because they point up or down: the chevrons of `Accordion`, `ChoicePicker`, `SplitButton`, `FontList`, `IconPicker` and `TokenButton`, and the
sort arrow of `DataTable`. The fold arrows of the code editor sit in a gutter that stays on the left, and a `Button`'s `Icon` and `Trailing_Icon`, a `TopAppBar`'s leading icon and any
icon an app names itself are the app's to mirror: write `Mirror_In_Rtl: true` where the icon points sideways.

## Not built yet

- **Keys.** The arrow keys are not swapped: Left is still Left in a row, a tab strip, a menu bar, a slider and a date grid, even where the row now runs the other way.
- **Spacing in the shipped views.** They still use physical left and right (`Padding { Left: 12, Right: 16 }`, `Align_Content: left`), so a button's icon and label gap, the
  insets of a field or a list item do not yet swap with the direction. The logical sides exist for them to move to.
- **Other bidirectional issues.** Text that mixes directions, the caret and the selection in a right-to-left field, `Text_Align: left` against `start`, positions that name a
  physical side (`Placement`, popups opening to the right) and the title bar's buttons have not been reviewed.
- **Locale strings.** Month and weekday names are still English; this page is about layout only.
