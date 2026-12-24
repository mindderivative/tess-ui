# Rich text editor

*Beyond MD3*

## In Material Design 3

Material Design 3 has no rich text editor. This is a multi-line editor whose runs can be bold, italic, underlined or struck through, with a toolbar of toggle buttons and the keys Ctrl+B, Ctrl+I, Ctrl+U and
Ctrl+Shift+X. It is a component to be hosted: the document goes in, the person's typing and formatting are written to it, and `On_Change` says the person changed it.

## In Tesserae

`RichEditor` is a view Tesserae ships (`RichEditor_View.tdl`, `RichEditor_Stylesheet.tdl`): a row of toggle `IconButton`s (bold, italic, underline, strikethrough, in a group with the role toolbar) over a multi-line
`TextInput` that is bound to a `RichDoc` (`tess_ui.richtext_model`, see the guide on the rich text model). The look is the `surface` color with 8 pixel corners and 8 pixels of padding.

The contract is its parameters. `Document` is the `RichDoc`: the one place the formatting lives, so a program that changes it (`doc.toggle`, `doc.replace`, `doc.assign`) is followed by the field, and the person's edits
keep the marks with their words. Left out, the field is plain text and the buttons are disabled. `Text` is two-way and holds the plain text. `Toolbar` (true by default) shows the buttons; `Read_Only` allows selecting and copying
but no edit or format and disables the buttons; `Label` (default `Rich text editor`) is the accessible name; `Typography_Role` and `Wrap` are as in the code editor; `Undo_Stack` (a `tess_ui.history.UndoStack`) makes
each formatting change one step on it; `On_Change` is called after each edit the person makes, with the document already holding it.

With a selection, a button or key flips the mark over the selection (off when every character already has it). With only a caret it sets the format of the text typed next, and a move of the caret drops it.
A button shows whether the format at the caret is on, and the field's accessible description names it (for example "Bold, Italic") so a screen reader can say what a key did.
The commands are handler actions, each taking the `Name` the component has where it is used: `rich_toggle(name, mark)` (`bold`, `italic`, `underline` or `strike`), `rich_set_link(name, href)`, `rich_set_color(name, color)`
and `rich_selection(name)` (the selection as a pair of character offsets).

A link is drawn in the primary color and underlined; opening it is the host's. The text input inside is named `editor`, so `focus('editor')` in the view that holds the component gives it the keyboard.

With `Images` (a picture store such as `tess_ui.rich_images.FolderImages`) the document's images are drawn in the text and there is an Insert image button; a picture can also be pasted or dropped in, and each one needs a
description. That needs an engine whose text input takes inline images (the development engine); on another there is no button and an image is one character. See the guide on the rich text editor.

Not built: a custom color entry, resizing or aligning an image, and the marks moving with an edit on an engine that cannot do it for the field. Not checked in a real window: an input
method's composition with marks, the painting of marks under the colors of a syntax, and how an image looks in the line.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `RichEditor { ... }`. A file of the same name in your project replaces it.

### `RichEditor`

