# Rich Text Editor

The [`RichEditor`](../components/rich-editor.md) is a multi-line field whose runs can be bold, italic, underlined or struck through, with a row of toggle buttons above it and the keys
Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X, plus a link button (Ctrl+K), bulleted and numbered lists, headings 1 to 3 (Ctrl+Alt+1 to 3) and a text color palette. What it edits is a [`RichDoc`](rich-text-model.md): the text and its marks in one object, with no window of its own. This page puts the two
together in an app; `examples/rich_notes/` in the repository is the whole app written here, and it checks itself with dispatched keys and clicks.

## The spec: headings and text color

This is what the editor does with a heading and with a color. Each line is a promise the tests keep, and what it does not do is said at the end. The spec for links and lists follows it.

**Model.** A heading is a paragraph format of `RichDoc`, beside the list formats: `doc.headings` (the level of each paragraph, 0 for none), `doc.heading_at(pos)`, `doc.heading_items`, `doc.set_heading(start, end, level)` (1 to 3; 0 or `None` makes a heading a plain paragraph),
`doc.formats` (the whole format of each paragraph: `None`, `"bullet"`, `"number"`, `"h1"`, `"h2"`, `"h3"`) and `doc.set_format(start, end, kind)`; `RichDoc(text, marks, lists, headings)` takes `headings` as `(paragraph, level)` pairs. A paragraph is a heading or a list item, never both:
making one the other replaces it, and clearing a list does not clear a heading (nor the other way round). Like a list, a heading is not in the text: the characters, the offsets, the selection, `Text` and the clipboard are the same with or without one. The format stays with its paragraph as the text is edited: typing in a
heading keeps it, Enter in the middle of a heading splits it into two headings, Enter at the end of a heading starts a plain paragraph, a paragraph that a deleted line feed joins to the one above is gone with its format, and a pasted `RichDoc` brings its paragraphs' formats (the first paragraph of the paste
takes the pasted format only when it lands at the start of a paragraph). `slice`, `copy`, `assign` and `==` carry headings.

**Text color.** A color is the `color` mark of a range, as before: a theme role (`primary`) or a CSS color. The palette sets theme roles (`primary`, `secondary`, `tertiary`, `error` and `on_surface_variant`, named Primary, Secondary, Tertiary, Error and Muted), so a colored word follows the theme, light or dark, and the
high-contrast variants; "Default color" takes the mark off. The `color` mark is in JSON, in undo, in `slice` and in a paste, and not in Markdown (which has no color).

**Toolbar and keys.** A style button at the start of the toolbar shows the caret's paragraph style (Paragraph, Heading 1, Heading 2, Heading 3) and opens a menu to choose one; choosing the style a paragraph already has changes nothing. Ctrl+Alt+1, Ctrl+Alt+2 and Ctrl+Alt+3 make the caret's paragraphs (or those of the selection) headings of that level,
and the same key again makes them plain paragraphs; Ctrl+Alt+0 makes plain paragraphs. A Text color button (a palette icon) opens a small popover of five swatches and a "Default color" button; it colors the selection it was opened on (the popover takes the focus, so the editor keeps that range), and with only a caret the color is the one of
the text typed next, which a move of the caret drops, as for Bold. Choosing a color closes the popover and gives the focus back to the field. The commands are `rich_set_heading(name, level)` (0 for a plain paragraph), `rich_ask_color(name)` and `rich_apply_color(name, color)`; `rich_set_color(name, color)` is as it was (the
selection only, no popover). All are refused in a read-only editor, where the buttons are disabled.

**How a heading looks.** A heading's text is bold and sized by level (28, 22 and 18 pixels for levels 1, 2 and 3, `HEADING_SIZES`) unless a range in it has a size of its own. This is in `runs()`, `spans()` and `style_spans()` of the document, so a styled `Text` shows it too. The editor gives the engine's text input a
weight and a `font_size` span; where the engine's input takes no size in its spans (feature-detected, as for the font size mark) the heading is bold only and the model still has its level. There is no extra space around a heading.

**Right to left.** A heading is not placed: it is the text's own size and weight, so it reads in the direction of its text. The editor lays out its toolbar and field left to right whatever the app's direction, as before; the style menu and the palette follow the app.

**Accessibility.** The field's accessible description starts with "Heading level N" when the caret is in a heading (before the format names, such as "Heading level 2, Bold"). The engine has no per-line roles for one text input, so a screen reader does not hear a heading role and level: this is UNVERIFIED with a real screen reader, and the
description is the way the level is exposed. The style button has the name "Paragraph style" (expanded while its menu is open) and shows the current style; the color button is named "Text color"; the swatches are buttons named "Primary color", "Secondary color", "Tertiary color", "Error color" and "Muted color" (the chosen one pressed) and "Default color".
**Color is never the only carrier of meaning:** an app that colors a word to say something (an error, a warning) also says it in words, a symbol or a weight, because some people cannot tell the colors apart and a screen reader does not say them. The palette's five roles read at 4.5:1 or more against the surface in the light, dark and
high-contrast themes (a test checks it with `contrast_ratio`); a color set another way (a CSS color through `rich_set_color` or `rich_apply_color`) that is below 4.5:1 against the surface sets `color_low_contrast` in `Rich_State` and the popover says so. The editor does not stop it.

