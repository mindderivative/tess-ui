"""The keys of the root `Window` block that are also `App()` arguments, and which of the two wins.

A `Window` block may give `Title`, `Width`, `Height`, `Icon`, `Resizable`, `Start_Position`, `Theme_Seed`, `Dark`, `Density`, `Direction` and `Theme`. Each is
the same setting as the `App` argument of that name (`Theme` is `custom_theme`), so for every key the order is: an explicit `App` argument, then the
`Window` property, then the toolkit's default. When an argument and the property both exist and differ, `Keys.read` says so in one note.

A value that is not allowed never raises: it is reported as one problem naming the key, the value and what is allowed, and the previous value stays
(the toolkit default when there was none). `Title` must not be empty. This module reads values and decides; `tess_ui.app.App` applies them.

`Width`, `Height` and `Start_Position` apply when the window first opens; the others follow an edit of the open window (see `docs/guide/hot-reload.md`).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Collection, Iterable, Mapping, NamedTuple

from tess_ui import direction, tokens

__all__ = ["ARG", "DARK", "DEFAULTS", "KEYS", "LIVE", "Keys", "Reading", "check", "key_name"]

#: The keys this module reads, in the order the docs list them. `title` is the older key and is read the same way.
KEYS = ("title", "width", "height", "icon", "resizable", "start_position", "theme_seed", "dark", "density", "direction", "theme")
#: The keys that follow an edit of the open window; the others (`width`, `height`, `start_position`) apply when it first opens.
LIVE = frozenset({"title", "icon", "resizable", "theme_seed", "dark", "density", "direction", "theme"})
#: The `App` argument each key is.
ARG = {"title": "title", "width": "width", "height": "height", "icon": "icon", "resizable": "resizable", "start_position": "start_position",
       "theme_seed": "theme_seed", "dark": "dark", "density": "density", "direction": "direction", "theme": "custom_theme"}
#: What a key is when nothing gives it (`None`: the toolkit has no value to set, and the window is as it was made).
DEFAULTS: dict[str, Any] = {"title": None, "width": None, "height": None, "icon": None, "resizable": True, "start_position": "default",
                            "theme_seed": None, "dark": "system", "density": "", "direction": "locale", "theme": None}
#: What `Dark` says, as `App(dark=)` takes it.
DARK = {"SYSTEM": "system", "LIGHT": False, "DARK": True}
_START = ("CENTER", "DEFAULT")
_SEED = re.compile(r"^#[0-9A-Fa-f]{6}$")


def key_name(key: str) -> str:
    """The key as a TDL file spells it: `theme_seed` is `Theme_Seed`."""
    return "_".join(part.capitalize() for part in key.split("_"))


def _words(values: Iterable[str]) -> str:
    return ", ".join(values)


def check(key: str, value: Any, *, minimum: tuple[float, float] = (0, 0), themes: Collection[str] = (), root: Path | None = None) -> Any:
    """`value` of the `Window` key `key` as `App` takes it (`Dark: DARK` is `True`; `Theme_Seed: "#6750A4"` is `(0x67, 0x50, 0xA4, 0xFF)`), or a
    `ValueError` saying what is allowed. `minimum` is the window's least width and height (a size below it is refused), `themes` the names of the
    project's theme files, `root` where an icon file written with a relative path is looked for."""
    if key == "title":
        if not isinstance(value, str) or not value.strip():
            raise ValueError("it takes a title that is not empty")
        return value
    if key in ("width", "height"):
        least = int(minimum[0] if key == "width" else minimum[1])
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value) or value < max(least, 1):
            raise ValueError(f"it takes a whole number of dp, at least {max(least, 1)}")
        return int(value)
    if key == "icon":
        if not isinstance(value, str) or not value.strip():
            raise ValueError("it takes the path of an image file (a PNG)")
        path = Path(value)
        if not path.is_absolute() and root is not None:
            path = root / path
        if not path.is_file():
            raise ValueError("it takes the path of an image file (a PNG); that file does not exist")
        return str(path)
    if key == "resizable":
        if not isinstance(value, bool):
            raise ValueError("it takes true or false")
        return value
    if key == "start_position":
        if not isinstance(value, str) or value.upper() not in _START:
            raise ValueError(f"it takes {_words(_START)}")
        return value.lower()
    if key == "theme_seed":
        if not isinstance(value, str) or not _SEED.match(value):
            raise ValueError('it takes a color written "#RRGGBB"')
        return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16), 255)
    if key == "dark":
        if not isinstance(value, str) or value.upper() not in DARK:
            raise ValueError(f"it takes {_words(DARK)}")
        return DARK[value.upper()]
    if key == "density":
        if not isinstance(value, str) or value.lower() not in tokens.DENSITY_LEVELS:
            raise ValueError(f"it takes {_words(level.upper() for level in tokens.DENSITY_LEVELS)}")
        return value.lower()
    if key == "direction":
        if not isinstance(value, str) or direction.ALIASES.get(value.lower(), value.lower()) not in direction.APP_VALUES:
            raise ValueError(f"it takes {_words(v.upper() for v in direction.APP_VALUES)}")
        return direction.ALIASES.get(value.lower(), value.lower())  # `AUTO` is the deprecated name of `LOCALE`
    if key == "theme":
        if not isinstance(value, str) or value not in themes:
            known = f"one of the project's themes ({_words(sorted(themes))})" if themes else "the name of a *_Theme.tdl file of the project, and there is none"
            raise ValueError(f"it takes {known}")
        return value
    raise KeyError(key)


