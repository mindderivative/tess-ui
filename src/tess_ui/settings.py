"""An app's preferences: typed values with defaults, kept in one TOML file between runs.

```python
from tess_ui.settings import Field, Settings

prefs = Settings("my-app", {
    "theme": Field("system", choices=("system", "light", "dark")),
    "font_size": Field(14, min=8, max=32),
    "recent": Field([], type=list[str]),
    "wrap": True,                       # a bare value is a field of its type
})
prefs.font_size.set(16)                 # every field is a Signal
prefs.wrap.get()
```

Each field is a `Signal` attribute of the store, so a ViewModel can hand it to a view (`self.font_size = prefs.font_size`). A value is checked when the file
is read and when it is set. The only conversion is between `int` and `float` (a `float` field takes an `int`, an `int` field takes a whole `float`); a
`bool` is never a number. A stored value that fails the check is replaced by the default, with one log line; `set()` of a bad value raises `ValueError`
naming the field. A list or dict value is replaced, not changed in place (an in-place change is not seen).

The file is `$XDG_CONFIG_HOME/<app_name>/settings.toml` (`~/.config` without it; `%APPDATA%` on Windows, `~/Library/Application Support` on macOS), or
`path`. A change is written after `debounce_ms` without another one, counted on the clock of `window` (so `window.advance` moves it); with no `window` a
change is written by `flush()` or `close()` only. The write goes to a temporary file next to the file and is renamed over it, so a crash never leaves
half a file. Keys the app does not declare are kept as they were. A file that is not valid TOML is moved to `settings.toml.bad` and the defaults are used.

`Settings.version` and `migrate` carry old files forward: `migrate={1: fn}` is called as `fn(data) -> data` for a file stored as version 1 when the
store is version 2 (and `{2: fn2}` after it for a file of version 1, in order), on the raw dict before the fields are checked. The version is stored as
`_version`. `App.settings(...)` makes a store on the app's window clock and flushes it when the app closes.

`write(data)` is the small TOML writer the store uses: tables, lists, strings, numbers and booleans, and what `tomllib.loads` reads back equal.
"""

from __future__ import annotations

import copy
import datetime
import math
import os
import re
import sys
import tempfile
import tomllib
import typing
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

from loguru import logger

from tess_ui.reactive import Signal, batch
from tess_ui.timers import Timers

__all__ = ["Field", "Settings", "write"]

_SCALARS = (bool, int, float, str, list, dict)
_BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")
_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r"}


# --- the TOML writer ----------------------------------------------------------------------------------------------------------------------------------


def _string(text: str) -> str:
    out = ['"']
    for char in text:
        escaped = _ESCAPES.get(char)
        if escaped is not None:
            out.append(escaped)
        elif char < " " or char == "\x7f":
            out.append(f"\\u{ord(char):04x}")
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def _key(key: Any) -> str:
    if not isinstance(key, str):
        raise TypeError(f"a TOML key is text, not {key!r}")
    return key if _BARE_KEY.fullmatch(key) else _string(key)


def _float(value: float) -> str:
    if math.isnan(value):
        return "nan"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return repr(value)


def _value(value: Any) -> str:
    """One value on one line: a list or a dict (an inline table) too."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(int(value))
    if isinstance(value, float):
        return _float(value)
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()  # only what a hand-edited file may hold: it is kept when the store writes
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_value(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_key(k)} = {_value(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"TOML cannot hold {value!r} ({type(value).__name__})")


def _table(data: dict[Any, Any], path: tuple[str, ...], out: list[str]) -> None:
    """`data` as the lines of the table at `path` (keys already quoted), then its sub-tables."""
    if path:
        out.append("[" + ".".join(path) + "]")
    tables = []
    for key, value in data.items():
        if isinstance(value, dict):
            tables.append((_key(key), value))
        else:
            out.append(f"{_key(key)} = {_value(value)}")
    for key, value in tables:
        if out and out[-1] != "":
            out.append("")
        _table(value, (*path, key), out)


def write(data: Mapping[str, Any]) -> str:
    """`data` as TOML text: plain values at the top, then a `[table]` for each dict (nested ones as `[a.b]`); lists are one line, a dict in a list an
    inline table. `bool`, `int`, `float` (`inf`, `-inf`, `nan` included), `str`, `list`, `tuple` (as a list) and `dict` with text keys; anything else
    (`None`, a set) is a `TypeError`; a `datetime`, `date` or `time` is written as TOML's own. `tomllib.loads(write(data))` gives `data` back."""
    if not isinstance(data, Mapping):
        raise TypeError(f"TOML text is made from a dict, not {type(data).__name__}")
    out: list[str] = []
    _table(dict(data), (), out)
    return "\n".join(out) + "\n" if out else ""


