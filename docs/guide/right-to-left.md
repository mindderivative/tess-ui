# Right to Left

An app can be laid out for a language that runs from right to left (Arabic, Hebrew, Persian, Urdu and the like): a row starts at the right, the scrollbar is on the left,
and the sides that mean "where text starts" swap. This page says what is built, what needs a newer engine, and what is not built yet.

## What needs the engine

The layout itself belongs to the engine. An engine that has right-to-left support gives every node a `direction` and the logical sides below. An engine without it
**ignores** `Direction` and `Mirror_In_Rtl` (it never fails) and gives a logical side the left or right side it is in `ltr`: the same view builds and looks as it does left to right. `direction()` and `app.direction`
still read what the app was told, so a view can choose its own pieces, but nothing lays out from the right until the engine can.

## The direction

`Direction` is `ltr`, `rtl` or `inherit`. It is a key of any node and a field of `Style` (the two are the same), so a stylesheet rule may give it too. The root of the tree
is the window's (see below), and a node that says `inherit` (the default) takes its parent's, so one `Direction: rtl` near the top is enough. *(Engine.)*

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

A `Direction` that is not `ltr`, `rtl`, `inherit` or `auto` is an error that names the file and line. `auto` is for the text of a text field only: see "Text the user types".

## The window and the app

| Where | How |
| --- | --- |
| the window view's root | `Window { Direction: RTL }`: `LOCALE` (the default), `LTR` or `RTL`; live, so an edit of the file applies it |
| in Python | `App(direction="rtl")`; it wins over the window block, like the other window keys |
| while running | `app.set_direction("rtl")`, or `app.set_locale("he")` while the direction is `locale` |

The default is `LOCALE`: the window runs the way the locale's language is written, so an app run in an Arabic or Hebrew locale is laid out right to left without a change.
`rtl` is for Arabic (`ar`), Hebrew (`he`), Persian (`fa`), Urdu (`ur`), Pashto (`ps`), Sindhi (`sd`), Yiddish (`yi`), Dhivehi (`dv`) and Kurdish written in Arabic script (`ku_IQ@arab`), and `ltr`
for any other language, for `C` and `POSIX` and for no locale. The locale is `App(locale=)`, else the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set. While the direction is `locale`,
`app.set_locale("he")` turns the window right to left and `app.set_locale("en")` turns it back, without reopening the window; `app.direction` and `direction()` read the change. `LTR` and `RTL` are fixed:
the locale does not change them, so an app that is not ready for right to left writes `Direction: LTR` (or `App(direction="ltr")`) to stay left to right in every locale. `AUTO` is the old name of `LOCALE`:
it is still accepted and means the same, but it is deprecated. The window's own `direction` follows the app's. *(The window's layout is the engine's.)*

## Text the user types

