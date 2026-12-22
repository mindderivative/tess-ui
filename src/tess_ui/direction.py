"""Right-to-left plumbing: which way text runs, from the app's setting and the locale, and whether the engine can lay out that way.

The engine (a version that has it) lays a node out in its `direction` (`ltr` or `rtl`, inherited down the tree), puts the logical sides
(`padding_start`, `margin_end`, `inset_start`, ...) on the right in `rtl` and the left in `ltr`, and paints a node with `mirror_in_rtl` flipped in `rtl`.
This module holds what the toolkit needs around that:

- `supported()`: whether the running engine has those properties. When it does not, the toolkit leaves the keys out of what it gives the engine, so a view that
  writes them builds and looks as it does in `ltr` (a documented no-op, never an error).
- `locale_direction()`: `rtl` when a locale's language is written right to left, else `ltr` (the locale named, or read from `LC_ALL`, `LC_MESSAGES` and `LANG`, in that order).
- `resolve(value)`: the app's `direction` (`locale`, `ltr` or `rtl`; `auto` is a deprecated alias of `locale`) as `ltr` or `rtl`.
- `text_direction(text)`: the direction a text's first strong character runs (`auto` on a text field); `None` for a text with none (digits, punctuation), which stays inherited.
- `MIRROR_IN_RTL` and `mirrors(name)`: the icons painted flipped in `rtl`, by name.
- `is_rtl(node)` and `step_key(key, node)`: whether a node is laid out right to left, and the key a horizontal arrow means there (`arrow_left` and `arrow_right` swap in `rtl`; every other key is as it was).
  Every key handler that moves along a row asks `step_key`, so the arrows follow the way the row runs.
- `place(placement, anchor)` and `follow_anchor(window, layer, anchor)`: a node or a layer placed against an anchor. The engine's `start`, `end`, `top_start`, ... are its left and right sides whatever the direction,
  so `place` hands it the other side where the anchor runs right to left, and `follow_anchor` gives a layer (which is not in its anchor's subtree) the anchor's direction.
"""

from __future__ import annotations

import functools
import os
import re
import unicodedata
from typing import Any, Mapping

__all__ = ["ALIASES", "APP_VALUES", "ENGINE_KEYS", "MIRROR_IN_RTL", "RTL_LANGUAGES", "STYLE_VALUES", "PHYSICAL_SIDE", "edge", "edge_shift", "follow_anchor", "is_rtl", "locale_direction", "mirrors", "place", "resolve", "step_key", "supported", "swipe_side", "text_direction"]

#: The values of the `Direction` style key: `inherit` takes the parent's; `auto` (a text field's own text only) takes the direction of the first strong character typed.
STYLE_VALUES = ("ltr", "rtl", "inherit", "auto")
#: The values of the root `Window`'s `Direction` and of `App(direction=)`: `locale` (the default) follows the locale, also when it changes while the app runs.
APP_VALUES = ("locale", "ltr", "rtl")
#: Other names for a value of `APP_VALUES`: `auto` is the old name of `locale` (deprecated).
ALIASES = {"auto": "locale"}
#: The languages written right to left (ISO 639 codes): Arabic, Hebrew, Persian, Urdu, Pashto, Sindhi, Yiddish and Dhivehi, and Kurdish when written in Arabic script.
RTL_LANGUAGES = frozenset({"ar", "he", "fa", "ur", "ps", "sd", "yi", "dv"})
#: The node properties that only an engine with right-to-left support knows; `supported()` says whether the engine has them.
ENGINE_KEYS = frozenset({"direction", "padding_start", "padding_end", "margin_start", "margin_end", "inset_start", "inset_end", "mirror_in_rtl"})

#: Where each logical side lands in `ltr`, as (group, physical side): what an engine with no right-to-left support is given, so a style that says `Padding_Start` looks as it does in `ltr`
#: (`padding_start` is the `padding` group's `left`, `inset_end` is the `right` inset).
PHYSICAL_SIDE = {"padding_start": ("padding", "left"), "padding_end": ("padding", "right"), "margin_start": ("margin", "left"), "margin_end": ("margin", "right"),
                 "inset_start": ("inset", "left"), "inset_end": ("inset", "right")}

