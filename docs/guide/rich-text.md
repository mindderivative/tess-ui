# Rich Text & Links

A `Text` is text in one style: one `Typography_Role`, one `Foreground`, one weight. For text that is partly bold, struck through, coloured
or a link, give it `Runs`: the pieces of one text, each with its own style. A whole line that opens a page is a [`Link`](#links).

```tdl
Text {
  Name: offer
  Typography_Role: body_large
  Style { Foreground: on_surface, Width: 360 }
  Runs {
    Item { Text: "Sale: " }
    Item { Text: <| was |>, Strikethrough: true, Color: on_surface_variant }
    Item { Text: " $9", Weight: 700, Color: error }
    Item { Text: " ends Friday. " }
    Item { Text: "Read the terms", Link: terms }
  }
  Handlers { On_Link { Call { Action: open_terms, Args: [<| event.href |>] } } }
}
```

A run is an `Item` with its `Text` and any of the keys below. (Runs of plain text only can be written as a list of strings, `Runs: ["Sale: ", "now"]`; a list cannot mix strings and `Item` blocks.)

| Key | What it does |
| --- | --- |
| `Color` | A theme role or a CSS colour. |
| `Weight` | A font weight, 1 to 1000 (`700` is bold). |
| `Italic`, `Underline`, `Strikethrough` | `true` for the style. |
| `Font_Size`, `Font_Family` | A size in pixels, a family. |
| `Link` | A name for the link; the run is the theme's `primary` and underlined unless it says otherwise. |

`Runs` is the text, so a `Text` has `Runs` or `Text`, not both. The pieces are joined into one text that wraps as one (give it a `Width`),
and the text of a run may be an expression (`Text: <| was |>`), so the pieces follow your data. A mistake is refused with the node named: an empty
list, a run with no `Text`, an unknown key, a `Weight` that is not a number. Only a `Text` has `Runs` (a `Link` is one piece, and what is typed in
a `TextInput` is one style).

## Pieces that need their own layout

When the pieces must be separate nodes (each with its own `Handlers`, padding or alignment), lay `Text` and `Link` nodes out in a row:

```tdl
Container {
  Style { Flex_Direction: horizontal, Align_Content: left, Width: 360, Padding: 16, Background: surface }
  Children {
    Text {
      Name: was
      Text: "$12"
      Typography_Role: body_large
      Style { Foreground: on_surface_variant }
    }
    Text {
      Name: now
      Text: " $9"
      Typography_Role: body_large
      Font_Weight: 700
      Style { Foreground: error }
    }
    Link {
      Name: terms
      Text: Read the terms
      Handlers { On_Click: open_terms }
    }
  }
}
```

Each piece takes its own `Typography_Role`, `Font_Size`, `Font_Family` and `Font_Weight`, and its own `Foreground`. The row keeps
its pieces on one line; for a paragraph that wraps, use one `Text` with `Runs` and a `Width`.

## Links

A `Link` is text that takes focus and that a click or Enter activates. It is the theme's `primary`, underlined
while the pointer is over it or it has the keyboard focus.

| Property | What it does |
| --- | --- |
| `Text` | What it says; it also names the link for a screen reader. |
| `Href` | A link the OS opens in the browser or mail program when it is activated: `http`, `https`, `mailto` and `tel` only. Anything else is not opened: activating it logs a warning. |
| `Visited` | Whether it has been followed. Opening its `Href` sets a bound one, and a stylesheet rule with `State: visited` can colour it. |
| `Underline` | `hover` (the default), `always` or `never`. |
| `Disabled` | Dimmed, out of the Tab order, and does nothing. |

`Handlers { On_Click: ... }` runs as well as the `Href` opens. A link that goes somewhere inside the app has no `Href`, only a
handler; the handler decides what it means:

```tdl
Link {
  Text: Settings
  Handlers { On_Click: open_settings }
}
```

To open an address from any other node, a handler calls `open_url('https://example.com')`
([Opening a link](view-language.md#opening-a-link)). The pointer is a hand over a link.

`On_Link` is the event of a link run inside one `Text`, with the run's `Link` in `event.href`: `On_Link { Call { Action: open_terms, Args: [<| event.href |>] } }`. A handler named
without brackets is called with no event, so write the call to get `event.href`.

## Sizing

A `Text` with no `Width` is measured to fit its text on one line. Give it a `Width` and it wraps, and is as tall as
its lines. `Max_Lines` and `Overflow: ellipsis` end a long text with an ellipsis; see
[Text in a box](layout.md#text-in-a-box).

## Selectable text

`Selectable: true` on a `Text` lets the user select it with the pointer, and copy it with Ctrl+C. Double-click
selects a word, triple-click a line, and a drag from one selectable text into another selects across them. Only a
`Text` can be selectable.

```tdl
Text {
  Name: help
  Text: "Press and drag to select this."
  Typography_Role: body_medium
  Selectable: true
  Style { Foreground: on_surface, Width: 240 }
}
```

To copy from a handler instead, `copy(text)` puts text on the clipboard ([The clipboard](view-language.md#the-clipboard)).

## In a text field

A `TextInput` takes `Style_Spans`, the styles of parts of what is typed, so a field can show bold, italic, underlined, struck or colored text (the model for it is a
[`RichDoc`](rich-text-model.md), whose `spans()` is this list). Each span is `[start, end, style]`, with `start` and `end` counted in characters (`end` not included) and the
style a mapping with any of `weight` (700 is bold), `italic`, `underline`, `strikethrough`, `color` (a theme role or a color), `link`, `font_size` (pixels) and `font_family`:

```tdl
TextInput {
  Name: note
  Text: <| text |>
  Multiline: true
  Style_Spans: <| spans |>
  Style_Of: <| of |>
}
```

```python
self.text = Signal("Sale: now")
self.spans = Signal([[6, 9, {"weight": 700}], [0, 5, {"link": "terms"}]])
```

- The spans are the field's looks only: the text is not changed. Give them in order; a span that starts inside the one before is cut to start where it ends, a position outside
  the text is moved to its start or end, and an empty span is left out. A mistake (a span that is not `[start, end, style]`, an unknown key, a `weight` outside 1 to 1000, a flag that is not
  true or false) is an error that names the field and the span (`TextInput 'root.note': style_spans[1]: unknown style key(s) ['bold']`). Keys are read without regard to case.
- A `link` draws the span as a link, the theme's `primary` and underlined unless the style has its own `color` or `underline`. When the engine's text input keeps links in its spans, the name goes
  to it too: a Ctrl+click on the link in an editable field (a plain click in a field the engine has as read-only) calls `On_Link` with the name as `event.href`. Otherwise the field only looks like a
  link and the name stays with the app, which keeps its own list of links.
- `font_size` and `font_family` change the size and the font of the span, and the line grows to its largest span. When the engine's text input takes them they are drawn; when it does not, the span
  is left out of what the engine gets (a span of only a size or a family is nothing), and the text keeps the field's size and font.
- The spans do not move with the text in every engine: after an edit the app sets the new ones (an engine that moves them has already done it, see the code editor's `Syntax_Of`). `Style_Of` says what text the spans were found from: while it is not the text of the field the spans are left alone,
  and once it is they are set.
- An `Obscured` field has no styles. `Syntax_Spans` may be given too (the colors are under the styles).

## An editor for it

The [Rich Text Editor](rich-text-editor.md) chapter has the whole story and an example app; this is the short form.

The [`RichEditor`](../components/rich-editor.md) view is that field with a toolbar, bound to a [`RichDoc`](rich-text-model.md): the document is the one place the formatting lives, so a program that edits
it is followed by the field, and the person's typing and formatting are written to it.

```tdl
RichEditor {
  Name: notes
  Document: <| doc |>
  On_Change: edited
  Style { Width: 480, Height: 240 }
}
```

```python
self.doc = Signal(RichDoc("Sale: now"))
```

- Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X (or the buttons above the text) flip bold, italic, underline and strikethrough over the selection. With only a caret they set the format of the text typed
  next, and a move of the caret drops it. Text typed beside marked text goes on in its format.
- The buttons show the format at the caret as pressed, and the field's accessible description names it. `Read_Only` leaves selecting and copying and disables the buttons.
- From a handler, `rich_toggle('notes', 'bold')`, `rich_set_link('notes', 'https://example.org')`, `rich_set_color('notes', 'error')` and `rich_selection('notes')` act on the editor by its name.
  `rich_set_size('notes', 20)` and `rich_set_family('notes', 'Serif')` set the size (pixels) and the font family of the selection (`None` takes them off).
  A link is drawn in the primary color and underlined. `On_Link` of the `RichEditor` is called with the link's name in `event.href` when the person follows it (Ctrl+click, or a plain click when
  `Read_Only`) on an engine that has links in a text input's spans; what it does is the app's.
- `Undo_Stack` takes a `tess_ui.history.UndoStack`: typing, Enter and Backspace in a list and each formatting change are steps, and Ctrl+Z in the editor is the stack's undo (see [The undo history](rich-text-editor.md#the-undo-history)).
- The same binding works on any `TextInput` with `Rich_Doc: <| doc |>` (and `Rich_State`, the format at the caret, for your own toolbar), when the toolbar of `RichEditor` is not wanted.
- Size and family are marks of the document (`Marks(size=..., family=...)`, kept in its JSON, left out of its Markdown). Where the engine's input has no spans with a size or a family they stay in the document and are not drawn.
- Not checked in a real window: composing text with an input method over marked text, and the painting of marks under the colors of a syntax. Quotes and code blocks have their own buttons ([Quotes and code blocks](rich-text-editor.md#the-spec-quotes-and-code-blocks)).

### What uses what from the engine

| Toolkit piece | Engine feature it uses | On an engine without it |
|---|---|---|
| `Style_Spans` of a `TextInput`, and the marks of a `RichDoc` in a `RichEditor` | `font_size` and `font_family` in a text input's spans | The span is left out of what the engine gets; the text keeps the field's size and font. The document keeps the marks. |
| A `link` in `Style_Spans` or a doc's link mark | `link` in a text input's spans, and the `link` event | The span looks like a link (`primary`, underlined) and calls nothing. |
| `On_Link` of a `RichEditor` | The `link` event: Ctrl+click in an editable input, a plain click in a read-only one (a read-only `RichEditor` sets the engine's own `read_only` for it) | Never called. |
| The images of a doc in a `RichEditor` with `Images`, and putting one in ([Images](rich-text-editor.md#images)) | `inline_nodes` of a text input, read back | No image button, nothing is drawn (each image is one character) and nothing is sent. |
| `RichBinding.offset_at(x, y)` and `link_at(x, y)`, and the hand cursor over a link | `offset_at` of a text input, with `text_rects` | Both give `None` and the cursor stays the text cursor. |

The toolkit tries each key once per kind of window (it sets a span with the key on a node of its own and reads it back), so nothing is tied to a version number. The `RichEditor` had no point-to-offset code of its
own to replace: the engine's input places the caret, and `offset_at` is used only to find the link under the pointer. Right-to-left text, wrapped rows and scrolling are the engine's to resolve in `offset_at`, so the
hand follows what a click would hit. For a screen reader nothing changes: the field's description names the format at the caret (a link as "Link"), and the engine's own text attributes are not yet exposed.
The hand shows only while the pointer moves with Ctrl held (always in a read-only editor); pressing Ctrl without moving the pointer does not change it.
