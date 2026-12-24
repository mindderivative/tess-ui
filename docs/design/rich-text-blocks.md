# Design: a color picker and block formats in rich text

Status: part 0, step 1 (model and Markdown) and step 2 (the color picker) are built; quotes and code in the editor are proposed. It covers the rest of the "Not built" lists of the [rich text editor guide](../guide/rich-text-editor.md): a custom text color from a picker, block quotes and code blocks. It also carries
one small fix of [images](rich-text-images.md) (part 0).

Three kinds of statement are marked:

- A fact about this repository was read there. Unless it says "probed", it was not run.
- A choice is a proposal of this note.
- **UNVERIFIED** needs a real window, a real keyboard, a screen reader or a development engine.

## Scope

| Named as not built | In this note |
| --- | --- |
| A custom color entry (hex or a picker) | yes |
| Quotes, code (block formats) | yes |
| Background (highlight) color; headings 4 to 6; space above and below a heading; a heading's role in the accessibility tree | no |
| Indent and outdent toolbar buttons; a list's indent in the text; a start number; a nested list in a heading; skipped levels | no |
| A link's text in the dialog; image resize, alignment, captions, copy and paste; paged printing; HTML export | no |

Horizontal rules and tables are on none of the lists and stay out. So do inline code (a mark, not a block), syntax colors in a code block and autoformatting of a typed `>` or three backticks.

## Part 0: the largest pictures first after an undo

A small step of its own, before the rest.

The case: with 97 of 100 large pictures deleted, the three left are decoded again with more pixels. Undoing the delete lowers the share again. Measured offscreen at scale factor 3.0: 4 pictures were boxes for 0.57 s.

Facts from `rich_images.py` and `rich_editor.py`: when what is held is over the pixel total, `entries` gives the oversized pictures to the engine first, so they stay shown, and whatever no longer fits is a box.
`Pictures._start` hands queued pictures to the workers in the queue's order, which is the document's. `_load_step` sends what has arrived only when nothing is pending, or every 30 turns (about half a second).

- `_start` takes the queued pictures whose size is known by the pixels they hold now, then by the pixels they want, largest first. The oversized ones free the most room, so they are scaled down first.
- Order alone changes nothing on screen until something is sent. So `_load_step` also sends as soon as no held picture is over its new size, without waiting for the rest of the queue.
- Test (no window): a fake store and a recorded `_submit` show the order; a fake window shows a send before the queue is empty.
- Acceptance: repeat the offscreen measurement and report the number of boxes and the time.

**Result** (dev14, offscreen at scale factor 3.0, one machine, five runs each, before and after in turn): 4 boxes at the start both times; the old code showed them for 490 to 670 ms and the new code for 470 to 540 ms, so hardly shorter. In one
traced run 3 boxes were left at 370 ms and none at 550 ms. A change the plan above did not have was needed: the pictures that stayed were scaled down only once the pixels already held passed the total, so they waited
for the others to be decoded; now what is still to come counts too. The 4 boxes are pictures whose pixels were dropped from the cache when the three that stayed were decoded larger, so they must be decoded again. Removing
the boxes would mean keeping those pixels, and the earlier copies of the ones that stayed, at the cost of memory; that is not built.

## Model

### Code blocks

`code` is a paragraph format beside `bullet`, `number` and `h1` to `h3`: a paragraph is at most one of them. A code block is a run of code paragraphs with the same quote state; two blocks that touch are one.

- A code paragraph has **no marks** (no bold, italic, underline, strike, color, link, size or family), on its characters or its line feed. Every way in keeps this: `set_format` clears them, `set_marks` and `toggle` skip
  code paragraphs, text typed or pasted into one is plain, and a paragraph joined to one by a deleted line feed loses its marks. The check covers only the paragraphs an edit touched.
- A code paragraph has **no image**. `set_format` to `code` over a paragraph with an image changes nothing and returns `False`: dropping a picture silently is worse. An image pasted from a `RichDoc` into code becomes its
  description. The constructor and JSON refuse the pair (`ValueError`) and drop marks on code.
