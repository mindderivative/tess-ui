"""A rich-text document: a text and the marks (bold, italic, underline, strikethrough, a color, a link, a font size, a font family) on ranges of it, with no window of its own.

`RichDoc` is the model under an editor and under a styled `Text`: the text and its marks change together (`replace` moves the marks with the text under them, `toggle` and
`set_marks` change the marks), and the doc gives its look to the view layer as `runs()` (the `Runs` of a `Text`), `spans()` (a `Style_Spans` list, in characters) and `style_spans()`
(what the engine takes, in UTF-8 bytes). It is stored as JSON (`to_json`, lossless) or as Markdown (`to_markdown`, which has no underline, color, size or family).

```python
doc = RichDoc("Sale: now")
doc.toggle(6, 9, "bold")            # "now" is bold
doc.set_marks(0, 5, link="https://example.org/terms")
doc.runs()                          # [{"text": "Sale:", "link": "https://example.org/terms"}, " ", {"text": "now", "weight": 700}]
```

A link is a web or mail address (`http:`, `https:` or `mailto:`) or an app link (`app:name`, which the app matches in `on_link` and the editor never opens), and nothing else (`link_check` is the one rule, used by `Marks`, so by every way a mark gets in).

A paragraph is a line of the text (the text split at line feeds); each can be a bulleted or a numbered list item (`set_list`) or a heading of level 1 to 3 (`set_heading`), kept with the paragraph as
text is edited: the markers are not characters of the text, so the text, offsets and copied text are the same with or without a list or a heading. A paragraph is one or the other, never both.
A list item also has a level, 0 to `LIST_LEVEL_MAX` (5), that says how deep it is nested (`indent`, `set_level`, `levels`): an item is at most one level deeper than the list item right before it, and the first
item of a list is level 0.

A paragraph can also be a line of a code block (`set_format(a, b, "code")`): such a paragraph has no marks and no image. A quote is a second property of a paragraph (`set_quote`), so a quote can hold any of the
formats; a list starts again at a quote's edge.

A picture is one U+FFFC (`OBJECT`) in the text with an `Image` at its position: a source (`image_source_check` is the one rule), a description (`alt`, required) and an optional size. The model never opens a source.
The images are kept beside the text, not in the marks, so offsets, marks, lists and headings work as for any character. A U+FFFC with no image is an ordinary character.

A position is an index into the text, in characters (code points). A call that changes nothing leaves `version` alone. Errors are `ValueError`, naming the call.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from bisect import bisect_left
from dataclasses import dataclass, fields, replace as _replace
from functools import lru_cache
from operator import itemgetter
from typing import Any, Callable, Iterable, Iterator
from urllib.parse import urlsplit

from tess_ui.reactive import Signal

__all__ = ["CODE_FAMILY", "HEADING_LEVELS", "HEADING_SIZES", "IMAGE_SOURCE_MAX", "LIST_KINDS", "LIST_LEVEL_MAX", "MARK_NAMES", "OBJECT", "Image", "Marks", "RichDoc", "image_source_check", "list_marker"]

RGBA = tuple[int, int, int, int]

#: The marks a character can have: four flags, a color (a theme role or a CSS color), a link (an `http`, `https` or `mailto` address or an `app:name` link, which `on_link` hands out as `event.href`), a font size (pixels) and a font family.
MARK_NAMES = ("bold", "italic", "underline", "strike", "color", "link", "size", "family")
#: The paragraph formats a paragraph (a line of the text, ended by a line feed) can have besides none: a bulleted list item and a numbered one. One level only.
LIST_KINDS = ("bullet", "number")
#: The deepest level of a list item: levels are 0 to this (six in all). The first item of a list is level 0 and an item is at most one level deeper than the list item before it.
LIST_LEVEL_MAX = 5
_BULLETS = ("\u2022", "\u25e6", "\u25aa")  # the bullet of a level; level 3 to 5 start the three again
_ROMAN = (("m", 1000), ("cm", 900), ("d", 500), ("cd", 400), ("c", 100), ("xc", 90), ("l", 50), ("xl", 40), ("x", 10), ("ix", 9), ("v", 5), ("iv", 4), ("i", 1))
#: The levels of a heading: a paragraph format besides the lists, 1 the largest.
HEADING_LEVELS = (1, 2, 3)
#: The font size in pixels a heading's text is given (`runs`, `spans`, `style_spans`) unless a range has a size of its own; the weight is bold. An engine that cannot size a span shows bold only.
HEADING_SIZES = {1: 28.0, 2: 22.0, 3: 18.0}
_HEADS = {f"h{level}": level for level in HEADING_LEVELS}  # the heading formats as the paragraph formats store them
_CODE = "code"  # the format of a line of a code block, as the paragraph formats store it
_CODE_LAYER = -1  # what `_layers` gives for code where it gives a heading's level
#: The font family a code block's text is given (`runs`, `spans`, `style_spans`): one of the engine's bundled faces. An engine whose text input takes no family in its spans shows the text in the field's own.
CODE_FAMILY = "Hack Nerd Font Mono"
_FLAGS = ("bold", "italic", "underline", "strike")
_TEXT_MARKS = ("color", "link", "family")
_PUNCT = frozenset("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")

#: The ways a link may start: nothing else is taken (the model only stores the text; it never opens or runs it).
LINK_SCHEMES = ("http", "https", "mailto")
#: The scheme of a link that names something in the app (`app:terms`); the model only stores it, and the app decides what it means.
APP_LINK_SCHEME = "app"
LINK_MAX = 2048
#: The longest name after `app:`.
APP_NAME_MAX = 128
_SCHEME_RE = re.compile(r"([A-Za-z][A-Za-z0-9+.\-]*):")
_APP_NAME_RE = re.compile(r"[A-Za-z0-9_./\-]+")

#: The character that stands for an image in a doc's text (U+FFFC, the object replacement character).
OBJECT = "\ufffc"
#: The longest image source.
IMAGE_SOURCE_MAX = 2048


@lru_cache(maxsize=512)
def _link_check(raw: str) -> tuple[str | None, str]:
    href = raw.strip()
    if not href:
        return None, "empty"
    if len(href) > LINK_MAX or any(ch.isspace() or unicodedata.category(ch)[0] == "C" for ch in href):
        return None, "chars"  # a space, a control, a zero-width or bidi character, a newline: a scheme hidden by them (`java\nscript:`) is no scheme
    found = _SCHEME_RE.match(href)
    scheme = found.group(1).lower() if found else ""
    if scheme == APP_LINK_SCHEME:
        name = href[found.end():]
        if not name:
            return None, "app"
        if len(name) > APP_NAME_MAX or _APP_NAME_RE.fullmatch(name) is None:
            return None, "app_name"  # a colon, a percent, a quote, a non-ASCII letter: only letters, digits and - _ . / make a name
        return APP_LINK_SCHEME + ":" + name, ""  # the scheme is folded to lower case; the name keeps its case
    if scheme not in LINK_SCHEMES:
        return None, "scheme"  # also a relative address, `//host`, `#top`, `&#106;avascript:` and `%6Aavascript:`: only a literal http, https or mailto scheme passes
    try:
        parts = urlsplit(href)
    except ValueError:
        return None, "invalid"
    if scheme == "mailto":
        return (None, "mailto") if not parts.path.strip() or parts.netloc else (href, "")
    try:
        host = parts.hostname
        parts.port  # a port that is not a number is refused here
    except ValueError:
        host = None
    return (href, "") if host else (None, "host")


def app_link_name(href: Any) -> str | None:
    """The name of an `app:name` link (`"terms"` for `"app:terms"`), or `None` when `href` is not one the model takes (a web address, `None`, `"app:"`, `"app:a b"`). For an `on_link` handler: `event.href` is the whole
    stored text (`"app:terms"`), and this reads the name from it."""
    found = link_check(href)[0]
    return found[len(APP_LINK_SCHEME) + 1:] if found is not None and found.startswith(APP_LINK_SCHEME + ":") else None


def link_check(raw: Any) -> tuple[str | None, str]:
    """The one rule for a link, used by `Marks` (so by `set_marks`, `with_`, `from_dict`, `from_markdown`, `RichDoc(...)` and the editor's commands): `(href, "")` when `raw` is an `http:` or `https:`
    address with a host, a `mailto:` address, or an `app:name` link (`name`: 1 to 128 ASCII letters, digits, `-`, `_`, `.` or `/`; the scheme is folded to lower case, the name keeps its case); else `(None, why)`
    with `why` one of `empty`, `chars`, `scheme`, `invalid`, `mailto`, `host`, `app` (no name) or `app_name` (a name with other characters or too long). Leading and trailing whitespace is trimmed (`href` is
    the trimmed text, its case kept). The scheme is read case-blind, but only a literal one counts: a relative or scheme-less address (`terms`, `/page`, `#top`, `www.example.org`), an entity or percent
    spelling of a scheme, a space, a control, a zero-width or a bidirectional character anywhere inside it, or more than 2048 characters, is refused."""
    if not isinstance(raw, str):
        return None, "empty"
    return _link_check(raw)


@dataclass(frozen=True)
class Marks:
    """The marks of a piece of text. `color` is a theme role or a CSS color, `link` an `http`, `https` or `mailto` address or an `app:name` link (`link_check`; the edges are trimmed, anything else is a `ValueError`) and `family` a font family; each is a non-empty text or `None`. `size` is a font size in
    pixels (a number above 0) or `None`, the size of the field's text."""

    bold: bool = False
    italic: bool = False
    underline: bool = False
    strike: bool = False
    color: str | None = None
    link: str | None = None
    size: float | None = None
    family: str | None = None

    def __post_init__(self) -> None:
        for name in _FLAGS:
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"Marks: {name} must be true or false, got {getattr(self, name)!r}")
        for name in _TEXT_MARKS:
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise ValueError(f"Marks: {name} must be a non-empty text or None, got {value!r}")
        if self.link is not None:
            href, why = link_check(self.link)
            if href is None:
                raise ValueError(f"Marks: link must be an http, https, mailto or app: link ({why}), got {self.link!r}")
            object.__setattr__(self, "link", href)
        if self.size is not None:
            if isinstance(self.size, bool) or not isinstance(self.size, (int, float)) or not 0 < self.size < float("inf"):
                raise ValueError(f"Marks: size must be a number of pixels above 0 or None, got {self.size!r}")
            object.__setattr__(self, "size", float(self.size))

    def __bool__(self) -> bool:
        return any(getattr(self, f.name) for f in fields(self))

    def with_(self, **changes: Any) -> Marks:
        """These marks with `changes` made (`bold=True`, `color=None`, ...)."""
        unknown = set(changes) - set(MARK_NAMES)
        if unknown:
            raise ValueError(f"Marks.with_: unknown mark(s) {sorted(unknown)}, expected {', '.join(MARK_NAMES)}")
        return _replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        """Only the marks that are set: `{"bold": True, "link": "terms"}`."""
        return {f.name: getattr(self, f.name) for f in fields(self) if getattr(self, f.name)}

    @classmethod
    def from_dict(cls, data: Any) -> Marks:
        """The marks of `to_dict`. An unknown key or a value of the wrong type is a `ValueError` naming the key. A `link` that is text but not a link `link_check` takes (`javascript:`, `data:`, a relative address) is left out,
        the other marks are kept: untrusted data does not raise for it."""
        if not isinstance(data, dict):
            raise ValueError(f"Marks.from_dict: a mapping of marks, got {data!r}")
        unknown = set(data) - set(MARK_NAMES)
        if unknown:
            raise ValueError(f"Marks.from_dict: unknown mark(s) {sorted(unknown)}, expected {', '.join(MARK_NAMES)}")
        if isinstance(data.get("link"), str) and data["link"] and link_check(data["link"])[0] is None:
            data = {name: value for name, value in data.items() if name != "link"}
        return cls(**data)


