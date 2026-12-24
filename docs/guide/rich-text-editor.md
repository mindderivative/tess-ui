# Rich Text Editor

The [`RichEditor`](../components/rich-editor.md) is a multi-line field whose runs can be bold, italic, underlined or struck through, with a row of toggle buttons above it and the keys
Ctrl+B, Ctrl+I, Ctrl+U and Ctrl+Shift+X, plus a link button (Ctrl+K), bulleted and numbered lists (nested up to level 5 with Tab), headings 1 to 3 (Ctrl+Alt+1 to 3) and a text color palette. What it edits is a [`RichDoc`](rich-text-model.md): the text and its marks in one object, with no window of its own. This page puts the two
together in an app; `examples/rich_notes/` in the repository is the whole app written here, and it checks itself with dispatched keys and clicks.

## The spec: nested lists

This is what the editor does with a nested list. Each line is a promise the tests keep (`tests/test_rich_nested_model.py` without a display, `tests/test_rich_nested_editor.py` with the headless window), and what it does not do is said at the end. The spec for headings and color, then the one for links and lists, follow it.

**Levels.** A list item has a level, 0 to 5: the limit is `LIST_LEVEL_MAX` (5), so a list is at most six deep, and 0 is the outermost. A paragraph that is no list item (a plain paragraph or a heading) is level 0. Two rules hold after every call, so a document is always valid: the first item of a list (an item with no item right before it) is level 0, and an item is at most one level deeper than the list item right before it. A call that would break a rule lowers the level to what the rule allows and does not raise: `RichDoc("a\nb", lists=[(0, "bullet", 3), (1, "bullet", 3)])` has the levels 0 and 1. The level is a paragraph format beside the kind, kept with its paragraph; like the markers it is not in the text, so the characters, offsets, selection and copied text are the same at every level.

**Model.** `doc.levels` (the level of each paragraph), `doc.level_at(pos)`, `doc.indent(start, end, delta)` (1 deeper, -1 shallower, for the items the range touches; a paragraph that is no item is left alone), `doc.set_level(start, end, level)`, `doc.set_format(start, end, kind, level=None)` (an item that stays an item keeps its level), `RichDoc(text, marks, lists)` with `lists` as `(paragraph, kind)` or `(paragraph, kind, level)`, `LIST_LEVEL_MAX` and `list_marker(kind, level, number)`. `indent` of a selection works from the top: the first item cannot go deeper, so a selection of three level-0 items becomes 0, 1, 1. An item made shallower pulls the items under it up with it where they would otherwise be more than one level deeper than the item above them (levels 0, 1, 2 with the middle one made shallower become 0, 0, 1). An item made a plain paragraph or a heading is level 0 and pulls the items after it up the same way. A line feed in an item starts an item of the same level, a deleted line feed joins the paragraphs and lowers what is then too deep, a pasted `RichDoc` brings its levels (its first paragraph keeps the level of the paragraph it lands in unless it lands at the start of one, as for the kind), and `slice`, `copy`, `assign` and `==` carry the levels. A slice that starts inside nested items starts at level 0 (it has no item above it) and keeps the depth below that.

**Keys.** In a list item (or with a selection that touches one):