What a person types may run the other way than the window: a Hebrew name in an English form. A text field's input (`TextField`, `TextInput`, the field of a `SearchBar`, a multi-line text area)
takes its direction from its own text: the first strong letter decides (`rtl` for a Hebrew or Arabic letter, `ltr` for any other script's), and a text with none (digits, punctuation, spaces, an empty field)
keeps the window's. It follows typing. Only the input's text does this: the label, the icons and the rest of the field follow the window. A password field (`Obscured`) always follows the window, and menus, toolbars and buttons
never change their direction by their text. A field says its own way with `Direction: ltr`, `rtl` or `inherit` in its `Style`, which turns this off for it; `Direction: auto` is the default and may be written. *(Engine.)*

The code editor is the other exception: a `CodeEditor` and its gutter are always `ltr`, as code is, in any window.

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

An icon is mirrored by its name when it does not say: the arrows and chevrons that point left or right (`arrow_back`, `arrow_forward`, `arrow_left`, `arrow_right`, `chevron_left`, `chevron_right`,
the double chevrons), `undo`, `redo`, `send`, `login`, `logout` and the indent icons. The media transport (`play`, `pause`, `skip_next`, `rewind`), `clock`, `check`, `plus`, `search` and the text styles
do not mirror, nor does an icon with another name; `tess_ui.direction.MIRROR_IN_RTL` is the list. `Mirror_In_Rtl: true` or `false` on an `Icon` (or an `IconButton`, or the `icon()` factory's node) says it explicitly and wins.

```text
Icon { Name: next, Icon: chevron_right }
Icon { Name: logo_arrow, Icon: chevron_right, Mirror_In_Rtl: false }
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

## Where things sit against an anchor

An engine's `start` and `end` placements, and its corners `top_start`, `top_end`, `bottom_start` and `bottom_end`, are its left and right sides whatever the direction. Tesserae gives the engine the other side where the
anchor runs right to left, so `Placement: end` is the side the text runs toward: a submenu opens toward the left of its item in `rtl`, a tooltip or an overlay placed `start` sits at the right of what it belongs to, and a
badge placed `top_end` is at the top left. This holds for an `Overlay` and an overlay class opened from Python (`Overlay.open(anchor, placement)`), a tooltip's `placement` and a node's `Anchor` and `Placement` style. `below`,
`above` and `center` are as they were, and so is every placement in `ltr`. *(Engine.)*

A layer is not in the subtree of its anchor, so it would take the window's direction. Tesserae gives it the direction of its anchor when it is shown (unless the layer says its own `Direction`), so a menu that opens
from a button inside a `Direction: rtl` container is laid out right to left too.

## Progress, switches and scrolling

A linear progress bar fills from the start edge: at 30 percent its right 30 percent is full in `rtl`, and the buffer and the stop dot follow (the dot is at the end edge). A `Switch` is on toward the end edge: its handle is at the
left when it is on in `rtl`, and the check on it is not flipped. A slider's thumb at 30 percent is 30 percent in from the right edge and the arrow toward the start edge (Right in `rtl`) lowers it. A snackbar sits at the start
edge (the bottom right in `rtl`), a segmented button's dividers are on the start side of their segment, and a badge over an icon sits at the end corner (the top left in `rtl`). *(Engine.)*

A horizontal `ScrollView` starts at its right end in `rtl`: offset 0 is the start, Home goes there and End goes to the left end; Left and Right scroll toward what they point at, so the first Left scrolls on in `rtl` and the first Right does
nothing. This is the engine's; Tesserae adds nothing to it.

## The mirror-image test

`tests/_mirror.py` checks a layout the way a person would: `mirror_check(build_view, physical=())` builds the same view with the window direction `ltr` and `rtl` in a window of one width, reads the layout rectangle of every
node by its view id (and of the parts a control draws itself, such as a slider's handle) and asserts that each `rtl` rectangle is the `ltr` one mirrored about the vertical center line of the view's root, within one dp (the engine
snaps each edge to a whole pixel, so a centered row of odd width rounds the other way; a view that needs more says so). A node with no area (an overlay's host, a menu's anchor) has no picture to mirror and is skipped. What a view keeps
physical on purpose is listed in `physical` with its reason, and the same reason is in the list below. The engine reads the rectangle of a scaled node (a switch's handle) before the scale, so such a node is left out of the rectangles and checked by pixels. The difference is reported by node id, the first few at a time. `tests/test_direction_mirror.py` runs it over the horizontal views the toolkit ships
(buttons, button groups, segmented buttons, chips, tabs, breadcrumbs, pagination, steppers, toolbars, menu bars, list and menu items, text fields, search bars, banners, form rows, status bars, snackbars, dialogs, navigation rails and drawers,
accordions, date pickers, sliders, switches, progress bars and a scroll view); `mirrored_pixels` is the exact check for a picture without text, such as a switch or a progress bar. They need an engine with right-to-left support and are skipped without one.

The test found these, now fixed: a segmented button's dividers, a badge over an icon, a snackbar's place, a linear progress bar and a switch were laid out or painted from the left in `rtl`.

## Parts that stay as they are, on purpose

- **The color picker's square and strips.** The saturation and value square and the hue and alpha strips are pictures: saturation grows toward the right and a strip is painted from its left end to its right
  in every direction, so they and their arrow keys (Right raises the value) stay physical. The hex field and the red, green, blue and alpha fields around them are laid out like any row: the first is at the right in `rtl`.
- **The code editor's gutter**, and a `Peek`'s edge (`Slide_From` names a physical side).
- **A `Viewport`'s world.** The viewport is left to right whatever the layout direction, and its arrow keys, the pan and the world's coordinates are physical: a drawing, a map or a node graph is not mirrored.
- **A stepper's hidden live region.** The 1 by 1 node a `Stepper` keeps for screen readers (`Opacity: 0`, at `X: 0`) has no picture to mirror.

## The tab bar, text fields, the title bar and the file browser

- **Tabs.** In `rtl` the first tab is at the right, the sliding indicator is under the selected tab (it eases to the new place as it does in `ltr`), a bar that has fewer tabs than its width starts at the right, and a scrolling
  strip starts at its right end: the chosen tab is scrolled into view from there, and the arrow keys follow the way the row reads. The bar takes its direction from its own node, so `Direction: rtl` on a parent is enough.
- **Text fields.** A leading icon is at the right in `rtl` and a trailing icon at the left, the floating label starts where the text does (it is placed with `Inset_Start`), and the padding of a search bar, a choice picker's
  button and a field is on the side it starts at.
- **The title bar.** A bar's padding is on the side it starts at: in `rtl` the icon and title are at the right and the window buttons at the left, which is where Windows and most Linux desktops put them in a right-to-left
  locale. A `padding` in the bar's own `Style` replaces it.
- **The file browser.** Alt with the arrow toward the start goes back and Alt with the other arrow goes forward, as `step_key` reads them: Alt+Right goes back in `rtl`. The crumb separators already mirror.

## Popups and the caret

A popup shown `below` or `above` a node (a menu, a picker, a date range picker's calendar, any `Overlay` with an `Anchor`) lines up with the anchor's **start** edge: in `rtl` its right edge is the anchor's right edge,
and it grows toward the left. The engine's `align` of a layer is logical (`start` is the default, and it is the right edge of an anchor that runs right to left), so the toolkit passes nothing and the engine does it;
a layer that is still too wide for the window is shifted by the engine as before. The caret of a right-to-left text field is the engine's: it starts at the right edge of the text, Home
and End are the first and last character of the text and the arrow toward the left moves it toward the end; a test on the dev engine keeps this (`tests/test_direction_popup.py`). *(Engine.)*

A tooltip is a popup and lines up the same way. A node placed against another by its style (`Style { Anchor: ... Placement: below }` or `above`) is lined up by the engine's `anchor_align` (`start` by default, also
logical): its right edge is the anchor's right edge where the anchor runs right to left, with no shift from the toolkit and no second look after the first layout, so it stays right when a width changes. The tests are in `tests/test_direction_tooltip.py`.

**`Placement: below` in `rtl` follows the logical `align`.** An overlay shown `below` or `above` an anchor that runs right to left used to be lined up by the toolkit with the physical left edge made into the start
edge (it asked for `align: end`, or shifted the node by the difference of the widths); it now follows the engine's logical `align`, so it is at the anchor's start edge (the right one) with nothing asked for. The result
is the same for a view that did not say anything about `align`; a view that placed an overlay by hand against that old shift (an `Offset` added to make up for it) moves by that much.

**A number label follows the node.** A `Text` takes `Text_Direction` (`auto`, the default, `node`, `ltr` or `rtl`) for the way its paragraph runs. `auto` is what a `Text` always did, the first strong letter of its text;
`node` follows the node's `Direction`, so `12 kg` sits at the right of its node in `rtl`; `ltr` and `rtl` fix it. A `Text` that says nothing is as it was.

## Selection in a field

A text field whose text is Hebrew or Arabic (so `rtl`, from the first strong character, see "Text the user types") selects in the visual order, which the engine does: Home puts the caret at the right end of the text,
Shift+Left extends the selection toward the left, which is later in the text, and Shift+Right toward the right; at the end, Shift+Right goes back; Ctrl+Shift+Left selects the next word (the one to the left);
Ctrl+A selects it all; a double click selects the word under the pointer and a drag selects from where it began to where it is. `tests/test_direction_selection.py` (dev engine) keeps these.

The text of a right-to-left text input is laid out from its start edge, the right: in a 300 dp wide field a Hebrew text fills the node from its right edge, next to the label and the leading icon, which follow
the direction, as it does from the left in `ltr`. `test_the_text_of_a_field_starts_at_its_right_edge` keeps this on the dev engine. Text that mixes directions in one field is under "Mixed-direction text".

## Mixed-direction text

A Latin word, a number, a URL or a file name inside Hebrew or Arabic text is ordered by the engine as the Unicode bidirectional algorithm says, and it is right: in a right-to-left paragraph the first word is at the
right, a Latin run stays whole and reads left to right in its place, `12 KB` reads `12` then `KB` toward the left, brackets and a closing full stop come after the text they close (a brackets pair is `(` at the
right of the word, drawn mirrored; a full stop at the end of the text is at the far left), and a field that starts with a Latin letter is left to right (its direction is the first strong letter, see "Text the
user types"). The isolates U+2068 and U+2069 are understood and take no room, so a translated message may wrap an interpolated value in them; the toolkit does not add them, since the order is the same without.
`tests/test_direction_mixed.py` (dev engine) keeps this. An ellipsis on a one line label keeps the start of the text at the right and cuts the end at the left. Nothing here is for the toolkit to do.

A label with no strong letter (a number, a date, `123`) takes the layout's start edge, so in a right-to-left layout it is at the right of its node, and a Hebrew text with a number between words (`שלום 123 עולם`)
starts at the left edge of its field, not outside it; `test_a_label_with_no_strong_letter_is_aligned_to_the_layouts_start_edge` and `test_a_text_with_a_number_between_hebrew_words_starts_inside_the_field` keep both on the dev engine.

One thing stays as it was, by design: a `Text` node is aligned by the start edge of its **own text** (Hebrew at the right, Latin at the left, in `ltr` and `rtl` alike), not of the layout, so a column of fixed
width labels in a Hebrew UI is ragged when a label is Latin. A `Text` whose width is `auto` sits where its row puts it, so the toolkit's own views are not affected. The engine can now align a text by the node's
direction (or by `ltr` or `rtl`) instead; the toolkit does not set it yet, so a label keeps this behavior.

Not checked: whether the engine draws a mirrored glyph for `(` in a right-to-left run (the rectangles do not say), the shaping of Arabic joins, and a table cell or list row, which are `Text` nodes.

## Window chrome

**The dock.** A dock's zones are mirrored with the layout: the `left` zone is the one at the start, at the right in `rtl`, with its resize handle on its left edge, and the first half of a split is at the right.
A resize handle follows the pointer (drag it to the right and the zone at its right gets narrower) and the arrow keys move it toward the arrow, as in `ltr`; Home and End are the smallest and largest size.
`tests/test_direction_chrome.py` (dev engine) keeps this.

**The room for macOS's traffic lights.** The OS keeps the lights at the window's left whichever way the layout runs (*unverified on a Mac: see below*), so a title bar leaves their room (`app.titlebar_inset`) at its
start in `ltr` (`<id>.inset`) and at its end in `rtl` (`<id>.inset_end`, which is out of the layout when it has no room to make), and the title and the content keep out of that corner only. Tested headless
with the inset the engine reports simulated (`titlebar_inset` event).

> **Unverified:** that macOS puts the traffic lights at the left of a window whose app runs right to left, that the engine's `titlebar_inset` is then the left corner, and how the transparent title bar looks.
> The headless test sets the inset by hand; it cannot tell. On a Mac, with the system or the app in Hebrew or Arabic: open an app with a borderless `TitleBar`, and check that the lights are at the left,
> the title is at the right with the window's icon beside it, and nothing sits under the lights. If the lights are at the right in that setting, the engine's inset needs a side (`left` or `right`) and `inset`
> and `inset_end` should follow it.

## Not built yet

- **Other bidirectional issues.** Not reviewed: glyph mirroring of brackets (the order of the runs was, see "Mixed-direction text").
- **Where the text of a right-to-left field sits.** See "Selection in a field": the engine starts it at the node's left edge.
- **Locale strings.** Month and weekday names are still English; this page is about layout only.
- **The scrollbar's side.** The engine puts the vertical scrollbar at the left edge in `rtl`; it has no query for the thumb's rectangle, so no test here reads it.
