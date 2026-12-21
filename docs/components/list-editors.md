# List editor

*Selection and input*

## In Material Design 3

Material Design 3 has no editor for a list of values. An app whose people keep a list (the words of a launcher's filter, the outputs of a layout, the colours of a palette) needs one, and it is built from what MD3
does describe: a column of rows, each with a field of its own kind and icon buttons to move and remove it, and a button that adds.

## In Tesserae

Two views and one control. `ListEditor` is the view you use. `ListEditorRow` is one of its rows, and `ListModel` is the control that draws nothing and is the editor's mind (`tess_ui.list_controls`: the items,
the edits and the identity of each item, which the view reaches through the names it binds to it).

`Value` is a Python list, two-way. `Item_Kind` says what every item is, and each row has the widget of that kind: `text` an outlined text field, `number` a spin box (bounded by `Least` and `Most`, stepped by `Step`;
a whole number stays an `int` when the step is whole, else it is a `float`), `bool` a switch, `enum` a button that shows the item's label and opens a menu of `Choices` (plain values, or `{Value, Label}`) and `colour`
a swatch that opens the colour picker in a popup (`'#rrggbb'` or `'#rrggbbaa'` text). A row also has Move up, Move down and Remove buttons (the first row cannot move up, the last cannot move down), and the Add
button under the rows appends an item of the kind: empty text, the least number (or 0), false, the first choice, black. `Min_Items` stops Remove (and says why under the list), `Max_Items` (0 is no limit)
stops Add; an empty list says "No items".

Writing. A text row writes when Enter is pressed or the field is left, never per key; a spin box, a switch, a menu and a colour picker write when they change. An edit writes a new list in which only the edited item differs,
and `On_Change` is called after it. A list the app sets is shown as it is and never rewritten: an item that does not fit the kind (`"x"` among numbers, a choice that is not one, a colour that is not one) is
shown as the kind's nearest value (0, the first choice, black) and left exactly as it was until the person edits that row. Each item has an identity of its own that stays with it when it is moved, so a row keeps
what is in it (a field being typed in, an open menu) when other rows move or go, and a list the app sets has new rows. Turning a list into text and back (a TDL list `[a, b, c]`) is not the editor's job.

The keyboard. Tab goes through each row's field or button, then Move up, Move down and Remove, and on to the next row and the Add button; Enter or Space press a button, the arrows are the spin box's and the menu's,
Escape closes a menu or a colour popup. A screen reader hears a group named by `Label`, a `list` of `listitem`s named by it and their place (`Shortcuts 2`), each widget with the same name, and buttons that say
"Move up", "Move down", "Remove" and the Add button's label; the message under the list is an alert. A disabled editor edits nothing. The look is in `ListEditor_Stylesheet.tdl` (the empty note and the message); the
rows' widgets look as their own do. With an app density the buttons and a text row are 40, 32 and 28 pixels, the gap between a row's controls is 8, 8 and 4 and the gap between rows 8, 4 and 4. Not built: dragging a row to move it, Alt+arrow keys to move one (a handler cannot yet choose between three calls by the key), items of mixed kinds, and items that are themselves lists.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `ListEditor { ... }`. A file of the same name in your project replaces it.

### `ListEditor`

A list editor: the items of a list as rows, each with the widget of the item kind (`Item_Kind`: `Text` a text field, `number` a spin box bounded by `Least` and `Most`, `bool` a switch, `enum` a button that opens a menu of `Choices`, `colour` a colour picker in a popup), and buttons to move a row up or down and to remove it, and an Add button that appends an item of the kind (empty text, the least number or 0, false, the first choice, black). `Value` is the list and is two-way: an edit writes a new list in which only the edited item differs, and `On_Change` is called after each edit the person makes; a list the app sets is shown as it is, with new rows, and never rewritten. `Min_Items` and `Max_Items` bound the length. The keyboard: Tab goes through each row's widget and buttons, Enter or Space press a button. Turning a list into TDL text and back is not its job. What the parts do is in the ListModel control (`tess_ui.list_controls`), which this view drives by writing a numbered command to `cmd`.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Value` | `list` | `[]` | The list: its items are all of `Item_Kind`. Two-way: give it a bare reference and the view writes it back. |
| `Item_Kind` | `text` or `number` or `bool` or `enum` or `colour` | `text` | The kind of every item. |
| `Choices` | `list` | `[]` | An enum's choices: plain values, or {value, label}. |
| `Least` | `float` |  | A number's least. |
| `Most` | `float` |  | A number's most. |
| `Step` | `float` | `1` | A number's step; whole numbers stay ints when it is whole. |
| `Min_Items` | `int`, 0 or more | `0` | The fewest items: the remove buttons stop at it. |
| `Max_Items` | `int`, 0 or more | `0` | The most items (0 for no limit): the Add button stops at it. |
| `Label` | `str` |  | What a screen reader calls the list; an item is called by it and its place. Left out, it reads Items, in the app's language. |
| `Add_Label` | `str` |  | The Add button's label. Left out, it reads Add, in the app's language. |
| `Add_Button` | `bool` | `true` | false: the editor has no Add button of its own (the caller puts one where it likes and asks for an item with `Add_Request`). |
| `Add_Request` | `int` | `0` | A number the caller raises to ask for one more item (the same as pressing Add): each change to a number above 0 adds one. |
| `Disabled` | `bool` | `false` | Dimmed and not editable. |
| `On_Change` | `handler` |  | Called after each edit the person makes. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `model` (ListModel), `rows` (Container), `item` (ListEditorRow), `empty` (Text), `message_text` (Text), `actions` (Container), `add` (Button).