**Undo.** A heading or style change is one step of `Undo_Stack` ("Heading 1", "Paragraph") that gives each touched paragraph the format it had (a list item comes back a list item); a color change is one step ("Color"). See "The undo history" below for what is a step and what groups.

**Import and export.** JSON gains an optional `"headings": [[paragraph, level], ...]` (absent when there are none, version still 1; a reader from before this refuses the key). Markdown writes a heading as a line that starts `# `, `## ` or `### `, and escapes a plain paragraph that starts that way (`\# x`); `from_markdown` reads a line
that starts with one to three `#` and a space (up to three spaces in) as a heading of that level with the marker taken off the text. Four or more `#`, `#` with no space and a closing `#` stay text. Underline, size, family and color have no Markdown. There is no HTML export.

**Public behavior changes.** `RichDoc.from_markdown` used to leave `# Title` as text: a line that starts with one to three `#` and a space is now a heading with the marker taken off the text, and `to_markdown` writes a heading back with its marker. A stored Markdown that has such a line therefore opens with a heading, and a plain paragraph that starts `# ` is
written `\# `. `RichEditor`'s toolbar has two new controls at its start and after Strikethrough (the style button `heading` and the color button `color`), so the first button in the toolbar is no longer Bold; `Rich_State` has `heading` and `color_low_contrast`; new commands `rich_set_heading`, `rich_ask_color` and `rich_apply_color`;
`RichDoc` has `headings`, `heading_items`, `heading_at`, `set_heading`, `formats` and `set_format`, `HEADING_LEVELS` and `HEADING_SIZES`, and `lists`, `list_items` and `list_at` keep reporting only the list formats (a heading is `None` in them). `rich_editor` has `COLOR_PALETTE`, `LOW_CONTRAST` and `contrast_ratio`.

**Not built.** Nested lists, images, a custom color entry (hex or a picker; the commands take any color), a background (highlight) color, headings of level 4 to 6, space above and below a heading, a heading's role and level in the accessibility tree, and an HTML export.

**UNVERIFIED.** Typing in a real window: that Ctrl+Alt+1 to 3 reach the field without typing a character and are not taken by the desktop (the engine's key names for a digit with Alt are assumed to be `1`, `2`, `3`, as the list keys' digits are; how an engine names the shifted digits is still UNVERIFIED), and that the caret and the pending color survive the
popover's closing; an input method over a heading; a screen reader on the heading description, the menu and the palette; how headings look (the sizes, the line height of a larger row, wrapped heading lines, the popover's placement and the swatches' tint on a selected button); and the color swatches in a real theme.

## The spec: links and lists

This is what the editor does with a link and with a list. Each line is a promise the tests keep, and what it does not do is said at the end.

