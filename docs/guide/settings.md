# Preferences

`tess_ui.settings.Settings` keeps an app's preferences between runs: typed values with defaults, each one a `Signal`, in one TOML file. It does
not remember the window's size and place; `Remember` does that (see Window Options & the OS).

```python
from tess_ui.settings import Field, Settings

prefs = Settings("my-app", {
    "theme": Field("system", choices=("system", "light", "dark")),
    "font_size": Field(14, min=8, max=32),
    "recent": Field([], type=list[str]),
    "wrap": True,
})

prefs.font_size.set(16)
prefs.wrap.get()
```

`App.settings(name, fields, ...)` makes the same store tied to the app's window clock, and writes what is pending when the window closes or `run()` returns.

## Fields

A bare value is a field of that value's type (`bool`, `int`, `float`, `str`, `list` or `dict`). `Field(default, type=, min=, max=, choices=)` adds the
rest: `type` may be `list[str]`, `list[int]`, `dict[str, float]` and so on; `min` and `max` bound a number (inclusive); `choices` lists the allowed values.
A default that does not fit its own field is a `ValueError` at declaration.

Each field is an attribute of the store and a `Signal`, so a ViewModel can hand it to a view:

```python
class Main(ViewModel):
    def __init__(self):
        self.font_size = prefs.font_size
```

A value is checked when it is read from the file and when it is set. The only conversion is between `int` and `float`: a `float` field takes an `int`,
an `int` field takes a whole `float`; a `bool` is never a number. `set()` of a value that does not fit raises `ValueError` naming the setting and leaves the
old value. A stored value that does not fit is replaced by the default, with one log line. Replace a list or a dict (`prefs.recent.set([...])`); changing
the one the signal holds in place is not seen, so it is neither notified nor saved.

```python
prefs.on_change(lambda name, value: print(name, value))   # any change by set(), update() or a reset; returns a function that stops it
prefs.reset("wrap")
prefs.reset_all()
```

## The file

The file is `$XDG_CONFIG_HOME/<app_name>/settings.toml` (`~/.config` when it is not set; `%APPDATA%` on Windows, `~/Library/Application Support` on macOS).
`path=` puts it elsewhere; tests give a path in a temporary directory so no home is touched.

* A change is written `debounce_ms` (500) after the last change, counted on the engine clock of `window=` (so `window.advance` moves it, and a window that sleeps
  does not write). With no window, a change is written by `flush()` or `close()` only. `flush()` writes now and returns whether the file is up to date;
  `close()` flushes and stops the timer.
* The write goes to a temporary file in the same directory and is renamed over the file: a crash leaves the old file or the new one, never half of one.
  A write that fails (a full disk, a read-only directory) is logged, and tried again at the next flush.
* Keys the app does not declare are kept as they were, so a newer or an older version of the app does not lose the other's settings.
* A file that is not valid TOML is moved to `settings.toml.bad` with one log line, and the defaults are used; the next write makes a new file.
* A store nobody changed writes no file.

## Migrating an older file

The store has a `version` (1 by default), stored as `_version`. When a file is older, `migrate` maps each old version to a function
`fn(data) -> data` that works on the file's raw dict before the fields are checked, and they run in order:

```python
def v1_to_v2(data):
    data["font_size"] = data.pop("size", 14)
    return data

prefs = Settings("my-app", {"font_size": 14}, version=2, migrate={1: v1_to_v2})
```

A file stored without `_version` is version 1. The migrated file is written at the next flush. A migration that raises sets the file aside as
`settings.toml.bad`, as for a file that cannot be read. A file from a newer version keeps its version.

## The writer

`tess_ui.settings.write(data)` is the small TOML writer behind it, with no dependency; `tomllib` reads. It writes `bool`, `int`, `float` (`inf`, `-inf` and `nan`
included), `str` (as a basic string: quotes, backslashes, newlines and control characters escaped, everything else as it is), lists (one line each),
and dicts: a table at the top, `[a.b]` below it, an inline table inside a list. A key that is not bare is quoted. `tomllib.loads(write(data))` is `data`.
Anything else (`None`, a set) is a `TypeError`.