Its look is in [`ListEditor_Stylesheet.tdl`](../stylesheets/list-editors/list-editor.md).

### `ListEditorRow`

One row of a list editor: the widget of the item kind (a text field, a spin box, a switch, a button that opens a menu of choices, or a colour picker in a popup) and the buttons that move the row up and down and remove it. It does not hold the list: when the person changes the item it writes the new value to `Typed` (a number, `true` or `false`, or a choice as text) and calls `On_Commit`, which is the list editor's to answer. A text field commits on Enter and when it is left, the others when they change. The row keeps what the person has typed and not yet committed, which is why the list editor gives each item a row of its own that follows it when it moves.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Kind` | `text` or `number` or `bool` or `enum` or `colour` | `text` | The kind of the item: which widget the row has. |
| `Item` | `any` |  | The item, as its kind has it (it seeds what the row shows; a change the app makes is a new row). |
| `Options` | `list` | `[]` | An enum's choices, as {value, label}. |
| `Least` | `float` |  | A number's least. |
| `Most` | `float` |  | A number's most. |
| `Step` | `float` | `1` | A number's step. |
| `Label` | `str` |  | What a screen reader calls the item. Left out, it reads Item, in the app's language. |
| `Position` | `int` | `1` | The row's place in the list, from 1, for a screen reader. |
| `First` | `bool` | `false` | The first row: it cannot move up. |
| `Last` | `bool` | `false` | The last row: it cannot move down. |
| `Can_Remove` | `bool` | `true` | Whether the remove button works. |
| `Disabled` | `bool` | `false` | Dimmed and not editable. |
| `Typed` | `any` |  | Written when the item is changed: its new value as text. Two-way: give it a bare reference and the view writes it back. |
| `On_Commit` | `handler` |  | Called after `Typed` has been written. |
| `On_Up` | `handler` |  | Called by the move up button. |
| `On_Down` | `handler` |  | Called by the move down button. |
| `On_Remove` | `handler` |  | Called by the remove button. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `cell` (Container), `text` (TextField), `number` (SpinBox), `flag` (Switch), `choice` (Button), `choices` (Menu), `colour` (ColourPicker), `up` (IconButton), `down` (IconButton), `remove` (IconButton).

### `ListModel`

The list editor's mind: it draws nothing. It holds the items of one kind, does the edits a row sends as commands, and tells the view through the names it is bound to.

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Value` | `list` | `[]` | The list. An edit writes a new list in which only the edited item differs; a list the app sets is never normalised. Two-way. |
| `Item_Kind` | `str` | `text` | The kind of every item: `Text`, `number`, `bool`, `enum` or `colour`. |
| `Choices` | `list` | `[]` | An `enum`'s choices: plain values, or {value, label}. |
| `Least` | `float` |  | A `number`'s least. |
| `Most` | `float` |  | A `number`'s most. |
| `Step` | `float` |  | A `number`'s step; a whole number stays an int when the step is one. |
| `Min_Items` | `int` |  | The fewest items: `remove` does nothing at it. |
| `Max_Items` | `int` |  | The most items (0 for no limit): `add` does nothing at it. |
| `Add_Request` | `int` |  | A number the caller raises to ask for one more item (what its own Add button does): each change to a number above 0 adds one. |
| `Command` | `str` |  | What to do, written as text that starts with a number that is new each time (`7 key arrow_down`): `set 2 new text` (item 2 is now that text; a number, `true` or `false`, a choice's value or a colour as its text), `add`, `remove 2`, `up 2`, `down 2`. |
| `Rows` | `list` |  | Output: written to the name it is bound to. The items as {uid, value}: the uid stays with an item when it is moved, and the value is as the item kind has it. Two-way. |
| `Options` | `list` |  | Output: written to the name it is bound to. An `enum`'s choices as {value, label}. Two-way. |
| `Count` | `int` |  | Output: written to the name it is bound to. How many items. Two-way. |
| `Can_Add` | `bool` |  | Output: written to the name it is bound to. Whether `add` would add. Two-way. |
| `Can_Remove` | `bool` |  | Output: written to the name it is bound to. Whether `remove` would remove. Two-way. |
| `Message` | `str` |  | Output: written to the name it is bound to. Why the last edit did nothing (the list is at its fewest, or `Item_Kind` is not a kind); empty when nothing is wrong. Two-way. |
| `Disabled` | `bool` |  |  |

## Using it

```tdl
Container {
  Name: launcher
  Style { Flex_Direction: vertical, Gap: 16, Width: 520, Height: 420, Padding: 16 }
  Children {
    ListEditor {
      Value: <| words |>
      Label: "Filter words"
      Add_Label: "Add word"
      On_Change: words_changed
    }
    ListEditor {
      Value: <| levels |>
      Item_Kind: enum
      Choices {
        Item { Value: low, Label: Low }
        Item { Value: high, Label: High }
      }
      Max_Items: 4
    }
    ListEditor {
      Value: <| sizes |>
      Item_Kind: number
      Least: 0
      Most: 64
    }
  }
}
```

## Using it in Python

```python
from tess_ui.list_controls import ListModel

model = ListModel("number", [1, 2, 3], least=0, most=10)
model.set(1, "50")        # a row sends the new item as text: 2 becomes 10
model.move(2, -1)         # the item keeps its identity: [1, 3, 10]
model.values              # [1, 3, 10]
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# ListEditor_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: ListEditor
    Part: empty
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Controls](../guide/controls.md)
- [Spin Boxes](../components/spin-boxes.md)
- [Colour Pickers](../components/colour-pickers.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