# --- fields -------------------------------------------------------------------------------------------------------------------------------------------


class _Bad(Exception):
    """A value that does not fit its field; the message says why."""


def _plain(value: Any) -> Any:
    """A copy of TOML-writable data, or `_Bad`."""
    if isinstance(value, (bool, int, float, str, datetime.datetime, datetime.date, datetime.time)):
        return value
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        for key in value:
            if not isinstance(key, str):
                raise _Bad(f"a table key is text, not {key!r}")
        return {key: _plain(item) for key, item in value.items()}
    raise _Bad(f"{value!r} ({type(value).__name__}) cannot be stored")


def _supported(tp: Any) -> bool:
    if tp in _SCALARS or tp is Any:
        return True
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is list and len(args) == 1:
        return _supported(args[0])
    if origin is dict and len(args) == 2:
        return args[0] is str and _supported(args[1])
    return False


def _coerce(value: Any, tp: Any) -> Any:
    if tp is Any:
        return _plain(value)
    if tp is bool:
        if isinstance(value, bool):
            return value
        raise _Bad(f"{value!r} is not true or false")
    if tp is int:
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, float) and math.isfinite(value) and value.is_integer():
            return int(value)
        raise _Bad(f"{value!r} is not a whole number")
    if tp is float:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                return float(value)
            except OverflowError:
                pass
        raise _Bad(f"{value!r} is not a number")
    if tp is str:
        if isinstance(value, str):
            return value
        raise _Bad(f"{value!r} is not text")
    if tp is list:
        return _coerce(value, list[Any])
    if tp is dict:
        return _coerce(value, dict[str, Any])
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is list:
        if not isinstance(value, (list, tuple)):
            raise _Bad(f"{value!r} is not a list")
        out = []
        for index, item in enumerate(value):
            try:
                out.append(_coerce(item, args[0]))
            except _Bad as err:
                raise _Bad(f"item {index}: {err}") from None
        return out
    if not isinstance(value, dict):
        raise _Bad(f"{value!r} is not a table")
    result = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise _Bad(f"a table key is text, not {key!r}")
        try:
            result[key] = _coerce(item, args[1])
        except _Bad as err:
            raise _Bad(f"{key!r}: {err}") from None
    return result


class Field:
    """One setting: its default and what a value may be.

    The type comes from `default` (`bool`, `int`, `float`, `str`, `list` or `dict`) unless `type` says it, which may also be `list[str]`,
    `list[int]`, `dict[str, float]` and so on. `min` and `max` bound a number, inclusive; `choices` lists the values allowed.
    """

    def __init__(self, default: Any, *, type: Any = None, min: Optional[float] = None, max: Optional[float] = None,
                 choices: Optional[tuple[Any, ...] | list[Any]] = None) -> None:
        tp = default.__class__ if type is None else type
        if not _supported(tp):
            raise ValueError(f"a setting is a bool, int, float, str, list or dict (list[str], dict[str, int] ...), not {tp!r}")
        if (min is not None or max is not None) and tp not in (int, float):
            raise ValueError("min and max are for an int or a float field")
        for bound in (min, max):
            if bound is not None and (isinstance(bound, bool) or not isinstance(bound, (int, float)) or bound != bound):
                raise ValueError(f"a bound is a number, not {bound!r}")
        if choices is not None and not choices:
            raise ValueError("choices cannot be empty")
        self.type = tp
        self.min = min
        self.max = max
        self.choices = None if choices is None else tuple(choices)
        try:
            self.default = self.check(default)
        except _Bad as err:
            raise ValueError(f"the default does not fit: {err}") from None

    def check(self, value: Any) -> Any:
        """`value` as this field holds it (a copy, `int` and `float` converted), or `_Bad` saying why not."""
        value = _coerce(value, self.type)
        if self.min is not None and not value >= self.min:
            raise _Bad(f"{value!r} is below the minimum {self.min!r}")
        if self.max is not None and not value <= self.max:
            raise _Bad(f"{value!r} is above the maximum {self.max!r}")
        if self.choices is not None and value not in self.choices:
            raise _Bad(f"{value!r} is not one of {', '.join(repr(c) for c in self.choices)}")
        return value


