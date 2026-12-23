# Rich Text Documents

`tess_ui.richtext_model.RichDoc` is a text with marks on ranges of it: bold, italic, underline, strikethrough, a color, a link, a font size and a font family. It has no window of its own. It is the model under a
styled `Text` and under an editor: the text and its marks change together, and the doc hands its look to the view layer as `Runs` ([Rich Text & Links](rich-text.md)), as the spans of a
text input, or as Markdown and JSON to store.

```python
from tess_ui.richtext_model import Marks, RichDoc

doc = RichDoc("Sale: now")
doc.toggle(6, 9, "bold")                 # "now" is bold
doc.set_marks(0, 5, link="terms")        # "Sale:" is the link `terms`
doc.runs()                               # [{"text": "Sale:", "link": "terms"}, " ", {"text": "now", "weight": 700}]
```

A position is an index into the text in characters (code points; a letter with an accent made of two code points counts as two). `start` and `end` are whole numbers with
`0 <= start <= end <= len(doc)`; anything else raises `ValueError` naming the call and the length of the text.

## Marks

`Marks` is a frozen dataclass: `bold`, `italic`, `underline`, `strike` (flags, `True` or `False`), `color` (a theme role such as `error`, or a CSS color) `link` (a name; a `Text`'s
`on_link` handler gets it as `event.href`). `color` and `link` are a non-empty text or `None`; `size` is a font size in pixels (a number above 0) and `family` a font family, each `None` for the field's own. `Marks()` is plain and false; `bool(marks)` is true when anything is set.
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
- `set_marks(start, end, bold=True, color="error", link=None, ...)`: `None` takes a color or a link off. Nothing is changed if one value is wrong.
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
{"version": 1, "text": "Sale: now", "marks": [[0, 5, {"link": "terms"}], [6, 9, {"bold": true}]]}
```

and read it strictly: an unknown key, a version that is not 1, a value of the wrong type or a range outside the text is a `ValueError` that names where (`marks[2][1]`).

Markdown keeps the part it can say. `to_markdown()` writes `**bold**`, `*italic*`, `~~strike~~` and `[text](href)`, and leaves out underline, color, size and family. A marker sits against its
words, so a space at the edge of a marked piece is written outside the markers (and a marked space between two marked words keeps the marks only when both words have them); no marker spans a
line feed, so each line of a marked paragraph is marked on its own. Backslash, `*`, `_`, `~`, brackets, parentheses, the backtick and angle brackets in the text are escaped with a backslash,
and a space in an href is written `%20`.

`RichDoc.from_markdown(text)` reads the same four marks (and `_italic_`), backslash escapes and list items. A marker with no partner is text, so is `_` inside a word (`snake_case`), and a link whose
href has a space or is empty. Headings of level 1 to 3 and list items are paragraph formats (below). Anything else in Markdown (deeper headings, quotes, code, images, nested lists) stays as text. It never fails on a text; a `from_markdown(doc.to_markdown())` is `doc` for bold,
italic, strike and links, apart from the edge spaces above. Ranges that cross (bold "one two" and italic "two three") are written with markers that close and open again.

## Paragraphs and lists

A paragraph is a line of the text, ended by a line feed (a text with `n` line feeds has `n + 1`). Each is a plain paragraph or a list item: `doc.set_list(start, end, "bullet")` (or `"number"`, or `None`) formats every paragraph the range touches, `doc.lists` gives the format of
each one, `doc.list_at(pos)` and `doc.paragraph_at(pos)` read it at a caret, `doc.paragraph_range(index)` gives its characters and `doc.list_numbers()` the number each shows (the place in a run of numbered paragraphs, 0 for the others). The marker is not a character: the text is the same with or
without a list. `replace` keeps the format with its paragraph (new paragraphs from a line feed in an item are items, a paragraph joined by a deleted line feed is gone, a pasted `RichDoc` brings its own), `slice`, `copy`, `assign` and `==` carry it, and a call that changes only a format raises
`version`. `RichDoc("a\nb", lists=[(0, "bullet")])` builds one.

A paragraph can instead be a heading of level 1 to 3: `doc.set_heading(start, end, 2)` (0 or `None` takes it off), `doc.headings` (the level of each paragraph, 0 for none), `doc.heading_at(pos)`, `doc.heading_items`, and `RichDoc("a\nb", headings=[(0, 1)])`. A paragraph is a heading or a list item, never both; `doc.formats` is the whole format of each
(`None`, `"bullet"`, `"number"`, `"h1"` to `"h3"`) and `doc.set_format(start, end, kind)` sets one whatever it was; `lists` and `list_items` still say only the list formats. A heading is bold and sized by its level (`HEADING_SIZES`) in `runs()`, `spans()` and `style_spans()`. Enter at the end of a heading starts a plain paragraph. JSON gets an optional `"headings": [[0, 1]]`;
Markdown writes `# `, `## ` and `### ` lines and reads them back (four or more `#` stay text; a plain paragraph that starts `# ` is written `\# `). See [Rich Text Editor](rich-text-editor.md#the-spec-headings-and-text-color).

JSON gets an optional `"lists": [[0, "bullet"], [2, "number"]]` (left out when there are no items). Markdown writes an item as `- text` or `1. text` (numbers from `list_numbers()`) and escapes a plain paragraph that starts like one (`\- x`, `1\. x`); `from_markdown` reads a line that
starts `- `, `+ `, `* ` or `1. `, up to three spaces in, as an item and counts the numbers again.

## Not here

Headings of level 4 and up, quotes, nested lists, images and HTML; grapheme clusters (an emoji with a skin tone is several positions); any view or engine call. There is no editor view yet: the model
is what one will edit. `style_spans()` in bytes is the engine's form; a `TextInput` takes `spans()` through `Style_Spans` and does the bytes itself.
