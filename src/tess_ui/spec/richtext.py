"""Rich text: a `Text` whose `text.runs:` are styled pieces of one text (tre 0.5.4's `spans`).

The engine styles ranges of a text, as UTF-8 byte offsets. A view lists the pieces instead and Tesserae works the
offsets out:

    text:
      runs:
        - "Sale: "
        - {text: "$12", strikethrough: true, color: on_surface_variant}
        - {text: "$9", weight: 700, color: error}
        - " ends Friday. "
        - {text: "Read the terms", link: terms}

A run is a string, or a mapping with its `text` and any of `color` (a theme role or a CSS colour), `weight`,
`italic`, `underline`, `strikethrough`, `font_size`, `font_family` and `link`. A run with a `link` is the theme's
`primary` and underlined unless it says otherwise: the engine styles nothing, and what the link means is for the
`on_link` handler to decide, from `event.href`.
"""

from __future__ import annotations

from typing import Any, Callable

__all__ = ["ENGINE_KEYS", "RUN_KEYS", "STYLE_KEYS", "build", "engine_keys", "measure", "spans_of", "style_spans"]

RGBA = tuple[int, int, int, int]

RUN_KEYS = ("text", "color", "weight", "italic", "underline", "strikethrough", "font_size", "font_family", "link")

Pieces = list[tuple[str, dict[str, Any]]]

#: The keys of the style of a `TextInput`'s `style_spans` (a run's keys without `text`). `font_size` and `font_family` are read always but reach the engine only when its text input takes them (`engine_keys`).
STYLE_KEYS = ("color", "weight", "italic", "underline", "strikethrough", "link", "font_size", "font_family")
#: The keys of a text input's span that only some engines take: a size and a family (the row grows to the largest span), and a link (the span is a link: a click, Ctrl+click in an editable input, fires `link`).
ENGINE_KEYS = ("font_size", "font_family", "link")

_PROBED: dict[type, frozenset[str]] = {}


def engine_keys(window: Any) -> frozenset[str]:
    """Which of `ENGINE_KEYS` the engine's `text_input` keeps in its `style_spans`: found once for the kind of window by setting a span with the key on a node of its own and reading it back
    (an engine that refuses the key raises, one that does not know it gives it back left out). Empty for a window that cannot say."""
    kind = type(window)
    if kind in _PROBED:
        return _PROBED[kind]
    found: set[str] = set()
    node = None
    try:
        probe = "\u0061"  # one letter, never shown: the node is not in any window
        node = window.create("text_input", text=probe)
        for key, value in (("font_size", 14.0), ("font_family", "Roboto"), ("link", "probe")):
            try:
                node.set(style_spans=[(0, 1, {key: value})])
                held = node.get("style_spans")
            except Exception:  # an engine that has no such key refuses it, in an error of its own kind
                continue
            if held and key in held[0][2]:
                found.add(key)
    except Exception:
        found.clear()
    finally:
        if node is not None:
            try:
                node.destroy()
            except Exception:
                pass
    _PROBED[kind] = frozenset(found)
    return _PROBED[kind]


def build(runs: Any, where: str, color: Callable[[Any], RGBA],
          link_color: RGBA) -> tuple[str, list[tuple[int, int, dict[str, Any]]], Pieces]:
    """`(content, spans, pieces)` for the list of `runs`: the text, its styled byte ranges, and each piece's text
    with its style (for measuring). Raises `ValueError`, naming `where`."""
    if not isinstance(runs, list) or not runs:
        raise ValueError(f"{where}: text.runs is a list of pieces of text, got {runs!r}")
    content: list[str] = []
    spans: list[tuple[int, int, dict[str, Any]]] = []
    pieces: Pieces = []
    offset = 0
    for index, run in enumerate(runs):
        name = f"{where}: text.runs[{index}]"
        item = {"text": run} if isinstance(run, str) else run
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            raise ValueError(f"{name} is a string, or a mapping with `text:`, got {run!r}")
        unknown = set(item) - set(RUN_KEYS)
        if unknown:
            raise ValueError(f"{name}: unknown key(s) {sorted(unknown)}, expected {', '.join(RUN_KEYS)}")
        style: dict[str, Any] = {}
        if "link" in item:
            if not isinstance(item["link"], str) or not item["link"]:
                raise ValueError(f"{name}: link must be a non-empty string, got {item['link']!r}")
            style.update(link=item["link"], color=link_color, underline=True)  # the engine styles no link
        if "color" in item:
            style["color"] = color(item["color"])
        for key in ("weight", "font_size"):
            if key in item:
                try:
                    style[key] = float(item[key])
                except (TypeError, ValueError):
                    raise ValueError(f"{name}: {key} must be a number, got {item[key]!r}") from None
        for key in ("italic", "underline", "strikethrough"):
            if key in item:
                if not isinstance(item[key], bool):
                    raise ValueError(f"{name}: {key} must be true or false, got {item[key]!r}")
                style[key] = item[key]
        if "font_family" in item:
            style["font_family"] = str(item["font_family"])
        text = item["text"]
        size = len(text.encode("utf-8"))
        if style and size:
            spans.append((offset, offset + size, style))
        pieces.append((text, style))
        content.append(text)
        offset += size
    return "".join(content), spans, pieces


