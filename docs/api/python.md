# Python API Reference

Every public class, function and constant, with its signature and what it does. This page is written from the code by `tools/generate_api_docs.py`, so it can't fall behind it.

## Contents

- [App](#app): The entry point: screens, one window, the loop.
- [Actions](#actions): Named actions with a label, shortcut, enabled and checked state, and the key listener that runs them.
- [Undo and redo](#undo-and-redo): An undo stack for one document: steps, groups, coalescing, a clean point and the undo and redo actions.
- [Printing and PDF export](#printing-and-pdf-export): What a window draws as pages of a PDF (a raster for each page), the page layout and pagination as plain code, and the desktop's print dialog.
- [Rich text documents](#rich-text-documents): A text with marks (bold, italic, underline, strikethrough, color, link) on ranges of it: edits that move the marks, runs and spans for a view, JSON and Markdown.
- [Pictures in rich text](#pictures-in-rich-text): The picture store of a `RichEditor` (`FolderImages`), the limits on what is loaded and what the engine's text input is given.
- [Forms](#forms): Form state for a ViewModel: fields with touched and dirty flags and errors, validators (sync and async), groups and a submit that waits for the checks.
- [Settings](#settings): An app's preferences: typed values with defaults and change signals, kept in one TOML file.
- [Notifications](#notifications): Desktop notifications through the freedesktop.org service: `App.notify`, the handle, the notifier and its connection.
- [Single instance](#single-instance): One running copy of an app: the lock, the socket, and the second start that hands its command line to the first.
- [Tray icon](#tray-icon): A tray icon (StatusNotifierItem) with a tooltip, a menu and click callbacks: `App.tray`, the handle and the menu entries.
- [Portals](#portals): Desktop portals: the file chooser, open a URI or folder, pick a color, screenshot, and the file dialog calls that use the portal or the toolkit's own dialog.
- [Inspector](#inspector): A read-only view of a running app's node tree: view ids, widgets, source lines, pick and damage.
- [Reactivity](#reactivity): Signals, computed values, effects and the ViewModel base class.
- [Views](#views): A built view: a spec of nodes, reconciled and wired.
- [Projects](#projects): A project's files, found by name.
- [Themes](#themes): A resolved MD3 theme, read from code.
- [Tokens](#tokens): MD3's colour, type, shape and motion tokens.
- [Widgets](#widgets): One function per MD3 widget, called against a window.
- [Controls](#controls): MD3's stateful controls.
- [Overlays](#overlays): Dialogs, menus, snackbars, tooltips, sheets, drawers.
- [File dialog](#file-dialog): Opening the file dialog from Python and hearing the paths.
- [File browser](#file-browser): The file dialog's state and rules, with no window.
- [File system](#file-system): The disk as the file dialog sees it, which a test can swap.
- [Icon browser](#icon-browser): The icon picker's list, search and cursor, with no window.
- [Font families](#font-families): The installed font families the font list shows, and the provider that can be swapped.
- [Font browser](#font-browser): The font list's search and cursor, with no window.
- [Key chords](#key-chords): Key chords as text, `Ctrl+Alt+Shift+Meta+Key`.
- [List editor](#list-editor): The list editor's items and edits, with no window.
- [Combo box](#combo-box): The combo box's options, text, list and keys, with no window.
- [Charts](#charts): The core of the charts, with no window: nice ticks, scales, the geometry of lines, areas, bars and gauges, decimation, descriptions and the series palette.
- [Command palette](#command-palette): The command palette's commands, matching, ranking, rows and keys, with no window.
- [Code editor](#code-editor): The code editor's syntax: the colors and the foldable blocks of a text, with no window.
- [Date range picker](#date-range-picker): The date range picker's selection, limits, keys, calendar cells and typed checks, with no window.
- [Token list](#token-list): The token button's tokens, search and cursor, with no window.
- [Docking](#docking): Panels the user can drag between zones.
- [Interaction](#interaction): State layer, ripple and focus ring.
- [Accessibility](#accessibility): What a node tells assistive technology.
- [Bindings](#bindings): The `{{ expression }}` language.
- [Fonts](#fonts): Registering font files.
- [Icons](#icons): The built-in icon set.
- [Translation](#translation): `T(...)`, gettext catalogs and the locale: the words of a view in the language of the user.
- [Translator tools](#translator-tools): Collect the words of a project into a template, start and merge a language's `.po`, check it and compile it to a `.mo`: `python -m tess_ui.i18n`.
- [Logging](#logging): Tesserae's log format.
- [Spec loading](#spec-loading): Reading, expanding and watching view files.

## App

`tess_ui.app`: The entry point: screens, one window, the loop.

### `App`

```python
class App(
    width: int | None = None,
    height: int | None = None,
    title: str | None = None,
    *,
    theme_seed: tuple[int, int, int, int] | None = None,
    dark: bool | str | None = None,
    density: str | None = None,
    direction: str | None = None,
    locale: str | None = None,
    domain: str | None = None,
    locale_dir: str | Path | None = None,
    resizable: bool | None = None,
    start_position: str | None = None,
    theme_store: str | Path | None = None,
    default_theme: str | Path | None = None,
    default_theme_spec: dict[str, Any] | None = None,
    custom_theme: str | Path | None = None,
    custom_theme_spec: dict[str, Any] | None = None,
    stylesheet: str | Path | None = None,
    stylesheet_spec: dict[str, Any] | None = None,
    state: Any = None,
    root: str | Path | None = None,
    search: Any = (),
    recursive: bool = False,
    borderless: bool = False,
    resize_border: int | None = None,
    min_width: int = 0,
    min_height: int = 0,
    fullscreen: bool = False,
    system_menu: bool = False,
    icon: str | Path | None = None,
    window_border: bool = True,
    dpi_scaling: bool = True,
    present_mode: str = 'vsync',
    transparent: bool = False,
    blur_behind: bool = False,
    click_through: bool = False,
    glyph_cache: bool = False,
    system_fonts: bool = False,
    reduced_motion: bool | str = 'system',
    high_contrast: bool | str = 'system',
    transition: str = 'none',
    ripple: str = 'nodes',
    focus_ring: str = 'solid',
    single_instance: str | None = None,
    runtime_dir: str | Path | None = None,
    native_dialogs: bool | str = 'auto',
    native_notifications: bool | str = 'auto'
) -> None
```

`width`/`height`/`title` describe the one real `Window` this `App` opens the first time `show()` is called -- every registered view is shown inside that same window, at whatever size it already is, not its own independent size (matching `Window.show_view`'s own real, stated scope: only the *currently* active view's `width`/ `height` are kept in sync with the window).

- `back() -> bool`: Shows the history's previous entry, calling its ViewModel's `on_navigated` with that entry's params.
- `bind(target: Any = None, *, factory: Any = None, views: Any = None) -> None`: Serves named views with a ViewModel: `bind(DataViewModel)` makes the one instance when its first view opens, `bind(instance)` uses yours, `bind(factory=DataViewModel)` makes one per view instance.
- `blur_behind` *(property)*: Whether the compositor blurs what is behind a see-through window (Wayland with KDE, macOS; ignored elsewhere).
- `borderless` *(property)*: Whether the OS window has no title bar and borders of its own: the app draws its own, with a `TitleBar` (on macOS the title bar stays, transparent, with the traffic lights).
- `check() -> list[str]`: Problems between the views opened with `open_view` and their ViewModels (names, actions and `expects:`), and ViewModels that serve a view none of them has.
- `choose_file(title: str = '', *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = '', current_folder: str | Path | None = None, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle`: Asks for a file to open with the dialog `native_dialogs` picks (the desktop portal's, or the in-framework `FileDialog`, opened over the window) and calls `on_result(Result)` with the chosen files as `paths` and `uris`, `on_cancel()` when the person closes it, and `on_error(reason)` (`"unavailable"` or `"failed"`) when the portal gives no answer; the in-framework dialog is what `"auto"` falls back to when there is no portal.
- `choose_folder(title: str = '', *, multiple: bool = False, accept_label: str = '', current_folder: str | Path | None = None, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle`: Asks for a folder, as `choose_file` does.
- `click_through` *(property)*: Whether the whole window ignores the pointer, so clicks reach what is behind it.
- `close() -> None`: Closes the window as the user's close would: `close_requested` fires first, so an app's "save changes?" check still runs and can cancel it.
- `close_window(name: str) -> None`: Closes the window `name` as the user's close would.
- `current` *(property)*: The name last passed to `show()`, or `None` before the first real call -- lets a registered handler ask "which screen is this, anyway" without the app keeping its own separate bookkeeping.
- `dark` *(property)*: Whether the app is showing its dark scheme right now.
- `dark_mode` *(property)*: `"system"` (following the OS), or the app's fixed `True`/`False`.
- `dpi_scaling` *(property)*: Whether the window lays out in logical pixels and draws at the display's scale (on by default), so it is sharp on a HiDPI screen.
- `enable_inspector() -> Any`: Shows the developer inspector: a window beside the app with the tree of this window's nodes, what is known of the one chosen, a search, a pick mode and a damage overlay, and the action `toggle_inspector` (Ctrl+Shift+I) that shows and hides it.
- `forward() -> bool`: Shows the entry `back()` left, if any.
- `frame_stats(reset: bool = False) -> dict[str, Any]`: What the window's frames cost: `frames`, `skipped`, `last` (the last frame's stage times in milliseconds) and `recent` (the last 240 frames: `fps`, and the mean, 95th percentile and maximum of the total and the CPU time).
- `fullscreen` *(property)*: Whether the window fills its monitor, borderless.
- `glyph_cache` *(property)*: Whether text is drawn from a glyph cache: about four times cheaper a label, with slightly different edge pixels.
- `guard(screen: str, check: Callable[[dict[str, Any]], Any]) -> None`: `check(params)` runs before the app goes to `screen` (by `navigate`, `navigate_to`, `back` or `forward`; `show` is a jump and skips it): `True` lets it in, `False` keeps the app where it is, and a route (a string) sends it there instead.
- `high_contrast` *(property)*: Whether the app uses MD3's highest-contrast colours: the user asked the OS for more contrast (or the app says so).
- `high_contrast_mode` *(property)*: `"system"` (following the OS), or the app's fixed `True` or `False`.
- `inspector` *(property)*: The app's `tess_ui.inspector.Inspector`, the read-only view of its node tree for development.
- `inspector_panel` *(property)*: The `tess_ui.inspector_panel.InspectorPanel` once the inspector is enabled (`run(inspector=True)`, `TESS_UI_INSPECTOR=1` or `enable_inspector()`), else `None`.
- `location` *(property)*: The screen showing, as a route string (for saving where the user was): from the first route of its screen that reads its params back exactly, or `None` if none does.
- `maximize() -> None`: Maximizes the window (before `run()`, it opens maximized).
- `min_height` *(property)*: The shortest the user can resize the window to (0 for no limit).
- `min_width` *(property)*: The narrowest the user can resize the window to (0 for no limit).
- `minimize() -> None`: Minimizes the window (before `run()`, it opens minimized).
- `native_dialogs` *(property)*: Which file dialog `choose_file`, `save_file_dialog` and `choose_folder` open: `"auto"` (the portal's inside a Flatpak or a Snap, the in-framework `FileDialog` elsewhere), `True` (always the portal's) or `False` (always the in-framework one).
- `native_notifications` *(property)*: Which service `notify` talks to: `"auto"` (the portal inside a Flatpak or a Snap when it answers, `org.freedesktop.Notifications` otherwise), `True` (always the portal) or `False` (always the freedesktop service).
- `navigate(name: str, **params: Any) -> Window`: Shows the screen registered under `name` as a step in the history : `back()` returns from it.
- `navigate_to(route: str) -> Window`: Navigates to the screen the first matching route names, with the params it reads from `route` (a deep link, say `"notes/42"`).
- `navigate_with(name: str, *, transition: str, origin: Any = None, params: dict[str, Any] | None = None) -> Window`: `navigate(name, **params)` with this `transition` instead of the app's.
- `notification_capabilities() -> frozenset[str]`: What the notification service can do, as its names (`"body"`, `"actions"`, `"body-markup"`, `"persistence"`, ...), so an app can leave out what the desktop does not show; an empty set when there is no service.
- `notifier` *(property)*: The app's `tess_ui.notify.Notifier`, made on first use: it sends as the app's title, calls the notification service from a worker thread and runs the callbacks on the event-loop thread.
- `notify(summary: str, body: str = '', *, icon: str = '', urgency: str = 'normal', timeout_ms: int = -1, actions: Any = (), replace: Notification | int | None = None, on_action: Callable[[str], None] | None = None, on_close: Callable[[str], None] | None = None, transient: bool = False, key: str = '') -> Notification`: Shows a desktop notification through the freedesktop.org notification service or the Notification portal (`native_notifications` says which) and returns its handle (`id`, `update`, `close`, the `closed` signal).
- `of(view: Any) -> 'App | None'`: The live app whose window `view` (a view, a component, or a window) is on, or `None`: for a ViewModel's constructor, before `super().__init__(view)` gives it `self.app`.
- `on_activate(fn: Callable[[list[str]], Any]) -> Callable[[list[str]], Any]`: Sets what happens in this, the first, instance when a later start hands over its command line (`App(single_instance=...)`): `fn(args)` gets that start's `sys.argv[1:]`, on the event-loop thread.
- `on_file_drop(handler: Any) -> None`: Calls `handler(event)` when files are dropped anywhere on the window (`event.paths`); `None` stops it.
- `on_open(fn: Callable[[list[str]], Any]) -> Callable[[list[str]], Any]`: Sets what happens in the first instance for the files and URIs of a later start's command line: `fn(items)` gets the arguments that are a URI (`scheme://...`, as given) or an existing path (absolute, a relative one read against the folder that start came from), after `on_activate` has run; it is not called when there are none.
- `open_view(view: str | Path, name: str | None = None) -> Any`: Opens a view written with `widget:` nodes against the ViewModel that serves its name, and registers it under `name` (default: its root `name:`, else its file's name) for `show(name)`.
- `open_window(view: str | Path, name: str | None = None, *, parent: Any = None, modal: bool = False, center: bool = True) -> Any`: Opens `view` (a path or a name in the project, as `open_view` takes) in a new OS window and returns its `AppWindow`.
- `platform` *(property)*: `"windows"`, `"macos"`, `"wayland"` or `"x11"`.
- `portal` *(property)*: The app's `tess_ui.portal.Portal`, made on first use: the desktop portals' file chooser (`open_file`, `save_file`, `select_folder`), `open_uri`, `open_directory`, `pick_color` and `screenshot`, and `available(name)`.
- `portal_parent(window: Any = None) -> str`: The `parent=` string of a direct `app.portal` call, so that the portal's dialog belongs to a window: the main one, or `window`, an `AppWindow` from `open_window`.
- `present_mode` *(property)*: How frames are paced: `"vsync"` (one a display refresh, the default: an animating window uses a few percent of a core) or `"low_latency"` (the newest frame at once, and a whole core while something animates).
- `print_window(setup: Any = None, *, title: str = '', nodes: Iterable[Any] | None = None, window: Any = None, light: bool = True, on_done: Callable[[], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, **options: Any) -> Any`: Prints what the main window draws, or `window` (an `AppWindow` from `open_window`), or `nodes` of that window (a page each): a PDF made in a temporary folder (see `tess_ui.printing`) is sent to the desktop's print dialog, and the folder is removed when the dialog has answered.
- `profile_nodes` *(property)*: Whether each node's drawing time is measured, so `frame_stats()["profile"]` says where it went.
- `reduced_motion` *(property)*: Whether the app is to reduce motion: the user asked the OS for it (or the app says so).
- `reduced_motion_mode` *(property)*: `"system"` (following the OS), or the app's fixed `True` or `False`.
- `register(name: str, view: Any, viewmodel: Any) -> None`: Registers `view` (already loaded) and its already-`_attach`ed `viewmodel` (e.g. `FooViewModel(view)`) under `name`, for a later `show(name)` to display.
- `remember_window(key: str) -> None`: Puts the window back as it was left under `key` (see `tess_ui.windowstate`) and keeps the file up to date as it changes: its size and, where the platform gives one, its place, while it is not maximized or fullscreen, and whether it is maximized.
- `resizable` *(property)*: Whether the user can resize the window (`Resizable` in the `Window` block, `App(resizable=)`).
- `resize_border` *(property)*: How many pixels along each edge resize a borderless window (`tess_re` turns it off while maximized or fullscreen, and on macOS).
- `restore() -> None`: Restores the window from maximized or minimized.
- `route(pattern: str, name: str) -> None`: Adds a route: a pattern like `"notes/{id}"` for the screen registered (now or later) under `name`.
- `run(max_frames: int | None = None, *, hot_reload: bool | None = None, keepalive: bool | float = False, inspector: bool | None = None) -> None`: The one blocking call -- opens the real `Window` and runs `tess_re`'s own real render loop, showing the screen `show()` made current and any nodes added to `app.window.root` by calls.
- `save_file_dialog(title: str = '', *, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = '', current_folder: str | Path | None = None, current_name: str = '', on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle`: Asks for a file name to save under, as `choose_file` does; `current_name` is the name it starts with.
- `scale_factor` *(property)*: The display's scale (2.0 on a 2x screen); 1.0 until the window opens.
- `screen(name: str) -> tuple[Any, Any]`: The `(view, viewmodel)` registered under `name` -- by `register`, `load` or an embedded view; `viewmodel` is `None` for a view with none.
- `set_dark(dark: bool | str) -> None`: `True`/`False` fixes the app dark or light, re-theming every screen in place; `"system"` goes back to following the OS from its next switch.
- `set_density(level: str) -> None`: Changes the density of every view that follows the app's (`default`, `compact` or `dense`; `""` is the components' own Material sizes).
- `set_direction(value: str) -> None`: Changes the way text runs for the whole app: `ltr`, `rtl`, or `locale` (the direction of the locale's language, followed through `set_locale`; `auto` is its old name).
- `set_high_contrast(value: bool | str) -> None`: `True` or `False` fixes the app's contrast, re-theming every screen in place; `"system"` follows the OS.
- `set_icon(icon: str | Path | None) -> None`: The window's icon, from an image file (a PNG, best square), or `None` for none.
- `set_locale(name: str) -> None`: Changes the locale (`de`, `de_AT`, `de_AT.UTF-8`) the app's words are translated for; every bound `T(...)` runs again, and `app.locale` reads the change.
- `set_reduced_motion(value: bool | str) -> None`: `True` or `False` fixes the app's motion; `"system"` goes back to following the OS.
- `set_stylesheet_spec(stylesheet_spec: dict[str, Any] | None) -> None`: Replaces the app's default stylesheet in place: every view the app made is re-styled, and views built later use it too.
- `set_theme_seed(theme_seed: tuple[int, int, int, int] | None) -> None`: Changes the color the theme is made from, re-theming every screen in place (`None` for no seed: the baseline palette).
- `set_theme_specs(default_theme_spec: Any, custom_theme_spec: Any) -> None`: Re-themes the running app in place: every view the app made.
- `settings(name: str, fields: Any, **options: Any) -> Settings`: The app's preferences (`tess_ui.settings.Settings`, which takes the same `fields` and `version`, `migrate`, `path`, `debounce_ms`): its writes are timed on this window's clock, and what is pending is written when the window closes or `run()` returns.
- `show(name: str) -> Window`: Shows the view registered under `name` in the app's window: its root is attached, and the screen shown before it is detached (kept alive, with its state and bindings).
- `single_instance_primary` *(property)*: True unless the last `run()` found another instance holding the lock of `App(single_instance=...)`: then it is False, whether that instance took the command line (`run()` returned at once) or did not answer (this one ran as an ordinary second instance).
- `start_trace(path: str | Path) -> None`: Writes every frame drawn from now on to `path`, for ui.perfetto.dev or chrome://tracing, until `stop_trace()`.
- `stats_handle() -> Any`: An object any thread can read the frame stats from: `handle.read()` is `frame_stats()` without the profile.
- `stats_overlay` *(property)*: Whether a small readout of the frame rate and what a frame costs shows in the window's top right corner.
- `stop_trace() -> int`: Ends the trace `start_trace` began and returns how many frames it holds.
- `system_menu` *(property)*: Whether a secondary press on the title bar opens the OS's window menu (Windows, and Wayland compositors with one).
- `theme` *(property)*: The app's resolved theme (`tess_ui.Theme`): roles, component shape and elevation, typography, and motion tokens.
- `thread_handle() -> Any`: `tess_re`'s thread-safe `LoopHandle` for this app: the one object that may cross threads.
- `toggle_maximized() -> None`: Maximizes the window, or restores it if it's maximized: a title bar's maximize button.
- `transition` *(property)*: How `navigate`, `back` and `forward` change screens: `none` (the default, a swap), `fade_through`, `shared_axis_x`, `shared_axis_y`, `shared_axis_z` or `container_transform` (see `tess_ui.screen_transition`).
- `transparent` *(property)*: Whether the window was made see-through (`App(transparent=True)`); `transparent_active` says whether it took.
- `transparent_active` *(property)*: Whether the window really is see-through (the platform may not allow it); `None` until it opens.
- `tray(icon: str = '', title: str = '', tooltip: str = '', menu: Iterable[MenuItem] = (), *, on_activate: Callable[[int, int], Any] | None = None, on_secondary: Callable[[int, int], Any] | None = None, on_scroll: Callable[[int, str], Any] | None = None, category: str = 'ApplicationStatus', status: str = 'active', icon_pixmap: tuple[int, int, bytes] | None = None) -> Tray`: Puts an icon for the app in the desktop's tray (a StatusNotifierItem) and returns its handle (`set_icon`, `set_title`, `set_tooltip`, `set_status`, `set_menu`, `close`, the `visible` signal).
- `window` *(property)*: The app's one window (it exists from the start).
- `window_border` *(property)*: Whether a borderless window gets its 1 px border (on by default): around the window, in the theme's `outline_variant`, a node of class `window_border` a theme or stylesheet can restyle.
- `window_of(name: str) -> Any`: The `AppWindow` named `name`.
- `window_problems` *(property)*: What is wrong with the root `Window` block as it was last read: one line per value that is not allowed (the window kept the value it had) and per size written both as a key and in `Style`.
- `windows` *(property)*: The app's other windows by name (not the main one, `app.window`).

## Actions

`tess_ui.actions`: Named actions with a label, shortcut, enabled and checked state, and the key listener that runs them.

### `Action`

```python
class Action(
    name: str,
    label: str,
    shortcut: str = '',
    icon: str = '',
    description: str = '',
    enabled: bool = True,
    checked: bool | None = None,
    handler: Callable[..., Any] | None = None
) -> None
```

A command by name. `shortcut` is a key chord as text (`"Ctrl+S"`, any way `key_chords.normalise` reads) and is kept in its canonical form; `""` is none.

### `ActionTable`

```python
class ActionTable() -> None
```

The actions of an app or a window, by name.

- `add(action: Action | None = None, **kwargs: Any) -> Action`: Adds `action`, or one made from `kwargs` (`name`, `label`, ...).
- `attach(target: Any, listeners: Listeners | None = None, root: Any = None) -> None`: Listens at the root of `target`'s window (an `App`, or a window) for key presses that match an enabled action, and invokes it.
- `detach() -> None`: Stops listening to the window.
- `enable(name: str, enabled: bool = True) -> None`: Enables or disables the action `name`.
- `get(name: str) -> Action`: The action called `name`; `KeyError` naming it when there is none.
- `invoke(name: str) -> bool`: Runs the action `name`.
- `match(key: str, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> Action | None`: The enabled action whose shortcut is the press of `key` (the engine's key name) with those modifiers, or `None`.
- `press(key: str, *, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> bool`: Invokes the enabled action whose chord is this press and says whether there was one.
- `set_checked(name: str, checked: bool) -> None`: Sets the checked state of the toggle action `name` (the handler is not called).

## Undo and redo

`tess_ui.history`: An undo stack for one document: steps, groups, coalescing, a clean point and the undo and redo actions.

### `Command`

```python
class Command(label: str, do: Callable[[], Any], undo: Callable[[], Any]) -> None
```

One undoable step: `do` makes the change (and runs again on redo), `undo` takes it back.

### `UndoStack`

```python
class UndoStack(max_depth: int = 200, clock: Callable[[], float] | None = None) -> None
```

A stack of `Command`s with redo, grouping, coalescing and a clean point. `max_depth` steps are kept (the oldest is dropped first); `clock` returns milliseconds.

- `clear() -> None`: Forgets every step, undone or not.
- `group(label: str) -> Iterator[None]`: Collects the commands run inside the block into one step called `label`; see the module text.
- `install(actions: Any, *, undo_shortcut: str = 'Ctrl+Z', redo_shortcut: str = 'Ctrl+Shift+Z', redo_alt_shortcut: str = 'Ctrl+Y') -> None`: Adds the actions `undo` and `redo` to the `ActionTable` `actions`, with those chords (`""` for none).
- `mark_clean() -> None`: Says the document is saved as it is: `dirty` is false until something changes, and true again after undoing past this point.
- `redo() -> bool`: Does the newest undone step again and says whether there was one.
- `run(label: str, do: Callable[[], Any], undo: Callable[[], Any], *, merge_key: str | None = None, merge_ms: float = 800) -> None`: Calls `do()` and keeps the command as the newest step (redo is cleared).
- `undo() -> bool`: Takes back the newest step and says whether there was one.

## Printing and PDF export

`tess_ui.printing`: What a window draws as pages of a PDF (a raster for each page), the page layout and pagination as plain code, and the desktop's print dialog.

### `Box`

```python
class Box(
    x: ForwardRef('float'),
    y: ForwardRef('float'),
    width: ForwardRef('float'),
    height: ForwardRef('float')
)
```

A rectangle on a page, in points from its top left corner.

### `PageSetup`

```python
class PageSetup(
    size: str | tuple[float, float] = 'A4',
    orientation: str = 'portrait',
    margin: float | tuple[float, float, float, float] = 36.0,
    header: str = '',
    footer: str = '',
    font_size: float = 9.0,
    fit: str = 'width'
) -> None
```

The paper and what goes on it. `size` is a name of `PAGE_SIZES` or a `(width, height)` in points, portrait; `orientation` is `"portrait"` or `"landscape"`; `margin` is one number or `(top, right, bottom, left)`, in points (36 is half an inch).

- `bands` *(property)*: The height the header and the footer take together, in points.
- `body` *(property)*: Where the content goes: the page inside its margins and the bands.
- `footer_band` *(property)*: Where the footer text goes: a band the width of the body just above the bottom margin (no height without a footer).
- `header_band` *(property)*: Where the header text goes: a band the width of the body at the top margin (no height without a header).
- `margins` *(property)*: `(top, right, bottom, left)` in points.
- `page_size` *(property)*: The paper's `(width, height)` in points, turned by the orientation.
- `portal_page_setup() -> dict[str, Any]`: This setup as the print portal names a page setup: `Width` and `Height` of the paper (portrait) and the four margins in millimeters, and `Orientation`.

### `PrintError`

```python
class PrintError
```

A print or export that cannot be done: a bad `PageSetup`, a picture that is empty, a window with no GPU. The message says what and how to put it right.

### `Raster`

```python
class Raster(rgba: ForwardRef('bytes'), width: ForwardRef('int'), height: ForwardRef('int'))
```

A picture: straight-alpha RGBA8 `rgba` bytes (`width * height * 4` of them, top row first), as `Window.snapshot` returns it.

### `RowPage`

```python
class RowPage(
    first: ForwardRef('int'),
    last: ForwardRef('int'),
    clipped: ForwardRef('bool') = False
)
```

The rows `first` up to `last` (not included) of a table, which fit one page; `clipped` is true for a row that is taller than a page and is cut.

### `Slice`

```python
class Slice(top: ForwardRef('int'), bottom: ForwardRef('int'))
```

The rows `top` up to `bottom` (not included) of a picture, in its pixels: what one page shows.

### `export_pdf`

```python
export_pdf(
    rasters: Sequence[Raster],
    path: str | os.PathLike[str],
    setup: PageSetup | None = None,
    *,
    title: str = '',
    dpi: int = 150,
    font: str | None = None,
    breaks: Sequence[Iterable[int]] | None = None,
    whole: Sequence[bool] | None = None
) -> Path
```

`render_pages` and `write_pdf` in one call: the PDF of the pictures, at `path`.

### `export_window`

```python
export_window(
    window: Any,
    path: str | os.PathLike[str],
    setup: PageSetup | None = None,
    *,
    nodes: Iterable[Any] | None = None,
    title: str = '',
    dpi: int = 150,
    scale: float = 2.0,
    font: str | None = None
) -> Path
```

Writes what `window` draws as a PDF: one picture of the whole window, or one for each of `nodes` (each starts a page, so an app lays out its pages as nodes). The window must be showing what is to print when this is called.

### `paginate_rows`

```python
paginate_rows(
    heights: Sequence[float],
    available: float,
    *,
    header: float = 0.0
) -> list[RowPage]
```

Which rows of a table go on which page: `heights` are the rows' heights, `available` the height of a page's body and `header` the height of a header row that is repeated at the top of every page (it is not one of `heights`). A row is never split: a page takes rows until the next does not fit.

### `has_pages`

```python
has_pages(window: Any) -> bool
```

Whether the engine of `window` can cut a node into pages (`Window.snapshot_pages`, and `Window.snapshot` of a node) and not only take a picture of the window. When it cannot, printing works as it always did: a node is cut out of the window's picture.

### `print_pdf`

```python
print_pdf(
    portal: Portal,
    path: str | os.PathLike[str],
    title: str = '',
    *,
    setup: PageSetup | None = None,
    on_done: Callable[[], Any] | None = None,
    on_cancel: Callable[[], Any] | None = None,
    on_error: Callable[[str], Any] | None = None,
    parent: str = ''
) -> Any
```

Sends the PDF at `path` to the desktop's print dialog: the person chooses the printer and the settings (`setup` seeds the page setup), then the job is handed to the desktop. `on_done()` says the job was handed over (not that it printed), `on_cancel()` that the person closed the dialog, `on_error(reason)` that there is no portal (`"unavailable"`) or it failed (`"failed"`).

### `print_window`

```python
print_window(
    app: App,
    setup: PageSetup | None = None,
    *,
    title: str = '',
    nodes: Iterable[Any] | None = None,
    window: Any = None,
    light: bool = True,
    dpi: int = 150,
    scale: float = 2.0,
    font: str | None = None,
    on_done: Callable[[], Any] | None = None,
    on_cancel: Callable[[], Any] | None = None,
    on_error: Callable[[str], Any] | None = None
) -> Any
```

Exports what the app's window draws (or `nodes` of it) to a PDF in a temporary folder and opens the desktop's print dialog for it; the folder is removed when the dialog has answered. `window` is an `AppWindow` from `App.open_window` to print instead of the main one (the nodes are then its), and the dialog belongs to it.

### `render_pages`

```python
render_pages(
    rasters: Sequence[Raster],
    setup: PageSetup | None = None,
    *,
    title: str = '',
    dpi: int = 150,
    font: str | None = None,
    breaks: Sequence[Iterable[int]] | None = None,
    whole: Sequence[bool] | None = None
) -> list[Image.Image]
```

The pages, as RGB pictures: every picture of `rasters` starts a new page and runs on over as many as `setup.fit` needs, each page with its header and footer (the `{pages}` of them counts all). `dpi` is the pixels for an inch of paper; `font` the path of a TrueType file for the header and footer (the default has Latin letters only); `breaks` one iterable of cut rows for each picture; `whole` says for each picture that it is already one page (what `snapshot_page_rasters` gives), so it is not cut again and is scaled to fit the body whatever `setup.fit` is.

### `slices`

```python
slices(
    width: int,
    height: int,
    setup: PageSetup,
    *,
    breaks: Iterable[int] = ()
) -> list[Slice]
```

Where a picture of `width` x `height` pixels is cut into pages. With `fit="width"` each page shows as many rows as the body holds at the scale that fits the picture's width, and with `fit="page"` there is one page.

### `snapshot_page_rasters`

```python
snapshot_page_rasters(
    window: Any,
    node: Any,
    setup: PageSetup | None = None,
    *,
    scale: float = 2.0
) -> list[Raster]
```

The pictures of `node` as pages of `setup`: the engine cuts the node (`Window.snapshot_pages`) into pages as tall as a body holds at the scale that fits the node's width, and ends a page between blocks (a paragraph or a card is not sliced through) where it can. Needs an engine that has `has_pages` (`PrintError` otherwise); a node with no width is a `PrintError`.

### `snapshot_raster`

```python
snapshot_raster(window: Any, node: Any = None, *, scale: float = 2.0) -> Raster
```

A picture of what `window` draws (`Window.snapshot`, which needs no display but does need a GPU), or of `node`. `scale` multiplies logical pixels into the picture's pixels: 2 is about 150 dpi for a window of 96 dpi interface pixels.

### `write_pdf`

```python
write_pdf(
    path: str | os.PathLike[str],
    pages: Sequence[Image.Image],
    *,
    title: str = '',
    dpi: int = 150
) -> Path
```

Writes `pages` (the pictures of `render_pages`) as a PDF at `path`, one picture to a page, and returns the path. An unwritable path is a `PrintError`.

**Constants**

- `PAGE_SIZES` = `dict of 5`

## Rich text documents

`tess_ui.richtext_model`: A text with marks (bold, italic, underline, strikethrough, color, link) on ranges of it: edits that move the marks, runs and spans for a view, JSON and Markdown.

### `Image`

```python
class Image(
    source: str,
    alt: str,
    width: float | None = None,
    height: float | None = None
) -> None
```

A picture in a doc. `source` is a relative path or an `app:name` (`image_source_check`); `alt` describes it for people who cannot see it (not blank, no line break, no U+FFFC); `width` and `height` are logical pixels, numbers above 0, or `None` (the picture's own width, and a height that follows its shape).

- `from_dict(data: Any) -> Image`: The image of `to_dict`.
- `to_dict() -> dict[str, Any]`: `{"source": ..., "alt": ...}`, with `width` and `height` when they are set.

### `Marks`

```python
class Marks(
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    strike: bool = False,
    color: str | None = None,
    link: str | None = None,
    size: float | None = None,
    family: str | None = None
) -> None
```

The marks of a piece of text. `color` is a theme role or a CSS color, `link` an `http`, `https` or `mailto` address or an `app:name` link (`link_check`; the edges are trimmed, anything else is a `ValueError`) and `family` a font family; each is a non-empty text or `None`.

- `from_dict(data: Any) -> Marks`: The marks of `to_dict`.
- `to_dict() -> dict[str, Any]`: Only the marks that are set: `{"bold": True, "link": "terms"}`.
- `with_(**changes: Any) -> Marks`: These marks with `changes` made (`bold=True`, `color=None`, ...).

### `RichDoc`

```python
class RichDoc(
    text: str = '',
    marks: Iterable[tuple[int, int, Marks]] = (),
    lists: Iterable[tuple[int, str] | tuple[int, str, int]] = (),
    headings: Iterable[tuple[int, int]] = (),
    images: Iterable[tuple[int, Image]] = (),
    code: Iterable[int] = (),
    quotes: Iterable[int] = ()
) -> None
```

A text with marks on ranges of it. `marks` are `(start, end, Marks)` in characters: any order, inside the text, not empty, not overlapping (adjacent is fine); plain ones are dropped.

- `assign(other: RichDoc) -> bool`: Makes this doc the same as `other`: one step of `version`, none when it already is.
- `clear_marks(start: int, end: int) -> bool`: Takes every mark off the range.
- `copy() -> RichDoc`: A doc with the same text, marks and images (and a `version` of its own).
- `edit_from(new_text: str, *, caret: int | None = None, marks: Marks | None = None) -> tuple[int, int, int]`: Makes the doc's text `new_text`, for a field that reports only its new text: the edit is what lies between the common start and the common end of the two texts.
- `formats` *(property)*: The whole format of each paragraph: `lists` and the headings as `"h1"`, `"h2"` and `"h3"` (what `set_format` takes back).
- `from_dict(data: Any) -> RichDoc`: The doc of `to_dict`.
- `from_json(text: str) -> RichDoc`: The doc of `to_json`; bad JSON is a `ValueError` too.
- `from_markdown(text: str) -> RichDoc`: The doc of Markdown with `**bold**`, `*italic*` or `_italic_`, `~~strike~~`, `[text](href)`, `![alt](source)` (an image, when the alt is not blank and `image_source_check` takes the source; `%20` and `%25` in it are read as a space and `%`), backslash escapes, list items (a line that starts `- `, `+ `, `* ` or `1.
- `has(start: int, end: int, name: str) -> bool`: Whether every character of the (not empty) range has the mark `name`: a flag set, or a `color`, `link`, `size` or `family` set.
- `has_list_items` *(property)*: Whether any paragraph is a list item (what `list_items` says, without building the tuple).
- `heading_at(pos: int) -> int`: The heading level (1 to 3) of the paragraph a caret at `pos` is in, 0 when it is no heading.
- `heading_items` *(property)*: `(paragraph, level)` of each heading (the `headings` argument of the constructor).
- `headings` *(property)*: The heading level of each paragraph, in order: 0 for a paragraph that is no heading, else 1 to 3.
- `image_at(pos: int) -> Image | None`: The image of the character at `pos`, or `None`.
- `images` *(property)*: `(position, Image)` of each image, in order (the `images` argument of the constructor).
- `indent(start: int, end: int, delta: int) -> bool`: Moves every list item the range touches `delta` levels (1 deeper, -1 shallower; a paragraph that is no item is left alone).
- `insert_image(pos: int, image: Image) -> bool`: Inserts U+FFFC with `image` at `pos`, as one step of `version`; it takes the marks typed text would (`replace`).
- `level_at(pos: int) -> int`: The level of the list item a caret at `pos` is in (0 for a paragraph that is no list item).
- `levels` *(property)*: The level of each paragraph, in order: 0 to `LIST_LEVEL_MAX` for a list item (0 is the outermost), 0 for any other paragraph.
- `list_at(pos: int) -> str | None`: The list format of the paragraph a caret at `pos` is in.
- `list_items` *(property)*: `(paragraph, kind)` of each paragraph that is a list item (the `lists` argument of the constructor).
- `list_numbers() -> list[int]`: The number each paragraph shows: its place in a run of numbered items of its own level that follow each other (1 for the first), 0 for a paragraph that is not numbered.
- `lists` *(property)*: The list format of each paragraph, in order: `None`, `"bullet"` or `"number"` (`None` for a heading too).
- `marks` *(property)*: The marked ranges, `(start, end, Marks)`, in order, with equal neighbors joined; the plain text between them is left out.
- `marks_at(pos: int) -> Marks`: The marks of the character before `pos` (of the first character at 0; plain in an empty doc): the format at a caret.
- `marks_in(start: int, end: int) -> Marks`: What every character of the range has in common: a flag is true when it is true everywhere, `color`, `link`, `size` and `family` are kept when they are the same everywhere (else `None`).
- `paragraph_at(pos: int) -> int`: The paragraph (from 0) a caret at `pos` is in: a position right after a line feed is in the paragraph that line feed starts.
- `paragraph_range(index: int) -> tuple[int, int]`: `(start, end)` of paragraph `index` in characters, its line feed left out.
- `plain_text() -> str`: The text with each image's character replaced by its `alt`.
- `quote_at(pos: int) -> bool`: Whether the paragraph a caret at `pos` is in is in a quote.
- `quotes` *(property)*: Whether each paragraph is in a quote, in order.
- `replace(start: int, end: int, text: str | RichDoc, marks: Marks | None = None) -> bool`: Replaces the range with `text`.
- `runs() -> list[str | dict[str, Any]]`: The pieces of the text as the `Runs` of a `Text` take them: a plain piece is a `str`, a marked one a mapping with `text` and its `weight` (700), `italic`, `underline`, `strikethrough`, `color`, `link`, `font_size` and `font_family`; the text of a heading is bold and has the size of its level (`HEADING_SIZES`) unless a range has a size of its own, and code has `CODE_FAMILY`.
- `set_format(start: int, end: int, kind: str | None, level: int | None = None) -> bool`: Makes every paragraph the range touches a `kind` of `formats` (`None`, `"bullet"`, `"number"`, `"h1"`, `"h2"`, `"h3"` or `"code"`), whatever it was.
- `set_heading(start: int, end: int, level: int | None) -> bool`: Makes every paragraph the range touches (a caret touches one) a heading of `level` (1 to 3; a list item becomes a heading), or, for 0 or `None`, a plain paragraph when it is a heading (a list item is left as it is).
- `set_image(pos: int, image: Image) -> bool`: Replaces the image at `pos` (a new description or size).
- `set_level(start: int, end: int, level: int) -> bool`: Makes every list item the range touches level `level` (0 to `LIST_LEVEL_MAX`), lowered to what the item before it allows.
- `set_list(start: int, end: int, kind: str | None) -> bool`: Makes every paragraph the range touches (a caret touches one) a `kind` item (a heading becomes an item), or, for `None`, a plain paragraph when it is a list item (a heading is left as it is).
- `set_marks(start: int, end: int, **changes: Any) -> bool`: Sets marks on the range: a flag takes `True` or `False`, `color` and `family` a text, `link` an http, https or mailto address or an `app:name` link (`ValueError` for any other), `size` a number of pixels, or `None` to take them off.
- `set_quote(start: int, end: int, on: bool) -> bool`: Puts every paragraph the range touches (a caret touches one) in a quote, or takes it out.
- `slice(start: int, end: int) -> RichDoc`: A doc of the range, with its marks and images (to copy inside the app; the OS clipboard gets `.text`).
- `spans() -> list[list[Any]]`: `[start, end, style]` of each marked range, in characters, the style with the keys of a run (the shape of `Style_Spans`).
- `style_spans(color: Callable[[str], RGBA | None] | None = None, link_color: RGBA | None = None) -> list[tuple[int, int, dict[str, Any]]]`: The engine's `style_spans`: `(start, end, style)` in UTF-8 bytes, marked ranges only, in order, none empty, none overlapping.
- `text` *(property)*: The text.
- `to_dict() -> dict[str, Any]`: `{"version": 1, "text": ..., "marks": [[start, end, {"bold": true}], ...]}`: everything the doc holds.
- `to_json(indent: int | None = None) -> str`: `to_dict` as JSON text (non-ASCII kept as it is).
- `to_markdown() -> str`: The doc as Markdown: `**bold**`, `*italic*`, `~~strike~~`, `[text](href)`, an image as `![alt](source)` (its size has no Markdown), a list item as a line that starts `- ` or `1.
- `toggle(start: int, end: int, name: str) -> bool`: Sets the flag `name` (`bold`, `italic`, `underline`, `strike`) on the range, or clears it when every character already has it.

### `image_source_check`

```python
image_source_check(raw: Any) -> tuple[str | None, str]
```

The one rule for where an image comes from, used by `Image` (so by every way an image gets into a doc): `(source, "")` for an `app:name` source (the name rule of `app:` links; the scheme is folded to lower case) or a relative path with `/` separators, else `(None, why)` with `why` one of `empty`, `long`, `chars` (a control, zero-width or bidirectional character, a space other than the plain one, or a space at an end), `app_name`, `scheme` (`http:`, `data:`, `file:`, `C:` and any other), `absolute` (a leading `/`, so `//host` too), `backslash` or `parent` (a `..` segment). Nothing is opened or fetched.

### `list_marker`

```python
list_marker(kind: str, level: int, number: int = 1) -> str
```

The marker an item shows. A bullet is `•`, `◦` or `▪` by level (levels 3 to 5 use the three again); a numbered item is `number` as digits (`1.`) at levels 0 and 3, as letters (`a.`, `b.`, `z.`, `aa.`) at levels 1 and 4 and as lower-case Roman numerals (`i.`, `iv.`) at levels 2 and 5 (digits again above 3999), where `number` is what `RichDoc.list_numbers()` gives.

**Constants**

- `CODE_FAMILY` = `'Hack Nerd Font Mono'`
- `HEADING_LEVELS` = `(1, 2, 3)`
- `HEADING_SIZES` = `{1: 28.0, 2: 22.0, 3: 18.0}`
- `IMAGE_SOURCE_MAX` = `2048`
- `LIST_KINDS` = `('bullet', 'number')`
- `LIST_LEVEL_MAX` = `5`
- `MARK_NAMES` = `('bold', 'italic', 'underline', 'strike', 'color', 'link', 'size', 'family')`
- `OBJECT` = `'￼'`

## Pictures in rich text

`tess_ui.rich_images`: The picture store of a `RichEditor` (`FolderImages`), the limits on what is loaded and what the engine's text input is given.

### `FolderImages`

```python
class FolderImages(root: str | Path) -> None
```

The store for pictures kept as files under one folder. A source is a relative path in it; an `app:` source is for a store of the app's own, so this one has none.

- `add(data: bytes, suggested_name: str) -> str`: Writes the picture under the folder (made when it is not there) and returns its name: a hash of the content and the ending of its real format.
- `load(source: str) -> bytes | None`: The file `source` names under the folder, or `None`: a bad source, a path that leaves the folder (symlinks included), something that is no regular file, or nothing there.

### `ImageStore`

```python
class ImageStore(*args, **kwargs)
```

Where an editor's pictures are kept.

- `add(data: bytes, suggested_name: str) -> str`: Keeps a new picture and returns the source that names it.
- `load(source: str) -> bytes | None`: The bytes of the picture called `source`, or `None` when there is none.

### `PictureError`

```python
class PictureError(reason: str, detail: str = '') -> None
```

Bytes that are not a picture that can be used. `reason` is `"format"` or `"large"`; `detail` says which limit, for the log.

### `Pictures`

```python
class Pictures(store: ImageStore) -> None
```

The entries for the pictures of one editor, from one store. `entries` never waits: a picture that is not ready is a placeholder and is queued.

- `close() -> None`: Drops what is queued and cancels what is being decoded (a decode that has started finishes, and its result is not kept).
- `entries(images: Sequence[tuple[int, Image]], text: str, colors: Callable[[], tuple[RGBA, RGBA]]) -> tuple[list[Entry], bool]`: The `inline_nodes` for `images` (`(position, Image)` in order, positions in characters of `text`), and whether any of them is a placeholder.
- `oversized(images: Sequence[tuple[int, Image]]) -> bool`: Whether a picture is held with more pixels than there is room for, so that another may have to be a box until it is scaled down.
- `pending` *(property)*: Whether a picture is still to be loaded.
- `step(images: Sequence[tuple[int, Image]]) -> bool`: One turn of loading for a document that has `images` now: what is no longer in it is cancelled, what the workers finished is taken, and more is started.
- `wants_more(images: Sequence[tuple[int, Image]]) -> bool`: Queues the pictures that are held with another number of pixels than they are now to have (another scale factor, a wider field, a picture deleted).

### `decode_scaled`

```python
decode_scaled(
    data: bytes,
    target: Callable[[tuple[int, int]], tuple[int, int]]
) -> tuple[tuple[int, int], tuple[bytes, int, int]]
```

The natural size of the picture in `data` and `(rgba, width, height)` of it at `target(natural)` pixels, never more than it has, or a `PictureError`. A JPEG is decoded at a half, a quarter or an eighth of its size when that is still large enough (Pillow's draft mode), so a large photograph costs little.

### `inline_images_supported`

```python
inline_images_supported(window: Any) -> bool
```

Whether the engine's `text_input` takes `inline_nodes`: found once for the kind of window by setting one on a node of its own and reading it back. `False` for a window that cannot say.

### `load_pixels`

```python
load_pixels(data: bytes) -> tuple[int, int, bytes]
```

`(width, height, rgba)` of a PNG, JPEG, GIF or WebP picture within the limits, decoded in full, or a `PictureError`.

### `picture_ending`

```python
picture_ending(data: bytes) -> str | None
```

The file ending of the picture in `data`, told by its first bytes (`.png`, `.jpg`, `.gif` or `.webp`), or `None` for anything else.

### `read_bounded`

```python
read_bounded(path: str | Path) -> bytes
```

The bytes of the regular file at `path`, at most one more than `MAX_BYTES` of them (so a larger file is seen to be too large). Anything else (a directory, a pipe, a device) is an `OSError`.

### `read_header`

```python
read_header(data: bytes) -> tuple[int, int]
```

`(width, height)` of the picture in `data` as it is shown (a turned JPEG is upright), read from its header: no pixel is decoded. A `PictureError` for a file over `MAX_BYTES`, another format, a broken header or a side over `MAX_SIDE`.

### `target_size`

```python
target_size(
    image: Image,
    natural: tuple[int, int],
    scale: float = 1.0,
    room: float = 0.0,
    share: float = 1.0
) -> tuple[int, int]
```

The pixels a picture is held with: its shown size (no wider than `room` logical pixels, when that is above 0) times the window's `scale` factor, never more than it has or than `MAX_PICTURE_PIXELS`. `share` (at most 1) then takes each side down, for a large picture of an editor whose pictures together would be over `MAX_PIXELS`.

**Constants**

- `DEFAULT_WIDTH` = `320.0`
- `MAX_BYTES` = `10485760`
- `MAX_IMAGES` = `100`
- `MAX_PICTURE_PIXELS` = `4000000`
- `MAX_PIXELS` = `32000000`
- `MAX_SIDE` = `4096`
- `WORKERS` = `4`

## Forms

`tess_ui.forms`: Form state for a ViewModel: fields with touched and dirty flags and errors, validators (sync and async), groups and a submit that waits for the checks.

### `AsyncValidator`

```python
class AsyncValidator(fn: Callable[[Any], str | None], debounce_ms: int = 300) -> None
```

A check that runs off the event thread: `fn(value) -> str | None`, started once the value was left alone for `debounce_ms`. Made by `async_validator`.

### `Field`

```python
class Field(
    name: str,
    value: Any = '',
    validators: Sequence[Validator | AsyncValidator] = (),
    *,
    initial: Any = UNSET,
    required: bool = False,
    label: str = ''
) -> None
```

One value of a form with its flags, its validators and its error. Make it in `Form([...])`; see the module's text for the signals.

- `focus() -> bool`: Moves the focus to a control bound to `value`, in whichever view it is: no `Name` is needed.
- `set(value: Any) -> None`: Sets the value, as typing does.
- `touch() -> None`: Marks the field as visited; its error may show from now on.

### `FieldGroup`

```python
class FieldGroup(name: str, fields: Sequence[str]) -> None
```

Some fields of a form that a tab or a section shows together: `valid`, `dirty`, `pending` and `error_count` over just those. Name the fields; `Form(groups=[...])` wires it.

### `Form`

```python
class Form(
    fields: Sequence[Field],
    groups: Sequence[FieldGroup] = (),
    *,
    scheduler: Scheduler | None = None,
    post: Callable[[Callable[[], None]], None] | None = None
) -> None
```

The state of a form: its fields, groups and the checks. See the module's text.

- `commit() -> None`: After a save: the current values become the `initial` ones (the form is clean), nothing touched, no submit tried.
- `dispose() -> None`: Stops the timers and the reactions of the fields; a check already running still ends, and its answer is dropped.
- `errors() -> dict[str, str]`: The problem of every field that has one (shown or not), by name.
- `field(name: str) -> Field`: The field called `name`; `KeyError` when there is none.
- `first_invalid() -> str | None`: The name of the first field, in the order given, that has a problem; `None` when none has.
- `focus_field(name: str) -> bool`: `Field.focus()` for the field called `name`: the focus moves to a control bound to its `value`.
- `focus_first_invalid(view: Any = None) -> bool`: Moves the focus to the first field with a problem: to a control bound to its `value` or, when none is and a `view` (a `ComposedView`) is given, to the node of that view with the field's name.
- `group(name: str) -> FieldGroup`: The group called `name`; `KeyError` when there is none.
- `reset() -> None`: Every value back to its `initial`, nothing touched, no submit tried, no async result kept, and no submit left waiting.
- `submit(on_valid: Callable[[dict[str, Any]], Any], on_invalid: Callable[[dict[str, str]], Any] | None = None) -> None`: Shows every error, finishes the async checks, then calls `on_valid(values)` when the form is valid, else `on_invalid(errors)`.
- `touch_all() -> None`: Marks every field as visited, so every error shows.
- `values() -> dict[str, Any]`: The current value of every field, by name.

### `Scheduler`

```python
class Scheduler(*args, **kwargs)
```

What a `Form` needs to wait and to work off-thread. Both callbacks must be called on the thread that owns the form.

- `later(ms: int, fn: Callable[[], None]) -> Callable[[], None]`: Calls `fn()` in `ms` milliseconds; returns a function that cancels it.
- `work(fn: Callable[[], Any], done: Callable[[Any, BaseException | None], None]) -> None`: Runs `fn()` off the thread, then calls `done(result, None)`, or `done(None, error)` when it raised.

### `ThreadScheduler`

```python
class ThreadScheduler(post: Callable[[Callable[[], None]], None] | None = None) -> None
```

The default `Scheduler`: a daemon `threading.Timer` for the wait and a daemon `Thread` for the work. `post(fn)` hands each callback to the thread that owns the form (`app.thread_handle().call_soon`); without it the callback runs on the timer or worker thread.

- `later(ms: int, fn: Callable[[], None]) -> Callable[[], None]`: Calls `fn()` in `ms` milliseconds (posted); returns the function that cancels the wait.
- `work(fn: Callable[[], Any], done: Callable[[Any, BaseException | None], None]) -> None`: Runs `fn()` on a new daemon thread, then posts `done(result, None)`, or `done(None, error)` when it raised.

### `async_validator`

```python
async_validator(
    fn: Callable[[Any], str | None],
    debounce_ms: int = 300
) -> AsyncValidator
```

A validator whose `fn(value)` runs on a worker thread after `debounce_ms` without a change, and only when the sync validators passed. See the module's text.

### `in_range`

```python
in_range(
    low: float | None = None,
    high: float | None = None,
    message: str | None = None
) -> Validator
```

Fails for a number outside `low` to `high` (either may be `None`), and for text that is not a number. A bool is not a number here.

### `matches`

```python
matches(other: str, message: str | None = None) -> Validator
```

Fails when the value differs from the value of the field `other`; it is checked again when `other` changes.

### `max_length`

```python
max_length(n: int, message: str | None = None) -> Validator
```

Fails for a value longer than `n`.

### `min_length`

```python
min_length(n: int, message: str | None = None) -> Validator
```

Fails for a value (not empty) shorter than `n`.

### `one_of`

```python
one_of(choices: Iterable[Any], message: str | None = None) -> Validator
```

Fails for a value (not empty) that is not one of `choices`.

### `pattern`

```python
pattern(regex: str | re.Pattern[str], message: str | None = None) -> Validator
```

Fails for a value (not empty) that the whole of `regex` does not match.

### `required`

```python
required(message: str | None = None) -> Validator
```

Fails for a blank value: `None`, text of spaces only, an empty list, tuple, set or dict. A number or a bool is never blank.

## Settings

`tess_ui.settings`: An app's preferences: typed values with defaults and change signals, kept in one TOML file.

### `Field`

```python
class Field(
    default: Any,
    *,
    type: Any = None,
    min: Optional[float] = None,
    max: Optional[float] = None,
    choices: Optional[tuple[Any, ...] | list[Any]] = None
) -> None
```

One setting: its default and what a value may be.

- `check(value: Any) -> Any`: `value` as this field holds it (a copy, `int` and `float` converted), or `_Bad` saying why not.

### `Settings`

```python
class Settings(
    app_name: str,
    fields: Mapping[str, Any],
    *,
    version: int = 1,
    migrate: Optional[Mapping[int, Callable[[dict[str, Any]], dict[str, Any]]]] = None,
    path: Optional[str | os.PathLike[str]] = None,
    debounce_ms: float = 500,
    window: Any = None
) -> None
```

The preferences of one app: the fields as `Signal` attributes, kept in a TOML file.

- `close() -> None`: Writes what is pending and stops the timer; later changes are written by `flush()` only.
- `flush() -> bool`: Writes the file now if anything changed since the last write; `True` when it is up to date, `False` when the write failed (it is tried again at the next flush).
- `on_change(fn: Callable[[str, Any], None]) -> Callable[[], None]`: Calls `fn(name, value)` after any setting changes by `set()`, `update()` or a reset (not for the values read from the file); returns the function that stops it.
- `reset(name: str) -> None`: Puts the setting `name` back to its default.
- `reset_all() -> None`: Puts every setting back to its default (its subscribers are told once).

### `write`

```python
write(data: Mapping[str, Any]) -> str
```

`data` as TOML text: plain values at the top, then a `[table]` for each dict (nested ones as `[a.b]`); lists are one line, a dict in a list an inline table. `bool`, `int`, `float` (`inf`, `-inf`, `nan` included), `str`, `list`, `tuple` (as a list) and `dict` with text keys; anything else (`None`, a set) is a `TypeError`; a `datetime`, `date` or `time` is written as TOML's own.

## Notifications

`tess_ui.notify`: Desktop notifications through the freedesktop.org service: `App.notify`, the handle, the notifier and its connection.

### `Connection`

```python
class Connection(*args, **kwargs)
```

What a `Notifier` needs of a bus: a blocking method call and a signal subscription.

- `call(destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]`: Calls a method and returns the reply's body.
- `subscribe(signal_name: str, callback: Callable[..., None]) -> None`: Has `callback(*arguments)` called for each `signal_name` signal of the notification service.

### `DBusError`

```python
class DBusError(name: str, text: str = '') -> None
```

Raised by the handler of an exported object to answer a call with the D-Bus error `name` (`org.freedesktop.DBus.Error.InvalidArgs`, ...) and `text`.

### `ExportingConnection`

```python
class ExportingConnection(*args, **kwargs)  # extends Connection
```

A `Connection` that also owns a name on the bus and serves objects (what a tray icon needs): the one connection that owns the name, answers the calls and sends the signals. Method calls to the bus daemon itself (`NameHasOwner`) go through `call`.

Also has everything `Connection` has.

- `emit(path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> None`: Sends the signal `member` of the object at `path`.
- `export(path: str, interface: str, introspection: str, handler: Handler) -> None`: Serves the object at `path`: every call to it (its `interface`, `org.freedesktop.DBus.Properties`, ...) goes to `handler(interface, member, args)`; `Introspect` is answered from the XML `introspection`.
- `own_name(name: str) -> bool`: Asks the bus for the well-known `name`; False when somebody else has it.
- `release_name(name: str) -> None`: Gives `name` back.
- `unexport(path: str) -> None`: Stops serving `path`.

### `JeepneyConnection`

```python
class JeepneyConnection(bus: str = 'SESSION', *, fds: bool = False) -> None
```

The real `Connection`: the session bus through `jeepney`, imported here, so `ImportError` (naming the extra) is raised when it is missing.

- `call(destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]`: Sends a method call and returns the body of the reply; `ServiceUnavailable` when there is no bus, nobody owns the service or no reply comes.
- `close() -> None`: Closes both connections; the reading thread ends within a second.
- `emit(path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> None`: Sends a signal of the object at `path`.
- `export(path: str, interface: str, introspection: str, handler: Handler) -> None`: Serves the object at `path`; see `ExportingConnection.export`.
- `own_name(name: str) -> bool`: Takes `name` (never queued: False when somebody else owns it).
- `release_name(name: str) -> None`: Gives `name` back.
- `request_call(destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]`: Like `call`, but on the serving connection, which `watch` listens on: a service that answers a call later with a signal sent to the caller alone (a desktop portal's `Response`) sends it to this connection.
- `subscribe(signal_name: str, callback: Callable[..., None]) -> None`: Calls `callback(*arguments)` for each `signal_name` signal of the service, on the reading thread (opened here, by the first call).
- `unexport(path: str) -> None`: Stops serving `path`.
- `unique_name() -> str`: The bus's name for the serving connection (`:1.42`), opening it first: the sender of what `request_call` sends and the one the answers go to.
- `watch(path: str, member: str, callback: Callable[..., None]) -> Callable[[], None]`: Calls `callback(*arguments)` for each signal `member` that reaches the serving connection from the object at `path`, on the reading thread.
- `watch_name(name: str, callback: Callable[[str], None]) -> Callable[[], None]`: Calls `callback(new_owner)` (`""`: nobody) each time the bus name `name` changes hands (`NameOwnerChanged`), on the reading thread, which must not be made to wait for a reply.

### `Notification`

```python
class Notification(
    notifier: Notifier,
    request: _Request,
    on_action: Callable[[str], None] | None,
    on_close: Callable[[str], None] | None,
    key: str
) -> None
```

One notification shown (or asked for) by `App.notify`.

- `close() -> None`: Asks the server to remove the notification (`closed_reason` becomes `"closed"` when it has).
- `closed_reason` *(property)*: Why the notification went away (`"expired"`, `"dismissed"`, `"closed"`, `"undefined"`), or `None` while it is shown.
- `id` *(property)*: The server's number for the notification; 0 while unknown, or when there is no service.
- `key` *(property)*: The id the portal knows it by: what `notify(key=)` was given, the key of the notification it replaces, or one made for this run.
- `update(summary: str | None = None, body: str | None = None, *, icon: str | None = None, urgency: str | None = None, timeout_ms: int | None = None, actions: Iterable[tuple[str, str]] | Mapping[str, str] | None = None, transient: bool | None = None) -> None`: Shows the notification again with the given parts changed (what is left out stays as it was), in place of the one shown: the same id is sent as `replaces_id`.

### `Notifier`

```python
class Notifier(
    connection: Connection | None = None,
    app_name: str = '',
    *,
    desktop_entry: str | None = None,
    post: Callable[[Callable[[], None]], None] | None = None,
    background: bool = False,
    portal: Portal | None = None,
    native: bool | str = 'auto',
    activate: Callable[[str | None], None] | None = None
) -> None
```

Sends notifications over a `Connection` (`JeepneyConnection` by default) as the application `app_name`.

- `close() -> None`: Stops the worker thread and closes the connection (when it has a `close`).
- `get_capabilities() -> frozenset[str]`: What the server can do (`GetCapabilities`: `"body"`, `"actions"`, `"body-markup"`, `"persistence"`, ...), asked once and kept; the call blocks for the server's answer.
- `notify(summary: str, body: str = '', *, icon: str = '', urgency: str = 'normal', timeout_ms: int = -1, actions: Iterable[tuple[str, str]] | Mapping[str, str] = (), replace: Notification | int | None = None, on_action: Callable[[str], None] | None = None, on_close: Callable[[str], None] | None = None, transient: bool = False, key: str = '') -> Notification`: Shows a notification and returns its handle; see `App.notify`.

### `ServiceUnavailable`

```python
class ServiceUnavailable
```

Raised by a `Connection` when there is no session bus or no notification service to talk to.

**Constants**

- `MISSING_EXTRA` = `str of 117`

## Single instance

`tess_ui.single_instance`: One running copy of an app: the lock, the socket, and the second start that hands its command line to the first.

### `SingleInstance`

```python
class SingleInstance(app_id: str, runtime_dir: str | os.PathLike[str] | None = None) -> None
```

The lock and the socket of one app id: `acquire()` the lock, `listen(handler)` when it is yours, or `send(args)` to the instance that has it.

- `acquire() -> bool`: Takes the lock without waiting: true when this is the first instance (a lock this object already holds counts), false when another holds it.
- `close() -> None`: Stops listening, removes the socket file and releases the lock.
- `holds_lock` *(property)*: Whether `acquire()` got the lock and `close()` has not given it back.
- `listen(handler: Callable[[list[str], str | None], None]) -> None`: Binds the socket (mode 0600) and starts the daemon thread that answers requests with `handler(args, cwd)`.
- `lock_path` *(property)*: `<runtime dir>/<id>.lock`.
- `send(args: Iterable[str], cwd: str | os.PathLike[str] | None = None, *, timeout: float | None = None) -> bool`: Sends `activate` with `args` and `cwd` (default: this process's) to the instance that holds the lock and waits for its answer; true when it said `{"ok": true}`.
- `socket_path` *(property)*: `<runtime dir>/<id>.sock`.

### `check_id`

```python
check_id(app_id: str) -> str
```

The id, if it can name a file: letters, digits, `.`, `_` and `-`, at most 128 characters, not starting with a punctuation mark (`org.example.MyApp`). Raises `ValueError` otherwise.

### `default_runtime_dir`

```python
default_runtime_dir(environ: Any = None) -> Path
```

The folder for the lock and the socket: `$XDG_RUNTIME_DIR` when it names a folder, else `tess_ui-<uid>` under the temporary folder, made with mode 0700. Raises `OSError` when that folder exists but is not the user's own or is open to others (another user could put a socket there).

### `open_items`

```python
open_items(args: Iterable[str], cwd: str | None = None) -> list[str]
```

What `on_open` gets from a request's arguments: each argument that is a URI (`scheme://...`) as it is, and each that names an existing path as its absolute, normalized path (a relative one is read against `cwd`, the folder the second instance was started in); every other argument is left out.

**Constants**

- `MAX_REQUEST` = `65536`
- `REPLY_TIMEOUT` = `2.0`

## Tray icon

`tess_ui.tray`: A tray icon (StatusNotifierItem) with a tooltip, a menu and click callbacks: `App.tray`, the handle and the menu entries.

### `ActionItem`

```python
class ActionItem(name: str) -> None
```

An entry that is the action `name` of the app's `ActionTable` (`app.actions`): its label, enabled state, checked state, icon and shortcut come from the action, the menu follows the action's signals, and choosing it runs `actions.invoke(name)`.

### `Item`

```python
class Item(
    label: str,
    on_click: Callable[[], Any] | None = None,
    enabled: bool = True,
    checked: bool | None = None,
    icon: str = '',
    shortcut: str = ''
) -> None
```

A menu entry: `label` (an underscore is an underscore, not an accelerator), `on_click()` called on the event-loop thread, `enabled`, `checked` (`None`: not a toggle; True or False: shows a check mark that way; change it with `Tray.set_menu`), an icon name and a `shortcut` as text (`"Ctrl+Q"`, shown beside the label: the tray does not listen for it).

### `Separator`

```python
class Separator() -> None
```

A line between groups of entries. The text `"-"` in a menu is the same.

### `Submenu`

```python
class Submenu(label: str, items: Sequence[MenuItem]) -> None
```

An entry that opens `items` (any entries, submenus included).

### `Tray`

```python
class Tray(
    connection: ExportingConnection | None = None,
    app_name: str = '',
    icon: str = '',
    title: str = '',
    tooltip: str = '',
    menu: Iterable[MenuItem] = (),
    *,
    on_activate: Callable[[int, int], Any] | None = None,
    on_secondary: Callable[[int, int], Any] | None = None,
    on_scroll: Callable[[int, str], Any] | None = None,
    category: str = 'ApplicationStatus',
    status: str = 'active',
    icon_pixmap: tuple[int, int, bytes] | None = None,
    actions: ActionTable | None = None,
    post: Callable[[Callable[[], None]], None] | None = None,
    background: bool = False
) -> None
```

The tray icon of an app (`App.tray` makes it; `connection` is for a test's fake one). See the module's text.

- `close() -> None`: Takes the icon away (the host notices that the name is gone) and stops the worker thread.
- `set_icon(icon: str = '', pixmap: tuple[int, int, bytes] | None = None) -> None`: Shows another icon: a theme icon name and/or `(width, height, argb_bytes)` pixels (see the module's text).
- `set_menu(items: Iterable[MenuItem]) -> None`: Replaces the menu: the host reads it again (`LayoutUpdated` with a new revision).
- `set_status(status: str) -> None`: `"active"`, `"passive"` (a host may hide the icon) or `"needs_attention"`; tells the host (`NewStatus`).
- `set_title(title: str) -> None`: Sets the title (the name of the icon in the host's lists) and tells the host (`NewTitle`).
- `set_tooltip(text: str = '', title: str = '') -> None`: Sets the tooltip (`text`, under a bold `title` that is empty by default: the host then shows the tray's title) and tells the host (`NewToolTip`).

**Constants**

- `MenuItem` = `Union`

## Portals

`tess_ui.portal`: Desktop portals: the file chooser, open a URI or folder, pick a color, screenshot, and the file dialog calls that use the portal or the toolkit's own dialog.

### `DialogHandle`

```python
class DialogHandle() -> None
```

The handle of `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`. `native` is true while the portal's dialog is the one in use, false for the in-framework one; `done` is true once a callback has been called or the dialog was cancelled.

- `cancel() -> None`: Closes the dialog, whichever it is, and drops its answer.

### `Dialogs`

```python
class Dialogs(app: App) -> None
```

Chooses between the portal and the in-framework dialog for an app, as `App.native_dialogs` says; `App.choose_file` and its two siblings are this.

- `native() -> bool | None`: `True` for the portal (forced), `False` for the in-framework dialog, `None` for the portal when it can be used and the in-framework dialog when it cannot (the sandbox says so, and `jeepney` is there, and the portal answers).
- `run(kind: str, title: str, *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = '', current_folder: str | os.PathLike[str] | None = None, current_name: str = '', on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle`: Opens the dialog for `kind` (`"open"`, `"save"` or `"folder"`) that `App.native_dialogs` picks and returns its `DialogHandle`; the arguments are those of `App.choose_file`, `App.save_file_dialog` and `App.choose_folder`.

### `Filter`

```python
class Filter(name: str, patterns: Iterable[str]) -> None
```

A file type for a chooser: a `name` the person sees and the `patterns` it matches, each a glob (`"*.png"`) or a MIME type (`"image/png"`, `"image/*"`).

- `encoded() -> tuple[str, list[tuple[int, str]]]`: The filter as the portal takes it, `(name, [(0, glob) | (1, mime type), ...])`: the value of the D-Bus type `(sa(us))`.
- `globs() -> list[str]`: The patterns as globs only: a MIME type becomes the extensions Python knows for it.

### `Portal`

```python
class Portal(
    connection: PortalConnection | None = None,
    *,
    post: Callable[[Callable[[], None]], None] | None = None,
    background: bool = False
) -> None
```

Calls the desktop portals over a `PortalConnection` (`JeepneyConnection` by default) and hands the answers to callbacks; see the module's note. `App.portal` is one made for the app, with `post` the event loop's `call_soon` and `background` on.

- `add_notification(id: str, title: str, body: str = '', *, icon: str = '', priority: str = 'normal', default_action: str = '', buttons: Iterable[tuple[str, str]] | Mapping[str, str] = (), on_action: Callable[[str], Any] | None = None, on_error: Callable[[str], Any] | None = None) -> None`: Shows a notification (`Notification.AddNotification`).
- `available(name: str) -> bool`: Whether the portal `name` (`"FileChooser"`, `"OpenURI"`, `"Screenshot"`, or a whole interface name) answers on the bus: its `version` is read once and the answer is kept, so the call blocks only the first time.
- `close() -> None`: Stops the worker thread and closes the connection (when it has a `close`).
- `open_directory(path: str | os.PathLike[str], *, on_result: Callable[[Result], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Asks the desktop to show `path` in the file manager (`OpenURI.OpenDirectory`, which takes the file descriptor of the item to show); `on_result` says it was handed over (`paths` and `uris` hold it).
- `open_file(title: str = '', *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = '', current_folder: str | os.PathLike[str] | None = None, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Asks the portal for a file to open (`FileChooser.OpenFile`); `on_result(Result)` gets the chosen files, `on_cancel()` is called when the person closes the dialog and `on_error(reason)` (`"unavailable"` or `"failed"`) when there is no answer.
- `open_uri(uri: str, *, on_result: Callable[[Result], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Asks the desktop to open `uri` in the program the person has for it (`OpenURI.OpenURI`); `on_result(Result)` says it was handed over (`uris` is the URI).
- `pick_color(on_result: Callable[[str], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, *, parent: str = '') -> PortalRequest`: Lets the person pick a color anywhere on the screen (`Screenshot.PickColor`); `on_result(color)` gets it as the toolkit's color text, `"#rrggbb"`.
- `prepare_print(title: str = '', *, page_setup: Mapping[str, Any] | None = None, on_result: Callable[[PrintSetup], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Opens the desktop's print dialog (`Print.PreparePrint`): the printer, the settings and the page setup are the person's to choose.
- `print_file(path: str | os.PathLike[str], title: str = '', *, token: int | None = None, modal: bool = True, on_result: Callable[[Result], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Sends the file `path` (a PDF, a PostScript or a plain text file) to the print job the desktop makes (`Print.Print`, which takes the file's descriptor).
- `remove_notification(id: str, on_error: Callable[[str], Any] | None = None) -> None`: Withdraws the notification `id` (`Notification.RemoveNotification`); one that is not shown is not an error.
- `save_file(title: str = '', *, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = '', current_folder: str | os.PathLike[str] | None = None, current_name: str = '', on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Asks the portal for a file name to save under (`FileChooser.SaveFile`); the answer is as `open_file`'s, with one path.
- `screenshot(on_result: Callable[[Result], Any], *, interactive: bool = False, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Takes a screenshot (`Screenshot.Screenshot`); `on_result(Result)` gets the picture's file (`uris` and `paths`).
- `select_folder(title: str = '', *, multiple: bool = False, accept_label: str = '', current_folder: str | os.PathLike[str] | None = None, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, parent: str = '') -> PortalRequest`: Asks the portal for a folder (`FileChooser.OpenFile` with `directory`); the answer is as `open_file`'s.

### `PortalConnection`

```python
class PortalConnection(*args, **kwargs)
```

What a `Portal` needs of a bus: its own name, a blocking method call and a signal watch on the connection that receives the answers.

- `request_call(destination: str, path: str, interface: str, member: str, signature: str, args: tuple[Any, ...]) -> tuple[Any, ...]`: Calls a method and returns the reply's body.
- `unique_name() -> str`: The bus's name for this connection.
- `watch(path: str, member: str, callback: Callable[..., None]) -> Callable[[], None]`: Has `callback(*arguments)` called for each signal `member` from `path`; returns the function that stops it.

### `PortalRequest`

```python
class PortalRequest(
    portal: Portal,
    parse: Callable[[Mapping[str, Any]], Any],
    on_result: Callable[[Any], Any] | None,
    on_cancel: Callable[[], Any] | None,
    on_error: Callable[[str], Any] | None
) -> None
```

The handle of one portal call (what `Portal.open_file` and the others return). `path` is its `Request` object path (`None` until it is made), `done` is true once an answer has been given to a callback or the call was cancelled.

- `cancel() -> None`: Closes the portal's dialog (`Request.Close`) and drops the answer; does nothing once the answer has been given.
- `done` *(property)*: True once a callback has been called for it, or it was cancelled.

### `PrintSetup`

```python
class PrintSetup(
    token: int,
    settings: Mapping[str, Any],
    page_setup: Mapping[str, Any]
) -> None
```

What the desktop's print dialog answered (`Portal.prepare_print`): the `token` that `Portal.print_file` takes to print without asking again, and the `settings` and `page_setup` the person chose, as the portal names them (strings, `Width` and `Height` in millimeters). Both are plain dictionaries of what the portal sent; an app that does not look at them only passes the token on.

### `Result`

```python
class Result(
    paths: tuple[str, ...] = (),
    uris: tuple[str, ...] = (),
    filter: str | None = None,
    cancelled: bool = False,
    error: str | None = None
) -> None
```

What a chooser answered: the chosen `paths` and `uris` (the same files, as paths and as `file://` URIs; a URI that is not a file has a URI and no path), the `filter` (the name of the file type the person had selected; `None` when the dialog does not say, which the in-framework one never does), and, for completeness, `cancelled` and `error` (an `on_result` never gets a result that has either: a cancel goes to `on_cancel` and an error to `on_error`).

### `path_to_uri`

```python
path_to_uri(path: str | os.PathLike[str]) -> str
```

The `file://` URI of an absolute `path` (anything that needs it is percent-escaped).

### `sandboxed`

```python
sandboxed(
    environ: Mapping[str, str] | None = None,
    exists: Callable[[str], bool] = exists
) -> bool
```

Whether the process runs in a Flatpak (`/.flatpak-info` exists, or `FLATPAK_ID` is set) or a Snap (`SNAP` and `SNAP_NAME` are set): where a portal is the only way to a file outside the sandbox. `environ` and `exists` are for a test.

### `uri_to_path`

```python
uri_to_path(uri: str) -> str
```

The path of a `file://` URI (`file:///tmp/a%20b.txt` is `/tmp/a b.txt`; percent-escapes are decoded as UTF-8, bytes that are not stay as the file system would hold them). Raises `ValueError` for any other scheme, and for a host other than empty or `localhost`.

### `window_handle`

```python
window_handle(window: Any) -> str
```

The `parent_window` string of an engine window (`Window.export_handle`), or `""` when the dialog gets no parent: an engine without the call, a window that is not open, a compositor that cannot export it, or a call that fails. Call it on the thread that runs the app.

## Inspector

`tess_ui.inspector`: A read-only view of a running app's node tree: view ids, widgets, source lines, pick and damage.

### `Inspector`

```python
class Inspector(app: 'App') -> None
```

Reads the node tree of `app`'s window. `selected` holds the view id the panel has chosen (or `None`); `select` sets it.

- `available` *(property)*: Whether the installed engine has `dump_tree`, `pick` and `last_damage`.
- `damage() -> dict[str, Any]`: What the last frame redrew: `{"kind": "none" | "rects" | "full" | None, "rects": [(x, y, w, h), ...]}`.
- `find(text: str) -> list[dict[str, Any]]`: The nodes whose view id, `Name` or accessible name contains `text` (ignoring case), in tree order; each is the snapshot's node without its `children`.
- `hide(node: Any) -> None`: Keeps the engine node `node` (and what is under it) out of what the inspector reads: for a node the inspector's own overlays make in the inspected window, which no view made.
- `pick_at(x: float, y: float) -> list[dict[str, Any]]`: The nodes input at window point `(x, y)` reaches, from the one it reaches outward to the root: each `{id, view_id, kind, rect}` (`id` is the engine's `Node.id`, the one `snapshot` gives).
- `select(view_id: Optional[str]) -> None`: Chooses the node with this view id (`None` clears it): sets `selected`.
- `snapshot(include: Sequence[str] = (), max_depth: Optional[int] = None, root: Any = None) -> dict[str, Any]`: The engine's `dump_tree` of the window (or of the engine node `root` and what is under it), with `view_id`, `widget`, `name` and `source` on every node.

### `InspectorUnavailable`

```python
class InspectorUnavailable
```

The engine installed cannot be inspected: it has no `Window.dump_tree`, `Window.pick` or `last_damage`.

## Reactivity

`tess_ui.reactive`: Signals, computed values, effects and the ViewModel base class.

### `Computed`

```python
class Computed(fn: Callable[[], Any]) -> None  # extends _Notifiable
```

A derived, cached value. `fn` runs inside a recording frame to find its dependencies; when one changes, it runs again, and notifies its own subscribers only if the result changed:

Also has everything `_Notifiable` has.

- `get() -> Any`: The derived value, recomputed only when something it read has changed.

### `Effect`

```python
class Effect(fn: Callable[[], None], *, deferred: bool = False) -> None
```

Runs `fn` now, and again whenever something it read last time changes -- for side effects:

- `dispose() -> None`: Stops the effect: it no longer runs when what it read changes.

### `Signal`

```python
class Signal(value: Any) -> None  # extends _Notifiable
```

A reactive value. `get()` records a dependency when read inside a `Computed`, an `Effect` or a binding; `set()`/`update()` notify when the value actually changes.

Also has everything `_Notifiable` has.

- `get() -> Any`: The value.
- `set(value: Any) -> None`: Replaces the value, and tells everything that depends on it if it changed.
- `update(fn: Callable[[Any], Any]) -> None`: Sets the value to `fn(current)`, e.g. `clicks.update(lambda n: n + 1)`, unless that's the value it already holds.

### `ViewModel`

```python
class ViewModel(view: Any = None) -> None
```

The object a view's bindings and handlers resolve against. Constructing one attaches it to `view`: every declared handler is wired and every binding evaluated and subscribed.

- `on_attached(handle: Any) -> None`: Called when one of the views this ViewModel serves is opened.
- `on_detached(handle: Any) -> None`: Called when one of the views this ViewModel serves is closed.
- `show(new: str, old: Any = None) -> None`: Shows the open view `new`.

### `batch`

```python
batch(fn: Callable[[], Any]) -> Any
```

Runs `fn()` with every `Signal`/`Computed` notification deferred until it returns, then runs each affected subscriber once -- not once per write, and not once per signal it depends on. Nested batches flush when the outermost returns.

### `untrack`

```python
untrack(fn: Callable[[], Any]) -> Any
```

Runs `fn()` and returns its result, without its reads being recorded by the enclosing `Computed`, `Effect` or binding.

## Views

`tess_ui.view`: A built view: a spec of nodes, reconciled and wired.

### `View`

```python
class View(
    source: Any,
    *,
    window: Any = None,
    frames: Optional[dict[str, tuple[bytes, int, int]]] = None,
    theme_seed: Optional[tuple[int, int, int, int]] = None,
    dark: Optional[bool] = None,
    default_theme_spec: Optional[dict[str, Any]] = None,
    custom_theme_spec: Optional[dict[str, Any]] = None,
    stylesheet_spec: Optional[dict[str, Any]] = None,
    contrast: float = 0.0
) -> None
```

A built view. `spec` is a view spec (a mapping of nodes: what a composed view is lowered to, or what a hand-built widget gives); `frames` maps an Image's id to its decoded `(rgba, width, height)`.

- `click(node: Any) -> None`: A synthetic click on `node`, for tests: `window.simulate`.
- `control(widget_id: str) -> Any`: The MD3 control (`tess_ui.controls`) behind `widget_id`, one of the eight control kinds; its `.node` is `node(widget_id)`.
- `dock_host(node_id: str) -> Any`: The `DockHost` of the `kind: Dock` node `node_id`: its `dock`, `size`, `set_size`, `layout` and `restore`.
- `interaction(widget_id: str) -> Optional[Interaction]`: The state layer and ripple on `widget_id`'s node, or `None` when it has none.
- `move_to(window: Any) -> None`: Rebuilds this view in `window`, keeping its spec, theme and ViewModel: bindings and handlers are wired again on the new nodes.
- `node(widget_id: str) -> Any`: The node `widget_id` names (a TextField's `text_input`; a Link's box, which holds its text).
- `reconcile(spec: dict[str, Any], frames: Optional[dict[str, tuple[bytes, int, int]]] = None) -> None`: Brings the live tree in line with `spec`, in place.
- `root` *(property)*: The root node of this view's tree.
- `set_stylesheet(stylesheet_spec: Optional[dict[str, Any]] = None) -> None`: Replaces the stylesheet and re-styles every node in place; `None` clears it.
- `set_theme(theme_seed: Optional[tuple[int, int, int, int]] = None, dark: bool = False, default_theme_spec: Optional[dict[str, Any]] = None, custom_theme_spec: Optional[dict[str, Any]] = None, contrast: float = 0.0) -> None`: Re-themes every node in place.
- `spec` *(property)*: The expanded spec the view was built from: every `component:` and `include:` resolved.
- `theme` *(property)*: This view's resolved theme (`tess_ui.Theme`).
- `viewmodel` *(property)*: The ViewModel attached to this view, or `None`.

## Projects

`tess_ui.project`: A project's files, found by name.

### `Project`

```python
class Project(
    root: str | Path,
    search: Iterable[str | Path] = (),
    recursive: bool = False
) -> None
```

The files under `root`, found by name. See the module docstring.

- `find(kind: str, name: str) -> Path`: The file of `kind` called `name`; `ProjectError` if there is none, or two.
- `folders(kind: str) -> list[Path]`: The folders that exist where `kind` is looked for, in order; with `recursive`, every folder under the root.
- `index(kind: str) -> dict[str, Path]`: Every name of `kind` and its file.
- `resolve(kind: str, ref: str | Path) -> Path`: `ref` as a file: a path is used as it is, a bare name is found.
- `viewmodel(name: str) -> type`: The class `NameViewModel` in `Name_ViewModel.py`, imported.

### `ProjectError`

```python
class ProjectError
```

A name that is nowhere, or in two places.

## Themes

`tess_ui.theme`: A resolved MD3 theme, read from code.

### `Theme`

```python
class Theme(
    seed: Optional[RGBA],
    dark: bool,
    roles: Optional[dict[str, RGBA]],
    components: dict[str, _Component] = <factory>,
    type_overrides: dict[str, dict[str, Any]] = <factory>,
    contrast: float = 0.0
) -> None
```

A resolved theme. Build one with `Theme.resolve(...)`.

- `duration(name: str) -> int`: An MD3 duration token, in milliseconds.
- `easing(name: str) -> Easing`: An MD3 easing token, as `animate(easing=...)` takes it.
- `elevation(component: str, variant: Optional[str] = None) -> Optional[float]`: A component's elevation level from `components:`, or `None`.
- `is_set` *(property)*: Whether there's a colour scheme (a seed was given somewhere).
- `resolve(theme_seed: Optional[RGBA] = None, dark: bool = False, default_theme_spec: Optional[dict[str, Any]] = None, custom_theme_spec: Optional[dict[str, Any]] = None, contrast: float = 0.0) -> 'Theme'`: Resolves a theme; raises `ValueError` for an unknown role, an unknown token in `components:` or an unknown `typography:` field.
- `role(name: str) -> Optional[RGBA]`: An MD3 colour role, or `None` without a scheme or for an unknown name.
- `shape(component: str, variant: Optional[str] = None) -> Optional[float]`: A component's corner radius from `components:`, or `None` when the theme doesn't say (the widget uses its own MD3 default).
- `spring(bounce: float = 0.0) -> Easing`: A spring easing: `bounce` from -1 to 1 (exclusive), 0 settling without overshoot, above 0 overshooting.
- `typography(role: str) -> Optional[tokens.TypeStyle]`: An MD3 type role with the theme's `typography:` overrides, or `None` for an unknown role.

**Constants**

- `DURATIONS` = `dict of 16`
- `EASINGS` = `dict of 8`

## Tokens

`tess_ui.tokens`: MD3's colour, type, shape and motion tokens.

### `TypeStyle`

```python
class TypeStyle(
    font_family: str,
    font_weight: float,
    font_size: float,
    line_height: float,
    tracking: float = 0.0
) -> None
```

TypeStyle(font_family: 'str', font_weight: 'float', font_size: 'float', line_height: 'float', tracking: 'float' = 0.0)

### `density_token`

```python
density_token(level: str, token: str) -> float
```

The value of density token `token` at `level` (`default`, `compact` or `dense`).

### `body_role`

```python
body_role(level: str) -> str
```

The type role of body text (a row label, a field's text) at density `level`: `body_large` 16/24 at `default` and with no density, `body_medium` 14/20 at `compact` and `dense` (ADR-0029; at `dense` the size is 13, see `dense_text_size`: the engine has no 13 dp role).

### `dense_text_size`

```python
dense_text_size(level: str) -> Optional[float]
```

The font size a text at density `level` is set to over its role's: 13 at `dense` (ADR-0029's `body_dense` 13/18), `None` (the role's own) at every other level.

### `toolbar_step`

```python
toolbar_step(level: str) -> float
```

How much room one item of a toolbar takes along it at density `level`: the button and the 4 dp gap (44 with no density: a 40 dp button).

### `mnemonic_split`

```python
mnemonic_split(label: str) -> tuple[str, str, str]
```

`(before, letter, after)` of a label with a mnemonic marked by `&` (`&File`: `("", "F", "ile")`); `&&` is a literal `&`; no mark: `(label, "", "")`.

### `mnemonic_plain`

```python
mnemonic_plain(label: str) -> str
```

The label without its `&` mark: the accessible name of a title.

### `mnemonic_of`

```python
mnemonic_of(label: str) -> str
```

The mnemonic letter of a label, in lower case (`""` when it has none).

### `mnemonic_runs`

```python
mnemonic_runs(label: str, show: bool) -> list[Any]
```

The runs of a `Text` for a label: the mnemonic letter underlined while `show`, else the plain text.

### `baseline_scheme`

```python
baseline_scheme() -> dict[str, RGBA]
```

Every role, for widgets with no theme: the engine's baseline table (`BASELINE`).

### `color_scheme`

```python
color_scheme(seed: RGBA, dark: bool = False, contrast: float = 0.0) -> dict[str, RGBA]
```

Every MD3 role for `seed`, light or dark. `contrast` is MD3's contrast level, from -1 (less) through 0 (the standard) to 1 (the most): the roles for a user who asked the OS for more contrast.

### `elevation`

```python
elevation(name: str) -> Optional[float]
```

The level (0 to 5) of the MD3 elevation token `name`, or `None` if it isn't one.

### `elevation_shadows`

```python
elevation_shadows(level: float) -> list[Shadow]
```

MD3 elevation `level` (0–5, fractional allowed) as a `shadows` list, `(color, offset_x, offset_y, blur, spread)`: `tess_re`'s key shadow (30% black) first, so it paints on top, then its ambient shadow (15%). Level 0 is no shadow.

### `height_class`

```python
height_class(height: float) -> str
```

The MD3 window size class for a window `height` tall: `compact` (under 480), `medium` or `expanded` (900).

### `width_class`

```python
width_class(width: float) -> str
```

The MD3 window size class for a window `width` wide: `compact` (under 600), `medium`, `expanded` (840), `large` (1200) or `extra_large` (1600).

### `resolve_color`

```python
resolve_color(raw: str, roles: Optional[dict[str, RGBA]] = None) -> RGBA
```

A colour as a style says it: a theme role (from `roles`), or anything `parse_color` takes, optionally ending in `@N%` to scale its alpha (`primary@12%`, `#6750A4@50%`; a colour that already has alpha keeps that fraction of it). Raises `ValueError`.

### `resolve_scheme`

```python
resolve_scheme(
    theme_seed: Optional[RGBA],
    dark: bool,
    default_theme: Optional[dict[str, Any]],
    custom_theme: Optional[dict[str, Any]],
    contrast: float = 0.0
) -> Optional[dict[str, RGBA]]
```

The scheme a view resolves roles against, by `tess_re`'s `View` rules: the seed is `theme_seed`, else the custom theme's `seed:`, else the default theme's; `colors:` overrides apply default theme first, then custom. With no seed at all, light is `None` (roles then don't resolve, and the engine's own baseline shows) and dark is the engine's dark baseline (`tess_re.scheme_colors("dark")`), since the engine's roles stay light whatever `dark` says.

### `shape`

```python
shape(name: str) -> Optional[float]
```

The corner radius of the MD3 shape token `name` (`"small"`, `"medium"`, ... `"full"`), or `None` if it isn't one.

### `type_style`

```python
type_style(role: str) -> Optional[TypeStyle]
```

The font size, weight, line height and tracking of the MD3 type role `role`, or `None` if it isn't one.

**Constants**

- `BASELINE` = `dict of 49`
- `DRAG_START_PX` = `4.0`
- `LAYER_FLIP_THRESHOLD` = `0.0`
- `LAYER_VIEWPORT_MARGIN` = `8.0`
- `DENSITY` = `dict of 98`
- `DENSITY_LEVELS` = `('default', 'compact', 'dense')`
- `DENSE_TEXT_SIZE` = `13.0`
- `ELEVATION_LEVELS` = `dict of 6`
- `ROLES` = `tuple of 49`
- `SHAPES` = `dict of 6`
- `TYPE_SCALE` = `dict of 15`
- `RIPPLE_INITIAL_SCALE` = `0.2`
- `RIPPLE_MS` = `dict of 5`
- `STATE_LAYER` = `{'hover': 0.08, 'focus': 0.1, 'pressed': 0.1, 'dragged': 0.16}`
- `FULL_RADIUS` = `9999.0`
- `HEIGHT_CLASSES` = `(('compact', 0.0), ('medium', 480.0), ('expanded', 900.0))`
- `MD3_TRACKING` = `dict of 15`
- `MD3_TRACKING_TYPOGRAPHY` = `dict of 15`
- `WIDTH_CLASSES` = `tuple of 5`

## Widgets

`tess_ui.widgets`: One function per MD3 widget, called against a window.

### `accordion_header`

```python
accordion_header(
    window: 'Window',
    title: str,
    expanded: bool = False,
    width: float = 360.0,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

An accordion header: a title and a chevron that turns over when `.expanded` (a `Signal`) is on. A click, Enter or Space toggles it; `.on_change(fn)` hears the user's toggles.

### `badge`

```python
badge(
    window: 'Window',
    label: str | None = None,
    width: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's badge: a 6 px `error` dot when `label=None`, otherwise a 16 px pill with a `label_small` `on_error` label (`width` defaults to fit it).

### `button`

```python
button(
    window: 'Window',
    label: str,
    width: float,
    height: float,
    variant: str = 'filled',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    corner_radius: float | None = None,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

MD3's button. `variant`: elevated, filled, filled_tonal, outlined or text.

### `button_group`

```python
button_group(
    window: 'Window',
    labels: list[str],
    width: float,
    height: float,
    variant: str = 'filled',
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[int], Any] | None = None
) -> Widget
```

MD3's button group: one button per label, `width`x`height`, 8 px apart; parts `b0`, `b1`, ... While one is pressed, its corners tighten and it grows 12 px, its neighbours sharing the loss, and it all comes back on release -- the intent of `tess_re`'s, whose reflow compounded and never restored.

### `card`

```python
card(
    window: 'Window',
    width: float,
    height: float,
    variant: str = 'elevated',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

MD3's card: elevated, filled or outlined. Content-free: add to `.node`.

### `carousel`

```python
carousel(
    window: 'Window',
    width: float,
    height: float,
    layout: str = 'multi_browse',
    items: Optional[list[Any]] = None,
    x: float | None = None,
    y: float | None = None,
    *,
    label: str | None = None,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's carousel: a clip holding items 16 px in, 8 apart and 8 above and below, each masked to 28 px corners (`extra_large`) on `surface_container_highest`. `hero` and `multi_browse` snap through large/medium/small slots (`small` 56, `medium` 112, `large` what's left), items before the current one small; moving blends the widths.

### `checkbox`

```python
checkbox(
    window: 'Window',
    background: tuple[int, int, int, int],
    width: float,
    height: float,
    checked: bool = False,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> controls.Checkbox
```

MD3's checkbox, `width`×`height` its touch target. A click, Space or Enter toggles it; `.checked` is its state.

### `chip`

```python
chip(
    window: 'Window',
    label: str,
    width: float,
    variant: str = 'assist',
    icon: str | None = None,
    selected: bool = False,
    removable: bool = False,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None,
    on_remove: Callable[[], Any] | None = None
) -> Widget
```

MD3's chip: assist, filter, input or suggestion, 32 px tall, with an optional leading `icon`.

### `colour_area`

```python
colour_area(
    window: Window,
    value: str = '#000000',
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> colour_controls.ColourArea
```

The square of saturation (across) and value (up) for the colour's hue; `width=` and `height=` size it (256 by 176). `.hue` is the hue the picker remembers for a colour with none of its own.

### `colour_field`

```python
colour_field(
    window: Window,
    channel: str = 'hex',
    value: str = '#000000',
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> colour_controls.ColourField
```

A text field for the `channel` (`"hex"`, `"red"`, `"green"`, `"blue"` or `"alpha"`) of the colour; `.error` is a `Signal` that says the text typed is not a colour.

### `colour_strip`

```python
colour_strip(
    window: Window,
    channel: str = 'hue',
    value: str = '#000000',
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> colour_controls.ColourStrip
```

A strip that picks the `channel` (`"hue"` or `"alpha"`) of the colour; `width=` and `height=` size it (256 by 24).

### `colour_swatches`

```python
colour_swatches(
    window: Window,
    value: str = '#000000',
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> colour_controls.ColourSwatches
```

A row of the theme's colour roles (`roles=` names others); pressing one sets `.value` to its colour.

### `circular_progress`

```python
circular_progress(
    window: 'Window',
    size: float = 48.0,
    value: Optional[float] = 0.0,
    x: float | None = None,
    y: float | None = None,
    foreground: tuple[int, int, int, int] | None = None,
    **kwargs: Any
) -> controls.CircularProgress
```

MD3's circular progress; `value=None` spins indeterminately.

### `date_picker_day`

```python
date_picker_day(
    window: 'Window',
    day: int,
    selected: bool = False,
    today: bool = False,
    outside_month: bool = False,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    on_click: Any = None,
    theme: Any = None
) -> Any
```

MD3's date-picker day: a 48 px target holding a 40 px circle with a `body_large` number. Selected, the circle is `primary` with `on_primary`; today (unselected) is outlined in `primary`; outside the month the number is `on_surface_variant`.

### `dialog`

```python
dialog(
    window: 'Window',
    headline: str,
    supporting_text: str,
    width: float,
    height: float,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    actions: list[tuple[str, Optional[Callable[[], Any]]]] | None = None,
    theme: 'Theme | None' = None
) -> overlays.Dialog
```

MD3's dialog (`tess_ui.overlays.Dialog`). `open()` it; Escape or an action closes it.

### `divider`

```python
divider(
    window: 'Window',
    length: float,
    orientation: str = 'horizontal',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's divider: a 1 px `outline_variant` line `length` long. `border_color`/`border_width` recolour or thicken it.

### `extended_fab`

```python
extended_fab(
    window: 'Window',
    label: str,
    width: float,
    icon: str | None = None,
    variant: str = 'primary',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

MD3's extended FAB: an optional leading icon and a label, 56 px tall.

### `fab`

```python
fab(
    window: 'Window',
    icon: str,
    size: str = 'default',
    variant: str = 'surface',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    label: str | None = None,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

MD3's floating action button. `size`: small (40), default (56) or large (96, with a 36 px icon).

### `graph_node`

```python
graph_node(
    window: 'Window',
    graph: 'Widget',
    label: str,
    x: float,
    y: float,
    width: float,
    height: float,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> 'Widget'
```

A node in a `node_graph`: a `surface_container_high` card with 12 px corners and an `outline_variant` border, a 32 px `title_small` title bar (`surface_container_highest`) over its body, at `x`, `y` in the graph's coordinates. Drag it to move it (its edges follow); focused, the arrow keys move it 8 px.

### `icon`

```python
icon(
    window: 'Window',
    name: str,
    foreground: tuple[int, int, int, int],
    size: float,
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None,
    label: str | None = None
) -> 'Widget'
```

One of Tesserae's icons (`tess_ui.icons`: home, search, menu, close, check, arrow_back, add, settings, expand_more, remove, arrow_forward, chevron_right), `size` square in `foreground`. It is Tesserae's own Icon.

### `icon_button`

```python
icon_button(
    window: 'Window',
    icon: str,
    size: float = 40.0,
    variant: str = 'standard',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    label: str | None = None,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

MD3's icon button. `variant`: standard, filled, filled_tonal or outlined.

### `image`

```python
image(
    window: 'Window',
    path: str,
    width: float,
    height: float,
    fit: str = 'fill',
    x: float | None = None,
    y: float | None = None,
    *,
    label: str | None = None
) -> 'Widget'
```

An image from a file, `width`x`height`, `fit` cover, contain or fill. Tesserae decodes the file (`tess_utils.decode_image_file`: PNG, JPEG, GIF or WebP) and builds the node itself (`window.create("image")` with the pixels).

### `svg`

```python
svg(
    window: 'Window',
    source: 'str | Path | bytes',
    width: float | None = None,
    height: float | None = None,
    x: float | None = None,
    y: float | None = None,
    *,
    color: str | None = None,
    base: 'str | Path | None' = None,
    label: str | None = None
) -> 'Widget'
```

An SVG drawn by the engine: `source` is a `.svg` or `.svgz` file, or the document's text or bytes. It is scaled to fit `width` by `height`, or one of them if the other is left out.

### `linear_progress`

```python
linear_progress(
    window: 'Window',
    width: float,
    height: float = 4.0,
    value: Optional[float] = 0.0,
    x: float | None = None,
    y: float | None = None,
    foreground: tuple[int, int, int, int] | None = None,
    **kwargs: Any
) -> controls.LinearProgress
```

MD3's linear progress; `value=None` sweeps indeterminately.

### `link`

```python
link(
    window: 'Window',
    content: str,
    width: float,
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None
) -> Widget
```

A link: `body_large` text in `primary`, `role="link"`, a Tab stop that Enter follows (`on_click`).

### `list_`

```python
list_(
    window: 'Window',
    items: list[Any],
    width: float = 360.0,
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None,
    selectable: str | None = None,
    selected: int | list[int] | None = None,
    announce: str | None = '{count} selected',
    unselectable: list[int] | None = None,
    label: str | None = None,
    select_all_key: bool = True,
    select_on_focus: bool = False,
    empty_text: str | None = None,
    on_context: Callable[[int], Any] | None = None
) -> Widget
```

Lays out `list_item(...)`s (or any nodes) as MD3's list: a column `width` wide. The items move into it.

### `list_item`

```python
list_item(
    window: 'Window',
    headline: str,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    supporting_text: str | None = None,
    width: float = 360.0,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None,
    selected: bool = False,
    disabled: bool = False
) -> Widget
```

One MD3 list row: a `body_large` headline, 56 px tall, or 72 with `supporting_text` (`body_medium`, `on_surface_variant`) under it; 24 px `on_surface_variant` icons either side. Parts: `headline`, `supporting`, `leading`, `trailing`.

### `loading_indicator`

```python
loading_indicator(
    window: 'Window',
    size: float = 48.0,
    foreground: tuple[int, int, int, int] | None = None,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> controls.LoadingIndicator
```

MD3's loading indicator: a shape morphing forever.

### `menu`

```python
menu(
    window: 'Window',
    items: list[Any],
    width: float = 200.0,
    *,
    theme: 'Theme | None' = None
) -> overlays.Menu
```

MD3's menu (`tess_ui.overlays.Menu`) of `menu_item(...)`s or `(label, fn)` pairs. `open(anchor)` below a node, `open_at(x, y)`, or `attach_context(node)` for a context menu (right-click, long press, the Menu key, Shift+F10).

### `menu_item`

```python
menu_item(
    window: 'Window',
    label: str,
    icon: str | None = None,
    submenu: bool | list[Any] = False,
    width: float = 200.0,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    on_click: Callable[[], Any] | None = None,
    theme: 'Theme | None' = None
) -> Widget
```

One of MD3's 48 px menu items, for `menu(...)`: a `label_large` label, an optional 24 px leading `icon`, and a trailing chevron when `submenu`. `on_click` runs when it's chosen (the menu closes).

### `navigation_drawer`

```python
navigation_drawer(
    window: 'Window',
    labels: list[str],
    icons: list[str],
    selected: int | None = None,
    modal: bool = False,
    width: float = 360.0,
    height: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's navigation drawer: `surface_container_low`, 12 px in, each item 56 px with a 24 px icon and a `label_large` label; the selected one a full-width `secondary_container` pill. `modal=True` is the modal drawer's look (rounded on its end side); open it as an overlay with `tess_ui.overlays.NavigationDrawer`.

### `navigation_rail`

```python
navigation_rail(
    window: 'Window',
    labels: list[str],
    icons: list[str],
    selected: int | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    style: dict[str, Any] | None = None
) -> Widget
```

MD3's navigation rail: 80 px wide on `surface`, each item a 24 px icon over a `label_medium` label; the selected item's icon sits in a 56x32 `secondary_container` pill, in `on_secondary_container`. `.selected`, `.on_change(fn)`; the up and down arrows move it.

### `node_graph`

```python
node_graph(
    window: 'Window',
    width: float,
    height: float,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> 'Widget'
```

A node graph's viewport: a clipped `surface_container_low` area whose content pans and zooms. Drag the background to pan; the wheel zooms about the pointer (`ZOOM_RANGE`).

### `pagination`

```python
pagination(
    window: 'Window',
    page_count: int,
    current: int = 0,
    x: float | None = None,
    y: float | None = None,
    *,
    max_visible: int = 7,
    theme: 'Theme | None' = None
) -> Widget
```

Previous, a numbered button per page, and next: 40 px circles 4 px apart, `label_large` numbers in `on_surface_variant`, the current page `primary` with an `on_primary` number. `.current` is a `Signal` (0-based) and `.on_change(fn)` hears the user's moves.

### `period_selector`

```python
period_selector(
    window: 'Window',
    selected: str = 'AM',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: Any = None
) -> Any
```

MD3's AM/PM period selector: 52x80, two 40 px halves in a 1 px `outline` frame with 8 px corners; the selected half `tertiary_container`/`on_tertiary_container`, the other `on_surface_variant`. `.period` (`"AM"`/`"PM"`) is a `Signal`; a click, Enter or the arrow keys switch it; `.on_change(fn)` hears the user's switches.

### `popover`

```python
popover(
    window: 'Window',
    supporting_text: str,
    subhead: str | None = None,
    width: float = 312.0,
    *,
    actions: list[tuple[str, Optional[Callable[[], Any]]]] | None = None,
    anchor: Any = None,
    theme: 'Theme | None' = None
) -> overlays.Popover
```

MD3's rich tooltip, `tess_re`'s popover (`tess_ui.overlays.Popover`). `open(anchor)` it, or `attach(anchor)` (or `anchor=`) to open and close it on the anchor's click; an outside press, Escape or an action closes it.

### `radio_button`

```python
radio_button(
    window: 'Window',
    size: float = 48.0,
    selected: bool = False,
    x: float | None = None,
    y: float | None = None,
    group: Optional[controls.RadioGroup] = None,
    **kwargs: Any
) -> controls.RadioButton
```

MD3's radio button, `size` its touch target; pass a shared `controls.RadioGroup()` as `group=` for buttons that exclude each other.

### `search_bar`

```python
search_bar(
    window: 'Window',
    placeholder: str,
    width: float,
    leading_icon: str | None = 'search',
    trailing_icons: list[str] | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    disabled: bool = False,
    clear_label: str | None = None,
    controlled: bool = False,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's search bar: a 56 px `surface_container_high` pill with elevation, a leading icon (`on_surface`), a `body_large` field whose `placeholder` is hint text in `on_surface_variant`, and trailing icon buttons (`on_surface_variant`). `.query` is a `Signal` of what's typed; `.on_query(fn)` hears each change.

### `search_view`

```python
search_view(
    window: 'Window',
    width: float,
    height: float,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    bar: Widget | None = None,
    results: list[tuple[str, Optional[Callable[[], Any]]]] | None = None,
    theme: 'Theme | None' = None
) -> 'SearchView'
```

MD3's docked search view (`tess_ui.overlays.SearchView`): the results panel under a `search_bar`, `height` its most. Give it the `bar` and it opens and closes with it; `set_results([(text, fn)])`.

### `segmented_button`

```python
segmented_button(
    window: 'Window',
    labels: list[str],
    width: float | None = None,
    height: float = 40.0,
    selected: 'int | list[int] | None' = None,
    multi: bool = False,
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's outlined segmented button: equal segments in one 1 px `outline` pill, 1 px dividers between them, `label_large` labels in `on_surface`. A selected segment is `secondary_container` with an 18 px check before its `on_secondary_container` label.

### `side_sheet`

```python
side_sheet(
    window: 'Window',
    width: float = 360.0,
    height: float | None = None,
    modal: bool = False,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> 'Widget | overlays.SideSheet'
```

MD3's side sheet. `modal=True` is `tess_ui.overlays.SideSheet` (an overlay: `open()` it); otherwise a standard sheet, a `surface` panel in the layout.

### `slider`

```python
slider(
    window: 'Window',
    background: tuple[int, int, int, int],
    width: float,
    height: float,
    value: float = 0.0,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> controls.Slider
```

MD3's slider; `value` in 0.0..=1.0 unless `min=`/`max=` say otherwise. Dragging and the arrow keys set `.value`.

### `snackbar`

```python
snackbar(
    window: 'Window',
    text: str,
    width: float,
    action_label: str | None = None,
    closable: bool = False,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    on_action: Callable[[], Any] | None = None,
    duration: int | None = 4000,
    theme: 'Theme | None' = None
) -> overlays.Snackbar
```

MD3's snackbar (`tess_ui.overlays.Snackbar`). `open()` it; it hides itself after `duration` ms (`None` keeps it).

### `spin_box`

```python
spin_box(
    window: 'Window',
    value: float | str = 0,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> controls.SpinBox
```

A number field between − and + buttons (`min=`, `max=`, `step=`). `value` may be a number or its text, as `tess_re`'s took.

### `splitter`

```python
splitter(
    window: 'Window',
    first: Any,
    second: Any,
    width: float,
    height: float,
    orientation: str = 'horizontal',
    position: float = 0.5,
    x: float | None = None,
    y: float | None = None,
    *,
    label: str | None = None,
    theme: 'Theme | None' = None
) -> Widget
```

Two panes and the handle between them: `first` and `second` (nodes or widgets) share `width` (a `horizontal` splitter) or `height` (`vertical`) less the 16 px handle, `first` getting `.position` (a `Signal`, 0..1) of it. The handle holds MD3's 4x48 `outline` drag handle, shows an `ew_resize` (or `ns_resize`) cursor, and is a focusable `role="separator"`: dragging it (with pointer capture) puts the split under the pointer, clamped, at once; the arrow keys move it by 5%, Home and End to the ends.

### `split_button`

```python
split_button(
    window: 'Window',
    label: str,
    width: float,
    height: float,
    variant: str = 'filled',
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    on_click: Callable[[], Any] | None = None,
    on_menu: Callable[[], Any] | None = None
) -> Widget
```

MD3's split button: a `leading` action and a `trailing` chevron, parts of the returned `Widget`. While it's hovered, the corners where the two meet tighten, as `tess_re`'s did.

### `status_bar`

```python
status_bar(
    window: 'Window',
    text: str,
    width: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    style: dict[str, Any] | None = None
) -> Widget
```

A window-bottom status strip: 24 px of `surface_container` with `label_small` text in `on_surface_variant`, announced politely when its text changes. `style` is laid over its own: `{height: 32}`, `background`, ...

### `switch`

```python
switch(
    window: 'Window',
    width: float = 52.0,
    height: float = 48.0,
    selected: bool = False,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> controls.Switch
```

MD3's switch, `width`×`height` its touch target (the track is MD3's 52×32); `.selected` is its state.

### `tabs`

```python
tabs(
    window: 'Window',
    labels: list[str],
    icons: list[str] | None = None,
    selected: int | None = None,
    width: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's primary tabs: 48 px tall, or 64 with `icons`; the labels `title_small`, `primary` when selected and `on_surface_variant` otherwise; a 3 px `primary` indicator under the selected label that slides to a new one; a 1 px `surface_variant` divider below. `.selected` (a `Signal`), `.on_change(fn)`; the left and right arrows move the selection.

### `text`

```python
text(
    window: 'Window',
    content: str,
    typography_role: str = 'body_medium',
    color: str = 'on_surface',
    width: float | None = None,
    x: float | None = None,
    y: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

Plain text in a type role and a colour of the theme: `color` is a colour role (`on_surface` by default) or any colour string. `.content` is a `Signal`; setting it re-measures the text in its resolved font, keeping `width` when one was given.

### `time_input_field`

```python
time_input_field(
    window: 'Window',
    value: int | str = 0,
    unit: str = 'hour',
    x: float | None = None,
    y: float | None = None,
    *,
    label: str | None = None,
    theme: Any = None
) -> Any
```

MD3's time input field: 96x72, `surface_container_highest` with 8 px corners and a centred `display_medium` numeral in `on_surface`; focused, `primary_container` with a 2 px `primary` outline. `unit` is `"hour"` (0-23) or `"minute"` (0-59).

### `time_picker_dial`

```python
time_picker_dial(
    window: 'Window',
    hour: int = 0,
    minute: int = 0,
    size: float = 256.0,
    x: float | None = None,
    y: float | None = None,
    **kwargs: Any
) -> 'controls.TimePickerDial'
```

MD3's time picker dial (a Tesserae control): `.hour`, `.minute` and `.mode` are `Signal`s.

### `toolbar`

```python
toolbar(
    window: 'Window',
    variant: str = 'docked',
    orientation: str | None = None,
    vibrant: bool = False,
    width: float | None = None,
    height: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

MD3's toolbar, for action icon buttons: add them to `.node`. `docked` spans its width, 64 px tall; `floating` is a pill with elevation, horizontal or vertical.

### `tooltip`

```python
tooltip(
    window: 'Window',
    text: str,
    width: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    anchor: Any = None,
    theme: 'Theme | None' = None
) -> overlays.Tooltip
```

MD3's plain tooltip (`tess_ui.overlays.Tooltip`). `attach(anchor)` (or `anchor=`) shows it on hover and keyboard focus.

### `top_app_bar`

```python
top_app_bar(
    window: 'Window',
    title: str,
    leading_icon: str | None = None,
    trailing_icons: list[str] | None = None,
    width: float | None = None,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None,
    window_controls: bool | None = None,
    style: dict[str, Any] | None = None
) -> Widget
```

MD3's small top app bar: 64 px of `surface`, a `title_large` title, an optional leading icon button (`on_surface`) and trailing ones (`on_surface_variant`), each 48 px. Parts: `title`, `leading`, `trailing0`, ...; wire them with `on_click(fn, part="leading")`.

### `tree_node`

```python
tree_node(
    window: 'Window',
    title: str,
    depth: int = 0,
    expanded: bool = False,
    leaf: bool = False,
    width: float = 360.0,
    x: float | None = None,
    y: float | None = None,
    border_color: tuple[int, int, int, int] | None = None,
    border_width: float | None = None,
    *,
    theme: 'Theme | None' = None
) -> Widget
```

A tree row, indented by its `depth`, `role="treeitem"` at `level` `depth + 1`. A branch has a chevron (pointing right, down when `.expanded`), toggled by a click, Enter or Space, and set by the right and left arrows.

### `video`

```python
video(
    window: 'Window',
    width: float,
    height: float,
    fit: str = 'fill',
    x: float | None = None,
    y: float | None = None,
    *,
    label: str | None = None
) -> 'Widget'
```

A surface for video frames (an `image` node Tesserae builds). `video.frame(rgba, width, height)` shows a frame (RGBA bytes, `width*height*4` of them); frames can change size.

## Controls

`tess_ui.controls`: MD3's stateful controls.

### `Checkbox`

```python
class Checkbox(
    window: Any,
    *,
    checked: Optional[bool] = False,
    color: Optional[RGBA] = None,
    error: bool = False,
    **kwargs: Any
) -> None  # extends Control
```

MD3's checkbox: an 18 px box with a 2 px outline, filled with `primary` and a check mark in `on_primary` when checked. `color` replaces `primary` (a fragment's `background:`).

Also has everything `Control` has.

### `Control`

```python
class Control(
    window: Any,
    *,
    theme: Optional[Theme] = None,
    label: Optional[str] = None,
    disabled: bool = False,
    listen: Optional[Listen] = None,
    size: Optional[float] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
    density: str = ''
) -> None
```

The shared part of every control. A subclass sets `role`, builds its drawing in `_build()`, paints its state in `_paint(animate)` (reading its `Signal`s, so a change repaints), and acts in `_activate()` when the user clicks it or presses Space or Enter.

- `color(role: str) -> RGBA`: A colour role of this control's theme, or MD3's baseline.
- `destroy() -> None`: Stops the control and frees its nodes.
- `dispose() -> None`: Stops the control (its repainting and listeners) but leaves its node, for a caller about to free the tree it sits in.
- `on_change(fn: Callable[[Any], None]) -> Callable[[], None]`: Calls `fn(value)` after each change the user makes.
- `set_theme(theme: Theme) -> None`: Re-tints the control for `theme`, at once.

### `RadioButton`

```python
class RadioButton(
    window: Any,
    *,
    selected: bool = False,
    group: Optional[RadioGroup] = None,
    color: Optional[RGBA] = None,
    error: bool = False,
    **kwargs: Any
) -> None  # extends Control
```

MD3's radio button: a 20 px ring, 2 px wide, in `on_surface_variant`, and when selected a `primary` ring with a 10 px `primary` dot that grows in. A click selects it (it never deselects itself); in a `group`, it deselects the others.

Also has everything `Control` has.

### `RadioGroup`

```python
class RadioGroup() -> None
```

Radio buttons that exclude each other, as HTML's same-`name` radios. Selecting one deselects the rest.

- `selected` *(property)*: The radio button that is selected, or `None`.

### `CircularProgress`

```python
class CircularProgress(
    window: Any,
    *,
    size: float = 48.0,
    thickness: float = 4.0,
    wavy: bool = False,
    **kwargs: Any
) -> None  # extends Indicator
```

MD3's circular progress indicator: a 4 px `primary` arc in a 48 px box. Determinate, the arc runs clockwise from 12 o'clock for the value's share of the circle; indeterminate, the arc spins (one turn per 1568 ms) while it lengthens and shortens (666 ms each way).

Also has everything `Indicator` has.

- `circle` *(property)*: The ring: clockwise from the top (the track's, and a plain arc's).
- `dispose() -> None`: Stops the indicator's repainting and loop but leaves its node.
- `radius` *(property)*: The ring's radius in view-box units (the box is 48 across however large the node is; the stroke is in pixels).
- `wave(phase: float) -> str`: The wavy arc's ring for a phase: a crest `WAVES` times round, as a closed polyline of 12 steps a crest.

### `LinearProgress`

```python
class LinearProgress(
    window: Any,
    *,
    width: float = 240.0,
    stop_indicator: bool = False,
    buffer: Optional[float] = None,
    thickness: float = 4.0,
    two_bar: bool = False,
    wavy: bool = False,
    **kwargs: Any
) -> None  # extends Indicator
```

MD3's linear progress indicator: a 4 px `surface_container_highest` track and a `primary` bar. Determinate, the bar fills to the value (sliding in over `medium1`); indeterminate, a bar 40% of the width sweeps across again and again (MD3's two-bar sweep, simplified to one).

Also has everything `Indicator` has.

- `dispose() -> None`: Stops the indicator's repainting and loop but leaves its node.

### `LoadingIndicator`

```python
class LoadingIndicator(
    window: Any,
    *,
    size: float = 48.0,
    contained: bool = False,
    **kwargs: Any
) -> None  # extends Indicator
```

MD3's loading indicator: a filled `primary` shape, 38 px in a 48 px box, morphing forever through a pentagon, a pill, a cookie and an oval, 650 ms per step, linear. These are the outlines `tess_re`'s MD3 handover defines (its `intended` pill and oval, not the diamonds `tess_re` drew).

Also has everything `Indicator` has.

### `RangeSlider`

```python
class RangeSlider(
    window: Any,
    *,
    low: float = 0.0,
    high: float = 1.0,
    min: float = 0.0,
    max: float = 1.0,
    step: Optional[float] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
    color: Optional[RGBA] = None,
    ticks: bool = False,
    value_indicator: bool = False,
    vertical: bool = False,
    size: Optional[str] = None,
    icon: Optional[str] = None,
    label: Optional[str] = None,
    **kwargs: Any
) -> None  # extends Slider
```

A slider with two handles: `low` and `high`, two `Signal`s, never crossing (`low <= high`). Each handle is its own stop for Tab, has the arrow, Page and Home/End keys (Home and End go to the ends of what that handle may reach), is its own slider for a screen reader (minimum and maximum) and has its own state layer and focus ring; the control itself is the group around them.

Also has everything `Slider` has.

- `dispose() -> None`: Stops the control (its repainting and listeners) but leaves its node, for a caller about to free the tree it sits in.
- `relabel(label: Optional[str]) -> None`: Names the handles from the group's new `label`.
- `set_theme(theme: Theme) -> None`: Re-tints the control for `theme`, at once.

### `Slider`

```python
class Slider(
    window: Any,
    *,
    value: float = 0.0,
    min: float = 0.0,
    max: float = 1.0,
    step: Optional[float] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
    color: Optional[RGBA] = None,
    ticks: bool = False,
    value_indicator: bool = False,
    vertical: bool = False,
    size: Optional[str] = None,
    icon: Optional[str] = None,
    **kwargs: Any
) -> None  # extends Control
```

MD3's slider: a 4 px track, `primary` up to the value and `surface_container_highest` after it, and a 20 px `primary` handle. Dragging the handle, or pressing anywhere on the track, sets the value (the pointer is captured, so a drag can leave the slider).

Also has everything `Control` has.

- `dispose() -> None`: Stops the control (its repainting and listeners) but leaves its node, for a caller about to free the tree it sits in.
- `on_input(fn: Callable[[float], None]) -> Callable[[], None]`: Calls `fn(value)` on every change the user makes, while a drag is still going (`on_change` hears the end of one).
- `width` *(property)*: The node's width: its length, or (stood up) the touch target's.

### `SpinBox`

```python
class SpinBox(
    window: Any,
    *,
    value: float = 0,
    min: Optional[float] = None,
    max: Optional[float] = None,
    step: float = 1,
    theme: Optional[Theme] = None,
    label: Optional[str] = None,
    disabled: bool = False,
    listen: Optional[Listen] = None,
    decimals: Optional[int] = None,
    prefix: str = '',
    suffix: str = '',
    wrap: bool = False,
    vertical: bool = False
) -> None
```

A number field between − and + buttons, as `tess_re`'s spin box was (MD3 has no spin box of its own, so it's built from MD3's parts: two 40 px icon buttons and a filled field).

- `color(role: str) -> RGBA`: A colour role of this control's theme, or MD3's baseline.
- `destroy() -> None`: Stops the spin box and frees its nodes.
- `dispose() -> None`: Stops the spin box (its repainting and listeners) but leaves its nodes, for a caller about to free the tree it sits in -- as a view does with its controls.
- `on_change(fn: Callable[[Any], None]) -> Callable[[], None]`: Calls `fn(value)` after each change the user makes.
- `set_theme(theme: Theme) -> None`: Re-tints the spin box for `theme`, at once.

### `Switch`

```python
class Switch(
    window: Any,
    *,
    selected: bool = False,
    color: Optional[RGBA] = None,
    icons: bool = False,
    **kwargs: Any
) -> None  # extends Control
```

MD3's switch: a 52×32 track and a handle that slides across it. Off, the track is `surface_container_highest` with a 2 px `outline` border and a 16 px `outline` handle; on, it's `primary` with a 24 px `on_primary` handle.

Also has everything `Control` has.

### `TimePickerDial`

```python
class TimePickerDial(
    window: Any,
    *,
    hour: int = 0,
    minute: int = 0,
    mode: str = 'hour',
    auto_advance: bool = True,
    size: float = 256.0,
    twelve: bool = True,
    selector: float = 48.0,
    hub: float = 8.0,
    **kwargs: Any
) -> None  # extends Control
```

MD3's time picker dial: a 256 px `surface_container_highest` face with the twelve hours (or the minutes, in fives) around it, a `primary` hand from the center to a 48 px `primary` selector, which shows its number in `on_primary`. With `twelve=False` (24-hour time) the hour face has two rings, as MD3's 24-hour dial does: 12 and 1 to 11 outside, 00 and 13 to 23 inside (00 at the top, 13 at one o'clock); the radius of a press picks the ring, and the minute face is the same as ever.

Also has everything `Control` has.

- `on_mode(fn: Callable[[str], None]) -> Callable[[], None]`: Calls `fn(mode)` when the dial moves itself on from the hour to the minutes after the user lets go.

**Constants**

- `DISABLED_CONTAINER` = `0.12`
- `DISABLED_CONTENT` = `0.38`
- `STATE_LAYER_SIZE` = `40.0`
- `TARGET_SIZE` = `48.0`

## Overlays

`tess_ui.overlays`: Dialogs, menus, snackbars, tooltips, sheets, drawers.

### `Dialog`

```python
class Dialog(
    window: Any,
    headline: str,
    text: str,
    *,
    width: float = 312.0,
    height: float = 200.0,
    actions: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's basic dialog: a `surface_container_high` panel with 28 px corners, a `headline_small` headline, `body_medium` supporting text, and text-button `actions` (`(label, fn)`, right- aligned, each closing it after calling `fn`), over a scrim. The actions are the shipped `Button`'s.

Also has everything `Overlay` has.

### `Menu`

```python
class Menu(
    window: Any,
    items: list[Any],
    *,
    width: float = 200.0,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's menu: a `surface_container` panel, 4 px corners, elevation 2, 8 px top and bottom, of 48 px `label_large` items (`(label, fn)`, or a ready `menu_item` widget). Clicking or Enter on an item calls it and closes the menu; the up and down arrows move between items (Home and End go to the first and last, typing the start of a label jumps to it); an outside press or Escape closes it.

Also has everything `Overlay` has.

- `attach_context(node: Any) -> Callable[[], None]`: Makes this `node`'s context menu: a right-click or a long press on it opens it at the pointer or finger, the Menu key or Shift+F10 (the focus in the node) below it.
- `open_at(x: float, y: float) -> None`: Opens it with its top-left corner at the window point `x`, `y`.
- `set_theme(theme: Theme) -> None`: Re-tints it, and its submenus, for `theme`, at once.

### `NavigationDrawer`

```python
class NavigationDrawer(
    window: Any,
    labels: list[str],
    icons: list[str],
    *,
    selected: Optional[int] = None,
    width: float = 360.0,
    theme: Optional[Theme] = None
) -> None  # extends _EdgeSheet
```

MD3's modal navigation drawer: `tess_ui.widgets.navigation_drawer`'s drawer, `modal=True`, over a scrim at the window's start; it slides in, and Escape closes it. Choosing an item closes it.

Also has everything `_EdgeSheet` has.

- `set_theme(theme: Theme) -> None`: Re-tints it for `theme`, at once.

### `Overlay`

```python
class Overlay(window: Any, widget: Widget) -> None
```

The shared part: a `Widget` shown as a layer. `modal` blocks input beneath it and traps focus; `dismissible` closes it on `dismiss`.

- `close() -> None`: Hides it and calls the `on_close` functions.
- `is_open` *(property)*: Whether it is showing.
- `on_close(fn: Callable[[], Any]) -> Callable[[], None]`: Calls `fn()` each time it closes.
- `open(anchor: Any = None, placement: str = 'below') -> None`: Shows it, next to `anchor` (a node) on the `placement` side, or centred if there is none.
- `set_theme(theme: Theme) -> None`: Re-tints it for `theme`, at once.

### `Popover`

```python
class Popover(
    window: Any,
    supporting_text: str,
    *,
    subhead: Optional[str] = None,
    width: float = 312.0,
    actions: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's rich tooltip, `tess_re`'s popover: a `surface_container` panel, 12 px corners, elevation 2, padded 16, with an optional `title_small` `subhead`, `body_medium` supporting text (both in `on_surface_variant`, the text wrapped to the width) and optional text-button `actions` (`(label, fn)`, in `primary`, each closing it after calling `fn`). It opens below its anchor and stays until an outside press, Escape or an action closes it; with actions, focus moves to the first.

Also has everything `Overlay` has.

- `attach(anchor: Any) -> Callable[[], None]`: Opens it below `anchor` when the anchor is clicked (or activated with Enter or Space), and closes it on the next.

### `SearchView`

```python
class SearchView(
    window: Any,
    *,
    bar: Optional[Widget] = None,
    width: float = 360.0,
    max_height: float = 336.0,
    results: Optional[list[tuple[str, Optional[Callable[[], Any]]]]] = None,
    max_results: int = 8,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's docked search view: the results under a search bar, a `surface_container_high` panel with 28 px corners and elevation, of 56 px `body_large` rows (`role="menuitem"`), at most `max_height` tall.

Also has everything `Overlay` has.

- `on_query(fn: Callable[[str], Any]) -> Callable[[], None]`: Hears the bar's typing (`fn(text)`).
- `set_results(results: list[tuple[str, Optional[Callable[[], Any]]]]) -> None`: Replaces the rows with `results`, `(text, fn)` each.

### `SideSheet`

```python
class SideSheet(
    window: Any,
    *,
    width: float = 360.0,
    label: Optional[str] = None,
    theme: Optional[Theme] = None
) -> None  # extends _EdgeSheet
```

MD3's modal side sheet (from its fragment): a `surface_container_low` panel `width` wide at the window's end, with 16 px corners on its open side, over a scrim; it slides in, and Escape closes it. Put its content in `.panel`.

Also has everything `_EdgeSheet` has.

### `Snackbar`

```python
class Snackbar(
    window: Any,
    text: str,
    *,
    width: float = 344.0,
    action: Optional[str] = None,
    on_action: Optional[Callable[[], Any]] = None,
    closable: bool = False,
    duration: Optional[int] = 4000,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's snackbar (from its fragment): 48 px of `inverse_surface`, `body_medium` `inverse_on_surface` text, an optional `action` text button (`inverse_primary`, calling `on_action` and closing) and an optional close icon button. It opens 24 px in and 72 px up from the bottom, isn't modal, ignores outside presses and Escape, and hides itself after `duration` ms (4000; `None` keeps it).

Also has everything `Overlay` has.

### `Tooltip`

```python
class Tooltip(
    window: Any,
    text: str,
    *,
    width: Optional[float] = None,
    theme: Optional[Theme] = None
) -> None  # extends Overlay
```

MD3's plain tooltip (from its fragment): 24 px of `inverse_surface` with `body_small` text, below its anchor. `attach(anchor)` shows it 500 ms after the anchor is hovered, or at once when it gets keyboard focus, and hides it when the pointer or focus leaves; an outside press or Escape closes it too.

Also has everything `Overlay` has.

- `attach(anchor: Any) -> Callable[[], None]`: Shows it for `anchor` on hover and keyboard focus.
- `open(anchor: Any = None, placement: str = 'below') -> None`: As `Overlay.open`, except that a tooltip whose text is empty or only whitespace never opens.

### `dismiss_surface`

```python
dismiss_surface(node: Any) -> bool
```

Closes the overlay (a dialog, a sheet, a menu, ...) that `node` is in, the nearest one up its parents, as its own `close()` does. A `surface.dismiss` handler, such as a `TitleBar`'s `dismiss` button, calls this.

## File dialog

`tess_ui.file_dialog`: Opening the file dialog from Python and hearing the paths.

### `FileDialogRequest`

```python
class FileDialogRequest(viewmodel: Any, prefix: str = 'file_') -> None
```

The names a `FileDialog` call binds, and the callbacks for what the person chose. See the module's note.

- `close() -> None`: Closes the dialog with no answer and without calling `on_cancel`.
- `is_open` *(property)*: Whether the dialog is showing.
- `show(*, mode: str = 'open', multiple: bool = False, start: str = '', root: str = '', filters: list[Any] | None = None, filter: int = 0, show_hidden: bool = False, filename: str = '', headline: str = '', accept_label: str = '', on_accept: Callable[[list[str]], Any] | None = None, on_cancel: Callable[[], Any] | None = None) -> None`: Opens the dialog.

## File browser

`tess_ui.file_browser`: The file dialog's state and rules, with no window.

### `FileBrowser`

```python
class FileBrowser(
    fs: FileSystem | None = None,
    *,
    mode: str = 'open',
    multiple: bool = False,
    start: str = '',
    root: str = '',
    filters: Iterable[Any] | None = None,
    filter_index: int = 0,
    show_hidden: bool = False,
    name: str = '',
    clock: Callable[[], float] = monotonic
) -> None
```

One file dialog's state. See the module's note.

- `activate(index: int) -> str`: Opens the row: a folder is entered (returns `"entered"`), a file is chosen (returns `"accept"`, for the dialog to finish with it).
- `back() -> bool`: Goes back to the folder before this one.
- `can_back` *(property)*: Whether there is a folder to go back to.
- `can_forward` *(property)*: Whether there is a folder to go forward to (after a Back).
- `can_up` *(property)*: Whether there is a folder above (not at the top of the file system, nor at the root).
- `click(index: int, *, ctrl: bool = False, shift: bool = False) -> str`: A press on row `index`.
- `crumbs` *(property)*: The path as a trail: from the root (or the file system's own, `/` or a drive) to the current folder, each `{name, path}`.
- `current_filter` *(property)*: The file type in use.
- `exists` *(property)*: A save whose file is there already, which wants the person's yes before it is written over.
- `filename() -> str`: The save name as it will be written: what was typed, and the extension of the filter when the name has none.
- `forward() -> bool`: Goes forward again after a Back.
- `home() -> bool`: Goes to the person's home folder, or to the root when home is outside it.
- `make_folder(name: str) -> bool`: Makes the folder `name` in the current one and selects it.
- `move(to: int, *, extend: bool = False) -> None`: Puts the keyboard on row `to` (held to the rows there are) and selects it; `extend` (several allowed) keeps the rows from the anchor to it.
- `navigate(target: str) -> bool`: Goes to the folder `target` (`~` is home; a relative one is read from the current folder).
- `offer(places: Iterable[Any]) -> list[dict[str, str]]`: The places a sidebar may show, from `places` (each a mapping with a `path` and optionally a `name`, default the folder's name, and an `icon`, default `folder`): `~` read as home, the path made normal, an entry with no path, one that is listed twice and one outside the root left out.
- `on_change(fn: Callable[[], None]) -> Callable[[], None]`: Calls `fn()` after each operation that may have changed anything.
- `press(key: str, *, shift: bool = False, ctrl: bool = False, alt: bool = False) -> str`: A key pressed in the list (`key` as the engine names it: `arrow_up`, `page_down`, `enter`, `a`).
- `problem` *(property)*: Why a save name will not do (empty when it will, or when none is typed yet).
- `refresh() -> bool`: Reads the current folder again, keeping what is selected that is still there.
- `result() -> list[str] | None`: The answer, or `None` while `valid` is false.
- `reveal(offset: float) -> float`: The scroll offset (pixels) that shows the cursor row, starting from `offset`: unchanged when it is in view already.
- `select_all() -> None`: Every selectable row (several allowed).
- `set_filter(index: int) -> None`: Chooses the type filter `index`; a file it hides stops being selected.
- `set_show_hidden(shown: bool) -> None`: Shows or hides the entries whose names start with a dot.
- `submit_path(text: str) -> bool`: What Enter in the path bar does: a folder is entered; an existing file is selected, in its own folder (an open dialog) or has its name taken (a save).
- `target` *(property)*: The paths OK would give now (empty when there is nothing valid to give).
- `up() -> bool`: Goes to the folder above, unless this is the top (the file system's, or the root).
- `valid` *(property)*: Whether OK may be pressed.

### `Filter`

```python
class Filter(label: str, patterns: tuple[str, ...]) -> None
```

A choice in the type list: a `label` and the glob `patterns` a file's name must match (case does not count) to be shown.

- `extension` *(property)*: The extension a file saved under this filter gets when its name has none: the first pattern written `*.ext` with nothing wild in `ext`, else empty.
- `matches(name: str) -> bool`: Whether a file called `name` is of this type.

### `read_filters`

```python
read_filters(filters: Iterable[Any] | None) -> list[Filter]
```

The filters a dialog is given (`{label, patterns}` mappings, `(label, patterns)` pairs or `Filter`s), then `All files` unless one already shows everything.

## File system

`tess_ui.filesystem`: The disk as the file dialog sees it, which a test can swap.

### `FileSystem`

```python
class FileSystem(*args, **kwargs)
```

What the dialog needs of a file system.

- `cwd() -> str`: The working folder.
- `exists(path: str) -> bool`: Whether there is anything at `path`, a broken link included.
- `home() -> str`: The person's home folder.
- `is_dir(path: str) -> bool`: Whether `path` is a folder (a link to one is).
- `list_dir(path: str) -> list[Entry]`: The entries of the folder `path`, in no particular order.
- `make_dir(path: str) -> None`: Makes the folder `path` (its parent must be there).
- `read_bytes(path: str, limit: int) -> bytes`: The first `limit` bytes of the file `path` (a preview reads a little of a file, never all of a big one).
- `real_path(path: str) -> str`: `path` with symlinks followed, as a root's check wants it.

### `LocalFileSystem`

```python
class LocalFileSystem()
```

The disk.

- `cwd() -> str`: The working folder.
- `exists(path: str) -> bool`: Whether there is anything at `path`, a broken link included.
- `home() -> str`: The person's home folder.
- `is_dir(path: str) -> bool`: Whether `path` is a folder (a link to one is).
- `list_dir(path: str) -> list[Entry]`: The entries of the folder `path`: one `scandir` and one `stat` for each; a failure is a `FileSystemError` in words.
- `make_dir(path: str) -> None`: Makes the folder `path`; a name that is taken, or a place that will not take it, is a `FileSystemError`.
- `read_bytes(path: str, limit: int) -> bytes`: The first `limit` bytes of the file `path`; a file that cannot be read is a `FileSystemError` in words.
- `real_path(path: str) -> str`: `path` with its symlinks followed.

### `FileSystemError`

```python
class FileSystemError(message: str, path: str = '') -> None
```

A file system call that failed in a way to tell the person: `str(error)` is the sentence, `path` the place it is about.

### `Entry`

```python
class Entry(
    name: str,
    path: str,
    is_dir: bool,
    size: int | None,
    modified: float | None,
    hidden: bool
) -> None
```

One thing in a folder: its `name`, full `path`, whether it is a folder (a link to one is), its `size` in bytes and `modified` time (seconds since the epoch; `None` for a folder's size, and for either when the entry cannot be stat'ed, such as a broken link), and whether it is `hidden` (a name that starts with a dot).

### `default`

```python
default() -> FileSystem
```

The file system a dialog uses when it is not given one: the disk, unless `use` put another in its place.

### `use`

```python
use(filesystem: FileSystem | None) -> FileSystem
```

Makes `filesystem` the default (`None` puts the disk back) and returns the one it replaced, so a test can put that back.

## Icon browser

`tess_ui.icon_controls`: The icon picker's list, search and cursor, with no window.

### `IconBrowser`

```python
class IconBrowser(
    fs: FileSystem,
    folder: str = '',
    columns: int = 8,
    page_rows: int = 6,
    builtin: Iterable[str] | None = None
) -> None
```

The icons, a search and a cursor. `folder` is read once, here (and again by `refresh`); `columns` and `page_rows` shape the keys.

- `click(index: int) -> str | None`: A press on cell `index`: it is picked.
- `entry_named(name: str) -> IconEntry | None`: The icon `name` among all of them (not only the results), or `None`.
- `index_of(name: str) -> int`: The place of the icon `name` in the results, or -1.
- `move(to: int) -> None`: Puts the cursor on `to`, kept inside the results.
- `picked` *(property)*: The icon under the cursor.
- `press(key: str, *, ctrl: bool = False, in_field: bool = False) -> str | None`: A key.
- `refresh() -> None`: Reads the folder again (the files first, then the built-in icons, each by name without regard to case) and searches again.
- `reveal(offset: float, row_height: float, rows: int | None = None) -> float`: The scroll offset that keeps the cursor's row in a window of `rows` rows (`page_rows` when not given), as near to `offset` as it can be.
- `rows` *(property)*: The results in rows of `columns`.
- `set_query(query: str) -> None`: Keeps the icons whose name has every word of `query` in it (`arrow back` finds `arrow_back`), the ones whose name starts with the first word first; the cursor goes to the first.

### `IconEntry`

```python
class IconEntry(name: str, kind: str, path: str = '') -> None
```

One icon: its `name` (what `value` holds), its `kind` (`glyph`, `svg` or `png`) and the `path` of its file (empty for a built-in one).

## Font families

`tess_ui.font_families`: The installed font families the font list shows, and the provider that can be swapped.

### `FontListError`

```python
class FontListError
```

The installed families cannot be listed: `str(error)` says why.

### `families`

```python
families() -> list[str]
```

The installed families, sorted without regard to case, each once. Raises `FontListError` when the provider cannot say (the failure is kept as well, so a machine without `fc-list` is not asked again).

### `refresh`

```python
refresh() -> None
```

Forgets the kept answer: the next `families()` asks the provider again.

### `use`

```python
use(provider: Callable[[], Iterable[str]] | None) -> Callable[[], Iterable[str]]
```

Makes `provider` the one `families()` asks (`None` puts `fc-list` back), forgets the kept answer, and returns the provider it replaced so a test can put that back.

### `parse`

```python
parse(text: str) -> list[str]
```

The families in the output of `fc-list : family`: split on newlines and commas, trimmed, with the empty ones and the repeats left out (a family differing only in case is a repeat), sorted without regard to case. A comma or a backslash inside a name is escaped by `fc-list` with a backslash and is kept.

### `default_provider`

```python
default_provider() -> list[str]
```

Runs `fc-list : family` and returns its families (see `parse`). Raises `FontListError` when there is no `fc-list`, it fails, it takes more than `TIMEOUT` seconds or it lists none.

## Font browser

`tess_ui.font_controls`: The font list's search and cursor, with no window.

### `FontBrowser`

```python
class FontBrowser(families: list[str], page_rows: int = 8) -> None
```

The families, a search and a cursor. `families` must be sorted already (`tess_ui.font_families.families()` is); `page_rows` shapes Page Up and Page Down.

- `click(index: int) -> str | None`: A press on row `index` (-1 is none): it is picked.
- `index_of(family: str) -> int`: The place of `family` in the results, or -1.
- `move(to: int) -> None`: Puts the cursor on `to`, kept inside the results.
- `picked` *(property)*: The family under the cursor.
- `press(key: str, *, in_field: bool = False) -> str | None`: A key.
- `reveal(offset: float, row_height: float, rows: int | None = None) -> float`: The scroll offset that keeps the cursor's row in a window of `rows` rows (`page_rows` when not given), as near to `offset` as it can be.
- `set_query(query: str) -> None`: Keeps the families that have every word of `query` in them (without regard to case), the ones that start with the first word first; the cursor goes to the first.

## Key chords

`tess_ui.key_chords`: Key chords as text, `Ctrl+Alt+Shift+Meta+Key`.

### `normalise`

```python
normalise(text: str) -> str | None
```

`text` as the canonical chord, or `None` when it is not one: parts joined by `+` (spaces around them are fine), zero or more modifiers then exactly one key, a modifier named once at most. Any case is read.

### `from_event`

```python
from_event(
    key: str,
    *,
    ctrl: bool = False,
    alt: bool = False,
    shift: bool = False,
    meta: bool = False
) -> str | None
```

The chord for the key press `key` (the engine's name for it) with the modifiers held, or `None` when `key` is a modifier of its own or a key a chord cannot have.

### `canonical_key`

```python
canonical_key(name: str) -> str | None
```

The canonical name of the key `name` (as typed or as the engine reports it), or `None` when it is not a key a chord can have.

### `is_modifier_key`

```python
is_modifier_key(name: str) -> bool
```

Whether the engine's key `name` is a modifier or a lock, which is no key of a chord (`shift`, `control_left`, `alt_graph`, `caps_lock`, ...).

### `modifier_of`

```python
modifier_of(name: str) -> str | None
```

The modifier (`Ctrl`, `Alt`, `Shift` or `Meta`) the engine's key `name` is, or `None` for any other key, a lock included (`control_left` is `Ctrl`, `caps_lock` is `None`).

**Constants**

- `MODIFIERS` = `('Ctrl', 'Alt', 'Shift', 'Meta')`

## List editor

`tess_ui.list_controls`: The list editor's items and edits, with no window.

### `ListModel`

```python
class ListModel(
    kind: str = 'text',
    values: list[Any] | None = None,
    *,
    choices: Any = None,
    least: float | None = None,
    most: float | None = None,
    step: float | None = None,
    min_items: int = 0,
    max_items: int = 0
) -> None
```

The items of one kind, and the edits. `least`, `most` and `step` bound a number; `choices` are an enum's; `min_items` and `max_items` (0 for none) bound the length.

- `add() -> bool`: Appends the default item of the kind; does nothing at `max_items`.
- `can_add` *(property)*: Whether `add` would add: the list is below `max_items` (or has no bound).
- `can_remove` *(property)*: Whether `remove` would remove: the list is above `min_items`.
- `default() -> Any`: The item `add` makes: empty text, the least number (or 0), false, the first choice, black.
- `move(place: int, by: int) -> bool`: Moves item `place` by `by` places (kept inside the list); the item keeps its identity.
- `parse(text: str) -> Any`: The item `text` stands for (the text a row sends), or raises `ValueError`.
- `remove(place: int) -> bool`: Takes item `place` out; does nothing at `min_items` or for a place that is not there.
- `rows` *(property)*: For the view: each item as `{uid, value}`, the value as `shown` has it.
- `set(place: int, text: str) -> bool`: Changes item `place` to the item `text` stands for.
- `set_values(values: list[Any]) -> None`: Takes `values` as the list (the app's): every item is a new one.
- `shown(raw: Any) -> Any`: What a row shows for `raw`: the item as its kind has it, or the kind's nearest value.
- `values` *(property)*: The list: each item as it was set or as the person made it.

### `choices_of`

```python
choices_of(raw: Any) -> list[tuple[Any, str]]
```

The `(value, label)` pairs of `choices`: each a plain value (its label is its text) or a mapping with `value` and optionally `label`.

**Constants**

- `KINDS` = `('text', 'number', 'bool', 'enum', 'colour')`

## Combo box

`tess_ui.combobox_controls`: The combo box's options, text, list and keys, with no window.

### `ComboboxModel`

```python
class ComboboxModel(
    options: list[dict[str, Any]] | None = None,
    *,
    strict: bool = True,
    value: Any = '',
    page_rows: int = 8
) -> None
```

See the module's note.

- `escape() -> bool`: Escape: close the list and keep the text; closed already, Strict puts the value back.
- `key(name: str, *, alt: bool = False) -> bool`: A key the field heard.
- `label_of(value: Any) -> str`: The label of the option whose value is `value` (empty when there is none).
- `leave() -> None`: The field loses the focus (Tab): see the module's note.
- `pick(index: int) -> bool`: Pick row `index` (a press on it, or Enter): the value is its value, the field shows its label, the list closes.
- `reveal(offset: float, row_height: float) -> float`: The scroll offset that keeps the active row among `page_rows` rows.
- `revert() -> None`: Strict: the text goes back to the label of the value, the list closes.
- `row_enabled(index: int) -> bool`: Whether row `index` of the results exists and can be picked.
- `set_options(options: list[dict[str, Any]]) -> None`: The options are now these (a row without a `value` and a `label` is left out); the list is filtered again.
- `set_value(value: Any) -> None`: The view's own change of the value: the field shows its label.
- `type(text: str) -> None`: The person edited the text: the list narrows at once and opens, and no row is active.

## Charts

`tess_ui.charts`: The core of the charts, with no window: nice ticks, scales, the geometry of lines, areas, bars and gauges, decimation, descriptions and the series palette.

### `Scale`

```python
class Scale(
    domain_lo: float,
    domain_hi: float,
    range_lo: float,
    range_hi: float,
    inverted: bool = False
) -> None
```

A linear map from a data range to a pixel range: `Scale(0, 100, 10, 210)` puts 50 at pixel 110. With `inverted` the pixel range runs the other way, so for a y axis (`Scale(0, 100, top, bottom, inverted=True)`) the larger value is the higher one.

- `from_pixel(pixel: float) -> float`: The value at `pixel` (the inverse of `to_pixel` without clipping).
- `pixel_hi` *(property)*: The larger end of the pixel range.
- `pixel_lo` *(property)*: The smaller end of the pixel range.
- `to_pixel(value: float, clip: bool = False) -> float`: The pixel of `value`; with `clip` the result stays inside the pixel range.

### `PlotArea`

```python
class PlotArea(x: float, y: float, w: float, h: float) -> None
```

The rectangle inside a chart box that holds the plot: `PlotArea.of(400, 200, padding=(40, 8, 8, 24))` is `x=40, y=8, w=352, h=168`. `padding` is one number or `(left, top, right, bottom)`; the width and height never go below 0.

- `bottom` *(property)*: The y of the bottom edge.
- `of(width: float, height: float, padding: float | Sequence[float] = 0) -> PlotArea`: The plot area of a `width` by `height` box inside `padding`.
- `right` *(property)*: The x of the right edge.
- `scales(x_domain: tuple[float, float], y_domain: tuple[float, float]) -> tuple[Scale, Scale]`: `(x scale, y scale)` over this area; the y scale is inverted.

### `ChartGeometry`

```python
class ChartGeometry()
```

Data to pixels: the points of a line, the path data of lines and areas, the rectangles of bars, the arcs of a gauge and the nearest point to a pointer. Every method is static and deterministic; nothing is drawn.

- `area_path_data(points: Sequence[Any], baseline: float, smooth: bool = False) -> str`: SVG path data of the filled area between the line through `points` and the pixel row `baseline`; each run of points is its own closed shape.
- `bar_rects(values: Sequence[Sequence[Any]], categories: Sequence[Any], scales: tuple[Scale, Scale], mode: str = 'grouped', gap: float = 0.2, orientation: str = 'vertical') -> list[Bar]`: The bars of `values` (one list per series, one value per category).
- `gauge_arc(value: float, min: float, max: float, start_deg: float, end_deg: float, radius: float, thickness: float, cx: float = 0.0, cy: float = 0.0) -> Gauge`: The arc of a gauge centered at `(cx, cy)` from `start_deg` to `end_deg` (0 degrees is the top, angles grow clockwise; a three-quarter dial is -135 to 135), its outer `radius` and `thickness`.
- `line_path_data(points: Sequence[Any], smooth: bool = False) -> str`: SVG path data through `points`; each gap starts a new `M`.
- `line_points(values: Sequence[Any], scales: tuple[Scale, Scale], xs: Sequence[float] | None = None) -> list[tuple[float, float] | None]`: The pixel points of a series: `values` against `xs` (the index when omitted).
- `nearest_point(points: Sequence[Any], x: float) -> int | None`: The index of the point whose x is nearest to `x` (the earlier one on a tie), by binary search: `points` are `(x, y)` pairs in ascending x, with `None` for gaps (a gap is never returned).

### `Bar`

```python
class Bar(
    series: ForwardRef('int'),
    category: ForwardRef('int'),
    x: ForwardRef('float'),
    y: ForwardRef('float'),
    w: ForwardRef('float'),
    h: ForwardRef('float'),
    value: ForwardRef('float')
)
```

One bar: the series and the category (both indexes), its rectangle in pixels and the value it shows.

### `Gauge`

```python
class Gauge(
    track: ForwardRef('str'),
    fill: ForwardRef('str'),
    angle: ForwardRef('float'),
    fraction: ForwardRef('float'),
    needle: ForwardRef('tuple[float, float, float, float]'),
    arc: ForwardRef('str')
)
```

A gauge's geometry: `track` (the whole arc) and `fill` (from the start to the value, empty at the minimum) as path data of filled shapes, the value's `angle` in degrees (0 at the top, clockwise), its `fraction` of the range, the `needle` line `(x1, y1, x2, y2)` from the center to the middle of the arc's thickness, and `arc`, the open path along the middle of the thickness over the whole sweep: stroked as wide as the thickness and trimmed to a fraction, it draws the track or the fill, and the engine can animate the trim.

### `nice_ticks`

```python
nice_ticks(
    lo: float,
    hi: float,
    target: int = 5
) -> tuple[list[float], float, float, float]
```

`(tick_values, nice_lo, nice_hi, step)` for the range `lo` to `hi`: steps of 1, 2 or 5 times a power of ten, with about `target` ticks, the first at or below `lo` and the last at or above `hi`. The values are the nearest doubles of exact decimals (`0.3`, not `0.30000000000000004`).

### `format_tick`

```python
format_tick(value: float, step: float) -> str
```

The text of a tick: `value` with as many decimals as `step` needs (step 0.5 gives `2.5`, step 20 gives `40`), grouped by thousands.

### `time_ticks`

```python
time_ticks(lo: Any, hi: Any, target: int = 5) -> list[tuple[int, str]]
```

Ticks for a time axis: `(day_number, label)` pairs inside `lo` to `hi`, each bound an ISO date (`2026-03-01`) or a day number (days since 1970-01-01). The step is 1, 2, 7 or 14 days (weeks start on a Monday), 1, 3 or 6 months, or 1, 2, 5, 10, 20, 50... years, whichever gives the count nearest `target`.

### `decimate`

```python
decimate(
    xs: Sequence[float],
    ys: Sequence[float],
    columns: int
) -> tuple[list[float], list[float]]
```

Reduces a long series to what shows at `columns` pixels of width: the first and last point and, in each of `columns` equal slices of the x range, the lowest and the highest point, kept in their original order, so no peak or dip is lost. The result has at most `2 * columns + 2` points.

### `gap_runs`

```python
gap_runs(
    xs: Sequence[float],
    ys: Sequence[Any]
) -> list[tuple[list[float], list[float]]]
```

Splits a series at its gaps (`None` or NaN in `ys`) into runs of points with values.

### `describe`

```python
describe(
    kind: str,
    series: Sequence[Mapping[str, Any]],
    unit: str = '',
    limit: int = 3
) -> str
```

A sentence or two a screen reader can say for a chart: `Line chart, 3 series. CPU rises from 12 to 80 percent.` `kind` is `line`, `area`, `bar`, `sparkline` or `gauge`; each entry of `series` is `{"name": ..., "values": [...]}` (gaps are ignored); `unit` is the word after the last value (`percent`).

### `palette`

```python
palette(
    scheme: Mapping[str, Sequence[int]],
    n: int = 8
) -> list[tuple[int, int, int, int]]
```

`n` series colors (`(r, g, b, 255)`) made from a color scheme: the hue of `primary` and then hues a golden angle apart, at the chroma of the scheme's primary, tertiary and secondary (at least 48), on alternating tones chosen for the scheme's `surface`: every color is at least 3:1 against it (light schemes use tones 40 and 50, dark ones 80 and 70). The list is the same for the same scheme.

### `series_style`

```python
series_style(index: int) -> dict[str, Any]
```

The line style of series `index` (0 and up), so color is never the only cue: `dash` is a dash pattern in pixels (`()` is solid) and `marker` is the shape of the point (`circle`, `square`, `triangle`, `diamond`, `cross`). The 20 combinations of the two cycles are all different.

## Command palette

`tess_ui.palette`: The command palette's commands, matching, ranking, rows and keys, with no window.

### `PaletteModel`

```python
class PaletteModel(level: str = 'default') -> None
```

See the module's note. `rows` is what the list draws, each `{kind, ...}`: a `header` (`label`) or a `row` (a command: `index` its place in the snapshot, `title`, `runs`, `group`, `shortcut`, `description`, `reason`, `icon`, `enabled`), every one with its `height`.

- `begin(items: Any, level: Any) -> None`: The palette opens: the commands are these (and stay so while it is open), the query is empty and the first enabled row is active.
- `fit(width: float) -> None`: Lays the text of each row out in a container `width` wide: the group label shows only while there is a query and only if it fits beside the whole title (it hides before the title is cut); a title that is still cut keeps its full text as `tip` (the tooltip), the shortcut never shrinks.
- `has_icons` *(property)*: Whether any command of the snapshot has an icon: then every row keeps the icon column.
- `height() -> float`: The height of every row together.
- `hover(index: int) -> None`: The pointer is over row `index`: it becomes the active row.
- `key(name: str, viewport: float = 0.0) -> bool`: A key the field heard.
- `reachable() -> list[int]`: The rows the keys stop at: every command row, a disabled one too (its reason is read); never a header.
- `reveal(offset: float, viewport: float) -> float`: The scroll offset that shows the active row by the least scroll (the header above the first row comes with it).
- `run(index: int) -> Optional[Command]`: Runs the command of row `index` (Enter or a press): the palette closes, the command joins the recents, and `result` is it.
- `set_level(level: Any) -> None`: The density changed while the palette is open: the rows take the new heights and the active row stays.
- `top_of(index: int) -> float`: How far below the top of the list row `index` starts.
- `type(query: str) -> bool`: The person's edit: the list follows at once and the first enabled row is active.

### `prepare`

```python
prepare(items: Any, said: Optional[set[Any]] = None) -> list[Command]
```

The commands of the host's `Commands`: an item with no `Title` is ignored and a repeated `Group` and `Title` pair is ignored after the first, each with one warning (`said` keeps what has been said, so a palette says it once).

### `geometry`

```python
geometry(
    window_width: float,
    window_height: float,
    level: str,
    content: float,
    max_results: int = 8
) -> dict[str, float]
```

Where the container is and how tall its list is: `width` (560, 480 or 420 dp, at most the window less 8 dp on each side), `top` (a tenth of the window's height, between 24 and 96 dp), `max_height` (at most 60 percent of the window's height and 8 dp from the window's bottom) and `list_height`: the smaller of `content` (the height of every row), `max_results` single-line rows and the room `max_height` leaves under the field.

### `announcement`

```python
announcement(query: str, matches: int, total: int) -> str
```

What is said once the person stops typing: "5 results", "1 result", "No commands match"; an emptied query says how many commands there are.

## Code editor

`tess_ui.code_editor`: The code editor's syntax: the colors and the foldable blocks of a text, with no window.

### `look`

```python
look(text: str, language: str) -> tuple[list[list], list[list[int]] | None]
```

What the editor shows of `text` in `language`: its colors, and its foldable blocks, or `None` for the blocks when the text has a mistake (the caller keeps the last good ones). `NONE` has neither colors nor blocks.

### `spans`

```python
spans(text: str) -> list[list]
```

`[start, end, role]` for each colored token of `text`, in characters (what a `TextInput`'s `Syntax_Spans` takes). Empty for an empty text.

### `fold_ranges`

```python
fold_ranges(text: str) -> list[list[int]]
```

`[first line, last line]` (counted from 1) of every braced body that spans lines: what the editor can fold.

### `clean`

```python
clean(text: str) -> bool
```

Whether `text` is read without a mistake (no token of the kind `error`).

**Constants**

- `REST_MS` = `80`
- `LANGUAGES` = `('NONE', 'TDL')`

## Date range picker

`tess_ui.daterange`: The date range picker's selection, limits, keys, calendar cells and typed checks, with no window.

### `RangeModel`

```python
class RangeModel(level: str = 'default') -> None
```

See the module's note. `begin` opens the popup; `pick`, `key`, `hover`, `leave`, `preset`, `shift` and `set_panels` are what the person does in it; `result` holds a commit until it is taken (`take`).

- `begin(start: str, end: str, *, origin: str = '', panels: int = 2, today: Optional[datetime.date] = None) -> None`: Opens the popup on the committed range.
- `configure(*, earliest: Any = '', latest: Any = '', max_span: Any = 0, first_day: Any = 'MONDAY', presets: list[str] | None = None, level: Any = None) -> None`: The limits and the settings the view hands over (the texts that are not a day count as none).
- `enabled(day: datetime.date) -> bool`: Whether `day` can be chosen.
- `end_open() -> None`: The popup closed without a commit (Escape, a press outside, focus loss): the draft is dropped.
- `hover(iso: str) -> None`: The pointer is over a day (empty or a day that cannot be chosen: none).
- `key(name: str, shift: bool = False) -> None`: A key in the grid (AC-DTP-3 of the Date Picker, across both panels).
- `leave() -> None`: The pointer left the grid: the preview goes.
- `nearest_enabled(day: datetime.date) -> Optional[datetime.date]`: `day` if it can be chosen, else the nearest day that can (the later one first), else None.
- `panels() -> list[dict[str, Any]]`: The panels: `title`, the seven `weekdays` ({initial, name}), six `weeks` of seven cells, and `first` / `last` (the previous and next buttons sit on them).
- `pick(iso: str) -> bool`: A press, Enter or Space on a day (see the module's note).
- `preset(name: str) -> bool`: A quick range: committed at once and the popup closes; False for one that is not offered or that breaks a limit.
- `preset_rows() -> list[dict[str, Any]]`: The quick ranges, in the order written: `name`, `label`, `text` (the range), `enabled`, `reason` and `description` (the reason, else the range).
- `preview_days() -> list[str]`: The days of the preview band, in order (empty when there is none).
- `range_reason(start: datetime.date, end: datetime.date) -> str`: Why the range cannot be applied as a quick range (never clipped): outside the limits, or longer than `max_span`.
- `reason(day: datetime.date) -> str`: Why `day` cannot be chosen: `Outside the allowed dates`, `More than N days from the start`, or empty (in the app's language).
- `set_committed(start: str, end: str) -> None`: The committed range changed from outside the popup (code, a typed pair): while the popup is closed the draft follows it.
- `set_panels(panels: int) -> None`: The window changed width: one panel or two; the day with the keyboard stays in view.
- `shift(months: int) -> bool`: The previous and next buttons: both panels move by `months`; the day with the keyboard moves with them (the same day number, else the last).
- `take() -> Optional[tuple[str, str]]`: The commit waiting to be told (`(start, end)`), once; None when there is none.

### `validate`

```python
validate(
    start: str,
    end: str,
    *,
    last: str = 'end',
    earliest: str = '',
    latest: str = '',
    max_span: int = 0,
    required: bool = False
) -> Validation
```

The rules of the typed pair (spec, Behavior, typed mode). `last` is the field changed last: only it is named in an error, when both are wrong.

### `sizes`

```python
sizes(level: str, panels: int = 2, presets: bool = False) -> dict[str, float]
```

The sizes of the spec's table: `pitch` (the day, the field height), `panel` (7 pitches), `gap` (between panels and before the presets), `padding`, `presets` (the column's width), `width` (the popup, with the presets column when there is one and it is beside the panels) and `height` (8 pitches and the padding, without the presets that wrap above one panel).

### `panel_count`

```python
panel_count(window_width: float, level: str, presets: bool) -> int
```

Two panels when the window less 24 dp on each side holds the two-month popup (with the presets column when there are presets), else one.

### `preset_range`

```python
preset_range(name: str, today: datetime.date) -> tuple[datetime.date, datetime.date]
```

The range of the quick range `name` with `today` the current day.

### `prepare_presets`

```python
prepare_presets(value: Any, said: Optional[set[str]] = None) -> list[str]
```

The names of the `Presets` (comma separated or a list), in the order written; an unknown name is ignored with one warning (`said` keeps what has been said).

## Token list

`tess_ui.token_controls`: The token button's tokens, search and cursor, with no window.

### `TokenList`

```python
class TokenList(
    tokens: Any = None,
    groups: Any = None,
    preferred: Any = None,
    page_rows: int = 7
) -> None
```

The tokens, a search and a cursor. `page_rows` shapes Page Up and Page Down.

- `click(index: int) -> str | None`: A press on row `index` (-1 is none): it is picked.
- `index_of(ref: str) -> int`: The place of `ref` in the results, or -1.
- `move(to: int) -> None`: Puts the cursor on `to`, kept inside the results.
- `picked` *(property)*: The token under the cursor.
- `press(key: str, *, in_field: bool = False) -> str | None`: A key.
- `reveal(offset: float, row_height: float, rows: int | None = None) -> float`: The scroll offset that keeps the cursor's row in a window of `rows` rows (`page_rows` when not given), as near to `offset` as it can be.
- `row_of(ref: str) -> dict[str, Any] | None`: The token with the ref `ref`, whether or not the search keeps it.
- `set_query(query: str) -> None`: Keeps the tokens that have every word of `query` in their name, ref, group or doc (without regard to case), the ones whose name starts with the first word first; the cursor goes to the first.

### `rows_of`

```python
rows_of(
    tokens: Any = None,
    groups: Any = None,
    preferred: Any = None
) -> list[dict[str, Any]]
```

The rows for `tokens` and `groups` (see the module's note): the preferred first, in the order of `preferred`, then the rest in the order given.

## Docking

`tess_ui.docking`: Panels the user can drag between zones.

### `Dock`

```python
class Dock(window: Any, *, theme: Optional[Theme] = None) -> None
```

The docking of one window (see the module doc). `add_zone(side, size)` returns the zone's node to place in the layout (the caller places them); `add_panel(side, node, title)` docks a panel; `show`, `move`, `side_of`, `panels`, `shown`, `titles`, `shown_title`, `panel(title)`; `on_move(fn)` hears a panel moving, `fn(node, side)`; `set_theme(theme)` re-colours it.

- `add_half(name: str, body: Any, title: Optional[str] = None) -> Any`: Makes `body`, a half of a split, a zone of the dock (key `HALF + name`): a column of a tab strip over `body`, put in `body`'s place in its parent with `body`'s size (`body` then fills the column).
- `add_panel(side: str, panel: Any, title: str, closable: bool = False, panel_id: Optional[str] = None) -> Any`: Docks `panel` (a node, or a widget's `.node`) in `side`'s zone (or a half: `HALF + name`), titled `title` on its tab, and shows it.
- `add_zone(side: str, size: float) -> Any`: Creates `side`'s zone -- a tab strip over the area that shows its selected panel -- `size` px wide (left, right) or tall (top, bottom), or filling what's left (center).
- `close(panel: Any) -> Any`: Closes `panel` as its tab's close button does: it is undocked (see `remove_panel`) and `on_close` is told.
- `dispose() -> None`: Stops the dock: its window events, its tabs' listeners.
- `half_slot(name: str) -> Any`: The column `add_half` made for the half `name`: what stands in the half's place in its parent.
- `half_state(name: str) -> tuple[list[Any], Optional[Any]]`: `(panels, shown)` of the half `name`: the panels docked in it, in tab order, and the one showing (`None`: its own content).
- `ids(side: str) -> list[str]`: `side`'s panel ids, in their tabs' order.
- `move(panel: Any, side: str) -> None`: Moves `panel` to `side`'s zone and shows it there, as a drag would, moving it between zones.
- `on_close(fn: Callable[[Any], Any]) -> Callable[[], None]`: Calls `fn(node)` when a panel's close button closes it.
- `on_half_drop(fn: Optional[Callable[[Any, str, str], Any]]) -> None`: Lets a dragged panel be dropped onto a half: `fn(panel_node, name, band)` is called with the panel already out of its zone or half, `band` being `left`, `right`, `top`, `bottom` (an edge: split the half there) or `middle` (the host docks it in the half, as a tab).
- `on_half_empty(fn: Optional[Callable[[str], Any]]) -> None`: Calls `fn(name)` when a half with no content of its own has lost its last panel: the host collapses it.
- `on_move(fn: Callable[[Any, str], Any]) -> Callable[[], None]`: Calls `fn(node, side)` when a panel moves zone.
- `on_shown(fn: Callable[[], Any]) -> Callable[[], None]`: Calls `fn()` after the panel a zone or half shows changes (a tab pressed, `show`, a panel closed, moved or dropped): ask `shown(side)` for what shows now.
- `panel(title: str) -> Optional[Any]`: The docked panel with the id `title`, else the one titled so now, else the one whose English title it is; or `None`.
- `panel_id(panel: Any) -> Optional[str]`: The id of `panel`, or `None` if it isn't docked.
- `panels(side: str) -> list[Any]`: `side`'s panels, in their tabs' order (not a half's own content).
- `remove_half(name: str) -> None`: Stops the half being a zone: its tabs and strip go (the column and the body are the caller's; a panel docked in it is not moved).
- `remove_panel(panel: Any) -> Any`: Undocks `panel`: its tab goes, and if it was shown the zone shows the next panel, else the previous.
- `rename(panel: Any, title: str) -> None`: Gives `panel` a new title, on its tab.
- `reveal(key: str) -> bool`: Shows the tab of the panel (or of a half's own content) that `key` names: its id, its title, or its English title.
- `set_theme(theme: Theme) -> None`: Re-colours the zones, tabs and highlight for `theme`, at once.
- `show(panel: Any) -> None`: Shows `panel` in its zone.
- `shown(side: str) -> Optional[Any]`: The panel `side`'s zone is showing, or `None` if it has none.
- `shown_id(side: str) -> Optional[str]`: The id of the panel showing in the `side` zone, or `None` if none is.
- `shown_title(side: str) -> Optional[str]`: The title of the panel showing in the `side` zone, or `None` if none is.
- `side_of(panel: Any) -> Optional[str]`: The side `panel` is docked on, or `None` if it isn't docked.
- `titles(side: str) -> list[str]`: `side`'s panel titles, in their tabs' order.

**Constants**

- `DRAG_THRESHOLD` = `4.0`
- `HALF` = `'half:'`
- `HALF_EDGE` = `0.25`
- `SIDES` = `('left', 'right', 'top', 'bottom', 'center')`
- `TAB_HEIGHT` = `48.0`

## Interaction

`tess_ui.interaction`: State layer, ripple and focus ring.

### `Interaction`

```python
class Interaction(
    window: Any,
    node: Any,
    tint: RGBA,
    listen: Listen,
    ring_color: RGBA,
    surface: Any = None,
    ring_around: Any = None,
    glow: tuple[RGBA, RGBA] | None = None
) -> None
```

The state layer, ripple and focus ring on one `box` node: the layer and ripple tinted `tint`, the ring `ring_color`.

- `detach() -> None`: Removes the listeners, the layer and any ripples.
- `enabled` *(property)*: Whether the node shows state feedback (hover, focus, press); set it to turn that on or off.
- `refresh() -> None`: Follows the node's corners (and, for the ring, its size).
- `release() -> None`: Lets go of every press held, for a widget whose pointer was taken by another node (a captured drag), so the release never came here.
- `retint(tint: RGBA, ring_color: RGBA, glow: tuple[RGBA, RGBA] | None = None, press: Optional[RGBA] = None) -> None`: New colors (a theme change), for the layer, live ripples and ring.
- `ring_visible` *(property)*: Whether the focus ring is showing.
- `ripples` *(property)*: The live ripples, oldest first: their circle nodes, or (drawn by the shader) the presses it holds.
- `set_dragged(dragged: bool) -> None`: For widgets that drag: MD3's dragged state.

**Constants**

- `DRAGGED` = `0.16`
- `FOCUSED` = `0.1`
- `HOVERED` = `0.08`
- `PRESSED` = `0.1`

## Accessibility

`tess_ui.a11y`: What a node tells assistive technology.

### `apply_extras`

```python
apply_extras(node: Any, props: dict[str, Any]) -> None
```

Sets the accessibility states of `EXTRAS` (and relations resolved to nodes) on `node`.

### `bind`

```python
bind(node: Any, **fields: Any) -> Callable[[], None]
```

Keeps `node`'s `label`, `hidden` or `level` up to date: each is a `Signal` or `Computed` (anything with `.get()`), a function of no arguments, or a plain value, and it's set now and again whenever what it read changes, checked as `describe` checks it (a wrong value raises, naming the field). `node` is a node, or a widget or control (its `.node`).

### `check`

```python
check(fields: dict[str, Any], where: str = '') -> dict[str, Any]
```

Checks `describe`'s fields and returns them as `tess_re` properties (`hidden` becomes `a11y_hidden`). Raises `ValueError` naming the field.

### `describe`

```python
describe(node: Any, **fields: Any) -> None
```

Sets what `node` tells assistive technology, for example `describe(node, role="switch", label="Wi-Fi", checked=True)`. Every field is checked before any is set.

### `on_action`

```python
on_action(
    node: Any,
    handlers: dict[str, Callable[[Any], Any]],
    listen: Callable[[Any, str, Callable[[Any], None]], Callable[[], None]] | None = None
) -> Callable[[], None]
```

Routes `node`'s `a11y_action` events to `handlers[action]`, each given the event (`event.value` carries `set_value`'s value). Returns a function that removes the routing.

**Constants**

- `ACTIONS` = `{'collapse', 'decrement', 'expand', 'increment', 'scroll_into_view', 'set_value'}`
- `BINDABLE` = `tuple of 21`
- `CURRENT` = `{'date', 'location', 'page', 'step', 'time'}`
- `EXTRAS` = `tuple of 8`
- `LIVE` = `{'assertive', 'off', 'polite'}`
- `POSITIONS` = `('level', 'set_size', 'pos_in_set')`
- `RELATIONS` = `('describedby', 'controls')`
- `ROLES` = `frozenset of 42`

## Bindings

`tess_ui.binding`: The `{{ expression }}` language.

### `BindingError`

```python
class BindingError
```

A binding that doesn't parse, or fails to evaluate.

### `Expression`

```python
class Expression(expr: Expr, source: str) -> None
```

A compiled binding. `kind`, `value` and `left` describe the one shape the two-way check looks for: a Signal's own ``name.get()`` (``kind == "Call"``, ``value == "get"``, ``left.kind == "Ident"``).

### `Handle`

```python
class Handle(obj: Any, id: int) -> None
```

Any value that is not a bool, int, float or str, inside an evaluation. `id` numbers the handles one evaluation made, in order.

### `evaluate`

```python
evaluate(expr: Expression, viewmodel: Any) -> Any
```

Evaluates `expr` against `viewmodel` and returns the Python value.

### `evaluate_value`

```python
evaluate_value(expr: Expression, viewmodel: Any) -> Value
```

Evaluates `expr` against `viewmodel`: a primitive or a `Handle`. Signal reads are recorded on `tess_ui.reactive`'s stack.

### `parse_binding`

```python
parse_binding(raw: str) -> Expression
```

Parses ``"{{ expression }}"``. Raises `BindingError` if it isn't wrapped in ``{{ }}`` or doesn't parse.

### `value_debug`

```python
value_debug(value: Value) -> str
```

A value as `tess_re` prints it (`Int(3)`, `Str("a")`, `Handle(0)`).

## Fonts

`tess_ui.fonts`: Registering font files.

### `register_font`

```python
register_font(path: str | Path) -> list[str]
```

Reads the font file at `path` and registers it with `tess_re`, process-wide. Returns the family names it contains -- the exact names to use as `font_family`.

## Icons

`tess_ui.icons`: The built-in icon set.

### `icon_path`

```python
icon_path(name: str) -> str | None
```

The path data for `name`, or `None` if there's no such icon.

### `icon_view_box`

```python
icon_view_box(name: str) -> tuple[float, float, float, float]
```

The view box `name`'s path is drawn in: MDI's 24 x 24 for an MDI icon, Material Symbols' otherwise.

**Constants**

- `ICON_VIEW_BOX` = `(0.0, -960.0, 960.0, 960.0)`
- `ICONS` = `dict of 173`
- `MDI_VIEW_BOX` = `(0.0, 0.0, 24.0, 24.0)`

## Translation

`tess_ui.i18n`: `T(...)`, gettext catalogs and the locale: the words of a view in the language of the user.

### `Translator`

```python
class Translator(locale: str | None = None) -> None
```

Gettext catalogs per domain, and the locale they are read for.

- `add_catalog_dir(domain: str, path: str | Path) -> None`: Reads the catalogs of `domain` from `path` (`<path>/<lang>/LC_MESSAGES/<domain>.mo`).
- `original(text: str) -> str`: The message `text` is the translation of, as the source writes it, if `translate` has given `text` out (the last message that did); else `text`.
- `reset() -> None`: Back to the toolkit's own domain and the locale of the environment (what a fresh process has).
- `set_locale(name: str) -> None`: Changes the locale (`de`, `de_AT`, `de_AT.UTF-8`); everything that read `locale` runs again.
- `translate(msgid: str, plural: str | None = None, n: int | float | None = None, context: str | None = None, params: Mapping[str, Any] | None = None) -> str`: `msgid` in the locale (`plural` when `n` is not 1 in a language with no catalog), with `{name}` filled from `params` and `{n}` from `n`.

### `translate`

```python
translate(
    msgid: str,
    plural: str | None = None,
    n: int | float | None = None,
    context: str | None = None,
    params: Mapping[str, Any] | None = None
) -> str
```

`Translator.translate` of the shared `translator`.

### `set_locale`

```python
set_locale(name: str) -> None
```

Changes the locale of `translator`.

### `resolve_locale`

```python
resolve_locale(
    explicit: str | None = None,
    environ: Mapping[str, str] | None = None
) -> str
```

The locale to start in: `explicit`, else the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and not empty, else `en`.

### `T`

```python
T(
    msgid: str,
    plural: str | None = None,
    n: int | float | None = None,
    context: str | None = None,
    **params: Any
) -> str
```

The text of a message in the app's locale: `T('Cancel')`, `T('{n} file', 'files', count)`, `T('Open', context='menu')`, `T('Hello, {name}', name=user)`. `plural` and `n` choose the form (a plural without `n` is an error); `context` tells two messages that read alike apart; each `{name}` in the text is filled from the keyword arguments, and `{n}` from `n`.

## Translator tools

`tess_ui.i18n_tools`: Collect the words of a project into a template, start and merge a language's `.po`, check it and compile it to a `.mo`: `python -m tess_ui.i18n`.

### `extract`

```python
extract(
    root: str | Path,
    domain: str | None = None,
    skip: Iterable[str] = ()
) -> tuple[Catalog, list[str]]
```

Collects the messages under `root` into a template catalog; returns it and the warnings (a call whose msgid is not a string literal, a file that does not parse).

### `parse_po`

```python
parse_po(text: str) -> Catalog
```

Reads a `.po` or `.pot` text; the entry with the empty msgid is the header. Raises `ValueError` naming the line of a malformed file.

### `dump_po`

```python
dump_po(catalog: Catalog) -> str
```

The text of `catalog`: the header, then the live entries in order, then the obsolete ones (`#~`).

### `init`

```python
init(template: Catalog, language: str) -> Catalog
```

A catalog for `language` from a template: the same messages, empty, with a plural slot per form and the header filled.

### `update`

```python
update(template: Catalog, current: Catalog) -> Catalog
```

Merges a new template into a translated catalog: translations stay, new messages are added empty, messages gone from the template are marked obsolete, and a message whose plural text changed is flagged fuzzy.

### `check`

```python
check(catalog: Catalog) -> list[str]
```

The problems of a catalog, one line each: an unpaired brace, a `{name}` missing from or added to a translation, a wrong number of plural forms. Untranslated, fuzzy-free and obsolete entries are skipped where they have no text.

### `compile_catalog`

```python
compile_catalog(catalog: Catalog) -> bytes
```

The `.mo` of a catalog: its translated, live, non-fuzzy messages (a plural entry joins its forms with NUL, a context goes before the msgid with EOT).

## Logging

`tess_ui.log`: Tesserae's log format.

### `configure_logging`

```python
configure_logging(
    level: str | int = 'INFO',
    *,
    sink: Any = sys.stderr,
    format: str = '<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>',
    capture_warnings: bool = True
) -> int
```

Sends log messages at `level` and above to `sink` (stderr by default) in Tesserae's format, and returns the loguru handler id.

**Constants**

- `DEFAULT_FORMAT` = `str of 112`

## Spec loading

`tess_ui.spec`: Reading, expanding and watching view files.

### `ComponentError`

```python
class ComponentError
```

A picture a view or widget names that cannot be loaded (a file that cannot be read, a path that leaves the view's folder, a picture that is too large).

### `load_stylesheet`

```python
load_stylesheet(path: str | Path) -> dict[str, Any]
```

Reads a stylesheet file (`*_Stylesheet.tdl`) into the dict `tess_re`'s `stylesheet_spec=` takes. A file whose keys say it is a view or a theme is refused, naming the file to give it.

### `load_theme`

```python
load_theme(path: str | Path) -> dict[str, Any]
```

Reads a theme file (`*_Theme.tdl`) into the dict `tess_re`'s `default_theme_spec=`/`custom_theme_spec=` take, for `View(...)` or for switching themes later:
