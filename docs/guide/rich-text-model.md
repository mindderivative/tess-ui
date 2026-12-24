# Rich Text Documents

`tess_ui.richtext_model.RichDoc` is a text with marks on ranges of it: bold, italic, underline, strikethrough, a color, a link, a font size and a font family. It has no window of its own. It is the model under a
styled `Text` and under an editor: the text and its marks change together, and the doc hands its look to the view layer as `Runs` ([Rich Text & Links](rich-text.md)), as the spans of a
text input, or as Markdown and JSON to store.

```python
from tess_ui.richtext_model import Marks, RichDoc

doc = RichDoc("Sale: now")
doc.toggle(6, 9, "bold")                 # "now" is bold
doc.set_marks(0, 5, link="https://example.org/terms")   # "Sale:" is a link
doc.runs()                               # [{"text": "Sale:", "link": "https://example.org/terms"}, " ", {"text": "now", "weight": 700}]
```

## Links: the rule

A link in a doc is an `http:`, `https:` or `mailto:` address, or an app link (`app:name`), and nothing else. The model enforces this in one place, `richtext_model.link_check(raw)`, which `Marks` calls when it is made, so
there is no way to put another link in a doc.

- **Accepted.** `http://` and `https://` with a host (a port, if any, a number), `mailto:` with an address, and `app:` followed by a name. The scheme is read in any case (`HTTPS://Example.org` is kept as typed). Space at either end is trimmed.
- **The `app:` rule.** The name after `app:` is 1 to 128 ASCII letters, digits, `-`, `_`, `.` or `/`, and nothing else: no space, no control character, no colon, no `%` or `&` escape, no non-ASCII letter. The scheme is folded
  to lower case (`APP:Terms` is stored as `app:Terms`); the name keeps its case, and the app compares it as it likes. `app:` with no name, `app:a b`, `app:\njavascript:x` and `app:javascript:x` (a colon is not in a name) are refused
  like any bad link. `app:javascript` is a name like any other: it is data, and nothing in the model or the editor reads it as anything else.
- **Refused.** Any other scheme (`javascript:`, `data:`, `vbscript:`, `file:`, `tel:`, `ftp:`); a link that has no scheme, which is every relative or scheme-less text (`terms`, `/docs`, `#top`, `//host`, `www.example.org`):
  a doc has no base address to read it against, so it is not a link; a space, a control character, a newline, a tab, or a zero-width or bidirectional character anywhere inside (`java\nscript:`); a scheme spelled with
  an entity or percent escapes (`&#106;avascript:`, `%6Aavascript:`), which is no scheme at all; more than 2048 characters; an `http:` link with no host, a `mailto:` with no address and an `app:` with no valid name.
- **Where it applies.** `Marks(link=...)`, `Marks.with_`, `RichDoc(text, marks)`, `set_marks`, `replace` with marks, `Marks.from_dict` and `RichDoc.from_dict` (so `from_json` and every stored doc), `RichDoc.from_markdown`,
  and the editor's `rich_set_link` and `rich_apply_link`. Markdown (`[terms](app:terms)`) and JSON (`{"link": "app:terms"}`) write and read an `app:` link back unchanged.
- **The link dialog stays web-only.** The editor's link dialog (the toolbar button and Ctrl+K) takes `http`, `https` and `mailto` and refuses `app:` with its usual message: a person typing an address is not choosing an
  app's internal name. An app makes an `app:` link in code, with `rich_set_link` (or `set_marks`).
- **A call you make** (`Marks`, `set_marks`, `with_`, `rich_set_link`) raises `ValueError` for a bad link and changes nothing. **A doc you read** (`from_dict`, `from_json`, `from_markdown`) never raises for one: the text is kept
  with its other marks and only the link is dropped.
- **What the app gets.** A click on a link calls `On_Link` with `event.href` set to the whole stored text, as before (`"app:terms"`, not `"terms"`). `richtext_model.app_link_name(href)` gives the name (`"terms"`), or `None`
  for anything that is not an `app:` link, so a handler is `if (name := app_link_name(event.href)) == "terms": ...`.

```python
doc.set_marks(0, 5, link="app:terms")                 # in code: a name the app knows
doc.to_markdown()                                      # "[Terms](app:terms) apply" and from_markdown reads it back
def on_link(event):
    if (name := app_link_name(event.href)) is not None:
        show_page(name)                                # the app decides what the name means
    else:
        open_url(event.href)                           # a web or mail address
```

**What changed.** A link used to be any non-empty text, `terms` as well as an address, and `from_markdown`, `from_dict` and `rich_set_link` kept `javascript:`, `data:` and relative links. Now such links are not kept: a stored doc
or a Markdown text that has one opens without the link (its text stays), and a program that sets a link by name (`link="terms"`) gets a `ValueError`. Use an address, or the `app:` form of the name (`link="app:terms"`).

**Public behavior change (this addition).** `app:name` is now a link the model keeps: `Marks(link="app:terms")`, `set_marks`, `rich_set_link`, `from_markdown` and `from_dict` accept it (they refused it, as any scheme but
`http`, `https` and `mailto`), and `On_Link` can hand an app `app:terms` as `event.href`. Every other scheme is still refused, and the link dialog is unchanged.

**Security.** The `On_Link` event hands the stored text to the app as `event.href`. An app that passes it to `webbrowser.open`, `xdg-open` or a shell would have run a `javascript:` or `data:` link from an imported
doc. A doc can no longer hold one, so a handler only sees `http`, `https`, `mailto` or `app:name` text. An `app:` name is restricted to a few harmless characters so that it cannot carry a nested scheme (`app:javascript:x`),
a path trick through a scheme-less address or markup; still, it is data, and an app must match it against the names it knows and ignore any other, never pass it to `open_url`, a shell or a file path. The editor never
opens, resolves or runs a link itself, `app:` included: it only emits `On_Link`. Use `tess_ui.urls.open_url` for a web address when you open one.

A position is an index into the text in characters (code points; a letter with an accent made of two code points counts as two). `start` and `end` are whole numbers with
`0 <= start <= end <= len(doc)`; anything else raises `ValueError` naming the call and the length of the text.

## Marks