_PLAIN = Marks()


def image_source_check(raw: Any) -> tuple[str | None, str]:
    """The one rule for where an image comes from, used by `Image` (so by every way an image gets into a doc): `(source, "")` for an `app:name` source (the name rule of `app:` links; the scheme is folded to lower case)
    or a relative path with `/` separators, else `(None, why)` with `why` one of `empty`, `long`, `chars` (a control, zero-width or bidirectional character, a space other than the plain one, or a space at an end),
    `app_name`, `scheme` (`http:`, `data:`, `file:`, `C:` and any other), `absolute` (a leading `/`, so `//host` too), `backslash` or `parent` (a `..` segment). Nothing is opened or fetched."""
    if not isinstance(raw, str) or not raw:
        return None, "empty"
    if len(raw) > IMAGE_SOURCE_MAX:
        return None, "long"
    if raw != raw.strip() or any(ch != " " and (ch.isspace() or unicodedata.category(ch)[0] == "C") for ch in raw):
        return None, "chars"  # also the line and paragraph separators and the other spaces, which Markdown would read as the end of the source
    found = _SCHEME_RE.match(raw)
    if found is not None:
        if found.group(1).lower() != APP_LINK_SCHEME:
            return None, "scheme"
        name = raw[found.end():]
        if len(name) > APP_NAME_MAX or _APP_NAME_RE.fullmatch(name) is None:
            return None, "app_name"
        return APP_LINK_SCHEME + ":" + name, ""
    if "\\" in raw:
        return None, "backslash"
    if raw.startswith("/"):
        return None, "absolute"
    if ".." in raw.split("/"):
        return None, "parent"
    return raw, ""


@dataclass(frozen=True)
class Image:
    """A picture in a doc. `source` is a relative path or an `app:name` (`image_source_check`); `alt` describes it for people who cannot see it (not blank, no line break, no U+FFFC); `width` and `height` are logical
    pixels, numbers above 0, or `None` (the picture's own width, and a height that follows its shape). Anything else is a `ValueError`."""

    source: str
    alt: str
    width: float | None = None
    height: float | None = None

    def __post_init__(self) -> None:
        source, why = image_source_check(self.source)
        if source is None:
            raise ValueError(f"Image: source must be a relative path or app:name ({why}), got {self.source!r}")
        object.__setattr__(self, "source", source)
        if not isinstance(self.alt, str) or not self.alt.strip() or any(ch in self.alt for ch in ("\n", "\r", OBJECT)):
            raise ValueError(f"Image: alt is a text that is not blank, with no line break and no U+FFFC, got {self.alt!r}")
        for name in ("width", "height"):
            value = getattr(self, name)
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= sys.float_info.max:  # not NaN, not infinite, not an int too large for a float
                raise ValueError(f"Image: {name} must be a number of pixels above 0 or None, got {value!r}")
            object.__setattr__(self, name, float(value))

    def to_dict(self) -> dict[str, Any]:
        """`{"source": ..., "alt": ...}`, with `width` and `height` when they are set."""
        return {f.name: getattr(self, f.name) for f in fields(self) if getattr(self, f.name) is not None}

    @classmethod
    def from_dict(cls, data: Any) -> Image:
        """The image of `to_dict`. A missing or unknown key or a bad value is a `ValueError`."""
        if not isinstance(data, dict) or not {"source", "alt"} <= set(data) <= {"source", "alt", "width", "height"}:
            raise ValueError(f"Image.from_dict: a mapping with source, alt and optionally width and height, got {data!r}")
        return cls(**data)

Run = tuple[int, Marks]  # a length and the marks of every character in it


def _merged(runs: Iterable[Run]) -> list[Run]:
    """`runs` with the empty ones dropped and equal neighbors joined."""
    out: list[Run] = []
    for length, marks in runs:
        if length <= 0:
            continue
        if out and out[-1][1] == marks:
            out[-1] = (out[-1][0] + length, marks)
        else:
            out.append((length, marks))
    return out


def _cut(runs: list[Run], start: int, end: int) -> list[Run]:
    """The part of `runs` from `start` to `end`."""
    out: list[Run] = []
    at = 0
    for length, marks in runs:
        a, b = max(start, at), min(end, at + length)
        if a < b:
            out.append((b - a, marks))
        at += length
        if at >= end:
            break
    return out