The rich text editor: a multi-line text field whose runs can be bold, italic, underlined or struck through, with a toolbar of toggle buttons and the keys Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X. The content is a `RichDoc` (`tess_ui.richtext_model`) given as `Document`: the document is the one place the formatting lives, so a program that edits it (`doc.toggle`, `doc.replace`, `doc.assign`) is followed by the field, and the person's typing and formatting are written to it. With a selection a button or key flips the mark over the selection; with only a caret it sets the format of the next typed text (a move of the caret drops it). `Text` is the plain text, kept in step with the document. Commands for the host to call from a handler: `rich_toggle(name, mark)`, `rich_set_link(name, href)`, `rich_set_color(name, color)`, `rich_set_size(name, size)`, `rich_set_family(name, family)` and `rich_selection(name)`, with `Name` the name this view has where it is used. `Undo_Stack` (a `tess_ui.history.UndoStack`) makes each formatting change one undoable step. A link button and Ctrl+K ask for the address in a small dialog (`rich_apply_link`: only http, https and mailto are taken; the address is only stored, never opened by the editor). Bulleted and numbered lists (nested up to level 5: Tab and Shift+Tab in an item, Ctrl+] and Ctrl+[) are paragraph formats of the document: two buttons, Ctrl+Shift+8 and Ctrl+Shift+7, Enter goes on in a list, Enter in an empty item makes it one level shallower (at level 0 it ends the list), Enter keeps the level, `rich_indent(name, delta)` nests the items one level (Tab outside a list is left as it was; Escape then Tab is the engine's own), Backspace at the start of an item makes it one level shallower, and at level 0 takes it out of the list. Their markers are drawn in a gutter beside the text (not in the text), on the side each paragraph starts on. `rich_toggle_list(name, kind)`, `rich_ask_link(name)`, `rich_apply_link(name, url)` and `rich_remove_link(name)` are commands too. Quotes and code blocks are paragraph formats too: two buttons, Ctrl+Shift+9 and Ctrl+Alt+Shift+C (`rich_toggle_quote(name)`, `rich_toggle_code(name)`), marked by bars in the gutter; in a code block the buttons of marks, the link and the picture are off. Enter and Backspace leave a block as they leave a list. Headings 1 to 3 are paragraph formats too: a style button opens a menu (Paragraph, Heading 1 to 3) and Ctrl+Alt+1 to 3 toggle them (Ctrl+Alt+0 makes a plain paragraph); `rich_set_heading(name, level)` is the command. A color button opens a small palette of theme colors (and one to take the color off): `rich_ask_color(name)` and `rich_apply_color(name, color)`. The color is a mark of the document and never the only carrier of meaning. With `Images` (a picture store) on an engine that draws them, the document's images show in the text, an image button asks for a file and a description (`rich_ask_image(name)`, `rich_insert_image(name, source, alt)`), and a picture can be pasted or dropped in. The palette's Custom color button shows a `ColourPickerPanel` (no alpha, no swatches) and an Apply button: nothing changes before Apply, which calls `rich_apply_color` with `#rrggbb`. Not built: resizing or aligning an image, spans that move with an edit on every engine, text drawn over an IME composition.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Document` | `any` |  | The `RichDoc` being edited. Left out, the field is plain text and the buttons are disabled. |
| `Text` | `str` |  | The plain text: the person's edits are written to it, and a text the program sets shows. Two-way: give it a bare reference and the view writes it back. |
| `Toolbar` | `bool` | `true` | The row of formatting buttons above the text. |
| `Read_Only` | `bool` | `false` | The text can be selected and copied but not changed or formatted; the buttons are disabled. |
| `Label` | `str` |  | The editor's accessible name. Left out, it reads Rich text editor, in the app's language. |
| `Typography_Role` | `str` | `body_medium` | The type role of the text. |
| `Wrap` | `NONE` or `WORD` | `WORD` | WORD wraps a long line at the width of the editor; NONE scrolls sideways. |
| `Undo_Stack` | `any` |  | A `tess_ui.history.UndoStack`: each formatting change is one step on it. |
| `Images` | `any` |  | The picture store (`tess_ui.rich_images.FolderImages`, or an object of the app's with `load` and `add`): with it the document's images are drawn and pictures can be inserted, on an engine whose text input takes inline images. Left out, or on another engine, there is no image button and an image is one character of the text. |
| `On_Change` | `handler` |  | Called after the person has changed the text (the document already holds it). |
| `On_Link` | `handler` |  | Called when a link of the document is followed, with the link's name as `event.href`: a Ctrl+click on it, or a click in a `Read_Only` editor. It needs an engine whose text input has link spans; on another it is never called. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `toolbar` (Container), `heading` (Button), `bold` (IconButton), `italic` (IconButton), `underline` (IconButton), `strike` (IconButton), `color` (IconButton), `link` (IconButton), `image` (IconButton), `bulleted` (IconButton), `numbered` (IconButton), `quote` (IconButton), `code` (IconButton), `body` (Container), `gutter_left` (Container), `bar_left` (Rect), `marker_left` (Text), `editor` (TextInput), `gutter_right` (Container), `bar_right` (Rect), `marker_right` (Text), `heading_menu` (Menu), `color_popup` (Overlay), `palette` (Container), `swatches` (Container), `swatch` (IconButton), `color_clear` (IconButton), `custom_color` (Button), `custom_scroll` (ScrollView), `custom_picker` (ColourPickerPanel), `custom_apply` (Button), `color_warning` (Text), `link_dialog` (Dialog), `link_address` (TextField), `link_remove` (Button), `link_cancel` (Button), `link_apply` (Button), `image_dialog` (Dialog), `image_choose` (Button), `image_file` (Text), `image_description` (TextField), `image_cancel` (Button), `image_apply` (Button).

Its look is in [`RichEditor_Stylesheet.tdl`](../stylesheets/rich-editor/rich-editor.md).

## Using it

```tdl
Container {
  Name: panel
  Style { Flex_Direction: vertical, Gap: 8, Width: 480, Height: 240, Padding: 16 }
  Children {
    RichEditor {
      Name: notes
      Document: <| doc |>
      On_Change: edited
      Style { Flex: expand_vertical, Width: 100% }
    }
    Button {
      Label: "Make the first word bold"
      Handlers { On_Click: "rich_toggle('notes', 'bold')" }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# RichEditor_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: RichEditor
    Part: editor
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Rich Text](../guide/rich-text.md)
- [Rich Text Model](../guide/rich-text-model.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