`Marks` is a frozen dataclass: `bold`, `italic`, `underline`, `strike` (flags, `True` or `False`), `color` (a theme role such as `error`, or a CSS color) `link` (an `http`, `https` or `mailto` address or an `app:name` link, see [Links: the rule](#links-the-rule); a `Text`'s
`on_link` handler gets it as `event.href`). `color` and `family` are a non-empty text or `None`, `link` an address or `None`; `size` is a font size in pixels (a number above 0) and `family` a font family, each `None` for the field's own. `Marks()` is plain and false; `bool(marks)` is true when anything is set.
`marks.with_(bold=True)` makes a changed copy, `marks.to_dict()` gives only what is set (`{"bold": True}`), and `Marks.from_dict(d)` is its strict inverse. `MARK_NAMES` lists the six names.

## The doc

`RichDoc(text="", marks=())` takes `marks` as `(start, end, Marks)`, in any order. A range must lie inside the text, must not be empty and must not overlap another (`ValueError`);
plain marks are dropped and equal neighbors are joined, so equal docs have equal `doc.marks`.

| | |
| --- | --- |
| `doc.text`, `len(doc)` | the text and its length in characters |
| `doc.marks` | the marked ranges `((start, end, Marks), ...)`, in order |
| `doc.version` | a `Signal[int]`: 0 at first, one more for each call that changed the text or a mark (a call that changes nothing leaves it). An `Effect` reads `doc.version.get()` to follow the doc |
| `doc == other`, `doc.copy()`, `doc.assign(other)` | same text and marks; a copy with its own `version`; make this doc the same as `other` (one step) |

Reading the marks:

- `marks_at(pos)`: the marks of the character before `pos` (of the first character at 0): the format at a caret.
- `marks_in(start, end)`: what every character of the range shares. A flag is true when it is true everywhere; `color`, `link`, `size` and `family` are kept when they are the same everywhere, else `None`.
  An empty range is `marks_at(start)`. This is what a toolbar shows as pressed.
- `has(start, end, name)`: every character of the range has the mark.

Changing marks (each returns whether anything changed; an empty range changes nothing):

- `toggle(start, end, name)` for a flag: clears it when every character has it, else sets it on all.
- `set_marks(start, end, bold=True, color="error", link=None, ...)`: `None` takes a color or a link off. Nothing is changed if one value is wrong (a `link` that is not an `http`, `https`, `mailto` or `app:` link is wrong).
- `clear_marks(start, end)`.

## Changing the text

`replace(start, end, text, marks=None)` replaces the range, and the marks of the text that stays stay with it: a mark that covered the range shrinks, and one that spanned it splits or
joins as the text under it does. The new text takes `marks` when given, else the marks of the character before `start`, except for a `link`, which it takes only when the character
before and the character after the range are in the same link (typing inside a link stays in it; typing at its edge does not extend it). `text` may be a `RichDoc`, which brings its own
marks (then `marks` must be left out).

`edit_from(new_text, caret=None, marks=None)` is for a field that tells only its new text: it finds the edit between the old and the new text (what lies between their common start and
common end), makes it with `replace` and returns `(start, removed, inserted)`. `caret`, the position after the edit in `new_text`, settles an edit that could be two (`"aaa"` to `"aa"`
with the caret at 1 is the character before the caret). `slice(start, end)` is a doc of a range, to copy inside an app (the OS clipboard gets `.text`).

## What the doc gives to a view

- `runs()`: the `Runs` of a `Text`. A plain piece is a string and a marked one a mapping with `text` and the keys of a run (`weight` 700, `italic`, `underline`, `strikethrough`,
  `color`, `link`). An empty doc gives `[]`, which `Runs` refuses: show `Text: ""` then.
- `spans()`: `[start, end, style]` of each marked range, in characters, with the same keys: the shape of a text input's [`Style_Spans`](rich-text.md#in-a-text-field).
- `style_spans(color=None, link_color=None)`: what the engine takes (`style_spans` of a `text_input` node): UTF-8 byte ranges, in order, none empty and none overlapping. A mark with a
  color needs `color`, a function from a role or a CSS color to an `(r, g, b, a)` tuple (`ValueError` otherwise). A link takes `link_color` and an underline when `link_color` is given,
  as `Runs` does; the engine styles no link on its own.

## Storing a doc

JSON keeps everything: `doc.to_json()` and `RichDoc.from_json(text)` (or `to_dict` and `from_dict`) give and read

```json
{"version": 1, "text": "Sale: now", "marks": [[0, 5, {"link": "https://example.org/terms"}], [6, 9, {"bold": true}]]}
```

and read it strictly: an unknown key, a version that is not 1, a value of the wrong type or a range outside the text is a `ValueError` that names where (`marks[2][1]`). The one exception is a link
that is text but not an `http`, `https` or `mailto` address: it is dropped, with the rest of that range's marks kept, and nothing is raised.

Markdown keeps the part it can say. `to_markdown()` writes `**bold**`, `*italic*`, `~~strike~~` and `[text](href)`, and leaves out underline, color, size and family. A marker sits against its
words, so a space at the edge of a marked piece is written outside the markers (and a marked space between two marked words keeps the marks only when both words have them); no marker spans a
line feed, so each line of a marked paragraph is marked on its own. Backslash, `*`, `_`, `~`, brackets, parentheses, the backtick and angle brackets in the text are escaped with a backslash,
and a space in an href is written `%20`.

`RichDoc.from_markdown(text)` reads the same four marks (and `_italic_`), backslash escapes and list items. A marker with no partner is text, so is `_` inside a word (`snake_case`), and a link whose
href has a space or is empty. A link to anything but an `http`, `https` or `mailto` address (`[x](javascript:...)`, `[x](/docs)`) keeps its visible text and has no link. Headings of level 1 to 3 and list items are paragraph formats (below). A list item may be indented to nest it (below). Images are read too ([Images](#images)). Quotes and fenced code blocks are read too ([Quotes and code](#quotes-and-code)). Anything else in Markdown (deeper headings, inline code, indented code) stays as text. It never fails on a text; a `from_markdown(doc.to_markdown())` is `doc` for bold,
italic, strike and links, apart from the edge spaces above. Ranges that cross (bold "one two" and italic "two three") are written with markers that close and open again.

## Paragraphs and lists

A paragraph is a line of the text, ended by a line feed (a text with `n` line feeds has `n + 1`). Each is a plain paragraph or a list item: `doc.set_list(start, end, "bullet")` (or `"number"`, or `None`) formats every paragraph the range touches, `doc.lists` gives the format of
each one, `doc.list_at(pos)` and `doc.paragraph_at(pos)` read it at a caret, `doc.paragraph_range(index)` gives its characters and `doc.list_numbers()` the number each shows (the place in a run of numbered paragraphs, 0 for the others). The marker is not a character: the text is the same with or
without a list. `replace` keeps the format with its paragraph (new paragraphs from a line feed in an item are items, a paragraph joined by a deleted line feed is gone, a pasted `RichDoc` brings its own), `slice`, `copy`, `assign` and `==` carry it, and a call that changes only a format raises
`version`. `RichDoc("a\nb", lists=[(0, "bullet")])` builds one.

A paragraph can instead be a heading of level 1 to 3: `doc.set_heading(start, end, 2)` (0 or `None` takes it off), `doc.headings` (the level of each paragraph, 0 for none), `doc.heading_at(pos)`, `doc.heading_items`, and `RichDoc("a\nb", headings=[(0, 1)])`. A paragraph is a heading or a list item, never both; `doc.formats` is the whole format of each
(`None`, `"bullet"`, `"number"`, `"h1"` to `"h3"`) and `doc.set_format(start, end, kind)` sets one whatever it was; `lists` and `list_items` still say only the list formats. A heading is bold and sized by its level (`HEADING_SIZES`) in `runs()`, `spans()` and `style_spans()`. Enter at the end of a heading starts a plain paragraph. JSON gets an optional `"headings": [[0, 1]]`;
Markdown writes `# `, `## ` and `### ` lines and reads them back (four or more `#` stay text; a plain paragraph that starts `# ` is written `\# `). See [Rich Text Editor](rich-text-editor.md#the-spec-headings-and-text-color).

JSON gets an optional `"lists": [[0, "bullet"], [2, "number"]]` (left out when there are no items). Markdown writes an item as `- text` or `1. text` (numbers from `list_numbers()`) and escapes a plain paragraph that starts like one, after any indent (`\- x`, `1\. x`); `from_markdown` reads a line that
starts `- `, `+ `, `* ` or `1. ` as an item and counts the numbers again.

### Nested lists

A list item has a level, 0 to `LIST_LEVEL_MAX` (5), 0 the outermost: `doc.levels`, `doc.level_at(pos)`, `doc.indent(start, end, delta)` (1 deeper, -1 shallower, for the items the range touches), `doc.set_level(start, end, level)`, `doc.set_format(start, end, kind, level=None)` and
`RichDoc("a\nb", lists=[(0, "bullet"), (1, "bullet", 1)])`. The first item of a list is level 0 and an item is at most one level deeper than the list item right before it; every call keeps that true by lowering a level that is too deep (it does not raise), so an outdented item pulls the items
under it up with it. A plain paragraph and a heading are level 0. `list_numbers()` numbers each level on its own (1, then `a.` nested, a bullet of the same level or a plain paragraph starts the count again; `list_marker(kind, level, number)` gives the marker: a disc, a circle and a small square for bullets, digits, letters and Roman
numerals for numbers). `replace` gives a new paragraph the level of the one it was typed in, a pasted doc brings its levels, `slice` starts at level 0 and keeps the depth below it, and `copy`, `assign` and `==` carry the levels. JSON writes `[paragraph, kind, level]` for a nested item and `[paragraph, kind]` for level 0 (a document stored before levels reads as level 0).
Markdown writes four spaces for each level and reads two spaces, four spaces or a tab for each, by the indent of the item before it (a line that is not an item ends the list; the first item is level 0; levels stop at 5). The spec and the editor's keys are in [Rich Text Editor](rich-text-editor.md#the-spec-nested-lists).

## Quotes and code

A code block is a run of paragraphs with the format `code`: `doc.set_format(start, end, "code")` makes them, `doc.formats` shows them and `set_format(start, end, None)` takes them back. A code paragraph has **no marks**: making one takes them off, `set_marks` and `toggle` skip it, typed and pasted text is plain there, and a paragraph joined to one loses them. It has **no image**: over a paragraph with an image `set_format` changes nothing and returns `False`, and an image brought into code becomes its description. No language is stored.

A quote is a second property of a paragraph, one level deep, so a quote can hold plain paragraphs, headings, lists and code. A list starts again at a quote's edge: the first item inside is level 0 and numbered 1. A new line keeps the quote.

| | |
| --- | --- |
| `RichDoc(..., code=[paragraph, ...], quotes=[paragraph, ...])` | paragraph numbers, after `images`; a code paragraph with a list item, a heading or an image is a `ValueError` |
| `doc.set_quote(start, end, on)` | puts the paragraphs the range touches in a quote, or takes them out |
| `doc.quotes`, `doc.quote_at(pos)` | whether each paragraph, or the caret's, is in a quote |
| `CODE_FAMILY` | the family `runs()`, `spans()` and `style_spans()` give code text |

A quote has no form in `runs()` or `spans()`: it is a property of the paragraph, not of a range of characters.

JSON has `"code": [1, 2]` and `"quotes": [0]`, each absent when empty.

In Markdown a quoted paragraph is `> ` and what it would be unquoted (`> - item`), an empty one `>`. Reading takes `>` or `> ` up to three spaces in; a second `>` is text, and a line without one ends the quote. A code block is written between fences of backticks (longer than any run of backticks that starts a line of the code), its lines unchanged. Reading takes a fence of three or more backticks or tildes, ignores any word after it and ends it at a fence of the same character at least as long. A fence that is never closed is text.

## Images

An image is one U+FFFC (`richtext_model.OBJECT`) in the text with an `Image` at its position, so offsets, selection, marks, lists and headings work as for any character. The model keeps the name of the picture and its description,
never its pixels, and opens nothing.

```python
from tess_ui.richtext_model import Image, RichDoc

doc = RichDoc("See  here")
doc.insert_image(4, Image("pictures/cat.png", "a cat", width=200))
doc.images          # ((4, Image(...)),)
doc.plain_text()    # "See a cat here"
doc.to_markdown()   # "See ![a cat](pictures/cat.png) here"
```

`Image(source, alt, width=None, height=None)` is frozen. `alt` is required: not blank, no line break, no U+FFFC. `width` and `height` are logical pixels, numbers above 0, or `None`. A bad value is a `ValueError`.

| | |
| --- | --- |
| `RichDoc(..., images=[(pos, image), ...])` | `pos` holds U+FFFC and is given once (`ValueError`) |
| `doc.images`, `doc.image_at(pos)` | `((pos, image), ...)` in order; the image of the character at `pos`, or `None` |
| `doc.insert_image(pos, image)` | inserts U+FFFC with the image, one `version` step; inside a link the image is in the link |
| `doc.set_image(pos, image)` | a new description, size or source for the image at `pos` (`ValueError` when there is none) |
| `doc.plain_text()` | the text with each image's character replaced by its `alt` |

- `replace` drops the images inside the range, moves those after it and takes those of a `RichDoc` it inserts; a `str` adds none, whatever it holds. `slice`, `copy`, `assign` and `==` carry them. `clear_marks` leaves them.
- A U+FFFC with no image is an ordinary character.
- `runs()` (a styled `Text` has no room for a picture) shows the `alt` in place of an image; `spans()` and `style_spans()` count the character.

**Sources.** A document is untrusted data: it names a picture and the app decides where pictures come from. `image_source_check(raw)` is the one rule and returns `(source, "")` or `(None, why)`. It takes `app:name` (the name
rule of `app:` links) or a relative path with `/` separators, at most `IMAGE_SOURCE_MAX` (2048) characters. It refuses any scheme (`http:`, `https:`, `data:`, `file:`, `C:`), a leading `/` (so `//host`), a backslash, a `..`
segment, a control, zero-width or bidirectional character, a space other than the plain one (U+00A0 and the like), and a space at either end. A plain space inside is fine.

**JSON** has an optional `"images": [[4, {"source": "pictures/cat.png", "alt": "a cat", "width": 200.0}]]` (version still 1, left out when there are none), read strictly: a bad position, source, description or size, or an unknown
key, is a `ValueError` that names `images[i]`.

**Markdown.** `to_markdown` writes `![alt](source)`, and `[![alt](source)](href)` for an image in a link; `alt` is escaped like text, `%` and space in the source are percent-encoded and `\ ( )` backslash-escaped, and
`from_markdown` reads both back. It makes an image only when the `alt` is not blank and the source is taken (`[` in the `alt` must be escaped); anything else reads as it did before, so `![x](https://example.org/c.png)` is still
`!` and a link. A size has no Markdown and is left out.

## Not here

Headings of level 4 and up, nested quotes, inline code, a code block's language and HTML; grapheme clusters (an emoji with a skin tone is several positions); any view or engine call. The view that edits this model is the
[rich text editor](rich-text-editor.md). `style_spans()` in bytes is the engine's form; a `TextInput` takes `spans()` through `Style_Spans` and does the bytes itself.