def _is_pos(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def list_marker(kind: str, level: int, number: int = 1) -> str:
    """The marker an item shows. A bullet is `\u2022`, `\u25e6` or `\u25aa` by level (levels 3 to 5 use the three again); a numbered item is `number` as digits (`1.`) at levels 0 and 3, as letters (`a.`, `b.`, `z.`, `aa.`) at levels 1 and 4 and as lower-case
    Roman numerals (`i.`, `iv.`) at levels 2 and 5 (digits again above 3999), where `number` is what `RichDoc.list_numbers()` gives."""
    if kind == "bullet":
        return _BULLETS[level % 3]
    if level % 3 == 1:
        letters, n = "", max(number, 1)
        while n:
            n, rest = divmod(n - 1, 26)
            letters = chr(97 + rest) + letters
        return letters + "."
    if level % 3 == 2 and 0 < number < 4000:
        out, n = "", number
        for word, value in _ROMAN:
            while n >= value:
                out, n = out + word, n - value
        return out + "."
    return f"{number}."


def _cap(kinds: list[str | None], levels: list[int], quotes: list[bool], j: int) -> int:
    """The deepest level the item `j` may have: one more than the item right before it, 0 when there is none (a paragraph that is no item, or one on the other side of a quote's edge)."""
    return levels[j - 1] + 1 if j > 0 and kinds[j - 1] in LIST_KINDS and quotes[j - 1] == quotes[j] else 0


def _clamped(kinds: list[str | None], levels: list[int], quotes: list[bool], start: int, stop: int) -> list[int]:
    """`levels` (a list the caller owns, changed and returned) made right from paragraph `start` on: a paragraph that is no list item is level 0, an item is at most 5 and at most one deeper than the item
    before it (`_cap`). The walk goes through `stop` and goes on only while a paragraph after it still changes, so an edit costs what it touches."""
    j, n = start, len(kinds)
    while j < n:
        want = max(0, min(levels[j], _cap(kinds, levels, quotes, j), LIST_LEVEL_MAX)) if kinds[j] in LIST_KINDS else 0
        if j >= stop and levels[j] == want:
            break
        levels[j] = want
        j += 1
    return levels


def _bare_code(text: str, runs: list[Run], kinds: list[str | None], at: int, first: int, stop: int) -> list[Run]:
    """`runs` with every mark taken off the code paragraphs among `first` to `stop` (not `stop` itself), their line feeds included. `at` is where paragraph `first` starts in `text`."""
    spans: list[list[int]] = []
    for index in range(first, stop):
        found = text.find("\n", at)
        end = len(text) if found < 0 else found + 1
        if kinds[index] == _CODE and end > at:
            if spans and spans[-1][1] == at:
                spans[-1][1] = end
            else:
                spans.append([at, end])
        at = end
    for a, b in spans:
        runs = _cut(runs, 0, a) + [(b - a, _PLAIN)] + _cut(runs, b, len(text))
    return runs


def _common_prefix(a: str, b: str, hint: int) -> int:
    """How many characters `a` and `b` start with in common, found with slice comparisons (C speed) and no per-character loop. `hint` is where the difference is expected (the caret): the first test is
    there, then the distance is doubled for each step on, and the rest is a bisection."""
    low = min(len(a), len(b))
    q = min(hint, low)
    if a[:q] == b[:q]:
        lo, hi, step = q, low, 1
        while lo < hi:
            end = min(lo + step, hi)
            if a[lo:end] != b[lo:end]:
                hi = end - 1
                break
            lo, step = end, step * 2
    else:
        lo, hi = 0, q - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if a[lo:mid] == b[lo:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


class RichDoc:
    """A text with marks on ranges of it. `marks` are `(start, end, Marks)` in characters: any order, inside the text, not empty, not overlapping (adjacent is fine); plain ones are dropped.
    `lists` are `(paragraph, kind)` or `(paragraph, kind, level)`: the paragraphs (counted from 0) that are list items, `kind` one of `LIST_KINDS`, `level` 0 (the default) to `LIST_LEVEL_MAX`; a level deeper than
    the item before it allows is lowered to what it allows. `headings` are `(paragraph, level)`, `level` one of `HEADING_LEVELS`; a paragraph is in only one of the two.
    `images` are `(position, Image)`: the position of a U+FFFC in the text, given once. `code` are the paragraphs that are lines of code blocks (none of them a list item, a heading or one with an image; marks on
    them are dropped) and `quotes` the paragraphs that are in a quote."""

    def __init__(self, text: str = "", marks: Iterable[tuple[int, int, Marks]] = (), lists: Iterable[tuple[int, str] | tuple[int, str, int]] = (), headings: Iterable[tuple[int, int]] = (),
                 images: Iterable[tuple[int, Image]] = (), code: Iterable[int] = (), quotes: Iterable[int] = ()) -> None:
        if not isinstance(text, str):
            raise ValueError(f"RichDoc: text is a str, got {text!r}")
        self._text = text
        self._starts_of: tuple[str, list[int]] | None = None  # (the text the starts were found for, where each paragraph starts): found again whenever the text is another object
        self._lists: list[str | None] = [None] * (text.count("\n") + 1)
        self._levels: list[int] = [0] * len(self._lists)  # the level of each paragraph: 0 unless it is a nested list item
        for entry in lists:
            try:
                index, kind, *more = entry
                if len(more) > 1:
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(f"RichDoc: a list paragraph is (paragraph, kind) or (paragraph, kind, level), got {entry!r}") from None
            level = more[0] if more else 0
            if not _is_pos(level) or not 0 <= level <= LIST_LEVEL_MAX:
                raise ValueError(f"RichDoc: the list level of paragraph {index!r} is 0 to {LIST_LEVEL_MAX}, got {level!r}")
            if not _is_pos(index) or not 0 <= index < len(self._lists):
                raise ValueError(f"RichDoc: the list paragraph {index!r} is not in the text (0 to {len(self._lists) - 1})")
            if kind not in LIST_KINDS:
                raise ValueError(f"RichDoc: the list kind of paragraph {index} is {' or '.join(LIST_KINDS)}, got {kind!r}")
            self._lists[index] = kind
            self._levels[index] = level
        for head in headings:
            try:
                at, rank = head
            except (TypeError, ValueError):
                raise ValueError(f"RichDoc: a heading paragraph is (paragraph, level), got {head!r}") from None
            if not _is_pos(at) or not 0 <= at < len(self._lists):
                raise ValueError(f"RichDoc: the heading paragraph {at!r} is not in the text (0 to {len(self._lists) - 1})")
            if not _is_pos(rank) or rank not in HEADING_LEVELS:
                raise ValueError(f"RichDoc: the heading level of paragraph {at} is one of {', '.join(map(str, HEADING_LEVELS))}, got {rank!r}")
            if self._lists[at] is not None:
                raise ValueError(f"RichDoc: the paragraph {at} is both a list item and a heading")
            self._lists[at] = f"h{rank}"
            self._levels[at] = 0
        for line in code:
            if not _is_pos(line) or not 0 <= line < len(self._lists):
                raise ValueError(f"RichDoc: the code paragraph {line!r} is not in the text (0 to {len(self._lists) - 1})")
            if self._lists[line] not in (None, _CODE):
                raise ValueError(f"RichDoc: the paragraph {line} is both code and a list item or a heading")
            self._lists[line] = _CODE
        self._quotes: list[bool] = [False] * len(self._lists)
        for quoted in quotes:
            if not _is_pos(quoted) or not 0 <= quoted < len(self._lists):
                raise ValueError(f"RichDoc: the quoted paragraph {quoted!r} is not in the text (0 to {len(self._lists) - 1})")
            self._quotes[quoted] = True
        _clamped(self._lists, self._levels, self._quotes, 0, len(self._lists))
        self._count = 0
        self.version = Signal(0)
        given = []
        for item in marks:
            try:
                start, end, mark = item
            except (TypeError, ValueError):
                raise ValueError(f"RichDoc: a mark is (start, end, Marks), got {item!r}") from None
            if not isinstance(mark, Marks):
                raise ValueError(f"RichDoc: the marks of {start}-{end} are a Marks, got {mark!r}")
            if not (_is_pos(start) and _is_pos(end)) or not 0 <= start < end <= len(text):
                raise ValueError(f"RichDoc: the range {start!r}-{end!r} is not inside the text (0 to {len(text)}, not empty)")
            given.append((start, end, mark))
        given.sort(key=lambda m: (m[0], m[1]))
        for before, after in zip(given, given[1:]):
            if after[0] < before[1]:
                raise ValueError(f"RichDoc: the marks of {before[0]}-{before[1]} and {after[0]}-{after[1]} overlap")
        runs: list[Run] = []
        at = 0
        for start, end, mark in given:
            runs.append((start - at, _PLAIN))
            runs.append((end - start, mark))
            at = end
        runs.append((len(text) - at, _PLAIN))
        self._runs = _merged(runs)
        if _CODE in self._lists:
            self._runs = _merged(_bare_code(text, self._runs, self._lists, 0, 0, len(self._lists)))
        placed: dict[int, Image] = {}
        for spot in images:
            try:
                pos, image = spot
            except (TypeError, ValueError):
                raise ValueError(f"RichDoc: an image is (position, Image), got {spot!r}") from None
            if not isinstance(image, Image):
                raise ValueError(f"RichDoc: the image at {pos!r} is an Image, got {image!r}")
            if not _is_pos(pos) or not 0 <= pos < len(text) or text[pos] != OBJECT:
                raise ValueError(f"RichDoc: the image position {pos!r} is not a U+FFFC in the text")
            if pos in placed:
                raise ValueError(f"RichDoc: two images at position {pos}")
            if self._lists[text.count("\n", 0, pos)] == _CODE:
                raise ValueError(f"RichDoc: the image at {pos} is in a code paragraph")
            placed[pos] = image
        self._images: list[tuple[int, Image]] = sorted(placed.items(), key=lambda item: item[0])  # replaced whole, never changed in place

    # -- reading ------------------------------------------------------------------------------------------------------------

    @property
    def text(self) -> str:
        """The text."""
        return self._text

    def __len__(self) -> int:
        return len(self._text)

    @property
    def marks(self) -> tuple[tuple[int, int, Marks], ...]:
        """The marked ranges, `(start, end, Marks)`, in order, with equal neighbors joined; the plain text between them is left out."""
        return tuple((start, end, marks) for start, end, marks in self._ranges() if marks)

    def _ranges(self) -> Iterator[tuple[int, int, Marks]]:
        at = 0
        for length, marks in self._runs:
            yield at, at + length, marks
            at += length

    def __eq__(self, other: object) -> bool:
        return isinstance(other, RichDoc) and self._text == other._text and self._runs == other._runs and self._lists == other._lists and self._levels == other._levels and self._images == other._images and self._quotes == other._quotes

    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        found, heads = [(i, kind, *([self._levels[i]] if self._levels[i] else [])) for i, kind in self.list_items], self.heading_items
        return f"RichDoc({self._text!r}, {list(self.marks)!r}{', lists=' + repr(found) if found else ''}{', headings=' + repr(list(heads)) if heads else ''}{', images=' + repr(self._images) if self._images else ''}{', code=' + repr(self._code_items()) if _CODE in self._lists else ''}{', quotes=' + repr(self._quote_items()) if True in self._quotes else ''})"

    def copy(self) -> RichDoc:
        """A doc with the same text, marks and images (and a `version` of its own)."""
        other = RichDoc(self._text)
        other._runs = list(self._runs)
        other._lists = list(self._lists)
        other._levels = list(self._levels)
        other._images = list(self._images)
        other._quotes = list(self._quotes)
        return other

    def assign(self, other: RichDoc) -> bool:
        """Makes this doc the same as `other`: one step of `version`, none when it already is. Returns whether anything changed."""
        if not isinstance(other, RichDoc):
            raise ValueError(f"RichDoc.assign: a RichDoc, got {other!r}")
        return self._set(other._text, list(other._runs), list(other._lists), list(other._levels), list(other._images), list(other._quotes))

    def _range(self, call: str, start: Any, end: Any) -> None:
        if not (_is_pos(start) and _is_pos(end)) or not 0 <= start <= end <= len(self._text):
            raise ValueError(f"RichDoc.{call}: the range {start!r}-{end!r} is not inside the text (0 to {len(self._text)})")

    def _pos(self, call: str, pos: Any) -> None:
        if not _is_pos(pos) or not 0 <= pos <= len(self._text):
            raise ValueError(f"RichDoc.{call}: the position {pos!r} is not inside the text (0 to {len(self._text)})")

    def _set(self, text: str, runs: list[Run], lists: list[str | None] | None = None, levels: list[int] | None = None, images: list[tuple[int, Image]] | None = None,
             quotes: list[bool] | None = None) -> bool:
        runs = _merged(runs)
        lists = self._lists if lists is None else lists
        levels = self._levels if levels is None else levels
        images = self._images if images is None else images
        quotes = self._quotes if quotes is None else quotes
        if text == self._text and runs == self._runs and lists == self._lists and levels == self._levels and images == self._images and quotes == self._quotes:
            return False
        self._text, self._runs, self._lists, self._levels, self._images, self._quotes = text, runs, lists, levels, images, quotes
        self._count += 1
        self.version.set(self._count)
        return True

    def marks_at(self, pos: int) -> Marks:
        """The marks of the character before `pos` (of the first character at 0; plain in an empty doc): the format at a caret."""
        self._pos("marks_at", pos)
        want = max(pos - 1, 0)
        for start, end, marks in self._ranges():
            if start <= want < end:
                return marks
        return _PLAIN  # an empty doc

    def _marked(self, start: int, end: int) -> list[Run]:
        """The runs of the range that can have marks: code paragraphs are left out."""
        if _CODE not in self._lists:
            return _cut(self._runs, start, end)
        out: list[Run] = []
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        for index in range(first, last + 1):
            if self._lists[index] != _CODE:
                a, b = self.paragraph_range(index)
                out += _cut(self._runs, max(a, start), min(b + 1, end))
        return out

    def marks_in(self, start: int, end: int) -> Marks:
        """What every character of the range has in common: a flag is true when it is true everywhere, `color`, `link`, `size` and `family` are kept when they are the same everywhere (else `None`).
        Code paragraphs are not counted. An empty range is `marks_at(start)`."""
        self._range("marks_in", start, end)
        if start == end:
            return self.marks_at(start)
        pieces = [marks for _, marks in self._marked(start, end)]
        if not pieces:
            return _PLAIN
        first = pieces[0]
        shared: dict[str, Any] = {name: getattr(first, name) if all(getattr(m, name) == getattr(first, name) for m in pieces) else (False if name in _FLAGS else None)
                                  for name in MARK_NAMES}
        return Marks(**shared)

    def has(self, start: int, end: int, name: str) -> bool:
        """Whether every character of the (not empty) range has the mark `name`: a flag set, or a `color`, `link`, `size` or `family` set. Code paragraphs are not counted (a range of code only has none)."""
        self._range("has", start, end)
        if name not in MARK_NAMES:
            raise ValueError(f"RichDoc.has: unknown mark {name!r}, expected {', '.join(MARK_NAMES)}")
        pieces = self._marked(start, end) if start < end else []
        return bool(pieces) and all(getattr(m, name) for _, m in pieces)

    # -- images -------------------------------------------------------------------------------------------------------------

    @property
    def images(self) -> tuple[tuple[int, Image], ...]:
        """`(position, Image)` of each image, in order (the `images` argument of the constructor)."""
        return tuple(self._images)

    def image_at(self, pos: int) -> Image | None:
        """The image of the character at `pos`, or `None`."""
        self._pos("image_at", pos)
        at = bisect_left(self._images, pos, key=itemgetter(0))
        return self._images[at][1] if at < len(self._images) and self._images[at][0] == pos else None

    def plain_text(self) -> str:
        """The text with each image's character replaced by its `alt`."""
        return self._spoken(0, len(self._text))

    def _spoken(self, start: int, end: int) -> str:
        """The text from `start` to `end` with the `alt` of each image in it in place of its character."""
        first = bisect_left(self._images, start, key=itemgetter(0))
        parts, at = [], start
        for pos, image in self._images[first:]:
            if pos >= end:
                break
            parts += [self._text[at:pos], image.alt]
            at = pos + 1
        parts.append(self._text[at:end])
        return "".join(parts)

    def insert_image(self, pos: int, image: Image) -> bool:
        """Inserts U+FFFC with `image` at `pos`, as one step of `version`; it takes the marks typed text would (`replace`). Returns `True`."""
        self._pos("insert_image", pos)
        if not isinstance(image, Image):
            raise ValueError(f"RichDoc.insert_image: an Image, got {image!r}")
        return self._replace(pos, pos, OBJECT, [(1, self._inherited(pos, pos))], None, [(0, image)])

    def set_image(self, pos: int, image: Image) -> bool:
        """Replaces the image at `pos` (a new description or size). `ValueError` when there is no image there. Returns whether anything changed."""
        if not isinstance(image, Image):
            raise ValueError(f"RichDoc.set_image: an Image, got {image!r}")
        if self.image_at(pos) is None:
            raise ValueError(f"RichDoc.set_image: no image at position {pos}")
        return self._set(self._text, list(self._runs), images=[(at, image if at == pos else old) for at, old in self._images])

    # -- changing marks -----------------------------------------------------------------------------------------------------

    def _map(self, start: int, end: int, change: Callable[[Marks], Marks]) -> bool:
        if start == end:
            return False
        runs = _cut(self._runs, 0, start) + [(n, change(m)) for n, m in _cut(self._runs, start, end)] + _cut(self._runs, end, len(self._text))
        if _CODE in self._lists:
            first = self._text.count("\n", 0, start)
            runs = _bare_code(self._text, runs, self._lists, self._text.rfind("\n", 0, start) + 1, first, self._text.count("\n", 0, end) + 1)
        return self._set(self._text, runs)

    def toggle(self, start: int, end: int, name: str) -> bool:
        """Sets the flag `name` (`bold`, `italic`, `underline`, `strike`) on the range, or clears it when every character already has it. An empty range does nothing. Returns whether anything changed."""
        self._range("toggle", start, end)
        if name not in _FLAGS:
            raise ValueError(f"RichDoc.toggle: {name!r} is not a flag, expected {', '.join(_FLAGS)} (`set_marks` sets a color, a link, a size or a family)")
        value = not self.has(start, end, name)
        return self._map(start, end, lambda m: m.with_(**{name: value}))

    def set_marks(self, start: int, end: int, **changes: Any) -> bool:
        """Sets marks on the range: a flag takes `True` or `False`, `color` and `family` a text, `link` an http, https or mailto address or an `app:name` link (`ValueError` for any other), `size` a number of pixels, or `None` to take them off. Returns whether anything changed."""
        self._range("set_marks", start, end)
        unknown = set(changes) - set(MARK_NAMES)
        if unknown:
            raise ValueError(f"RichDoc.set_marks: unknown mark(s) {sorted(unknown)}, expected {', '.join(MARK_NAMES)}")
        _PLAIN.with_(**changes)  # the values are checked before anything changes
        return self._map(start, end, lambda m: m.with_(**changes))

    def clear_marks(self, start: int, end: int) -> bool:
        """Takes every mark off the range. Returns whether anything changed."""
        self._range("clear_marks", start, end)
        return self._map(start, end, lambda m: _PLAIN)

    # -- changing text ------------------------------------------------------------------------------------------------------

    def _inherited(self, start: int, end: int) -> Marks:
        base = self.marks_at(start)
        inside = start > 0 and end < len(self._text) and self.marks_at(start).link == self.marks_at(end + 1).link
        return base if inside or base.link is None else base.with_(link=None)  # typing at the edge of a link does not make the text a link

    def replace(self, start: int, end: int, text: str | RichDoc, marks: Marks | None = None) -> bool:
        """Replaces the range with `text`. A `str` takes `marks`, or the marks of the character before `start` (a link only when the character before and the character after the range are in the same link).
        A `RichDoc` brings its own marks and images; a `str` adds no image, whatever it holds, and the images inside the range are gone. The marks of the text that stays stay with it. Returns whether anything changed."""
        self._range("replace", start, end)
        extra: tuple[list[str | None], list[int], list[bool]] | None
        images: list[tuple[int, Image]] = []
        if isinstance(text, RichDoc):
            if marks is not None:
                raise ValueError("RichDoc.replace: a RichDoc has its own marks, `marks` must be None")
            inserted, runs, extra = text._text, list(text._runs), (text._lists, text._levels, text._quotes)
            images = text._images
        elif isinstance(text, str):
            if marks is not None and not isinstance(marks, Marks):
                raise ValueError(f"RichDoc.replace: marks is a Marks or None, got {marks!r}")
            inserted, extra = text, None
            runs = [(len(text), marks if marks is not None else self._inherited(start, end))]
        else:
            raise ValueError(f"RichDoc.replace: text is a str or a RichDoc, got {text!r}")
        return self._replace(start, end, inserted, runs, extra, images)

    def _replace(self, start: int, end: int, inserted: str, runs: list[Run], brought: tuple[list[str | None], list[int], list[bool]] | None, images: list[tuple[int, Image]]) -> bool:
        """`replace` once its arguments are read: `runs` and `images` (at positions in `inserted`) are those of the new text. A picture that comes into a code paragraph becomes its description; a picture that
        was already in the text and is joined to one makes that paragraph plain."""
        lists, levels, quotes = self._lists_after(start, end, inserted, brought)
        first = self._text.count("\n", 0, start)
        if images and _CODE in lists:
            inserted, runs, images = self._described(inserted, runs, images, lists, first)
        low = bisect_left(self._images, start, key=itemgetter(0))
        high = bisect_left(self._images, end, key=itemgetter(0))
        shift = len(inserted) - (end - start)
        placed = self._images[:low] + [(start + pos, image) for pos, image in images] + [(pos + shift, image) for pos, image in self._images[high:]]
        text = self._text[:start] + inserted + self._text[end:]
        merged = _cut(self._runs, 0, start) + runs + _cut(self._runs, end, len(self._text))
        if _CODE in lists:
            at = self._text.rfind("\n", 0, start) + 1
            stop = first + inserted.count("\n") + 1
            for pos, _ in placed:
                if pos >= at:
                    index = first + text.count("\n", at, pos)
                    if index >= stop:
                        break
                    if lists[index] == _CODE:
                        lists[index] = None
            merged = _bare_code(text, merged, lists, at, first, stop)
        return self._set(text, merged, lists, levels, placed, quotes)

    @staticmethod
    def _described(inserted: str, runs: list[Run], images: list[tuple[int, Image]], lists: list[str | None], first: int) -> tuple[str, list[Run], list[tuple[int, Image]]]:
        """`inserted` with each picture that lands in a code paragraph replaced by its description, and the runs and the other pictures at their places in the new text."""
        parts: list[str] = []
        out: list[Run] = []
        kept: list[tuple[int, Image]] = []
        at = grown = 0
        for pos, image in images:
            if lists[first + inserted.count("\n", 0, pos)] != _CODE:
                kept.append((pos + grown, image))
                continue
            parts += [inserted[at:pos], image.alt]
            out += _cut(runs, at, pos) + [(len(image.alt), _PLAIN)]
            grown += len(image.alt) - 1
            at = pos + 1
        parts.append(inserted[at:])
        out += _cut(runs, at, len(inserted))
        return "".join(parts), out, kept

    def _lists_after(self, start: int, end: int, inserted: str, brought: tuple[list[str | None], list[int], list[bool]] | None) -> tuple[list[str | None], list[int], list[bool]]:
        """The paragraph formats once `start` to `end` is replaced by `inserted`. The paragraph the range starts in keeps its format and every paragraph the new text starts is the same (Enter in an item
        goes on in the list; Enter at the end of a heading starts a plain paragraph); a paragraph merged into it by a removed line feed is gone with it. `brought` (the formats of a pasted doc's paragraphs) gives the paragraphs after the first, and the first
        too when it lands at the start of a paragraph. The levels and the quotes go the same way (Enter in a nested item starts an item of the same level, in a quote a quoted paragraph), the levels made right again where the edit touched them (`_clamped`)."""
        first = self._text.count("\n", 0, start)
        gone = self._text.count("\n", start, end)
        count = inserted.count("\n") + 1
        kinds: list[str | None] = [self._lists[first]] * count
        levels = [self._levels[first]] * count
        quotes = [self._quotes[first]] * count
        before = self._text.rfind("\n", 0, start) + 1
        if self._lists[first] in _HEADS and count > 1 and start > before and (end == len(self._text) or self._text[end] == "\n"):
            kinds = [self._lists[first]] + [None] * (count - 1)  # Enter at the end of a heading starts a plain paragraph
            levels = [0] * count
        if brought is not None:
            kinds, levels, quotes = list(brought[0]), list(brought[1]), list(brought[2])
            whole = start == 0 or self._text[start - 1] == "\n"
            if not whole or kinds[0] is None:
                kinds[0], levels[0] = self._lists[first], self._levels[first]
            if not whole or not quotes[0]:
                quotes[0] = self._quotes[first]
        lists = self._lists[:first] + kinds + self._lists[first + gone + 1:]
        quotes = self._quotes[:first] + quotes + self._quotes[first + gone + 1:]
        return lists, _clamped(lists, self._levels[:first] + levels + self._levels[first + gone + 1:], quotes, first, first + count), quotes

    def edit_from(self, new_text: str, *, caret: int | None = None, marks: Marks | None = None) -> tuple[int, int, int]:
        """Makes the doc's text `new_text`, for a field that reports only its new text: the edit is what lies between the common start and the common end of the two texts.
        `caret` (the position after the edit, in `new_text`) settles an edit that could be two ("aaa" to "aa"). Returns `(start, removed, inserted)`; `(0, 0, 0)` when the text is the same."""
        if not isinstance(new_text, str):
            raise ValueError(f"RichDoc.edit_from: new_text is a str, got {new_text!r}")
        old = self._text
        if new_text == old:
            return 0, 0, 0
        if caret is not None and (not _is_pos(caret) or not 0 <= caret <= len(new_text)):
            raise ValueError(f"RichDoc.edit_from: the caret {caret!r} is not inside the new text (0 to {len(new_text)})")
        low = min(len(old), len(new_text))
        prefix = _common_prefix(old, new_text, low if caret is None else max(caret - 1, 0))
        tail = None if caret is None else len(new_text) - caret
        if tail is not None and tail <= len(old) and new_text[len(new_text) - tail:] == old[len(old) - tail:]:
            suffix = tail
        else:
            suffix = 0
            while suffix < low - prefix and old[len(old) - 1 - suffix] == new_text[len(new_text) - 1 - suffix]:
                suffix += 1
        start = min(prefix, len(old) - suffix, len(new_text) - suffix)
        removed = len(old) - suffix - start
        inserted = len(new_text) - suffix - start
        self.replace(start, start + removed, new_text[start:start + inserted], marks)
        return start, removed, inserted

    def slice(self, start: int, end: int) -> RichDoc:
        """A doc of the range, with its marks and images (to copy inside the app; the OS clipboard gets `.text`)."""
        self._range("slice", start, end)
        other = RichDoc(self._text[start:end])
        other._runs = _cut(self._runs, start, end)
        other._images = [(pos - start, image) for pos, image in self._images if start <= pos < end]
        a, b = self._text.count("\n", 0, start), self._text.count("\n", 0, end) + 1
        other._lists = self._lists[a:b]
        other._quotes = self._quotes[a:b]
        other._levels = _clamped(other._lists, self._levels[a:b], other._quotes, 0, len(other._lists))  # the first item has no item before it: it is level 0, and what is under it is still at most one deeper than the item before it
        return other

    # -- paragraphs and lists -----------------------------------------------------------------------------------------------

    @property
    def lists(self) -> tuple[str | None, ...]:
        """The list format of each paragraph, in order: `None`, `"bullet"` or `"number"` (`None` for a heading too). There is one more paragraph than there are line feeds."""
        return tuple(kind if kind in LIST_KINDS else None for kind in self._lists)

    @property
    def formats(self) -> tuple[str | None, ...]:
        """The whole format of each paragraph: `lists` and the headings as `"h1"`, `"h2"` and `"h3"` (what `set_format` takes back)."""
        return tuple(self._lists)

    @property
    def levels(self) -> tuple[int, ...]:
        """The level of each paragraph, in order: 0 to `LIST_LEVEL_MAX` for a list item (0 is the outermost), 0 for any other paragraph. There is one more paragraph than there are line feeds."""
        return tuple(self._levels)

    @property
    def headings(self) -> tuple[int, ...]:
        """The heading level of each paragraph, in order: 0 for a paragraph that is no heading, else 1 to 3."""
        return tuple(_HEADS.get(kind, 0) if kind else 0 for kind in self._lists)

    @property
    def heading_items(self) -> tuple[tuple[int, int], ...]:
        """`(paragraph, level)` of each heading (the `headings` argument of the constructor)."""
        return tuple((index, _HEADS[kind]) for index, kind in enumerate(self._lists) if kind in _HEADS)

    @property
    def list_items(self) -> tuple[tuple[int, str], ...]:
        """`(paragraph, kind)` of each paragraph that is a list item (the `lists` argument of the constructor)."""
        return tuple((index, kind) for index, kind in enumerate(self._lists) if kind in LIST_KINDS)

    @property
    def quotes(self) -> tuple[bool, ...]:
        """Whether each paragraph is in a quote, in order."""
        return tuple(self._quotes)

    def quote_at(self, pos: int) -> bool:
        """Whether the paragraph a caret at `pos` is in is in a quote."""
        return self._quotes[self.paragraph_at(pos)]

    def _code_items(self) -> list[int]:
        return [index for index, kind in enumerate(self._lists) if kind == _CODE]

    def _quote_items(self) -> list[int]:
        return [index for index, quoted in enumerate(self._quotes) if quoted]

    @property
    def has_list_items(self) -> bool:
        """Whether any paragraph is a list item (what `list_items` says, without building the tuple)."""
        return any(kind in LIST_KINDS for kind in self._lists)

    def paragraph_at(self, pos: int) -> int:
        """The paragraph (from 0) a caret at `pos` is in: a position right after a line feed is in the paragraph that line feed starts."""
        self._pos("paragraph_at", pos)
        return self._text.count("\n", 0, pos)

    def paragraph_range(self, index: int) -> tuple[int, int]:
        """`(start, end)` of paragraph `index` in characters, its line feed left out."""
        if not _is_pos(index) or not 0 <= index < len(self._lists):
            raise ValueError(f"RichDoc.paragraph_range: the paragraph {index!r} is not in the text (0 to {len(self._lists) - 1})")
        starts = self._paragraph_starts()
        start = starts[index]
        return start, starts[index + 1] - 1 if index + 1 < len(starts) else len(self._text)

    def _paragraph_starts(self) -> list[int]:
        """Where each paragraph starts, found once for a text (one pass of `find`) and kept until the text is replaced: `_set` is the only place that gives the doc another text object."""
        held = self._starts_of
        if held is not None and held[0] is self._text:
            return held[1]
        text, starts, at = self._text, [0], 0
        while True:
            at = text.find("\n", at)
            if at < 0:
                break
            at += 1
            starts.append(at)
        self._starts_of = (text, starts)
        return starts

    def list_at(self, pos: int) -> str | None:
        """The list format of the paragraph a caret at `pos` is in."""
        kind = self._lists[self.paragraph_at(pos)]
        return kind if kind in LIST_KINDS else None

    def level_at(self, pos: int) -> int:
        """The level of the list item a caret at `pos` is in (0 for a paragraph that is no list item)."""
        return self._levels[self.paragraph_at(pos)]

    def heading_at(self, pos: int) -> int:
        """The heading level (1 to 3) of the paragraph a caret at `pos` is in, 0 when it is no heading."""
        return _HEADS.get(self._lists[self.paragraph_at(pos)] or "", 0)

    def list_numbers(self) -> list[int]:
        """The number each paragraph shows: its place in a run of numbered items of its own level that follow each other (1 for the first), 0 for a paragraph that is not numbered. Numbers start again
        under an item of a shallower level, after a bulleted item of the same level, after any paragraph that is no item and at a quote's edge; items of a deeper level between two numbered ones do not break the run."""
        out, runs = [], [0] * (LIST_LEVEL_MAX + 1)
        inside = False
        for kind, level, quoted in zip(self._lists, self._levels, self._quotes):
            if quoted != inside:
                inside, runs = quoted, [0] * (LIST_LEVEL_MAX + 1)
            if kind in LIST_KINDS:
                runs[level + 1:] = [0] * (LIST_LEVEL_MAX - level)
                runs[level] = runs[level] + 1 if kind == "number" else 0
                out.append(runs[level])
            else:
                runs = [0] * (LIST_LEVEL_MAX + 1)
                out.append(0)
        return out

    def _format_range(self, start: int, end: int, kind: str | None, clears: Iterable[str]) -> bool:
        """Makes every paragraph the range touches `kind`; `None` clears only the formats in `clears` (a heading is no list item to take off)."""
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        gone = tuple(clears)
        lists = self._lists[:first] + [kind if kind is not None else (None if old in gone else old) for old in self._lists[first:last + 1]] + self._lists[last + 1:]
        levels = self._levels[:first] + [self._levels[i] if lists[i] in LIST_KINDS else 0 for i in range(first, last + 1)] + self._levels[last + 1:]  # an item that stays an item keeps its level
        return self._set(self._text, list(self._runs), lists, _clamped(lists, levels, self._quotes, first, last + 1))

    def set_list(self, start: int, end: int, kind: str | None) -> bool:
        """Makes every paragraph the range touches (a caret touches one) a `kind` item (a heading becomes an item), or, for `None`, a plain paragraph when it is a list item (a heading is left as it is).
        Returns whether anything changed."""
        self._range("set_list", start, end)
        if kind is not None and kind not in LIST_KINDS:
            raise ValueError(f"RichDoc.set_list: the kind is {' or '.join(LIST_KINDS)} or None, got {kind!r}")
        return self._format_range(start, end, kind, LIST_KINDS)

    def set_heading(self, start: int, end: int, level: int | None) -> bool:
        """Makes every paragraph the range touches (a caret touches one) a heading of `level` (1 to 3; a list item becomes a heading), or, for 0 or `None`, a plain paragraph when it is a heading (a list
        item is left as it is). Returns whether anything changed."""
        self._range("set_heading", start, end)
        if level is not None and level != 0 and (not _is_pos(level) or level not in HEADING_LEVELS):
            raise ValueError(f"RichDoc.set_heading: the level is {', '.join(map(str, HEADING_LEVELS))}, 0 or None, got {level!r}")
        return self._format_range(start, end, f"h{level}" if level else None, tuple(_HEADS))

    def set_format(self, start: int, end: int, kind: str | None, level: int | None = None) -> bool:
        """Makes every paragraph the range touches a `kind` of `formats` (`None`, `"bullet"`, `"number"`, `"h1"`, `"h2"`, `"h3"` or `"code"`), whatever it was. Code takes the marks off; over a paragraph with an image
        nothing changes and the result is `False`. A list item takes `level` (0 to `LIST_LEVEL_MAX`, lowered to
        what the item before it allows); left out, an item that was an item keeps its level and any other starts at 0. Returns whether anything changed."""
        self._range("set_format", start, end)
        if kind is not None and kind not in LIST_KINDS and kind not in _HEADS and kind != _CODE:
            raise ValueError(f"RichDoc.set_format: the format is None, {', '.join(LIST_KINDS)}, {', '.join(_HEADS)} or {_CODE}, got {kind!r}")
        if level is not None and (not _is_pos(level) or not 0 <= level <= LIST_LEVEL_MAX):
            raise ValueError(f"RichDoc.set_format: the level is 0 to {LIST_LEVEL_MAX} or None, got {level!r}")
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        lists = self._lists[:first] + [kind] * (last - first + 1) + self._lists[last + 1:]
        made = [(level if level is not None else self._levels[i] if self._lists[i] in LIST_KINDS else 0) if kind in LIST_KINDS else 0 for i in range(first, last + 1)]
        levels = self._levels[:first] + made + self._levels[last + 1:]
        runs = list(self._runs)
        if kind == _CODE:
            a, b = self.paragraph_range(first)[0], self.paragraph_range(last)[1]
            if any(a <= pos < b for pos, _ in self._images):
                return False
            runs = _bare_code(self._text, runs, lists, a, first, last + 1)
        return self._set(self._text, runs, lists, _clamped(lists, levels, self._quotes, first, last + 1))

    def set_quote(self, start: int, end: int, on: bool) -> bool:
        """Puts every paragraph the range touches (a caret touches one) in a quote, or takes it out. A list starts again at the quote's edge. Returns whether anything changed."""
        self._range("set_quote", start, end)
        if not isinstance(on, bool):
            raise ValueError(f"RichDoc.set_quote: on is true or false, got {on!r}")
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        quotes = self._quotes[:first] + [on] * (last - first + 1) + self._quotes[last + 1:]
        return self._set(self._text, list(self._runs), list(self._lists), _clamped(self._lists, list(self._levels), quotes, first, last + 1), quotes=quotes)

    def indent(self, start: int, end: int, delta: int) -> bool:
        """Moves every list item the range touches `delta` levels (1 deeper, -1 shallower; a paragraph that is no item is left alone). A level stays 0 to `LIST_LEVEL_MAX` and an item is at most one
        deeper than the item before it, so the first item of a list cannot go deeper and an item cannot go deeper than its neighbor above; a shallower item pulls the items under it up with it where they
        would be too deep. Returns whether anything changed."""
        self._range("indent", start, end)
        if not _is_pos(delta):
            raise ValueError(f"RichDoc.indent: delta is a whole number, got {delta!r}")
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        levels = list(self._levels)
        for i in range(first, last + 1):
            if self._lists[i] in LIST_KINDS:
                levels[i] = max(0, min(levels[i] + delta, LIST_LEVEL_MAX))
                levels[i] = min(levels[i], _cap(self._lists, levels, self._quotes, i))
        return self._set(self._text, list(self._runs), list(self._lists), _clamped(self._lists, levels, self._quotes, first, last + 1))

    def set_level(self, start: int, end: int, level: int) -> bool:
        """Makes every list item the range touches level `level` (0 to `LIST_LEVEL_MAX`), lowered to what the item before it allows. A paragraph that is no item is left alone. Returns whether anything changed."""
        self._range("set_level", start, end)
        if not _is_pos(level) or not 0 <= level <= LIST_LEVEL_MAX:
            raise ValueError(f"RichDoc.set_level: the level is 0 to {LIST_LEVEL_MAX}, got {level!r}")
        first, last = self._text.count("\n", 0, start), self._text.count("\n", 0, end)
        levels = list(self._levels)
        for i in range(first, last + 1):
            if self._lists[i] in LIST_KINDS:
                levels[i] = min(level, _cap(self._lists, levels, self._quotes, i))
        return self._set(self._text, list(self._runs), list(self._lists), _clamped(self._lists, levels, self._quotes, first, last + 1))

    # -- output -------------------------------------------------------------------------------------------------------------

    @staticmethod
    def _style(marks: Marks, weight: float = 700, level: int = 0) -> dict[str, Any]:
        style: dict[str, Any] = {}
        if level == _CODE_LAYER:
            return {"font_family": CODE_FAMILY}  # code has no marks
        if marks.bold or level:
            style["weight"] = weight
        for name, key in (("italic", "italic"), ("underline", "underline"), ("strike", "strikethrough")):
            if getattr(marks, name):
                style[key] = True
        if marks.color is not None:
            style["color"] = marks.color
        if marks.link is not None:
            style["link"] = marks.link
        if marks.size is not None:
            style["font_size"] = marks.size
        elif level:
            style["font_size"] = HEADING_SIZES[level]
        if marks.family is not None:
            style["font_family"] = marks.family
        return style

    def _layers(self) -> list[tuple[int, int, Marks, int]]:
        """`(start, end, marks, level)` over the whole text: the ranges of `marks` cut at the edges of the heading and code paragraphs (their line feeds are outside them), `level` the heading's, `_CODE_LAYER` for code, else 0."""
        if not any(kind in _HEADS or kind == _CODE for kind in self._lists):
            return [(start, end, marks, 0) for start, end, marks in self._ranges()]
        heads: list[tuple[int, int, int]] = []
        at = 0
        for kind, line in zip(self._lists, self._text.split("\n")):
            if line and (kind in _HEADS or kind == _CODE):
                heads.append((at, at + len(line), _HEADS.get(kind or "", _CODE_LAYER)))
            at += len(line) + 1
        cuts = sorted({0, len(self._text), *(x for a, b, _ in heads for x in (a, b)), *(x for a, b, _ in self._ranges() for x in (a, b))})
        out: list[tuple[int, int, Marks, int]] = []
        ranges, h = list(self._ranges()), 0
        r = 0
        for a, b in zip(cuts, cuts[1:]):
            while ranges[r][1] <= a:
                r += 1
            while h < len(heads) and heads[h][1] <= a:
                h += 1
            level = heads[h][2] if h < len(heads) and heads[h][0] <= a else 0
            out.append((a, b, ranges[r][2], level))
        return out

    def runs(self) -> list[str | dict[str, Any]]:
        """The pieces of the text as the `Runs` of a `Text` take them: a plain piece is a `str`, a marked one a mapping with `text` and its `weight` (700), `italic`, `underline`,
        `strikethrough`, `color`, `link`, `font_size` and `font_family`; the text of a heading is bold and has the size of its level (`HEADING_SIZES`) unless a range has a size of its own, and code has `CODE_FAMILY`. A quote has no run form. An empty doc gives `[]`
        (`Runs` refuses an empty list: show `Text: ""`). A `Text` has no room for a picture: an image shows its `alt`."""
        return [{"text": self._spoken(start, end), **self._style(marks, level=level)} if marks or level else self._spoken(start, end) for start, end, marks, level in self._layers()]

    def spans(self) -> list[list[Any]]:
        """`[start, end, style]` of each marked range, in characters, the style with the keys of a run (the shape of `Style_Spans`)."""
        return [[start, end, self._style(marks, level=level)] for start, end, marks, level in self._layers() if marks or level]

    def style_spans(self, color: Callable[[str], RGBA | None] | None = None, link_color: RGBA | None = None) -> list[tuple[int, int, dict[str, Any]]]:
        """The engine's `style_spans`: `(start, end, style)` in UTF-8 bytes, marked ranges only, in order, none empty, none overlapping. `color` turns a mark's color (a role or a CSS color)
        into an `(r, g, b, a)` tuple and is needed when a mark has a color; a color it answers `None` for is left out. A link takes `link_color` and an underline when `link_color` is given (the engine styles no link), as `Runs` does."""
        out: list[tuple[int, int, dict[str, Any]]] = []
        byte = 0
        for start, end, marks, level in self._layers():
            size = len(self._text[start:end].encode("utf-8"))
            if (marks or level) and size:
                style = self._style(marks, 700.0, level)
                if marks.link is not None and link_color is not None:
                    style.update(color=link_color, underline=True)
                if marks.color is not None:
                    if color is None:
                        raise ValueError(f"RichDoc.style_spans: the range {start}-{end} has the color {marks.color!r}: pass `color`, a function from a color to an (r, g, b, a) tuple")
                    resolved = color(marks.color)
                    if resolved is not None:
                        style["color"] = resolved
                    elif marks.link is not None and link_color is not None:
                        style["color"] = link_color
                    else:
                        del style["color"]  # the run form's text of it
                out.append((byte, byte + size, style))
            byte += size
        return out

    # -- JSON ---------------------------------------------------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """`{"version": 1, "text": ..., "marks": [[start, end, {"bold": true}], ...]}`: everything the doc holds. A doc with list items also has `"lists": [[paragraph, "bullet"], ...]` (`[paragraph, "bullet", level]` for an item of level 1 or more) one with headings `"headings": [[paragraph, 1], ...]` one with images `"images": [[position, {"source": ..., "alt": ...}], ...]`, one with code `"code": [paragraph, ...]` and one with quotes `"quotes": [paragraph, ...]`; one without has no such key."""
        out: dict[str, Any] = {"version": 1, "text": self._text, "marks": [[start, end, marks.to_dict()] for start, end, marks in self.marks]}
        if self.list_items:
            out["lists"] = [[index, kind, *([self._levels[index]] if self._levels[index] else [])] for index, kind in self.list_items]
        if self.heading_items:
            out["headings"] = [[index, level] for index, level in self.heading_items]
        if self._images:
            out["images"] = [[pos, image.to_dict()] for pos, image in self._images]
        if _CODE in self._lists:
            out["code"] = self._code_items()
        if True in self._quotes:
            out["quotes"] = self._quote_items()
        return out

    @classmethod
    def from_dict(cls, data: Any) -> RichDoc:
        """The doc of `to_dict`. Anything else (an unknown key, another version, a wrong type, a range outside the text) is a `ValueError` that names where. A link that is not an http, https, mailto or app: link
        address is not an error: the text keeps its other marks and loses the link (`Marks.from_dict`)."""
        if not isinstance(data, dict):
            raise ValueError(f"RichDoc.from_dict: a mapping, got {data!r}")
        unknown = set(data) - {"version", "text", "marks", "lists", "headings", "images", "code", "quotes"}
        if unknown:
            raise ValueError(f"RichDoc.from_dict: unknown key(s) {sorted(unknown)}, expected version, text, marks, lists, headings, images, code, quotes")
        if data.get("version") != 1 or isinstance(data.get("version"), bool):
            raise ValueError(f"RichDoc.from_dict: version is 1, got {data.get('version')!r}")
        text = data.get("text")
        if not isinstance(text, str):
            raise ValueError(f"RichDoc.from_dict: text is a str, got {text!r}")
        listed = data.get("marks", [])
        if not isinstance(listed, list):
            raise ValueError(f"RichDoc.from_dict: marks is a list, got {listed!r}")
        found = []
        for index, item in enumerate(listed):
            where = f"marks[{index}]"
            if not isinstance(item, (list, tuple)) or len(item) != 3:
                raise ValueError(f"RichDoc.from_dict: {where} is [start, end, marks], got {item!r}")
            for place in (0, 1):
                if not _is_pos(item[place]):
                    raise ValueError(f"RichDoc.from_dict: {where}[{place}] is a whole number, got {item[place]!r}")
            try:
                found.append((item[0], item[1], Marks.from_dict(item[2])))
            except ValueError as error:
                raise ValueError(f"RichDoc.from_dict: {where}[2]: {error}") from None
        items = data.get("lists", [])
        if not isinstance(items, list):
            raise ValueError(f"RichDoc.from_dict: lists is a list, got {items!r}")
        for index, item in enumerate(items):
            if not isinstance(item, (list, tuple)) or len(item) not in (2, 3) or not _is_pos(item[0]) or item[1] not in LIST_KINDS or (len(item) == 3 and (not _is_pos(item[2]) or not 0 <= item[2] <= LIST_LEVEL_MAX)):
                raise ValueError(f"RichDoc.from_dict: lists[{index}] is [paragraph, {' or '.join(LIST_KINDS)}] or [paragraph, {' or '.join(LIST_KINDS)}, level 0 to {LIST_LEVEL_MAX}], got {item!r}")
        heads = data.get("headings", [])
        if not isinstance(heads, list):
            raise ValueError(f"RichDoc.from_dict: headings is a list, got {heads!r}")
        for index, item in enumerate(heads):
            if not isinstance(item, (list, tuple)) or len(item) != 2 or not _is_pos(item[0]) or not _is_pos(item[1]) or item[1] not in HEADING_LEVELS:
                raise ValueError(f"RichDoc.from_dict: headings[{index}] is [paragraph, {' or '.join(map(str, HEADING_LEVELS))}], got {item!r}")
        flagged: dict[str, list[int]] = {}
        for key in ("code", "quotes"):
            entries = data.get(key, [])
            if not isinstance(entries, list):
                raise ValueError(f"RichDoc.from_dict: {key} is a list, got {entries!r}")
            for index, item in enumerate(entries):
                if not _is_pos(item):
                    raise ValueError(f"RichDoc.from_dict: {key}[{index}] is a paragraph number, got {item!r}")
            flagged[key] = entries
        pictures = data.get("images", [])
        if not isinstance(pictures, list):
            raise ValueError(f"RichDoc.from_dict: images is a list, got {pictures!r}")
        placed: dict[int, Image] = {}
        for index, item in enumerate(pictures):
            where = f"images[{index}]"
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError(f"RichDoc.from_dict: {where} is [position, image], got {item!r}")
            pos = item[0]
            if not _is_pos(pos) or not 0 <= pos < len(text) or text[pos] != OBJECT or pos in placed:
                raise ValueError(f"RichDoc.from_dict: {where}[0] is the position of a U+FFFC in the text, given once, got {pos!r}")
            try:
                placed[pos] = Image.from_dict(item[1])
            except ValueError as error:
                raise ValueError(f"RichDoc.from_dict: {where}[1]: {error}") from None
        try:
            return cls(text, found, [tuple(item) for item in items], [(item[0], item[1]) for item in heads], placed.items(), flagged["code"], flagged["quotes"])
        except ValueError as error:
            raise ValueError(f"RichDoc.from_dict: {error}") from None

    def to_json(self, indent: int | None = None) -> str:
        """`to_dict` as JSON text (non-ASCII kept as it is)."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    @classmethod
    def from_json(cls, text: str) -> RichDoc:
        """The doc of `to_json`; bad JSON is a `ValueError` too."""
        try:
            data = json.loads(text)
        except (TypeError, ValueError) as error:
            raise ValueError(f"RichDoc.from_json: not JSON: {error}") from None
        return cls.from_dict(data)

    # -- Markdown -----------------------------------------------------------------------------------------------------------

    def to_markdown(self) -> str:
        """The doc as Markdown: `**bold**`, `*italic*`, `~~strike~~`, `[text](href)`, an image as `![alt](source)` (its size has no Markdown), a list item as a line that starts `- ` or `1. `, a heading as a line that starts `# `, `## ` or `### `, a code block between fences of backticks, its lines as they are, and a quoted paragraph after `> ` (`>` when empty). Underline, color, size and family have no Markdown and are left out.
        A nested item is written four spaces in for each level. Markers sit against words (a space at the edge of a marked piece goes outside them) and none spans a line feed. Characters that mean something in Markdown are escaped with a backslash (so is a
        `-`, `+`, `1.` or `#` that starts a plain paragraph, which would read as a list item or a heading); a space in an href is written `%20`. The numbers are the ones `list_numbers` gives."""
        if len(self._lists) == 1 and self._lists[0] is None and not self._quotes[0] and "\n" not in self._text:
            return _md_unlist(_markdown_line(self._text, list(self._ranges()), dict(self._images)))
        numbers = self.list_numbers()
        lines: list[str] = []
        starts = self._paragraph_starts()
        block: list[str] = []  # the lines of the code block being gathered
        count = len(self._lists)
        for index, (kind, (text, ranges)) in enumerate(zip(self._lists, self._paragraph_runs())):
            quoted = self._quotes[index]
            if kind == _CODE:
                block.append(text)
                if index + 1 == count or self._lists[index + 1] != _CODE or self._quotes[index + 1] != quoted:
                    fence = "`" * max(3, 1 + max((len(found.group(1)) for found in map(_TICKS_RE.match, block) if found), default=0))
                    lines.extend(_md_quoted(line, quoted) for line in (fence, *block, fence))
                    block = []
                continue
            low = bisect_left(self._images, starts[index], key=itemgetter(0))
            high = bisect_left(self._images, starts[index] + len(text), key=itemgetter(0))
            line = _markdown_line(text, ranges, {pos - starts[index]: image for pos, image in self._images[low:high]})
            if kind == "bullet":
                line = "    " * self._levels[index] + "- " + line
            elif kind == "number":
                line = "    " * self._levels[index] + f"{numbers[index]}. " + line
            elif kind in _HEADS:
                line = "#" * _HEADS[kind] + " " + line
            else:
                line = _md_unlist(line)
            lines.append(_md_quoted(line, quoted))
        return "\n".join(lines)

    def _paragraph_runs(self) -> Iterator[tuple[str, list[tuple[int, int, Marks]]]]:
        """Each paragraph's text with its runs as `(start, end, Marks)` inside that text, in one pass over the doc (a `slice` for each paragraph would cut the runs from the start every time)."""
        runs, at, used = self._runs, 0, 0  # `at`: the run being read, `used`: how much of it is read

        def take(count: int) -> list[tuple[int, int, Marks]]:
            nonlocal at, used
            out: list[tuple[int, int, Marks]] = []
            here = 0
            while count > 0 and at < len(runs):
                length, marks = runs[at]
                size = min(length - used, count)
                out.append((here, here + size, marks))
                here, count, used = here + size, count - size, used + size
                if used >= length:
                    at, used = at + 1, 0
            return out

        paragraphs = self._text.split("\n")
        for index, text in enumerate(paragraphs):
            found = take(len(text))
            if index + 1 < len(paragraphs):
                take(1)  # the line feed
            yield text, found

    @classmethod
    def from_markdown(cls, text: str) -> RichDoc:
        """The doc of Markdown with `**bold**`, `*italic*` or `_italic_`, `~~strike~~`, `[text](href)`, `![alt](source)` (an image, when the alt is not blank and `image_source_check` takes the source; `%20` and `%25` in it are read as a space and `%`), backslash escapes, list items (a line that starts `- `, `+ `, `* ` or `1. `, up to three spaces in; the
        numbers are counted again from the level's run, not read) and headings (a line that starts `# `, `## ` or `### `, up to three spaces in). A list item may be indented: an item indented more than the item
        before it (by any number of spaces, or tabs that count to the next multiple of four) is one level deeper, an item indented like an earlier item is at that item's level, and a line that is not an item ends the list, so
        two-space, four-space and tab nesting all read the same (at most 5 levels deep; a deeper one stays at level 5). A marker that has no partner is text; `_` inside a word is text;
        A line that starts `>` (up to three spaces in) is in a quote; a second `>` is text, and a line without one ends the quote. A fence of three or more backticks or tildes opens a code block, any word after it
        ignored; it ends at a fence of the same character at least as long, and its lines are taken as they are. A fence that is never closed is text.
        Everything else (a heading of level 4 or more, `#` with no space after it, inline code, any other image) stays as it is, as text. A link to anything but an http, https, mailto or app: link
        (`javascript:`, `data:`, a relative address) keeps its text and has no link."""
        if not isinstance(text, str):
            raise ValueError(f"RichDoc.from_markdown: text is a str, got {text!r}")
        kinds: list[str | None] = []
        levels: list[int] = []
        quotes: list[bool] = []
        blocks: list[tuple[bool, list[str]]] = []  # (whether code, its lines): inline Markdown is read within a block that is not code
        stack: list[int] = []  # the indents of the open levels, shallowest first
        source = text.split("\n")
        failed: dict[tuple[bool, str], tuple[int, int]] = {}
        index = 0
        while index < len(source):
            quote = _QUOTE_RE.match(source[index])
            quoted = quote is not None
            line = source[index][quote.end():] if quote else source[index]
            if quotes and quotes[-1] != quoted:
                stack.clear()
            fenced = _md_fenced(source, index, line, quoted, failed)
            if fenced is not None:
                body, index = fenced
                stack.clear()
                kinds += [_CODE] * len(body)
                levels += [0] * len(body)
                quotes += [quoted] * len(body)
                blocks.append((True, body))
                continue
            item = _LIST_RE.match(line)
            found = item or _HEAD_RE.match(line)
            level = 0
            if item is not None:
                width = _indent_width(item.group(1))
                while stack and stack[-1] > width:
                    stack.pop()
                if not stack or stack[-1] < width:
                    stack.append(width)
                level = min(len(stack) - 1, LIST_LEVEL_MAX)
            else:
                stack.clear()
            kinds.append(None if found is None else f"h{len(found.group(1))}" if found.re is _HEAD_RE else "bullet" if found.group(2) else "number")
            levels.append(level)
            quotes.append(quoted)
            if not blocks or blocks[-1][0]:
                blocks.append((False, []))
            blocks[-1][1].append(line if found is None else line[found.end():])
            index += 1
        doc = _joined(blocks)
        doc._lists = kinds
        doc._quotes = quotes
        doc._levels = _clamped(kinds, levels, quotes, 0, len(kinds))
        return doc


# -- Markdown writing ---------------------------------------------------------------------------------------------------------

_Kind = tuple[str, "str | None"]  # ("bold", None), ("link", href)
_MD_MARKERS = {"bold": "**", "italic": "*", "strike": "~~"}
_MD_ORDER = ("link", "bold", "italic", "strike")
_MD_ESCAPED = frozenset("\\*_~[]()`<>")
_LIST_RE = re.compile(r"^([ \t]*)(?:([-+*])|(\d{1,9})\.) ")  # the start of a list item line: its indent, then the marker
_HEAD_RE = re.compile(r"^ {0,3}(#{1,3}) ")  # the start of a heading line
_QUOTE_RE = re.compile(r"^ {0,3}> ?")  # the start of a quoted line
_FENCE_RE = re.compile(r"^ {0,3}(?:(`{3,})[^`]*|(~{3,}).*)$", re.DOTALL)  # an opening fence, with any word after it
_CLOSE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t\r]*$")
_TICKS_RE = re.compile(r"^ {0,3}(`{3,})")  # what a code line may start with that a fence of backticks must be longer than


def _md_quoted(line: str, quoted: bool) -> str:
    return line if not quoted else "> " + line if line else ">"


def _md_fenced(source: list[str], index: int, line: str, quoted: bool, failed: dict[tuple[bool, str], tuple[int, int]]) -> tuple[list[str], int] | None:
    """The lines of the code block that `line` (line `index` of `source`, its quote marker taken off) opens, and the number of the line after its closing fence; `None` when it opens none or is never closed
    (in a quote the block cannot go past the quote). `failed` remembers a search that found no end, so that many open fences do not each read the rest of the text."""
    opening = _FENCE_RE.match(line)
    if opening is None:
        return None
    fence = opening.group(1) or opening.group(2)
    key = (quoted, fence[0])
    shortest, until = failed.get(key, (0, 0))
    if index < until and len(fence) >= shortest:
        return None
    body: list[str] = []
    end = index + 1
    while end < len(source):
        inner = source[end]
        if quoted:
            quote = _QUOTE_RE.match(inner)
            if quote is None:
                break
            inner = inner[quote.end():]
        closing = _CLOSE_RE.match(inner)
        if closing is not None and closing.group(1)[0] == fence[0] and len(closing.group(1)) >= len(fence):
            return body or [""], end + 1
        body.append(inner)
        end += 1
    failed[key] = (len(fence), end)
    return None


def _joined(blocks: list[tuple[bool, list[str]]]) -> RichDoc:
    """The doc of the blocks `from_markdown` found: inline Markdown read in each that is not code, the code lines as they are."""
    if len(blocks) == 1 and not blocks[0][0]:
        return _parse_markdown("\n".join(blocks[0][1]))
    texts: list[str] = []
    runs: list[Run] = []
    images: list[tuple[int, Image]] = []
    size = 0
    for code, lines in blocks:
        if texts:
            runs.append((1, _PLAIN))  # the line feed between two blocks
            size += 1
        if code:
            text = "\n".join(lines)
            runs.append((len(text), _PLAIN))
        else:
            part = _parse_markdown("\n".join(lines))
            text = part.text
            runs += part._runs
            images += [(size + pos, image) for pos, image in part._images]
        texts.append(text)
        size += len(text)
    doc = RichDoc("\n".join(texts))
    doc._runs = _merged(runs)
    doc._images = images
    return doc


def _indent_width(lead: str) -> int:
    """The columns of a line's indent: a space is one, a tab goes on to the next multiple of four."""
    columns = 0
    for char in lead:
        columns += 4 - columns % 4 if char == "\t" else 1
    return columns


def _md_unlist(line: str) -> str:
    """`line` (a plain paragraph) so that Markdown does not read its start as a list item or a heading: `- x` is written `\\- x`, `1. x` is written `1\\. x`, `# x` is written `\\# x` (an item is read at any indent,
    a heading up to three spaces in)."""
    found = re.match(r"^([ \t]*)(?:([-+]) |(\d{1,9})\. )|^( {0,3})(#{1,3}) ", line)
    if found is None:
        return line
    lead = found.group(1) if found.group(1) is not None else found.group(4)
    return lead + "\\" + line[len(lead):] if found.group(2) or found.group(5) else lead + found.group(3) + "\\" + line[len(lead) + len(found.group(3)):]


def _markdown_line(text_: str, ranges: list[tuple[int, int, Marks]], images: dict[int, Image]) -> str:
    """One paragraph as Markdown: its marks as markers, its characters escaped and its `images` (by position in the paragraph) written as images."""
    out: list[str] = []
    stack: list[_Kind] = []
    at = 0  # where the piece starts: the pieces cover the paragraph in order
    for text, kinds in _md_pieces(text_, ranges):
        keep = 0
        while keep < len(stack) and stack[keep] in kinds:
            keep += 1
        closed = stack[keep:]
        out.extend(_md_close(kind) for kind in reversed(closed))
        del stack[keep:]
        reopen = [kind for kind in closed if kind in kinds]
        if text.isspace():  # a marker never opens before a space: the space stays outside it and the next word opens it again
            kinds = kinds - set(reopen)
            reopen = []
        fresh = sorted(kinds - set(stack) - set(reopen), key=_md_rank)
        for kind in reopen + fresh:
            if kind[0] == "link" and out and out[-1].endswith("!"):
                out[-1] = out[-1][:-1] + "\\!"  # `![` would make the link an image
            out.append(_md_open(kind))
            stack.append(kind)
        out.append(_md_text(text, at, images) if images else _md_escape(text))
        at += len(text)
    out.extend(_md_close(kind) for kind in reversed(stack))
    return "".join(out)


def _md_rank(kind: _Kind) -> int:
    return _MD_ORDER.index(kind[0])


def _md_open(kind: _Kind) -> str:
    return "[" if kind[0] == "link" else _MD_MARKERS[kind[0]]


def _md_close(kind: _Kind) -> str:
    if kind[0] != "link":
        return _MD_MARKERS[kind[0]]
    href = (kind[1] or "").replace(" ", "%20").replace("\n", "%0A").replace("\r", "%0D").replace("\t", "%09")
    return "](" + "".join("\\" + c if c in "\\()" else c for c in href) + ")"


def _md_escape(text: str) -> str:
    return "".join("\\" + c if c in _MD_ESCAPED else c for c in text)


def _md_text(text: str, at: int, images: dict[int, Image]) -> str:
    """`text`, which starts at position `at` of its paragraph, escaped, with the images in it written."""
    return "".join(_md_image(images[at + i]) if at + i in images else _md_escape(char) for i, char in enumerate(text))


def _md_image(image: Image) -> str:
    source = image.source.replace("%", "%25").replace(" ", "%20")
    return "![" + _md_escape(image.alt) + "](" + "".join("\\" + c if c in "\\()" else c for c in source) + ")"


def _md_kinds(marks: Marks) -> frozenset[_Kind]:
    kinds: set[_Kind] = {(name, None) for name in ("bold", "italic", "strike") if getattr(marks, name)}
    if marks.link is not None:
        kinds.add(("link", marks.link))
    return frozenset(kinds)


def _md_pieces(text: str, ranges: list[tuple[int, int, Marks]]) -> list[tuple[str, frozenset[_Kind]]]:
    """The text in words and spaces, each with the marks Markdown can say. A space at the edge of a run takes only what the run shares with its neighbor, a line break takes none."""
    kinds = [_md_kinds(marks) for _, _, marks in ranges]
    out: list[tuple[str, frozenset[_Kind]]] = []
    for index, (start, end, _) in enumerate(ranges):
        tokens = re.findall(r"\s+|\S+", text[start:end])
        for place, token in enumerate(tokens):
            have = kinds[index]
            if token[0].isspace():
                if "\n" in token or "\r" in token:
                    have = frozenset()
                else:
                    if place == 0:
                        have = have & (kinds[index - 1] if index else frozenset())
                    if place == len(tokens) - 1:
                        have = have & (kinds[index + 1] if index + 1 < len(kinds) else frozenset())
            out.append((token, have))
    return out


# -- Markdown reading ---------------------------------------------------------------------------------------------------------

_DELIMS = ("**", "~~", "*", "_")
_DELIM_MARK = {"**": "bold", "~~": "strike", "*": "italic", "_": "italic"}


def _runs_of_spans(size: int, spans: list[tuple[int, int, int, str, Any]]) -> list[Run]:
    """The runs of a text of `size` characters once every span `(start, end, order, mark, value)` is set on it, in one pass over the sorted ends (what `set_marks` for each span in order of `order` makes:
    a flag is on inside any span of it, and of two links that cover a character the later `order` wins)."""
    edges: dict[int, list[tuple[int, tuple[int, str, Any]]]] = {}
    for start, end, order, name, value in spans:
        edges.setdefault(start, []).append((1, (order, name, value)))
        edges.setdefault(end, []).append((-1, (order, name, value)))
    counts = {"bold": 0, "italic": 0, "strike": 0}
    links: list[tuple[int, str, Any]] = []
    runs: list[Run] = []
    made: dict[tuple[bool, bool, bool, Any], Marks] = {}
    at = 0
    for edge in sorted(edges):
        if edge > at:
            link = max(links)[2] if links else None
            key = (counts["bold"] > 0, counts["italic"] > 0, counts["strike"] > 0, link)
            if key not in made:
                made[key] = _PLAIN.with_(bold=key[0], italic=key[1], strike=key[2], link=link)
            runs.append((edge - at, made[key]))
            at = edge
        for sign, span in edges[edge]:
            if span[1] == "link":
                links.append(span) if sign > 0 else links.remove(span)
            else:
                counts[span[1]] += sign
    runs.append((size - at, _PLAIN))
    return _merged(runs)


def _md_read_image(source: str, start: int) -> tuple[Image, int] | None:
    """The image written at `start` (`![alt](source)`) and where it ends, or `None`: then the `!` is read as before. The alt is not blank and holds no unescaped `[`, and the source is one `image_source_check` takes."""
    n, i, alt = len(source), start + 2, []
    while i < n and source[i] != "]":
        if source[i] == "[":
            return None  # also keeps the scan of a long run of `![` short
        if source[i] == "\\" and i + 1 < n and source[i + 1] in _PUNCT:
            i += 1
        alt.append(source[i])
        i += 1
    if not source.startswith("](", i):
        return None
    i, depth = i + 2, 0
    href: list[str] = []
    while i < n and not source[i].isspace() and len(href) <= 3 * IMAGE_SOURCE_MAX:  # a `%20` is three characters of the source for one
        char = source[i]
        if char == "\\" and i + 1 < n and source[i + 1] in _PUNCT:
            i += 1
            char = source[i]
        elif char == "(":
            depth += 1
        elif char == ")":
            if not depth:
                break
            depth -= 1
        href.append(char)
        i += 1
    if not source.startswith(")", i):
        return None
    try:
        image = Image(re.sub("%(20|25)", lambda found: " " if found.group(1) == "20" else "%", "".join(href)), "".join(alt))
    except ValueError:
        return None  # a blank description or a source that is refused (a web address): nothing is lost and nothing fetched
    return image, i + 1


def _parse_markdown(source: str) -> RichDoc:
    n = len(source)
    # items: ["lit", c] | ["delim", marker, can_open, can_close] | ["lb"] | ["link", href, raw] | ["image", Image]
    items: list[list[Any]] = []
    i = 0
    while i < n:
        c = source[i]
        if c == "\\" and i + 1 < n and source[i + 1] in _PUNCT:
            items.append(["lit", source[i + 1]])
            i += 2
            continue
        if c == "!" and source.startswith("[", i + 1):
            picture = _md_read_image(source, i)
            if picture is not None:
                items.append(["image", picture[0]])
                i = picture[1]
                continue
        marker = next((m for m in _DELIMS if source.startswith(m, i)), None)
        if marker is not None:
            before = source[i - 1] if i else " "
            after = source[i + len(marker)] if i + len(marker) < n else " "
            can_open = not after.isspace()
            can_close = not before.isspace()
            if marker == "_":
                can_open = can_open and not before.isalnum()
                can_close = can_close and not after.isalnum()
            items.append(["delim", marker, can_open, can_close])
            i += len(marker)
            continue
        if c == "[":
            items.append(["lb"])
            i += 1
            continue
        if c == "]" and source.startswith("(", i + 1):
            j, href, ok = i + 2, [], False
            while j < n:
                d = source[j]
                if d == "\\" and j + 1 < n and source[j + 1] in _PUNCT:
                    href.append(source[j + 1])
                    j += 2
                elif d == ")":
                    ok = True
                    break
                elif d.isspace():
                    break
                else:
                    href.append(d)
                    j += 1
            if ok and href:
                items.append(["link", "".join(href), source[i:j + 1]])
                i = j + 1
                continue
        items.append(["lit", c])
        i += 1
    # a closer takes the nearest opener of its own marker; pairs may cross, they are only ranges
    pair: dict[int, int] = {}
    open_marks: list[int] = []
    open_links: list[int] = []
    for index, item in enumerate(items):
        if item[0] == "delim":
            found = next((o for o in reversed(open_marks) if items[o][1] == item[1] and o != index - 1), None) if item[3] else None
            if found is not None:
                open_marks.remove(found)
                pair[found] = index
                pair[index] = found
            elif item[2]:
                open_marks.append(index)
        elif item[0] == "lb":
            open_links.append(index)
        elif item[0] == "link" and open_links:
            opener = open_links.pop()
            pair[opener] = index
            pair[index] = opener
    out: list[str] = []
    where: list[int] = []  # item index -> its position in the text made
    size = 0
    for index, item in enumerate(items):
        where.append(size)
        shown = ""
        if item[0] == "lit":
            shown = item[1]
        elif item[0] == "image":
            shown = OBJECT
        elif index not in pair:  # a marker with no partner is text
            shown = item[1] if item[0] == "delim" else "[" if item[0] == "lb" else item[2]
        out.append(shown)
        size += len(shown)
    doc = RichDoc("".join(out))
    spans: list[tuple[int, int, int, str, Any]] = []  # (start, end, order, mark, value) of each pair
    for index, item in enumerate(items):
        if index not in pair or pair[index] < index:
            continue
        start, end = where[index], where[pair[index]]
        if item[0] == "delim":
            spans.append((start, end, index, _DELIM_MARK[item[1]], True))
        elif link_check(items[pair[index]][1])[0] is not None:  # a link that is not an http, https, mailto or app: link keeps its text and loses the mark
            spans.append((start, end, index, "link", items[pair[index]][1]))
    doc._images = [(where[index], item[1]) for index, item in enumerate(items) if item[0] == "image"]
    if spans:
        doc._runs = _runs_of_spans(len(doc._text), spans)
    doc._count = 0
    doc.version.set(0)
    return doc
