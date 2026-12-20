"""Right-to-left plumbing: which way text runs, from the app's setting and the locale, and whether the engine can lay out that way.

The engine (a version that has it) lays a node out in its `direction` (`ltr` or `rtl`, inherited down the tree), puts the logical sides
(`padding_start`, `margin_end`, `inset_start`, ...) on the right in `rtl` and the left in `ltr`, and paints a node with `mirror_in_rtl` flipped in `rtl`.
This module holds what the toolkit needs around that:

- `supported()`: whether the running engine has those properties. When it does not, the toolkit leaves the keys out of what it gives the engine, so a view that
  writes them builds and looks as it does in `ltr` (a documented no-op, never an error).
- `locale_direction()`: `rtl` when the locale's language is written right to left, else `ltr` (read from `LC_ALL`, `LC_MESSAGES` and `LANG`, in that order).
- `resolve(value)`: the app's `direction` (`ltr`, `rtl` or `auto`) as `ltr` or `rtl`.
"""

from __future__ import annotations

import functools
import os
import re
from typing import Mapping

__all__ = ["APP_VALUES", "ENGINE_KEYS", "RTL_LANGUAGES", "STYLE_VALUES", "locale_direction", "resolve", "supported"]

#: The values of the `Direction` style key: `inherit` takes the parent's.
STYLE_VALUES = ("ltr", "rtl", "inherit")
#: The values of the root `Window`'s `Direction` and of `App(direction=)`: `auto` follows the locale.
APP_VALUES = ("ltr", "rtl", "auto")
#: The languages written right to left (ISO 639 codes): Arabic, Hebrew, Persian, Urdu, Pashto, Sindhi, Yiddish and Dhivehi, and Kurdish when written in Arabic script.
RTL_LANGUAGES = frozenset({"ar", "he", "fa", "ur", "ps", "sd", "yi", "dv"})
#: The node properties that only an engine with right-to-left support knows; `supported()` says whether the engine has them.
ENGINE_KEYS = frozenset({"direction", "padding_start", "padding_end", "margin_start", "margin_end", "inset_start", "inset_end", "mirror_in_rtl"})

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


def locale_direction(environ: Mapping[str, str] | None = None) -> str:
    """`rtl` when the language of the locale is written right to left, else `ltr`. The locale is the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and
    not empty (`ar_EG.UTF-8`, `he_IL`, `ku_IQ@arab`, `ar-EG`); `C`, `POSIX` and no locale are `ltr`."""
    environ = os.environ if environ is None else environ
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


def resolve(value: str) -> str:
    """`ltr` or `rtl` for an app `direction`: `auto` is the locale's (`locale_direction`), read now."""
    if value == "auto":
        return locale_direction()
    if value not in ("ltr", "rtl"):
        raise ValueError(f"direction must be one of {', '.join(APP_VALUES)}, got {value!r}")
    return value
