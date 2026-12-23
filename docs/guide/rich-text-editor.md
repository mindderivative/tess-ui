# Rich Text Editor

The [`RichEditor`](../components/rich-editor.md) is a multi-line field whose runs can be bold, italic, underlined or struck through, with a row of toggle buttons above it and the keys
Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X, plus a link button (Ctrl+K) and bulleted and numbered lists. What it edits is a [`RichDoc`](rich-text-model.md): the text and its marks in one object, with no window of its own. This page puts the two
together in an app; `examples/rich_notes/` in the repository is the whole app written here, and it checks itself with dispatched keys and clicks.

## The spec: links and lists

This is what the editor does with a link and with a list. Each line is a promise the tests keep, and what it does not do is said at the end.

**API.** A `RichDoc` has paragraph formats: `doc.lists` (the format of each paragraph: `None`, `"bullet"` or `"number"`), `doc.set_list(start, end, kind)`, `doc.list_at(pos)`, `doc.list_numbers()`, `doc.paragraph_at(pos)` and
`doc.paragraph_range(index)`; `RichDoc(text, marks, lists)` takes `lists` as `(paragraph, kind)` pairs. The commands are `rich_toggle_list(name, kind)`, `rich_ask_link(name)`, `rich_apply_link(name, url)` and `rich_remove_link(name)` (below).
`rich_set_link(name, href)` is as it was: it stores any name an app chooses (`terms`), unchecked. The toolbar has a Link button, a Bulleted list button and a Numbered list button after Strikethrough.

**Model.** A paragraph is a line of the text, ended by a line feed. Its list format lives beside the text, not in it: the markers are not characters, so the text, the offsets, the selection, `Text` and what goes to the clipboard are the same with a list or
without. The format stays with its paragraph as the text is edited: a line feed typed in an item starts an item (Enter goes on in the list), a paragraph that a deleted line feed joins to the one above is gone with its format, and a pasted `RichDoc` brings its paragraphs' formats (the first paragraph of the paste
takes the pasted format only when it lands at the start of a paragraph). A link is a mark, `link`, as before; the model stores any text, the editor's dialog accepts only some (below). `slice`, `copy`, `assign`, `==`, JSON and Markdown carry both.

**Link dialog.** The Link button and Ctrl+K open a small dialog (a `Dialog` with a `TextField`: Remove link, Cancel and Apply, Enter applies) when there is a selection; with only a caret nothing opens. It starts with the link the caret is in. Only `http:` and `https:` (with a host)
and `mailto:` (with an address) are taken, in any letter case, with the edges trimmed; `javascript:`, `data:`, `file:`, a bare `example.org`, a space or control character inside, or more than 2048 characters are refused and the reason shows under the field, with the dialog still open.
The address is data: the editor stores it in the mark and never opens or runs it; what a click does is the app's `On_Link`. The selection is kept while the dialog has the focus. A link made or removed is one step of `Undo_Stack`. An engine without link spans keeps the link in the model
and the button works; the link is drawn underlined in the theme's `primary` as it always was, and a click calls nothing there.

