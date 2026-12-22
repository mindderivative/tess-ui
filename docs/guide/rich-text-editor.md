# Rich Text Editor

The [`RichEditor`](../components/rich-editor.md) is a multi-line field whose runs can be bold, italic, underlined or struck through, with a row of toggle buttons above it and the keys
Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X. What it edits is a [`RichDoc`](rich-text-model.md): the text and its marks in one object, with no window of its own. This page puts the two
together in an app; `examples/rich_notes/` in the repository is the whole app written here, and it checks itself with dispatched keys and clicks.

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

From a handler, four commands act on an editor by the `Name` it has where it is used:

| Command | What it does |
| --- | --- |
| `rich_toggle(name, mark)` | Flips `bold`, `italic`, `underline` or `strike` as a button would. Returns whether anything changed. |
| `rich_set_link(name, href)` | Makes the selection a link (`None` takes the link off). A link is drawn in the theme's `primary` and underlined; what a click on it does is the app's. |
| `rich_set_color(name, color)` | Colors the selection with a theme role or a color (`None` takes the color off). |
| `rich_selection(name)` | The selection as `[start, end]` in characters. |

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

`format` is a map with `bold`, `italic`, `underline`, `strike`, `link`, `color`, `description` and `selection` (`[start, end]` in characters). It follows the caret and the selection as the person moves them,
and a selection set from a program is read at the next move.

## What it does not do yet

Not built: a button for links and a color picker (the commands exist), lists, headings, images, and block formats. UNVERIFIED, because they need a real window and the headless checks do not show them:
composing text with an input method over marked text, the painting of marks under the colors of a syntax, the look of the toolbar, and whether a real keyboard's Ctrl+B, Ctrl+I and Ctrl+U reach the field without
also typing a letter.