- Enter in a code block continues it. A list item cannot hold a code block: the paragraph model is flat.
- No language name is stored.

### Quotes

A quote is **not** a format but a second, independent property of a paragraph, as the list level is. So a quote can hold plain paragraphs, headings, lists and code blocks.

- One level. A quote inside a quote is not built.
- A list starts again at a quote's edge: the level rule (`_clamped`) and `list_numbers()` treat an item on the other side of the edge as no item. The first item inside a quote is level 0 and numbered 1.
- Line feeds follow the list rules: a new paragraph from Enter keeps the quote, a joined paragraph takes the upper one's state, a paste brings its own.

### API and JSON

| | |
| --- | --- |
| `RichDoc(..., code=[paragraph, ...], quotes=[paragraph, ...])` | new arguments, after `images` |
| `doc.formats` | may now be `"code"`; `set_format` takes it |
| `doc.quotes` | a bool for each paragraph |
| `doc.quote_at(pos)`, `doc.set_quote(start, end, on)` | |
| `CODE_FAMILY` | `"Hack Nerd Font Mono"`, one of the engine's bundled faces |

JSON gets optional `"code": [1, 2]` and `"quotes": [0]`, version still 1, absent when empty. A reader from before this refuses the keys, as it does `headings`. `copy`, `assign`, `slice`, `==`, `repr` and `replace` carry both.

`runs()`, `spans()` and `style_spans()` give code text `font_family: CODE_FAMILY`. A quote has no span form (a `Text` has no paragraph indent); an app that draws quotes itself reads `doc.quotes`.

## Color

The model does not change: `color` stays a mark holding a theme role or a CSS color text.

**Palette and free color.** The five role swatches stay the first choice: a role follows light, dark and high contrast. A free color is stored as `#rrggbb` and does not follow the theme. The existing low-contrast warning
(`color_low_contrast`, 4.5:1 against `surface`) applies; it warns and does not block.