class _Value(Signal):
    """The `Signal` of one field: a write is checked, and tells the store."""

    def __init__(self, store: Settings, name: str, field: Field, value: Any) -> None:
        super().__init__(value)
        self._store = store
        self._name = name
        self._field = field

    def set(self, value: Any) -> None:
        try:
            value = self._field.check(value)
        except _Bad as err:
            raise ValueError(f"setting {self._name!r}: {err}") from None
        if value == self._value:
            return
        super().set(value)
        self._store._changed(self._name, value)

    def update(self, fn: Callable[[Any], Any]) -> None:
        self.set(fn(self._value))


# --- the store -------------------------------------------------------------------------------------------------------------------------------------


def _config_home() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


class Settings:
    """The preferences of one app: the fields as `Signal` attributes, kept in a TOML file.

    `fields` maps each name to a `Field`, or to a bare default (a `Field` of that value's type). `version` and `migrate` carry an older file forward
    (see the module text). `path` puts the file somewhere else than the config directory (tests do). `window` is the window whose clock times the
    write, `debounce_ms` after the last change; with none, only `flush()` and `close()` write.
    """

    def __init__(self, app_name: str, fields: Mapping[str, Any], *, version: int = 1,
                 migrate: Optional[Mapping[int, Callable[[dict[str, Any]], dict[str, Any]]]] = None,
                 path: Optional[str | os.PathLike[str]] = None, debounce_ms: float = 500, window: Any = None) -> None:
        if not isinstance(app_name, str) or not app_name:
            raise ValueError(f"the app's name is text, not {app_name!r}")
        if path is None and (re.search(r"[\\/]", app_name) or app_name.startswith(".")):
            raise ValueError(f"the app's name is a directory name, not {app_name!r}")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError(f"the version is a whole number from 1, not {version!r}")
        self.app_name = app_name
        self.version = version
        self.path = Path(path) if path is not None else _config_home() / app_name / "settings.toml"
        self._migrate = dict(migrate or {})
        if isinstance(debounce_ms, bool) or not isinstance(debounce_ms, (int, float)) or not 0 <= debounce_ms < math.inf:
            raise ValueError(f"the debounce is milliseconds, 0 or more, not {debounce_ms!r}")
        self._debounce_ms = debounce_ms
        self._timers = Timers(window) if window is not None else None
        self._listeners: list[Callable[[str, Any], None]] = []
        self._dirty = False
        self._closed = False
        self._extra: dict[str, Any] = {}
        self._stored_version = version
        self._fields: dict[str, Field] = {}
        self._signals: dict[str, _Value] = {}
        for name, spec in fields.items():
            if not isinstance(name, str) or not name.isidentifier() or name.startswith("_") or hasattr(Settings, name) or name in self.__dict__:
                raise ValueError(f"{name!r} cannot be a setting's name: it is a Python name without a leading underscore, and not one of Settings' own")
            try:
                self._fields[name] = spec if isinstance(spec, Field) else Field(spec)
            except ValueError as err:
                raise ValueError(f"setting {name!r}: {err}") from None
        stored = self._read()
        for name, field in self._fields.items():
            value = copy.deepcopy(field.default)
            if name in stored:
                try:
                    value = field.check(stored.pop(name))
                except _Bad as err:
                    logger.warning("settings {}: {!r} in {}: {}; using the default {!r}", app_name, name, self.path, err, value)
            self._signals[name] = _Value(self, name, field, value)
        self._extra = stored
        if self._stored_version < version:
            self._stored_version = version
            self._changed(None, None)  # the migrated file is written, not migrated again

    # -- reading and writing the file

    def _read(self) -> dict[str, Any]:
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        except OSError as err:
            logger.warning("settings {}: cannot read {}: {}; using the defaults", self.app_name, self.path, err)
            return {}
        except UnicodeDecodeError as err:
            return self._set_aside(f"not UTF-8 text ({err})")
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as err:
            return self._set_aside(f"not valid TOML ({err})")
        stored = data.pop("_version", 1)
        if isinstance(stored, bool) or not isinstance(stored, int) or stored < 1:
            return self._set_aside(f"_version is {stored!r}, not a whole number from 1")
        self._stored_version = stored
        for old in range(stored, self.version):
            step = self._migrate.get(old)
            if step is None:
                continue
            try:
                data = step(data)
                if not isinstance(data, dict):
                    raise TypeError(f"it returned {data!r}, not a dict")
                _plain(data)
            except Exception as err:  # a migration is the app's code
                return self._set_aside(f"migration {old} failed ({err})")
        return data

    def _set_aside(self, why: str) -> dict[str, Any]:
        bad = self.path.with_name(self.path.name + ".bad")
        try:
            os.replace(self.path, bad)
            where = f"moved to {bad}"
        except OSError as err:
            where = f"left where it is ({err})"
        logger.warning("settings {}: {} is {}; {}, using the defaults", self.app_name, self.path, why, where)
        self._stored_version = self.version
        return {}

    def flush(self) -> bool:
        """Writes the file now if anything changed since the last write; `True` when it is up to date, `False` when the write failed (it is tried
        again at the next flush)."""
        if self._timers is not None:
            self._timers.cancel("settings")
        if not self._dirty:
            return True
        data: dict[str, Any] = {"_version": max(self._stored_version, self.version)}
        data.update(self._extra)
        data.update({name: signal._value for name, signal in self._signals.items()})
        tmp = ""
        try:
            text = write(data)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=f".{self.path.name}.", suffix=".tmp")
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
            tmp = ""
        except (OSError, UnicodeError) as err:
            logger.warning("settings {}: cannot write {}: {}", self.app_name, self.path, err)
            return False
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
        self._dirty = False
        return True

    def close(self) -> None:
        """Writes what is pending and stops the timer; later changes are written by `flush()` only."""
        self.flush()
        self._timers = None

    # -- the fields

    def __getattr__(self, name: str) -> Signal:
        signals = self.__dict__.get("_signals")
        if signals is not None and name in signals:
            return signals[name]
        raise AttributeError(f"{type(self).__name__!r} has no setting {name!r}")

    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__dict__.get("_signals", ()):
            raise AttributeError(f"setting {name!r} is a Signal: use {name}.set(...)")
        object.__setattr__(self, name, value)

    def _changed(self, name: Optional[str], value: Any) -> None:
        self._dirty = True
        if self._timers is not None:
            self._timers.after(self._debounce_ms, self.flush, name="settings")
        if name is not None:
            for listener in list(self._listeners):
                listener(name, value)

    def on_change(self, fn: Callable[[str, Any], None]) -> Callable[[], None]:
        """Calls `fn(name, value)` after any setting changes by `set()`, `update()` or a reset (not for the values read from the file); returns the
        function that stops it."""
        self._listeners.append(fn)

        def stop() -> None:
            if fn in self._listeners:
                self._listeners.remove(fn)
        return stop

    def reset(self, name: str) -> None:
        """Puts the setting `name` back to its default."""
        if name not in self._signals:
            raise ValueError(f"no setting {name!r}; there are {', '.join(self._signals) or 'none'}")
        self._signals[name].set(copy.deepcopy(self._fields[name].default))

    def reset_all(self) -> None:
        """Puts every setting back to its default (its subscribers are told once)."""
        def each() -> None:
            for name in self._signals:
                self.reset(name)
        batch(each)