- Tab makes the item one level deeper and Shift+Tab one level shallower, for every item the selection touches; Ctrl+] and Ctrl+[ do the same (the editor takes the characters `]` and `[` and the names `bracket_right` and `bracket_left`; which one a real keyboard sends is UNVERIFIED). The command is `rich_indent(name, delta)` with `delta` 1 or -1 (`ValueError` for any other); it is refused in a read-only editor. Tab and Shift+Tab in an item are always the editor's: the key is cancelled (`prevent_default`) so the engine types no tab character, also when the item cannot move (the first item, an item as deep as the item above allows, level 5). Where the engine cannot cancel the key and types a tab character anyway, the editor takes it out again and puts the selection back.
- **Outside a list Tab keeps its current meaning.** In a paragraph that is no item, with no selected item, in a read-only editor and while an input method composes, the editor does nothing with Tab: the key goes to the engine as it did before nesting (today the engine's multi-line text input types a tab character for it).
- Enter at the end or in the middle of an item starts an item of the same level. Enter in an empty item lowers its level by one; in an empty item of level 0 it ends the list (the item becomes a plain paragraph and no line feed is added), as before.
- Backspace with the caret at the start of an item lowers its level by one and joins nothing; at level 0 it takes the item out of the list, as before (a further Backspace joins the paragraph to the one above).

**Keyboard users can leave the field (accessibility).** Tab in a list item is a nesting key, so the editor gives a way out that does not need the mouse: **press Escape, then Tab** (or Shift+Tab to go back). Escape arms one pass: the next Tab or Shift+Tab is the engine's own key, exactly what it is in a paragraph that is no item, and any other key in between (a modifier going down does not count) spends the Escape. Without a list nothing changes: the field handles Tab as it always did, and the toolbar before the field is one Tab stop (`Focus_Group`). Whether the engine's multi-line input lets Tab move the focus on, or types a tab character, is the engine's and is UNVERIFIED in a real window (below); the nesting keys never made that worse. The same change is available without Tab: the key pair Ctrl+] and Ctrl+[ and the command `rich_indent`. There is no toolbar button for it yet (Not built).

**Numbering.** Numbers count a run of numbered items of the item's own level, from 1: they start again under an item of a shallower level, after a bulleted item of the same level and after a paragraph that is no item; items of a deeper level in between do not break the run (1., a., b., 2.). The marker by level is `list_marker`: bullets are a disc, a circle and a small square for levels 0, 1 and 2 (3 to 5 use the three again); numbers are digits (`1.`) at levels 0 and 3, lower-case letters (`a.` to `z.`, then `aa.`) at levels 1 and 4 and lower-case Roman numerals (`i.`, `iv.`) at levels 2 and 5, digits above 3999. `doc.list_numbers()` is the number of each paragraph at its own level (0 for a bullet or a plain paragraph); Markdown always writes digits.

**Markers.** The toolkit still draws the markers, in a column beside the field, and still does not indent the text: the engine's text input has no paragraph indent, so a nested item's text starts where its parent's does. The level is shown by the marker's shape and by its place: each level moves the marker 12 pixels nearer the text, on the side the paragraph starts on, so the level-0 marker is the one farthest from the text. The column is as wide as the widest label plus 12 pixels for each level of the deepest item on that side (a list of level 0 only has the width it had). Each marker of `markers_left` and `markers_right` has `level`, and `x` and `w`, the left edge and width of its box in the column. The cost of the markers is linear in the number of items (one `line_rect` call, one label and one box for each item), as before. An engine whose text input has no `line_rect` draws none; the levels stay in the model.

**Right to left.** The column and the 12 pixels are on the side the paragraph starts on: for a right-to-left paragraph the column is on the right, the box of a deeper item starts nearer the text (its `x` is smaller) and the level-0 box is the one farthest from it. A right-to-left and a left-to-right paragraph in one list nest each in its own column. The toolbar and field are still laid out left to right whatever the app's direction.

**Accessibility.** The field's accessible description gives the level of a nested item after the item: "Bulleted list item, level 2", "Numbered list item 2, level 3" (levels are counted from 1 when spoken; level 0 is described as it was, without a level). `Rich_State` has `list_level` (0 to 5) beside `list`. The engine has no list roles for the lines of one text input, so a screen reader does not hear a nested list; UNVERIFIED with a real screen reader. The markers are not in the accessibility tree.

**Undo.** A Tab, a Shift+Tab, Ctrl+] and Ctrl+[ and `rich_indent` are one step of `Undo_Stack` ("Indent" or "Outdent"); so are Enter in an empty nested item ("Outdent") and Backspace at the start of one ("Outdent"), next to "End list" for an item of level 0 that leaves the list. Each step keeps a copy of the document, so undo and redo give back the levels exactly, including the items that an outdent pulled up. A list or heading toggle gives back the whole document's formats and levels on undo (the toggle of an item that had items under it pulls them up; undo puts them back).

**Import and export.** JSON: an item of level 0 is written `[paragraph, kind]` as before and a nested one `[paragraph, kind, level]`; a document stored before levels, which has only the two-element form, reads as level 0 (and a document with no nested item writes the same JSON as before). A level that is not a whole number from 0 to 5 is a `ValueError` naming `lists[i]`; a level deeper than its place allows is lowered. Markdown: `to_markdown` writes four spaces for each level before the marker (`- a` then `    - b`), numbers each level on its own, and escapes a plain paragraph that starts with a list marker after any indent (`    \- x`). `from_markdown` reads an item at any indent: an item indented more than the item before it is one level deeper, an item indented like an earlier item is at that item's level, so two spaces, four spaces (or three) and tabs (a tab goes to the next multiple of four columns) all nest; a line that is not an item (a plain paragraph, a heading, a blank line) ends the list and forgets the indents; the first item is level 0 whatever its indent; a level deeper than 5 stays at 5. A seeded round trip (`tests/test_rich_nested_model.py`) checks that the text, the formats and the levels come back for text full of Markdown characters, indents and tabs. There is no HTML export.

**Cost.** A level is one more list beside the kinds. A typed character makes the levels right for the one paragraph it is in (`_clamped` stops at the first paragraph after the edit that needs no change); a change of level keeps the text object, so the paragraph starts that `RichDoc` keeps for a text stay valid and are not found again; `list_numbers`, the markers and Markdown take time in proportion to the number of paragraphs (a test checks a document of 20,000 items).

**Public behavior changes.** (1) `RichDoc.from_markdown` used to leave an indented marker (`    - b` after `- a`) as text; it is now a nested item, and a marker indented under a plain paragraph is a level-0 item. A stored Markdown with indented lists therefore opens nested, and `to_markdown` writes a plain paragraph that starts with a marker after any indent with a backslash (it escaped up to three spaces before). (2) Tab and Shift+Tab in a list item, and Ctrl+] and Ctrl+[, no longer type a tab character or do nothing: they nest the item; outside a list they are unchanged. (3) Enter in an empty nested item and Backspace at the start of a nested item lower the level first; they ended the list or left it before. (4) `RichDoc` has `levels`, `level_at`, `indent`, `set_level`, `set_format(..., level=)`; the module has `LIST_LEVEL_MAX` and `list_marker`; `RichDoc(lists=...)` takes a third element; `list_numbers()` numbers each level on its own (it did not know levels before, so a document of level 0 gives the same numbers); `to_dict` may have a third element in `lists`, which a reader from before levels refuses. (5) `RichEditor` has the command `rich_indent`, `Rich_State` has `list_level`, and each marker has `level`, `x` and `w` (the marker boxes are positioned by `x` and `w`, they were `0` and the column's whole width). The accessible description of a nested item ends with its level. The undo labels "Indent" and "Outdent" are new. The marker column of a list that has a nested item is wider.

**Images** are built on the development engine's `inline_nodes` ([Images](#images); the design is [Images in rich text](../design/rich-text-images.md)).

**Not built.** A toolbar button for Increase indent and Decrease indent (the keys and `rich_indent` do it), indenting the text of a nested item (the engine has no paragraph indent: the level shows in the marker), a start number other than 1, a nested list in a heading, outline levels that skip (an item deeper than the item above it plus one), and an HTML export.

**UNVERIFIED.** Typing in a real window: that Tab and Shift+Tab reach the field and are cancelled so that no tab character is typed (the headless checks cancel through `prevent_default` and also check the fallback that takes a typed tab character out again), that Escape then Tab leaves the field in the engine's own way, and that Ctrl+] and Ctrl+[ reach the field with the key names the code accepts (`]`, `[`, `bracket_right`, `bracket_left`); an input method in a nested item; a screen reader on the level in the description; how the markers look (the 12-pixel step, a marker nearer the text for a deeper item, the width of the column for Roman numerals) and that they stay on their rows while a long document scrolls.

## The spec: headings and text color

This is what the editor does with a heading and with a color. Each line is a promise the tests keep, and what it does not do is said at the end. The spec for links and lists follows it (nesting is above).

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

**Custom color.** Under the swatches, **Custom color** shows a [`ColourPickerPanel`](../components/colour-pickers.md) without alpha and swatches, starting at the color at the caret (else `on_surface`), and **Apply**. Nothing changes before Apply; Escape or a press outside discards the choice. In a low window the picker scrolls, and Apply and the low-contrast warning stay below it. The color is stored as `#rrggbb`: it does not follow light, dark or high contrast as a swatch's role does, and the low-contrast warning applies to it. A stored color that cannot be read is not drawn and stays in the document.

**Not built.** A background (highlight) color, headings of level 4 to 6, space above and below a heading, a heading's role and level in the accessibility tree, and an HTML export.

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
it to the paragraph above, as in a plain paragraph). These are the rules of level 0; a nested item first goes one level up (see "The spec: nested lists"). Numbers count a run of numbered paragraphs of one level that follow each other from 1 and start again after any other paragraph.

**Markers.** The engine's text input has no paragraph styles, so the toolkit draws the markers: a column beside the field (the field gets narrower by its width, and only while a paragraph of that side is an item) with a bullet or `1.` at the top of each item's first row, put where the engine's
`line_rect` says the line is (wrapped, scrolled and folded lines are right because the engine placed them). The text of an item is not indented; the level of a nested item shows in its marker (see the spec for nested lists). An engine whose text input has no `line_rect` keeps the lists in the model and draws no markers. The markers are not in the accessibility tree.

**Right to left.** A marker is on the side the paragraph starts on: the left for a paragraph whose first letter with a direction is left to right (and for one with none), the right for one that is right to left, in a column on that side. The editor lays its toolbar and field out left to right whatever the app's direction, as before.

**Accessibility.** The field's accessible description starts with the item the caret is in ("Bulleted list item", "Numbered list item 2"), before the format names. The engine has no list roles for the lines of one text input, so a screen reader does not hear a list; this is UNVERIFIED with a real screen reader.
The link dialog is a `dialog` named "Link" with a labeled field and buttons; the toolbar buttons have names.

**Undo.** A toolbar button, a key or a command that changes a list or a link is one step of `Undo_Stack` ("Bulleted list", "Numbered list", "Link", "Remove link"), undone with the other steps of "The undo history" below; Enter continuing or ending a list and Backspace leaving it are steps too.

**Import and export.** JSON gains an optional `"lists": [[paragraph, "bullet" | "number"], ...]` (absent when there are none, version still 1; a reader from before this refuses the key). Markdown writes `- ` and `1. ` lines, numbered by `list_numbers()`, and escapes a plain paragraph that starts like one (`\- x`,
`1\. x`); `from_markdown` reads lines that start `- `, `+ `, `* ` or `1. ` as items (indented ones are nested: see the spec for nested lists) and counts the numbers again. There is no HTML export.

**Public behavior changes.** `RichDoc.from_markdown` used to leave `- item` as text: a line that starts with a list marker is now a list item with the marker taken off the text, and `to_markdown` writes a list item back with its marker. A stored Markdown that has such a line therefore opens as a list. The text input of a `RichEditor`
is now inside a row that holds the marker columns, so its node id is `root.<name>.body.editor` (it was `root.<name>.editor`), and `RichEditor` has the new commands above; `Rich_State` has `list`, `can_link`, `link_error` and the marker keys.

**Not built.** A list's indent in the text, a start number other than 1, and a link's text edited in the dialog (only the address).

**UNVERIFIED.** Typing in a real window (that Ctrl+K, Ctrl+Shift+7 and Ctrl+Shift+8 reach the field without typing a letter, and the names an engine gives the shifted digits), an input method over a list item, a screen reader on the list description and the dialog, the look of the marker column (its size is an estimate of the glyph widths), and the markers while a long document scrolls.

## The spec: quotes and code blocks

The model is in [Quotes and code](rich-text-model.md#quotes-and-code). In the editor:

- **Buttons and keys.** **Quote** (Ctrl+Shift+9) and **Code block** (Ctrl+Alt+Shift+C) toggle the paragraphs of the selection, or the caret's, and show pressed. The commands are `rich_toggle_quote(name)` and `rich_toggle_code(name)`. Code block is disabled when a touched paragraph holds a picture. Both are refused in a read-only editor and do nothing while an input method composes.
- **In a code block** Bold, Italic, Underline, Strikethrough, Text color, Link and Insert image are disabled, and their keys and commands do nothing. A heading or list button turns the block into that format.
- **Enter** in the empty last paragraph of a quote ends the quote. In a code block, the third Enter (the last two lines empty) turns them into one plain paragraph after the block. No line is added.
- **Backspace** at the start of the first paragraph of a quote unquotes it, and at the start of the first line of a code block makes that line plain. Nothing is joined. A list's rules come first.
- **Looks.** A quote has a bar in the gutter on the side its paragraph starts on; a code block has a narrower bar of another color on the left, and the monospace face where the engine's input takes `font_family` in spans. On the pinned engine the bar is the only sign. Without `line_rect` there is no bar.
- **Undo.** "Quote", "Remove quote", "Code block", "Remove code block", "End quote" and "End code block" are one step each of `Undo_Stack`; undo gives back the marks and levels too.
- **Copy and paste.** The clipboard has plain text, with no `>` and no fences. Pasted text takes the caret's paragraph's format.
- **Accessibility.** The field's description starts with the block at the caret, "Quote" first. The bars are hidden from assistive technology.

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
| `rich_toggle_quote(name)` | Puts the selection's paragraphs in a quote, or takes them out when they all are in one. |
| `rich_toggle_code(name)` | Makes the selection's paragraphs a code block, or plain when they all are code; false when one holds a picture. |
| `rich_indent(name, delta)` | Makes the selection's list items one level deeper (`delta` 1) or shallower (-1), as Tab and Shift+Tab do; returns whether anything changed. |
| `rich_ask_link(name)` | Gets the editor ready for its link dialog (the Link button calls it); returns whether there is a selection. |
| `rich_apply_link(name, url)` | Makes the selection a link to `url` when it is an `http`, `https` or `mailto` address (else the reason is `link_error` and nothing changes). |
| `rich_remove_link(name)` | Takes the link off the selection. |

```text
Button { Name: link_button, Label: "Link", Variant: tonal, Handlers { On_Click: "rich_set_link('editor', 'https://example.org')" } }
Button { Name: red_button, Label: "Red", Variant: tonal, Handlers { On_Click: "rich_set_color('editor', 'error')" } }
```

A name with no rich text editor on the screen is an error that says so.

## Images

```python
from tess_ui.rich_images import FolderImages

self.images = Signal(FolderImages(Path(__file__).parent / "pictures"))
```

```tdl
RichEditor { Name: notes, Document: <| doc |>, Images: <| images |> }
```

Images need an engine whose text input takes `inline_nodes`: the development engine, not the released one that `tesserae-ui` pins. The toolkit tries the property once for each kind of window. With `Images` and such an
engine the document's images are drawn in the text, and the toolbar has an **Insert image** button. Without either there is no button, nothing is drawn (each image is one character in the field, which can be
deleted; how that character looks is UNVERIFIED) and the document keeps its images.

**The store.** The document holds only a picture's source ([Images](rich-text-model.md#images)); the editor loads it through `Images`, an object with `load(source) -> bytes | None` and `add(data, suggested_name) -> source`.
`FolderImages(root)` keeps files under one folder. It refuses a source that leaves the folder (symlinks included), reads regular files only, and names a new picture after a hash of its content, so a picture from outside
is **copied in** and the document never holds an absolute path. Nothing deletes a copy that no document uses. An `app:name` source is for a store of your own. Nothing is fetched from a network.

**Limits.** PNG, JPEG, GIF (the first frame) and WebP, told by content; at most 10 MiB and 4096 pixels on a side, read from the file's header before anything is decoded. One editor draws 100 images and keeps 32
million decoded pixels, counted for each image in the text; when the images together would be more, the largest are held with fewer pixels (and look a little softer), and the smaller ones stay as sharp as without the limit. Deleting an image gives its pixels back to the others. One that is missing, broken or over a limit is a box in the theme's colors with its description; one warning is logged (it says which limit) and the
document is not changed.

**Loading.** A document with pictures opens at once: each is a box first, and the picture takes its place when it is ready. The editor reads your store on the app's thread, a few pictures each turn, and decodes
and scales on worker threads, so `load` needs no locking but should return quickly. Each picture is scaled down to the pixels it is shown with: its shown size (its own width, at most 320, unless the image says
otherwise; never wider than the field) times the window's scale factor, never more than it has, and at most 4 million (less when the total above is reached; then the first picture appears after every header has been read). A larger scale factor or a wider field decodes it again. In a long load the pictures appear
in a few batches. Deleting an image, changing the store or closing the window drops its load. A print or a snapshot taken before a picture is ready shows its box.

**Putting one in.** Each way asks for a description before anything is stored.

| Way | What happens |
| --- | --- |
| The Insert image button, `rich_ask_image(name)` | A dialog with **Choose file** (`app.choose_file`), the description, and Apply |
| Ctrl+V with a picture and no plain text on the clipboard | The dialog opens with the picture. It needs `app.clipboard` (Wayland data-control: KWin and sway, not GNOME or X11) |
| A dropped file | The dialog opens with the first picture among the files, to go where it was dropped (at the caret when the engine says no place) |
| `rich_insert_image(name, source, alt)` | Inserts a source your store already has, with no dialog; `ValueError` for a bad source or a blank description |

With an image selected, or the caret right after one, the button opens the dialog on its description. A read-only editor inserts nothing. `On_Change` runs after an image is put in.

**Editing.** An image is deleted like a character. Copy and cut put its description on the clipboard, and a paste never makes an image, so pasting a copied image gives its description as text. With an `Undo_Stack`,
undo brings a deleted image back with its picture; the engine's own undo (a `TextInput` with `Rich_Doc` and `history: true` but no stack) gives back the character without one, so such an input needs a stack.

**Accessibility.** The description is required. The engine exposes each picture as an image named by it, and the field's description says "Image: ..." when the caret is after one or one is selected.

UNVERIFIED, because they need a real window: how an image looks in the line (row height, wrapping, selection, right to left), what a screen reader says, a paste on a real compositor, a drop from another app on
Wayland and X11 (and where it lands), the file chooser over the dialog, and what giving the engine many pictures costs on a real GPU.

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
- **Lists.** Enter on an empty list item and Backspace at the start of an item (both take the item out of the list, or one level shallower when it is nested: "Outdent") are one step each, "End list". Tab, Shift+Tab, Ctrl+] and Ctrl+[ are one step each, "Indent" or "Outdent". Enter that continues a list is a line feed typed, so a step of its own.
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

`format` is a map with `bold`, `italic`, `underline`, `strike`, `link`, `color`, `color_low_contrast`, `heading` (0 to 3), `description`, `selection` (`[start, end]` in characters), `list` (`""`, `bullet` or `number`), `list_level` (0 to 5), `can_link` and `link_error`, `quote`, `code` and `can_code`, the bars (`bars_left`, `bars_right`: each has `key`, `kind`, `x`, `y`, `w`, `h` and `color`), and the markers
(`markers_left`, `markers_right`, `gutter_left`, `gutter_right`: what a custom layout needs to draw the lists itself; each marker has `line`, `y`, `h`, `label`, `level`, `x` and `w`). It follows the caret and the selection as the person moves them,
and a selection set from a program is read at the next move.

## What it does not do yet

Not built: resizing, aligning or captioning an image, keeping an image over a copy and paste, paged printing of a document with images, nested quotes, a code block's language and syntax colors. UNVERIFIED, because they need a real window and the headless checks do not show them:
composing text with an input method over marked text, the painting of marks under the colors of a syntax, the look of the toolbar, the bars beside a wrapped last paragraph, the key names a real keyboard sends for the quote and code chords, and whether a real keyboard's Ctrl+B, Ctrl+I and Ctrl+U reach the field without
also typing a letter.
