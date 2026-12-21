# Design: an app preferences store (gap-list UI-14), one page

## Facts on main
`windowstate` remembers window geometry only. The config app has its own `Settings` class (apps/shell_config). No framework-level typed settings with change signals; every app writes its own JSON/TOML.

## Proposal: `tess_ui.settings.Settings`
1. Declaration (typed, with defaults) then use:
   `prefs = Settings("my-app", {"theme": "system", "font_size": Field(14, min=8, max=32), "recent": Field([], type=list[str]), "wrap": True})`
   Values are `Signal`s: `prefs.wrap.get()`, `prefs.wrap.set(False)`; bindable in views (`<| prefs.font_size |>` via a ViewModel attribute, same as any Signal).
2. Storage: one TOML file `$XDG_CONFIG_HOME/<app>/settings.toml` (JSON if TOML writing is unavailable: stdlib reads TOML, writes need a tiny writer: dependency-free for flat/list values); written atomically (temp + rename), debounced ~500 ms after the last change on the engine clock, flushed on app close. Unknown keys are kept (round trip), invalid values fall back to the default with one log line.
3. Migrations: `Settings(..., version=2, migrate={1: fn})` runs `fn(dict) -> dict` for each older stored version; the version is stored under `_version`.
4. Reset: `prefs.reset(name)` / `prefs.reset_all()`; `prefs.on_change(fn)` for any change.
5. Tests/CI: `Settings(..., path=tmp)` injects the file; no real home touched.
6. Docs: guide page `settings.md`. Not in scope: GSettings/dconf, per-window state (windowstate stays), sync, schema export.

## PR plan
One PR: settings.py, tests, guide. Config app adoption is separate and optional.