**Lists.** Two buttons, Ctrl+Shift+8 (bulleted) and Ctrl+Shift+7 (numbered), and `rich_toggle_list`. They make every paragraph the selection touches (the caret's, with none) an item of that kind, or plain paragraphs when they all are items of that kind already; a button shows pressed while the caret's paragraph is
an item of its kind. Enter at the end or in the middle of an item starts the next item; Enter in an empty item ends the list (the item becomes a plain paragraph and no line feed is added); Backspace with the caret at the start of an item takes the item out of the list and joins nothing (a second Backspace joins
it to the paragraph above, as in a plain paragraph). One level only: Tab and Shift+Tab are not used for nesting and do nothing special. Numbers count a run of numbered paragraphs that follow each other from 1 and start again after any other paragraph.

**Markers.** The engine's text input has no paragraph styles, so the toolkit draws the markers: a column beside the field (the field gets narrower by its width, and only while a paragraph of that side is an item) with a bullet or `1.` at the top of each item's first row, put where the engine's
`line_rect` says the line is (wrapped, scrolled and folded lines are right because the engine placed them). The text of an item is not indented. An engine whose text input has no `line_rect` keeps the lists in the model and draws no markers. The markers are not in the accessibility tree.

**Right to left.** A marker is on the side the paragraph starts on: the left for a paragraph whose first letter with a direction is left to right (and for one with none), the right for one that is right to left, in a column on that side. The editor lays its toolbar and field out left to right whatever the app's direction, as before.

**Accessibility.** The field's accessible description starts with the item the caret is in ("Bulleted list item", "Numbered list item 2"), before the format names. The engine has no list roles for the lines of one text input, so a screen reader does not hear a list; this is UNVERIFIED with a real screen reader.
The link dialog is a `dialog` named "Link" with a labeled field and buttons; the toolbar buttons have names.

**Undo.** A toolbar button, a key or a command that changes a list or a link is one step of `Undo_Stack` ("Bulleted list", "Numbered list", "Link", "Remove link"), undone only while the text is the one it was made on. What the person types is not a step of the stack: that includes
Enter continuing or ending a list and Backspace leaving it (the engine's own Ctrl+Z undoes the text; the formats of the paragraphs follow the text).

**Import and export.** JSON gains an optional `"lists": [[paragraph, "bullet" | "number"], ...]` (absent when there are none, version still 1; a reader from before this refuses the key). Markdown writes `- ` and `1. ` lines, numbered by `list_numbers()`, and escapes a plain paragraph that starts like one (`\- x`,
`1\. x`); `from_markdown` reads lines that start `- `, `+ `, `* ` or `1. ` (up to three spaces in) as items, counts the numbers again, and leaves an indented, nested marker as text. There is no HTML export.

**Public behavior changes.** `RichDoc.from_markdown` used to leave `- item` as text: a line that starts with a list marker is now a list item with the marker taken off the text, and `to_markdown` writes a list item back with its marker. A stored Markdown that has such a line therefore opens as a list. The text input of a `RichEditor`
is now inside a row that holds the marker columns, so its node id is `root.<name>.body.editor` (it was `root.<name>.editor`), and `RichEditor` has the new commands above; `Rich_State` has `list`, `can_link`, `link_error` and the marker keys.

**Not built.** Nested lists (a single level only), a color picker, headings, images, other block formats (quotes, code), a list's indent in the text, a start number other than 1, and a link's text edited in the dialog (only the address).

**UNVERIFIED.** Typing in a real window (that Ctrl+K, Ctrl+Shift+7 and Ctrl+Shift+8 reach the field without typing a letter, and the names an engine gives the shifted digits), an input method over a list item, a screen reader on the list description and the dialog, the look of the marker column (its size is an estimate of the glyph widths), and the markers while a long document scrolls.

## The document is the model

Keep the `RichDoc` in a `Signal` of the ViewModel and give it to the editor as `Document`:

```tdl
RichEditor {
  Name: editor
  Document: <| doc |>
  On_Change: edited
  Style { Width: 388, Height: 160 }
}
```

```python
from tess_ui import Signal, ViewModel
from tess_ui.richtext_model import RichDoc


class NotesViewModel(ViewModel):
    views = "Notes"

    def __init__(self):
        super().__init__()
        self.doc = Signal(RichDoc.from_markdown("Meeting **notes**: *call* Sam."))

    def edited(self):
        ...  # the person typed or formatted: `self.doc.get()` already holds it
```

The editor and the document follow each other both ways:

- What the person types goes into the document, and the marks stay with their words: text typed inside or beside marked text goes on in its format, and an edit that removes a word removes its marks.
- What the program does to the document shows in the field, with the caret kept where it can be: `doc.toggle(0, 7, "bold")`, `doc.replace(...)`, `doc.assign(RichDoc(...))`. `version` of the document is a `Signal`, so a `Computed` of it
  follows every change (see below). `On_Change` is called for the person's edits only, never for the program's.
- The `Text` parameter (two-way) holds the plain text, for an app that also wants it as a string.

Without a `Document` the field is plain text and the buttons are disabled.

## Formatting

With a selection, a button or a key flips the mark over the selection: it is set when some of the characters lack it and taken off when all have it. With only a caret it sets the format of the
text typed next, and a move of the caret drops it. A button shows as pressed while the format at the caret (or over the selection) has it, and the field's accessible description names the format,
for example "Bold, Italic", so a screen reader can say what a key did. `Read_Only` leaves selecting and copying and disables the buttons and keys.

From a handler, these commands act on an editor by the `Name` it has where it is used:

| Command | What it does |
| --- | --- |
| `rich_toggle(name, mark)` | Flips `bold`, `italic`, `underline` or `strike` as a button would. Returns whether anything changed. |
| `rich_set_link(name, href)` | Makes the selection a link (`None` takes the link off). A link is drawn in the theme's `primary` and underlined; what a click on it does is the app's. |
| `rich_set_color(name, color)` | Colors the selection with a theme role or a color (`None` takes the color off). |
| `rich_selection(name)` | The selection as `[start, end]` in characters. |
| `rich_toggle_list(name, kind)` | Makes the selection's paragraphs `bullet` or `number` items, or plain when they all are such items. |
| `rich_ask_link(name)` | Gets the editor ready for its link dialog (the Link button calls it); returns whether there is a selection. |
| `rich_apply_link(name, url)` | Makes the selection a link to `url` when it is an `http`, `https` or `mailto` address (else the reason is `link_error` and nothing changes). |
| `rich_remove_link(name)` | Takes the link off the selection. |

```text
Button { Name: link_button, Label: "Link", Variant: tonal, Handlers { On_Click: "rich_set_link('editor', 'https://example.org')" } }
Button { Name: red_button, Label: "Red", Variant: tonal, Handlers { On_Click: "rich_set_color('editor', 'error')" } }
```

A name with no rich text editor on the screen is an error that says so.

## Showing the document again

A `Computed` of the document's `version` gives a view anything the document can produce: `runs()` for a styled `Text`, `to_markdown()` for a line of Markdown, `to_json()` to store it.

```python
from tess_ui import Computed

self.preview = Computed(lambda: (self.doc.get().version.get(), self.doc.get().runs())[1])
self.markdown = Computed(lambda: (self.doc.get().version.get(), self.doc.get().to_markdown())[1])
```

```text
Text { Name: preview, Runs: <| preview |>, Typography_Role: body_large, Style { Width: 388, Foreground: on_surface } }
Text { Name: markdown, Text: <| markdown |>, Typography_Role: body_small, Style { Width: 388, Foreground: on_surface_variant } }
```

`RichDoc.from_json(text)` and `RichDoc.from_markdown(text)` read a stored document back; JSON keeps every mark, Markdown keeps bold, italic, strikethrough and links.

## Undo

Give `Undo_Stack` a `tess_ui.history.UndoStack` and each formatting change becomes one step on it, with the label "Bold", "Italic" and so on. A step is undone only while the text is still the one it was made on; the
person's typing is not a step of this stack, so wire it in the app if typing should undo too.

## Your own toolbar

The toolbar of the editor is `Toolbar: false` away. The same binding works on any `TextInput` with `Rich_Doc`, and `Rich_State` writes the format at the caret to a name, so you can lay out what you want:

```tdl
Container {
  Name: custom
  State { Format: null }
  Style { Flex_Direction: vertical, Width: 400, Height: 240, Gap: 8 }
  Children {
    IconButton {
      Name: bold
      Icon: format_bold
      Label: "Bold"
      Toggle: true
      Selected: <| (format or {}).get('bold', False) |>
      Handlers { On_Click: "rich_toggle('field', 'bold')" }
    }
    TextInput {
      Name: field
      Multiline: true
      Rich_Doc: <| doc |>
      Rich_State: <| format |>
      Style { Width: 380, Height: 160 }
    }
  }
}
```

`format` is a map with `bold`, `italic`, `underline`, `strike`, `link`, `color`, `description`, `selection` (`[start, end]` in characters), `list` (`""`, `bullet` or `number`), `can_link` and `link_error`, and the markers
(`markers_left`, `markers_right`, `gutter_left`, `gutter_right`: what a custom layout needs to draw the lists itself). It follows the caret and the selection as the person moves them,
and a selection set from a program is read at the next move.

## What it does not do yet

Not built: a color picker (the command exists), nested lists, headings, images, and other block formats (see the spec above). UNVERIFIED, because they need a real window and the headless checks do not show them:
composing text with an input method over marked text, the painting of marks under the colors of a syntax, the look of the toolbar, and whether a real keyboard's Ctrl+B, Ctrl+I and Ctrl+U reach the field without
also typing a letter.