**Picker.** The existing Text color popup gets a **Custom color** button that shows a [`ColourPickerPanel`](../components/colour-pickers.md) (the component's existing spelling; new names say "color") and an **Apply** button.

- The panel is bound to a state of the popup, not to the document. A drag changes nothing until Apply, so one choice is one undo step ("Color"). Escape and a press outside discard it.
- Apply calls the existing `rich_apply_color(name, value)`, so the kept selection, the caret-only pending color and read-only work as they do now. No new command.
- It starts at the color at the caret (a role resolved to hex), else `on_surface`.
- `ColourPickerPanel` gets two parameters, `Alpha` and `Swatches`, both default `true`, and the editor turns both off: see-through text defeats the contrast warning, and the panel's own role swatches write hex, which
  looks like the palette above them but stops following the theme.

A related fact to fix in the same step: `Marks` takes any non-empty color text, and `tokens.resolve_color` raises `ValueError` for one it cannot read (both probed; that the editor passes the error on was only read). A
stored document with a bad color would therefore fail in the editor. The editor should not draw such a color, and keep it in the model.

## Markdown

**Color has no Markdown form and `to_markdown` drops it**, as it does underline, size and family. The repository writes and reads no HTML: `to_markdown` escapes `<` and `>`, and `from_markdown` reads tags as text. A
`<span style="...">` would need a reader for styles in untrusted text, for one mark. JSON is the lossless form.

**Quote.** Each quoted paragraph is written `> ` and then what it would be unquoted (`> - item`, `> ## Head`); an empty one is `>`. `from_markdown` reads `>` or `> `, up to three spaces in, then reads the rest of the line as
today. A plain paragraph that starts `>` needs no new escape: `>` is already escaped everywhere (probed: `\>`). A second `>` stays as text. A line without `>` ends the quote (no lazy continuation).

**Code.** A block is written as a fence, its lines unchanged with no escapes, and the closing fence; in a quote every line has `> `.

- The fence is backticks: three, or one more than the longest run of backticks that starts a content line (after up to three spaces).
- `from_markdown` reads an opening fence of three or more backticks or tildes, up to three spaces in, and ignores any word after it; the closing fence is the same character, at least as long. Nothing between them is read
  as Markdown, and no mark pairs across a fence.
- A fence with no closing fence stays text. This differs from CommonMark, so that a stray line cannot turn the rest of a document into code.
- A fence with no lines is one empty code paragraph. Code indented by four spaces is not read (it would collide with nested list items).
- Backticks and tildes in normal text are already escaped, so normal text never opens a fence.

`from_markdown(to_markdown(doc))` gives back the text, the formats, the levels and the quotes (seeded test).

## The editor

### Toolbar and keys

| Control | Keys | Command |
| --- | --- | --- |
| Quote (toggle button, after Numbered list) | Ctrl+Shift+9 | `rich_toggle_quote(name)` |
| Code block (toggle button) | Ctrl+Alt+Shift+C | `rich_toggle_code(name)` |

The icons are `format_quote_close` and `code_tags` from Material Design Icons; neither is in `icon_data/mdi.json`, so `tools/import_mdi.py` adds them.

Both toggle the paragraphs of the selection, or the caret's, as the list buttons do. In a code block Bold, Italic, Underline, Strikethrough, Text color, Link and Insert image are disabled and their keys and commands do
nothing. Code block is disabled when a touched paragraph holds an image. A heading or list button on a code block turns it into that format. Both new controls are disabled and refused when read-only.

**Shortcuts.** Both chords are in the canonical form of `key_chords`, so `display` and `normalise` round-trip them with the one-character CJK key words. Neither is Ctrl+Space, Ctrl+Shift+F, Ctrl+period, Ctrl+comma,
Ctrl+semicolon or Ctrl+Shift+U, which input methods are known to take by default (from general knowledge, not checked on a desktop), and neither is one of the editor's keys today. A digit with Shift depends on the layout
(the list keys accept `7` or `&`, `8` or `*`). The quote key accepts `9` and `(`, but on a German layout Shift+8 is `(`: what key names the engine sends is **UNVERIFIED**, and if it sends the shifted character there, `(`
must be dropped. While an input method composes, neither key acts.

### Typing

| Key | Where | Result |
| --- | --- | --- |
| Enter | an empty quoted paragraph that is the quote's last (after the list rules) | the quote ends; no line is added |
| Enter | an empty last line of a code block whose line above is empty too (the third Enter) | the two empty lines become one plain paragraph after the block |
| Backspace | the start of the first paragraph of a quote (after the list rules) | that paragraph is unquoted; nothing joins |
| Backspace | the start of the first line of a code block | that line becomes a plain paragraph |
| Tab | code block | unchanged: the engine's own (it types a tab character today, **UNVERIFIED** in a real window) |

Elsewhere Enter and Backspace act as they do now.

### Looks

The text input has no paragraph indent, border or background. So:

- A quote is a vertical **bar** in the marker column, on the side the paragraph starts on, one piece per quoted paragraph, placed by `line_rect` as the markers are. List markers sit between the bar and the text.
- A code block is the monospace face, where the engine's input takes `font_family` in spans (the development engine; `engine_keys` finds it), and a bar of another color and width in the same column. On the pinned engine
  the bar is the only sign. No background.
- Without `line_rect` there is no bar; the model keeps the blocks.

### Undo

"Quote", "Remove quote", "Code block" and "Remove code block" are one step each, made as the heading step is (a copy of the doc, so the marks and levels that the change removed come back). Leaving a block by Enter or
Backspace is a step, "End quote" or "End code block". Typing in a block groups as typing does now.

### Copy and paste

The engine copies plain text: no `>` and no fences. Pasted plain text takes the caret's paragraph, as for lists now: every line pasted into a quote is quoted, and into a code block is code. Pasted Markdown is not read.
`slice` inside the app carries quotes and code.

### Accessibility

- The buttons are named **Quote** and **Code block** and show pressed. The picker is a group named **Custom color**; its button and Apply have names.
- The field's description starts with the block kinds at the caret, outermost first: "Quote, Bulleted list item", "Code block". `Rich_State` gets `quote`, `code` and `can_code`.
- The bars are hidden from assistive technology. One text input has no per-line roles, so a screen reader hears a block only through the description (**UNVERIFIED** with a real one).
- The two bars differ in width as well as color. Color is never the only carrier of meaning.

### Right to left

A quote's bar is on the paragraph's start side, by its first letter with a direction, as a marker is. A code block's bar is on the left. How the engine lays out code that begins with right-to-left text is **UNVERIFIED**;
the field has no per-paragraph direction to force.

### Printing

`snapshot_pages` cuts a node between its blocks, and a text input is one node that shows only what fits its box. This does not change: the editor does not print a long document. In a box tall enough, the bars and the
monospace text should print as drawn (**UNVERIFIED**). Paged output is laid out by the app from the doc.

## Words

New, all through `T()`: "Quote", "Code block", "Remove quote", "Remove code block", "End quote", "End code block", "Custom color". "Apply" exists.

## Tests

In CI, with no window on screen; the files go in the dev-engine list of `ci.yml` too.

- `tests/test_rich_blocks_model.py` (no window): invariants after each operation (no marks and no image on code; lists at quote edges; levels and numbers), `replace`, `slice`, `assign`, `edit_from`, JSON and its errors,
  Markdown with fences in the content, unclosed fences, quotes around lists and code, and a seeded round trip.
- `tests/test_rich_blocks_editor.py` (headless window): toolbar state and disabled buttons, commands, keys by `simulate`, the Enter and Backspace table, undo and redo of each step, read-only, the description, the bars by a
  stand-in `line_rect`, the spans with and without `font_family`, and the picker: nothing changes before Apply, one undo step, alpha never stored.
- `tests/test_rich_keystroke_perf.py`: a long document with blocks costs no more per keystroke than one without.
- `tests/test_shipped_words_are_translated.py` covers the words.

## Files and steps

| Step | Changes |
| --- | --- |
| 0. Picture order | `rich_images.py`, `rich_editor.py`; a test; this note's and the images note's numbers; changelog |
| 1. Model and Markdown | `richtext_model.py`; model tests; `rich-text-model.md`; changelog |
| 2. Color picker | `ColourPickerPanel_View.tdl`, `RichEditor_View.tdl`, the bad color; component docs and schema (generated); guides; changelog |
| 3. Quote and code in the editor | `rich_editor.py`, `composed.py`, `RichEditor_View.tdl`, the icons; `examples/rich_notes/`; `rich-text-editor.md`, `rich-text.md`; `ci.yml`; changelog |

Steps 1 and 3 ship in one release: a model that reads blocks an editor cannot show is confusing.

**Behavior changes to name in the changelog.** A stored Markdown line that starts `>` opens as a quote, and a closed fence opens as a code block; both were text, and marks inside a fence are no longer read. `formats` can be
`"code"`. Documents with blocks do not load in an older release.

## Risks

- The toolbar is one row that does not wrap. Two more buttons make it wider, probably wider than the 388 pixel example. Step 3 takes a picture of it and, if it is cut off, lets the toolbar wrap.
- The picker popup is roughly 450 pixels tall (estimated from its parts) and may not fit below the button in a small window (**UNVERIFIED**). If it does not, use a dialog, as the link does.
- On the pinned engine code is not monospace, which readers will expect.
- A list is split by a quote or code paragraph inside it, and its numbers start again.

## Open questions

1. One quote level, or nested quotes (email replies)? Proposed: one. More later means a depth in place of the flag.
2. Store a code block's language name, so foreign Markdown keeps it? Proposed: no.
3. Should an unclosed fence be code to the end, as CommonMark says? Proposed: no, text.
4. Drop color from Markdown, or write an HTML span? Proposed: drop.
5. Should a picture block the Code block button, or turn into its description? Proposed: block.
6. Is no monospace on the pinned engine acceptable until the pin moves? Proposed: yes.

## UNVERIFIED

The key names a real keyboard sends for both chords; what `line_rect` gives for a wrapped paragraph (a bar may cover only the first row); a `font_family` span's row height on the development engine; the icons' look; the
toolbar's width; the popup's placement and the picker's focus inside it; right-to-left code; a screen reader; printing; part 0's effect.