_SPLIT = re.compile(r"[_\-.@]")


@functools.cache
def supported() -> bool:
    """Whether the engine in use has `direction` (and with it the logical sides and `mirror_in_rtl`): asked once, of a node of a window of the engine's own."""
    from tess_re import Window

    try:
        Window(width=8, height=8).root.set(direction="ltr")
    except ValueError:
        return False
    return True


def locale_direction(locale: str | Mapping[str, str] | None = None) -> str:
    """`rtl` when the language of a locale is written right to left, else `ltr`. `locale` is a name (`ar_EG.UTF-8`, `he`, `ku_IQ@arab`, `ar-EG`; `C` and `POSIX` are `ltr`), or an environment
    mapping, or nothing for the process environment: the locale is then the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and not empty, and no locale is `ltr`."""
    if isinstance(locale, str):
        text = locale.strip()
    else:
        environ = os.environ if locale is None else locale
        for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
            text = environ.get(name, "").strip()
            if text:
                break
        else:
            return "ltr"
    parts = [part.lower() for part in _SPLIT.split(text) if part]
    if not parts:
        return "ltr"
    if parts[0] in RTL_LANGUAGES:
        return "rtl"
    return "rtl" if parts[0] == "ku" and "arab" in parts[1:] else "ltr"


def resolve(value: str, locale: str | None = None) -> str:
    """`ltr` or `rtl` for an app `direction`: `locale` (and its old name `auto`) is the direction of `locale` (`locale_direction`), the environment's when no name is given."""
    value = ALIASES.get(value, value)
    if value == "locale":
        return locale_direction(locale)
    if value not in ("ltr", "rtl"):
        raise ValueError(f"direction must be one of {', '.join(APP_VALUES)}, got {value!r}")
    return value


def text_direction(text: str) -> str | None:
    """The direction of `text` by its first strong character: `rtl` for a Hebrew or Arabic letter, `ltr` for a letter of another script, `None` when it has none (empty, digits, punctuation, spaces),
    so such a text keeps the direction it inherits."""
    for char in text:
        kind = unicodedata.bidirectional(char)
        if kind == "L":
            return "ltr"
        if kind in ("R", "AL"):
            return "rtl"
    return None


#: The icons painted flipped while the direction is `rtl`, by name: the ones that point the way text runs or move along it (back and forward, chevrons and arrows left and right, undo and redo, send,
#: indent, a menu opening sideways). Not the media transport (play, pause, skip, rewind, fast forward: a recording runs left to right in every script), the clock, a check, a plus, a magnifier, the
#: text styles or a logo. A name that is not here does not mirror.
MIRROR_IN_RTL = frozenset({
    "arrow_back", "arrow_forward", "arrow_left", "arrow_right", "arrow_back_ios", "arrow_forward_ios", "arrow_back_ios_new", "arrow_circle_left", "arrow_circle_right",
    "chevron_left", "chevron_right", "chevron_double_left", "chevron_double_right", "keyboard_arrow_left", "keyboard_arrow_right", "keyboard_double_arrow_left", "keyboard_double_arrow_right",
    "navigate_before", "navigate_next", "first_page", "last_page", "menu_left", "menu_right", "subdirectory_arrow_left", "subdirectory_arrow_right",
    "undo", "redo", "reply", "reply_all", "forward", "send", "login", "logout", "exit_to_app",
    "format_indent_increase", "format_indent_decrease",
    "arrow_right_alt", "arrow_left_alt", "east", "west",
})


def mirrors(name: str | None) -> bool:
    """Whether the icon called `name` is painted flipped in `rtl` (`MIRROR_IN_RTL`); an unknown name or none does not."""
    return name in MIRROR_IN_RTL


#: The horizontal arrows: what each means in a right-to-left subtree.
_SWAPPED = {"arrow_left": "arrow_right", "arrow_right": "arrow_left"}


def is_rtl(node: Any) -> bool:
    """Whether `node` is laid out right to left (its resolved direction, inherited from the nearest `Direction`). False for no node, a node already gone, and on an engine with no right-to-left support."""
    if node is None or not supported():
        return False
    try:
        return node.get("resolved_direction") == "rtl"
    except (AttributeError, ValueError):
        return False