def spans_of(runs: Any, color: Callable[[Any], RGBA], link_color: RGBA,
             where: str = "text") -> tuple[str, list[tuple[int, int, dict[str, Any]]]]:
    """`(content, spans)` for `runs`, for a `text` node made in code: `node.set(text=content, spans=spans)`."""
    content, spans, _ = build(runs, where, color, link_color)
    return content, spans


def measure(window: Any, pieces: Pieces, base: dict[str, Any]) -> tuple[float, float]:
    """The `(width, height)` of the pieces on one line, each in its own style over the node's `base`
    (`font_family`, `font_size`, `font_weight`, `line_height`)."""
    width = height = 0.0
    for text, style in pieces:
        if not text:
            continue
        font = dict(font_family=style.get("font_family", base["font_family"]),
                    font_size=style.get("font_size", base["font_size"]),
                    font_weight=style.get("weight", base["font_weight"]),
                    font_style="italic" if style.get("italic") else "normal", line_height=base.get("line_height"))
        # the engine leaves a text's trailing spaces out of its width, so a piece is measured between two bars
        w, h = window.measure_text("|" + text + "|", **font)
        width += w - window.measure_text("||", **font)[0]
        height = max(height, h)
    return width, height


def style_spans(spans: Any, text: str, color: Callable[[Any], RGBA], link_color: RGBA, where: str = "style_spans",
                engine: frozenset[str] = frozenset()) -> list[tuple[int, int, dict[str, Any]]]:
    """The engine's `style_spans` for a text input's `[start, end, style]` list: `start` and `end` in characters of `text` (UTF-8 byte offsets in the result), `style` a mapping
    with any of `STYLE_KEYS` (a key is read without regard to case). A position outside the text is moved to its start or end and an empty span dropped; a span that starts inside the one before
    is cut to start where it ends (the engine takes them in order, apart). A link is drawn in the theme's `primary` and underlined unless the style says otherwise; the engine's spans of a
    text input cannot hold the link's name (its `style_spans` refuse `link`, as tried on 0.6.17), so the name is left out of the result. Raises `ValueError`, naming `where`
    and the span's place, for a list that is not one, a span that is not `[start, end, style]` and a style that is not right."""
    if spans is None or spans == []:
        return []
    if not isinstance(spans, (list, tuple)):
        raise ValueError(f"{where}: style_spans is a list of [start, end, style], got {spans!r}")
    ascii_text = text.isascii()
    size = len(text)
    out: list[tuple[int, int, dict[str, Any]]] = []
    floor = 0
    for index, item in enumerate(spans):
        name = f"{where}: style_spans[{index}]"
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ValueError(f"{name} is [start, end, style], got {item!r}")
        start, end, given = item
        for value in (start, end):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name}: start and end are whole numbers (characters), got {value!r}")
        if not isinstance(given, dict):
            raise ValueError(f"{name}: the style is a mapping, got {given!r}")
        style: dict[str, Any] = {}
        mapped = {str(key).lower(): value for key, value in given.items()}
        unknown = set(mapped) - set(STYLE_KEYS)
        if unknown:
            raise ValueError(f"{name}: unknown style key(s) {sorted(unknown)}, expected {', '.join(STYLE_KEYS)}")
        if "link" in mapped:
            if not isinstance(mapped["link"], str) or not mapped["link"]:
                raise ValueError(f"{name}: link must be a non-empty string, got {mapped['link']!r}")
            style.update(color=link_color, underline=True)  # it looks like one; the name goes to the engine only when its text input keeps it
            if "link" in engine:
                style["link"] = mapped["link"]
        if "color" in mapped:
            try:
                style["color"] = color(mapped["color"])
            except ValueError as error:
                raise ValueError(f"{name}: {error}") from None
        if "weight" in mapped:
            weight = mapped["weight"]
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not 1 <= weight <= 1000:
                raise ValueError(f"{name}: weight must be a number from 1 to 1000, got {weight!r}")
            style["weight"] = float(weight)
        for key in ("italic", "underline", "strikethrough"):
            if key in mapped:
                if not isinstance(mapped[key], bool):
                    raise ValueError(f"{name}: {key} must be true or false, got {mapped[key]!r}")
                style[key] = mapped[key]
        if "font_size" in mapped:
            size = mapped["font_size"]
            if isinstance(size, bool) or not isinstance(size, (int, float)) or not 0 < size < float("inf"):
                raise ValueError(f"{name}: font_size must be a number of pixels above 0, got {size!r}")
            if "font_size" in engine:
                style["font_size"] = float(size)
        if "font_family" in mapped:
            if not isinstance(mapped["font_family"], str) or not mapped["font_family"]:
                raise ValueError(f"{name}: font_family must be a non-empty string, got {mapped['font_family']!r}")
            if "font_family" in engine:
                style["font_family"] = mapped["font_family"]
        a, b = max(0, min(start, size)), max(0, min(end, size))
        a = max(a, floor)
        if b <= a or not style:
            continue
        floor = b
        if ascii_text:
            out.append((a, b, style))
        else:
            out.append((len(text[:a].encode()), len(text[:b].encode()), style))
    return out
