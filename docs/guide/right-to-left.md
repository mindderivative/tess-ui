# Right to Left

An app can be laid out for a language that runs from right to left (Arabic, Hebrew, Persian, Urdu and the like): a row starts at the right, the scrollbar is on the left,
and the sides that mean "where text starts" swap. This page says what is built, what needs a newer engine, and what is not built yet.

## What needs the engine

The layout itself belongs to the engine. An engine that has right-to-left support gives every node a `direction` and the logical sides below. An engine without it
**ignores** `Direction` and `Mirror_In_Rtl` (it never fails) and gives a logical side the left or right side it is in `ltr`: the same view builds and looks as it does left to right. `direction()` and `app.direction`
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
(`Padding { Left: 8 }` with `Padding_Start: 30` is 30 in `ltr`). In a style, a `Padding` or `Margin` given by a later rule or the node takes back the logical sides an earlier rule gave. An engine without right-to-left support lays them out as `ltr`: `Padding_Start` is the left padding. *(Engine, for `rtl`.)*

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

## The arrow keys

In a subtree that runs right to left the horizontal arrows mean the other way, so Left moves to the next item and Right to the previous one, the way the row reads. Home, End, Up and
Down stay. Left to right is as it was. This holds for the focus groups (a tab bar, a chip group, a button group, a segmented button, a stepper, a carousel, a toolbar), a radio
group, a menu bar (Left goes on to the next title), a submenu (Left opens it, Right closes it), a tree (Left opens a branch, Right closes it), an accordion header, a splitter, a
date picker's grid (Left is the next day), a data table's cells and a slider. A horizontal `Slider` and `RangeSlider` also run from the right: their track is painted mirrored (the
value bubbles keep their text the right way round) and Left raises the value. *(Engine.)*

A handler of your own reads the key as the row reads it with `event.step_key` in an `On_Key` (or `On_Submit`) handler, where it would read `event.key`: the key with Left and Right swapped where
the node that heard it runs right to left, and the same key otherwise (`Set { Target: forward, Value: <| event.step_key == 'arrow_right' |> }`).

In Python, `tess_ui.direction.step_key(key, node)` does the same for a key and the node (or `event.target`) that heard it, and `direction.is_rtl(node)` says whether a node runs right
to left.

## Spacing in the shipped views

The shipped views write the sides that mean "where the content starts" with the logical sides: the padding of a button, a chip, a field, a list item, a tree row, a menu item, a
dialog bar, a snackbar and a navigation item, the label column of a form row, the margin of an inset divider and of a stepper's connector, the inset of a list item's divider and the
resize handle of a table column. In `rtl` an icon before its label is on the right, a trailing shortcut or action is at the left end, and a leading gap is on the right. *(Engine.)* An
engine without right-to-left support gets the left or right side each is in `ltr` (`Padding_Start` is the left padding, `Inset_End` the right inset), so a shipped view looks as it did.
A `Padding` or `Margin` that a later rule or the node gives takes back the logical sides an earlier rule gave.

`Text_Align` takes `start`, `center` and `end` (there is no `left` or `right`), and the positions of `Align_Content` (`left`, `top_right`, ...) are the engine's start and end sides, so
text and content that start at the "left" start at the right in `rtl`.

## Not built yet

- **Other bidirectional issues.** Text that mixes directions, the caret and the selection in a right-to-left field, the tab strip's sliding indicator and its scrolling (placed from the left), the color pickers, the file
  browser's Left and Right, the dock handles, the `Peek` edges (`Slide_From` names a physical side on purpose) and the title bar's buttons have not been reviewed.
- **Locale strings.** Month and weekday names are still English; this page is about layout only.