def step_key(key: str, node: Any) -> str:
    """The key a handler should act on: `key`, with `arrow_left` and `arrow_right` swapped when `node` (the node that heard it, or the event's `target`) is in a right-to-left subtree.
    Up, Down, Home, End and the rest come back as they are. Use it where a horizontal arrow means "the next" or "the previous" along a row; a key that means a physical side stays as it is."""
    return _SWAPPED.get(key, key) if key in _SWAPPED and is_rtl(node) else key


def swipe_side(way: str, node: Any) -> str:
    """A swipe's `direction` (`left`, `right`, `up` or `down`: where the finger went on the screen) as a side of the reading direction: `start` for a swipe toward the start edge (left in left to right, right in `rtl`) and `end`
    for one toward the end edge; `up` and `down` are as they were. Use it where a swipe means "toward the start", as a row that reveals its actions at the end edge does."""
    if way not in ("left", "right"):
        return way
    return "start" if (way == "left") != is_rtl(node) else "end"


#: What each placement that names a horizontal side is on the other side (the engine's `start` and `end` are its left and right).
_FLIPPED = {"start": "end", "end": "start", "top_start": "top_end", "top_end": "top_start", "bottom_start": "bottom_end", "bottom_end": "bottom_start"}


#: The direction `follow_anchor` last gave each layer (by `hash`), to tell it from a `Direction` the layer was built with.
_FOLLOWED: dict[int, str | None] = {}


def place(placement: str, anchor: Any) -> str:
    """The placement to give the engine for `placement` against `anchor`: where `anchor` runs right to left, `start`, `end` and the corners that name one (`top_start`, `bottom_end`, ...) are
    the engine's other side, so a submenu, a tooltip or a badge sits at the start or the end of what it belongs to, the way the anchor reads. `below`, `above` and `center` and every placement in
    `ltr` (and on an engine with no right-to-left support) come back as they are."""
    return _FLIPPED.get(placement, placement) if placement in _FLIPPED and is_rtl(anchor) else placement


def edge(placement: str, anchor: Any) -> dict[str, str]:
    """The extra `show_layer` argument that lines a layer shown `below` or `above` `anchor` up with the anchor's start edge: `{"align": "end"}` where `anchor` runs right to left, else nothing.
    The engine's `align` of `start` (its default) is the left edge whichever way the layer runs, so without this a popup under a field opens at the field's left edge in `rtl`, which is its end."""
    return {"align": "end"} if placement in ("below", "above") and is_rtl(anchor) else {}


def edge_shift(placement: str, anchor: Any, node: Any) -> float:
    """How far to move a node placed `below` or `above` `anchor` by its style (`Style { Anchor: ... }`), which has no `align`, to line it up with the anchor's start edge: in `rtl` the anchor's width minus
    its own (the width it laid out at, else the width its style gave), else 0. The shift is in the anchor's coordinates, as an `offset` is."""
    if not edge(placement, anchor):
        return 0.0
    def width(one: Any) -> float:
        for key in ("layout_width", "width"):  # what it laid out at, else the number its style gave (a node is not laid out yet when the view is first synced)
            try:
                value = one.get(key)
            except (AttributeError, ValueError):
                return 0.0
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
                return float(value)
        return 0.0

    return width(anchor) - width(node)


def follow_anchor(window: Any, layer: Any, anchor: Any) -> None:
    """Gives `layer`, a node shown with `window.show_layer(...)` against `anchor`, the direction of `anchor` (a layer sits beside the window's root, not in its anchor's subtree, so it would take the
    window's), unless the layer says its own `Direction`. A layer whose anchor runs the way the window does keeps inheriting, so it follows a later `set_direction`. Does nothing without an anchor,
    and on an engine with no right-to-left support."""
    if anchor is None or not supported():
        return
    held = layer.get("direction")
    if held is not None and held != _FOLLOWED.get(hash(layer)):  # the layer's own, not the one an earlier show gave it
        return
    own = "rtl" if is_rtl(anchor) else "ltr"
    way = None if own == window.root.get("resolved_direction") else own
    layer.set(direction=way)
    _FOLLOWED[hash(layer)] = way