class Reading(NamedTuple):
    """What one reading of a `Window` block decided."""

    values: dict[str, Any]  #: the value of every key some source gives (an `App` argument, else the block); a key nothing gives is not here
    problems: list[str]  #: one line per value that is not allowed, and per size written twice
    notes: list[str]  #: one line per key an `App` argument and the block both give with different values: which one won

    def get(self, key: str) -> Any:
        """The value of `key`, or what it is when nothing gives it."""
        return self.values.get(key, DEFAULTS[key])


class Keys:
    """The window keys of one app: the `App` arguments that were given, and the last good value the block gave each key.

    `Keys(explicit)` takes the arguments as `App` takes them (only the ones that were passed). `read(raw)` takes a root `Window`'s lowered keys
    (`title`, `width`, ... as `tess_ui.spec.window` leaves them in `window:`, and `style_width` and `style_height`, the sizes written in `Style`)
    and gives a `Reading`. It may be called again for the same window each time the view is edited: a key that is not allowed keeps the value it
    had from the block, and a key taken out of the block gives way to the argument or the default."""

    def __init__(self, explicit: Mapping[str, Any]) -> None:
        self.explicit: dict[str, Any] = dict(explicit)
        self._block: dict[str, Any] = {}
        self._written: dict[str, Any] = {}  # the last good value as the file wrote it, for a note

    def read(self, raw: Mapping[str, Any], *, minimum: tuple[float, float] = (0, 0), themes: Collection[str] = (), root: Path | None = None) -> Reading:
        problems: list[str] = []
        notes: list[str] = []
        for key in KEYS:
            if key not in raw:
                self._block.pop(key, None)
                self._written.pop(key, None)
                continue
            try:
                self._block[key] = check(key, raw[key], minimum=minimum, themes=themes, root=root)
                self._written[key] = raw[key]
            except ValueError as error:
                kept = f"keeping {self._written[key]!r}" if key in self._block else "keeping the default"
                problems.append(f"Window {key_name(key)}: {raw[key]!r} is not allowed, {error}; {kept}")
        values: dict[str, Any] = {}
        for key in KEYS:
            if key in ("width", "height"):
                continue
            if key in self.explicit:
                values[key] = self.explicit[key]
                if key in self._block and self._block[key] != self.explicit[key]:
                    notes.append(self._note(key))
            elif key in self._block:
                values[key] = self._block[key]
        for axis in ("width", "height"):
            given = raw.get(f"style_{axis}")
            if axis in self._block:
                if given is not None:
                    problems.append(f"Window {key_name(axis)}: {self._written[axis]!r} and Style {key_name(axis)}: {given:g} both set the {axis}; "
                                    f"{key_name(axis)} of the Window wins")
                values[axis] = self.explicit.get(axis, self._block[axis])
                if axis in self.explicit and self.explicit[axis] != self._block[axis]:
                    notes.append(self._note(axis))
            elif given is not None:
                values[axis] = given  # a size written in `Style` is what it was before these keys
            elif axis in self.explicit:
                values[axis] = self.explicit[axis]
        return Reading(values, problems, notes)

    def _note(self, key: str) -> str:
        return f"App({ARG[key]}={self.explicit[key]!r}) wins over Window {key_name(key)}: {self._written[key]!r}"