**API.** A `RichDoc` has paragraph formats: `doc.lists` (the format of each paragraph: `None`, `"bullet"` or `"number"`), `doc.set_list(start, end, kind)`, `doc.list_at(pos)`, `doc.list_numbers()`, `doc.paragraph_at(pos)` and
`doc.paragraph_range(index)`; `RichDoc(text, marks, lists)` takes `lists` as `(paragraph, kind)` pairs. The commands are `rich_toggle_list(name, kind)`, `rich_ask_link(name)`, `rich_apply_link(name, url)` and `rich_remove_link(name)` (below).
`rich_set_link(name, href)` takes an `http`, `https` or `mailto` address too (the model's [link rule](rich-text-model.md#links-the-rule)); any other text raises `ValueError`. The toolbar has a Link button, a Bulleted list button and a Numbered list button after Strikethrough.

**Model.** A paragraph is a line of the text, ended by a line feed. Its list format lives beside the text, not in it: the markers are not characters, so the text, the offsets, the selection, `Text` and what goes to the clipboard are the same with a list or
without. The format stays with its paragraph as the text is edited: a line feed typed in an item starts an item (Enter goes on in the list), a paragraph that a deleted line feed joins to the one above is gone with its format, and a pasted `RichDoc` brings its paragraphs' formats (the first paragraph of the paste
takes the pasted format only when it lands at the start of a paragraph). A link is a mark, `link`; the model keeps only an `http`, `https` or `mailto` address ([the rule](rich-text-model.md#links-the-rule)), and the dialog gives the reason when it refuses one (below). `slice`, `copy`, `assign`, `==`, JSON and Markdown carry both.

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

**Undo.** A toolbar button, a key or a command that changes a list or a link is one step of `Undo_Stack` ("Bulleted list", "Numbered list", "Link", "Remove link"), undone with the other steps of "The undo history" below; Enter continuing or ending a list and Backspace leaving it are steps too.

**Import and export.** JSON gains an optional `"lists": [[paragraph, "bullet" | "number"], ...]` (absent when there are none, version still 1; a reader from before this refuses the key). Markdown writes `- ` and `1. ` lines, numbered by `list_numbers()`, and escapes a plain paragraph that starts like one (`\- x`,
`1\. x`); `from_markdown` reads lines that start `- `, `+ `, `* ` or `1. ` (up to three spaces in) as items, counts the numbers again, and leaves an indented, nested marker as text. There is no HTML export.

**Public behavior changes.** `RichDoc.from_markdown` used to leave `- item` as text: a line that starts with a list marker is now a list item with the marker taken off the text, and `to_markdown` writes a list item back with its marker. A stored Markdown that has such a line therefore opens as a list. The text input of a `RichEditor`
is now inside a row that holds the marker columns, so its node id is `root.<name>.body.editor` (it was `root.<name>.editor`), and `RichEditor` has the new commands above; `Rich_State` has `list`, `can_link`, `link_error` and the marker keys.

**Not built.** Nested lists (a single level only), images, other block formats (quotes, code), a list's indent in the text, a start number other than 1, and a link's text edited in the dialog (only the address).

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
| `rich_set_link(name, href)` | Makes the selection a link to an `http`, `https` or `mailto` address, else `ValueError` (`None` takes the link off). A link is drawn in the theme's `primary` and underlined; what a click on it does is the app's. |
| `rich_set_color(name, color)` | Colors the selection with a theme role or a color (`None` takes the color off). |
| `rich_set_heading(name, level)` | Makes the selection's paragraphs headings of `level` (1 to 3), or plain paragraphs for 0. |
| `rich_ask_color(name)` | Gets the editor ready for its color palette (the Text color button calls it): keeps the selection. |
| `rich_apply_color(name, color)` | Colors the range the palette was opened on, else the selection, or the text typed next with none (`None` takes the color off). |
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

## The undo history

Give `Undo_Stack` a `tess_ui.history.UndoStack` and everything the person does to the document is a step on it, so Ctrl+Z takes back the last thing done, whatever it was:

- **Typing and deleting.** Characters typed or deleted one at a time are one step for as long as the caret does not leave the run (each character is typed or deleted where the last one was) and
  the stack's `merge_ms` gap (800 ms) has not passed since the last character. The label is "Typing" or "Delete". A pause, a caret move, a format step or an undo ends the run.
- **A step of its own.** A line feed (Enter), a paste, a replaced selection, a deletion of more than one character and a composed word (an input method) are each one step: grouping runs of
  single characters only, so a paste never swallows the typing before it.
- **Lists.** Enter on an empty list item and Backspace at the start of an item (both take the item out of the list) are one step each, "End list". Enter that continues a list is a line feed typed, so a step of its own.
- **Formats.** A mark (bold, italic, underline, strike, color, size, family), a link made or removed, a heading, a plain paragraph and a list toggle are each one step, labeled "Bold", "Color", "Link", "Heading 1", "Bulleted list" and so on.

In the focused editor Ctrl+Z is the stack's undo, and Ctrl+Shift+Z and Ctrl+Y its redo, in place of the engine's own undo of the text (which does not know the formats). Undoing a format step does
something visible after typing, because the typing is a step above it that is taken back first. A step does and undoes the text, the marks and the paragraph formats it changed; the caret goes to
where the change was. A change the program makes to the document (`Rich_Doc` replaced or edited in code) is not a step: undoing past it puts the document as it was before the person's step, so a
program that changes the document while the person edits should `clear()` the stack, or call `mark_clean()` to stop typing from merging across it. A read-only editor records nothing. The stack
keeps a copy of the document's text and marks for each step (at most `max_depth`, 200 by default), so a very large document with a deep history uses memory in proportion.

## Markdown round trip

`RichDoc.from_markdown(doc.to_markdown())` gives back the same text and paragraph formats (a seeded test checks it over text full of Markdown characters), so text that looks like Markdown stays text: a paragraph that starts `1984. `, `- `, `+ `, `# ` (up to three
spaces in) is written with a backslash (`1984\. a novel`, `\- x`, `\# x`) whether it is the only paragraph of the document or one of many, and the characters `\ * _ ~ [ ] ( ) ` < >` are escaped everywhere. Marks that Markdown
has (bold, italic, strike, link) come back on the same words; a mark on a space only, underline, color, size and family do not (they have no Markdown). `to_markdown` and `from_markdown` take time in proportion to the
size of the document (5,000 paragraphs took over a second each way before and take about a tenth of a second now).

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

`format` is a map with `bold`, `italic`, `underline`, `strike`, `link`, `color`, `color_low_contrast`, `heading` (0 to 3), `description`, `selection` (`[start, end]` in characters), `list` (`""`, `bullet` or `number`), `can_link` and `link_error`, and the markers
(`markers_left`, `markers_right`, `gutter_left`, `gutter_right`: what a custom layout needs to draw the lists itself). It follows the caret and the selection as the person moves them,
and a selection set from a program is read at the next move.

## What it does not do yet

Not built: a custom color entry, nested lists, images, and other block formats (see the specs above). UNVERIFIED, because they need a real window and the headless checks do not show them:
composing text with an input method over marked text, the painting of marks under the colors of a syntax, the look of the toolbar, and whether a real keyboard's Ctrl+B, Ctrl+I and Ctrl+U reach the field without
also typing a letter.
