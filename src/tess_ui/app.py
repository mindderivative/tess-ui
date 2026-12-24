"""`App` -- the real, single Tesserae entry point every real `app.py`
owns exactly one of, per the user's own explicit design requirement:
"app.py should be the entry point for the app... this allows for
switching of current views without needing to bootstrap each
view/viewModel."

Owns a registry of named `(View, ViewModel)` pairs -- each `*_View.tdl`
+ `*_ViewModel.py` file pair a real app registers once, up front -- and
exactly one live `tess_re.Window`, created with the `App`. Screens are built
into it by Tesserae; `App.show(name)` attaches that screen's root
to the window and detaches the one shown before. Neither a `View` nor
its `ViewModel` is ever re-parsed,
re-attached, or otherwise re-bootstrapped by a later `show()` call --
each stays alive, its own `Signal` subscriptions intact, for the whole
life of the `App`.
"""

from __future__ import annotations

import contextlib
import os
import sys
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from loguru import logger
from tess_re import App as _TreApp
from tess_re import Window

from tess_ui import _tip_watch as tip_watch
from tess_ui.actions import ActionTable
from tess_ui.i18n import T
from tess_ui.follow import alive, app_of, forget_window as forget_app_window, register_app, register_window, retheme
from tess_ui.listeners import Listeners, forget_window as forget_listeners, listen_window
from tess_ui.project import Project, is_name, view_stem
from tess_ui import direction as _direction, focusring as _focusring, i18n, mind, ripple as _ripple, tel
from tess_ui import breadcrumb, datatable, stepper
from tess_ui.spec.window import window_of
from tess_ui.window_view import Frame
from tess_ui import single_instance as _single, tokens, window_keys
from tess_ui.typing_effects import BLINK_MS
from tess_ui.reactive import Computed, Effect, Signal, batch
from tess_ui.spec import load_stylesheet, load_theme
from tess_ui.spec import transition
from tess_ui.spec.nodes import LoadError
from tess_ui.view import View as TesseraeView
from tess_ui.viewmodel import Bindings, check_view
from tess_ui.spec.watch import ComposedWatcher, FileWatcher

if TYPE_CHECKING:
    from tess_ui.printing import PageSetup
    from tess_ui.settings import Settings
    from tess_ui.notify import Notification, Notifier
    from tess_ui.portal import DialogHandle, Dialogs, Filter, Portal, Result
    from tess_ui.tray import MenuItem, Tray

#: How often `run(keepalive=True)` ticks, in seconds: about 50 times a second,
#: which costs about half a percent of one core while a window is idle.
KEEPALIVE_INTERVAL = 0.02
#: The title of a window that was given none, in the app's language.
_DEFAULT_TITLE = i18n.N_("Tesserae App")


def inspector_wanted(flag: bool | None, max_frames: int | None, environ: Any = None) -> bool:
    """Whether `App.run(inspector=flag, max_frames=...)` shows the developer inspector: `flag` when it is given, else `TESS_UI_INSPECTOR` (`1`, `true`, `on` or `yes`); never in a headless run (`max_frames`)."""
    if max_frames is not None:
        return False
    if flag is not None:
        return flag
    return (os.environ if environ is None else environ).get("TESS_UI_INSPECTOR", "").strip().lower() in ("1", "true", "on", "yes")


def _keepalive_interval(keepalive: bool | float | None) -> float | None:
    """Seconds between keepalive ticks for `run(keepalive=)`, or `None` for
    none. Off by default since 0.3.2: before `tess_re` 0.5.1 its idle window
    starved other Python threads (so a hot-reload watcher couldn't hand a
    reload over without a tick: 0.3.1 ticked by default), and Tesserae now
    requires a `tess_re` that doesn't. `None` is accepted as `False`, for code
    that passed 0.3.1's "follow hot_reload"."""
    if keepalive is None or keepalive is False:
        return None
    if keepalive is True:
        return KEEPALIVE_INTERVAL
    if isinstance(keepalive, (int, float)) and keepalive > 0:
        return float(keepalive)
    raise ValueError(f"keepalive must be True, False or a positive number of seconds, got {keepalive!r}")


@dataclass
class _Route:
    """A route: its pattern, the screen it names, and its segments,
    each a literal or a `(param, converter)`."""

    pattern: str
    name: str
    segments: list[Any]

    def match(self, parts: list[str]) -> dict[str, Any] | None:
        if len(parts) != len(self.segments):
            return None
        params: dict[str, Any] = {}
        for part, segment in zip(parts, self.segments):
            if isinstance(segment, str):
                if part != segment:
                    return None
                continue
            param, converter = segment
            if converter == "int":
                if not part.lstrip("-").isdigit():
                    return None
                params[param] = int(part)
            else:
                params[param] = part
        return params


def _route_parts(route: str) -> list[str]:
    """A route's segments: `"notes/42"` is `["notes", "42"]`, and `""` or
    `"/"` (the app's root) has none."""
    route = route.strip("/")
    return route.split("/") if route else []


@dataclass
class _Registered:
    view: Any
    viewmodel: Any


@dataclass
class _Built:
    """A view the app made -- one a theme or stylesheet reload reaches."""

    view: Any


def _os_dark(window: Any) -> bool | None:
    """The OS's appearance: `True` dark, `False` light, or `None` when it
    can't say. On
    Linux it answers at once; on macOS and Windows, once the window is open;
    headless, never. One function, so tests can fix the answer."""
    try:
        value = window.get("dark")
    except ValueError:  # a `tess_re` before 0.3.5.2
        return None
    return None if value is None else bool(value)


def announce_screen(window: Any, title: str) -> None:
    """A screen change is told to assistive technology, once and politely, without moving the focus (WCAG 4.1.3; the Routed View note, AC-RTV-10). `Window.announce` is the engine's since 0.6.9; an older
    engine has none and the change is silent."""
    announce = getattr(window, "announce", None)
    if announce is not None:
        announce(str(title), "polite")


_SAME: Any = object()  # `spec` not given: the app's current one


def _apply_all(views: list[Any], apply: Any, undo: Any) -> None:
    """`apply(view)` for each view; if one raises, `undo(view)` the ones
    already done, then re-raise -- so a rejected theme or stylesheet
    leaves every screen as it was."""
    done: list[Any] = []
    try:
        for view in views:
            apply(view)
            done.append(view)
    except Exception:
        for view in done:
            undo(view)
        raise


def _from_file(path: Path, what: str, fn: Any) -> Any:
    """Wraps `fn(arg)`, a change read from `path`: a `ValueError` from
    `tess_re` names the file, as a failed view reload does, and a change that
    applies is logged."""

    def apply(arg: Any) -> None:
        try:
            fn(arg)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        logger.info("{} from {}", what, path)

    return apply


def _inset(value: Any) -> tuple[float, float]:
    height, width = value
    return (float(height), float(width))


def _non_negative(name: str, value: Any, *, allow_none: bool = False) -> Any:
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"App: {name} must be a number of pixels, 0 or more, got {value!r}")
    return int(value)


def _file_or_spec(owner: str, file_arg: str, file: Any, spec: Any, loader: Any) -> Any:
    """One `*=` file path / `*_spec=` dict pair -> the dict (or `None`).
    The file is read here, by Tesserae; `tess_re` only ever gets the dict."""
    if file is not None and spec is not None:
        raise ValueError(f"{owner}: pass {file_arg}= or {file_arg}_spec=, not both")
    return loader(file) if file is not None else spec


def _script_folder() -> Path:
    """The folder of the script that runs (`app.py`), or the current folder."""
    script = getattr(sys.modules.get("__main__"), "__file__", None)
    return Path(script).resolve().parent if script else Path.cwd()


def _icon_pixels(icon: str | Path) -> tuple[bytes, int, int]:
    """An icon file as the engine takes it: `(rgba, width, height)`. A file that is no image is a `ValueError`."""
    from PIL import Image

    path = Path(icon)
    try:
        with Image.open(path) as image:
            rgba = image.convert("RGBA")
    except (OSError, ValueError) as exc:
        raise ValueError(f"App: icon {str(path)!r} isn't an image file ({exc})") from None
    return rgba.tobytes(), rgba.width, rgba.height


def _set_up_window(window: Any) -> None:
    """What every window of the app is set to, once: the baseline look of its text (the engine's `set_defaults`): MD3's body medium, so a `text` or
    `text_input` the toolkit builds without a type role is in the type scale and not in the engine's own 16 px."""
    body = tokens.TYPE_SCALE["body_medium"]
    look = {"font_family": body.font_family, "font_weight": body.font_weight, "font_size": body.font_size}
    # a text input also shows the I-beam and its caret blinks while it has focus (the engine's is steady and the pointer an arrow; it keeps the caret steady under reduced motion)
    window.set_defaults({"text": look, "text_input": {**look, "cursor": "text", "caret_blink": BLINK_MS}})
    # a text input shows the I-beam and its caret blinks while it has focus (the engine's own is steady and the pointer an arrow); the engine keeps the caret steady under reduced motion
    # a press is a click until it has moved this far (the engine holds back the moves); a layer that flips or shifts keeps this far from the window's edges
    window.set(drag_start_px=tokens.DRAG_START_PX, layer_viewport_margin=tokens.LAYER_VIEWPORT_MARGIN, layer_flip_threshold=tokens.LAYER_FLIP_THRESHOLD)


class App:
    """`width`/`height`/`title` describe the one real `Window` this
    `App` opens the first time `show()` is called -- every registered
    view is shown inside that same window, at whatever size it already
    is, not its own independent size (matching `Window.show_view`'s own
    real, stated scope: only the *currently* active view's `width`/
    `height` are kept in sync with the window).

    M30: the theme is app-wide -- `theme_seed=`, `dark=`,
    `default_theme=`/`custom_theme=` (file paths) or their `*_spec=`
    dict forms apply to every view the app opens. The
    theme is Tesserae's (`tess_ui.Theme`, `app.theme`); since M42 the
    window's own `tess_re` theme is never set or read, as nothing `tess_re` draws
    uses it any more.

    `stylesheet=`/`stylesheet_spec=` here is the default stylesheet for
    every screen.

    The theme and default stylesheet files are read once, here, by
    Tesserae (so a `FontFallbackWarning` fires once, not once per
    screen). `tess_re` only ever gets the dicts.

    `single_instance="org.example.MyApp"` keeps one running copy of the app: `run()` of the first start takes a lock and listens on a socket, and a second start
    hands its command line to the first (`on_activate`, `on_open`) and returns at once. `runtime_dir` is where the lock and the socket go (default
    `$XDG_RUNTIME_DIR`). Both are only read when `run()` starts. See `tess_ui.single_instance`.

    `native_dialogs` says which file dialog `choose_file`, `save_file_dialog` and `choose_folder` open: `"auto"` (the default) the desktop portal's when the app runs in a Flatpak
    or a Snap and the in-framework `FileDialog` otherwise, `True` always the portal's, `False` always the in-framework one. It can be changed later (`app.native_dialogs = False`).
    See `tess_ui.portal`.

    `native_notifications` says which service `notify` talks to: `"auto"` (the default) the desktop's Notification portal when the app runs in a Flatpak or a Snap and the
    portal answers, `org.freedesktop.Notifications` otherwise; `True` always the portal, `False` always the freedesktop service. It can be changed later, and applies to the
    notifications shown from then on. See `tess_ui.notify`.
    """

    def __init__(
        self,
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
        present_mode: str = "vsync",
        transparent: bool = False,
        blur_behind: bool = False,
        click_through: bool = False,
        glyph_cache: bool = False,
        system_fonts: bool = False,
        reduced_motion: bool | str = "system",
        high_contrast: bool | str = "system",
        transition: str = "none",
        ripple: str = "nodes",
        focus_ring: str = "solid",
        single_instance: str | None = None,
        runtime_dir: str | Path | None = None,
        native_dialogs: bool | str = "auto",
        native_notifications: bool | str = "auto",
    ) -> None:
        #: The app's shared state (M65): any object, typically a class of
        #: `Signal`s every screen reads. A ViewModel reaches it as
        #: `self.state`, and a binding as `<| state.<name>.get() |>`.
        self.state = state
        #: The project's files, found by name: `Views/`, `ViewModels/`, `Components/`, `Themes/` and `Styles/`
        #: under `root` (the folder of the script that runs, by default), and the folders in `search`; with
        #: `recursive`, the whole project. See `tess_ui.project`.
        self.project = Project(root if root is not None else _script_folder(), search, recursive)
        default_theme = self._named("theme", default_theme)
        custom_theme = self._named("theme", custom_theme)
        stylesheet = self._named("stylesheet", stylesheet)
        if dark is not None and dark not in (True, False, "system"):
            raise ValueError(f'App: dark must be True, False or "system", got {dark!r}')
        if density is not None and density not in tokens.DENSITY_LEVELS:
            raise ValueError(f"App: density must be None or one of {', '.join(tokens.DENSITY_LEVELS)}, got {density!r}")
        # The window's own keys are read from the project's `Window_View.tdl` before the window is made: an explicit argument wins over the file's
        # `Window` block, which wins over the defaults (`tess_ui.window_keys`)
        given: dict[str, Any] = {"title": title, "width": width, "height": height, "icon": icon, "resizable": resizable, "start_position": start_position,
                                 "theme_seed": theme_seed, "dark": dark, "density": density, "direction": direction}
        explicit = {key: value for key, value in given.items() if value is not None}
        for key in ("resizable", "start_position", "direction"):
            if key in explicit:
                try:
                    explicit[key] = window_keys.check(key, explicit[key])
                except ValueError as error:
                    raise ValueError(f"App: {key}={explicit[key]!r} is not allowed, {error}") from None
        if custom_theme is not None or custom_theme_spec is not None:
            explicit["theme"] = str(custom_theme) if custom_theme is not None else "custom_theme_spec"
        self._wk = window_keys.Keys(explicit)
        self._wk_said: set[str] = set()
        self._problems: list[str] = []
        reading = self._read_window_keys(self._peek_window_block(), (min_width, min_height))
        self._wk_applied: dict[str, Any] = {key: reading.get(key) for key in window_keys.KEYS}
        theme_seed, dark, density = reading.values.get("theme_seed"), reading.get("dark"), reading.get("density") or None
        if "theme" not in explicit and reading.values.get("theme"):
            custom_theme = self.project.find("theme", reading.values["theme"])
        width, height, title = int(reading.get("width") or 480), int(reading.get("height") or 320), reading.get("title") or ""
        self._width = width
        self._height = height
        self._title = title  # the default title is in the app's language, once the locale is known (below)
        self._default_title = not title
        self._theme_seed = theme_seed
        #: The density level (`default`, `compact`, `dense`: the spec's Spacing and Density) that components follow, read as `<| app.density.get() |>`; `""` (no `density=`) is the Material sizes
        #: the components always had, so an app that does not ask for a level looks as it did. A component may be given its own.
        self._density = Signal(density or "")
        self.density = Computed(self._density.get)
        tel._app_density.set(density or "")
        #: The locale the app's words are translated for (`T(...)` in a view): `App(locale=)`, else `LC_ALL`, `LC_MESSAGES` or `LANG`, else `en`. `app.set_locale('de')` changes it
        #: and every bound `T(...)` follows. `App(domain=, locale_dir=)` names the app's gettext catalogs: `<locale_dir>/<lang>/LC_MESSAGES/<domain>.mo` (`tess_ui.i18n`).
        if (domain is None) != (locale_dir is None):
            raise ValueError("App: domain and locale_dir go together (the catalog name and the folder that holds the languages)")
        i18n.translator.reset()
        if domain is not None and locale_dir is not None:
            i18n.translator.add_catalog_dir(domain, locale_dir)
        i18n.translator.set_locale(i18n.resolve_locale(locale))
        if self._default_title:
            self._title = title = i18n.translate(_DEFAULT_TITLE)
        self.locale = Computed(i18n.translator.locale.get)
        #: The way text runs, `ltr` or `rtl`, for a view to read as `<| app.direction.get() |>` or `direction()`: `App(direction=)` or the `Window`'s `Direction`. `locale` (the default; `auto` is its
        #: old name) is the direction of the locale's language and follows `set_locale`; `ltr` and `rtl` are fixed. An engine with right-to-left support also lays the window out that way (`tess_ui.direction`).
        self._direction_setting = _direction.ALIASES.get(reading.get("direction"), reading.get("direction"))
        self._direction = Signal(_direction.resolve(self._direction_setting, locale))
        self.direction = Computed(self._direction.get)
        tel._app_direction.set(self._direction.get())
        self._locale_seen = i18n.translator.locale.get()
        self._locale_direction_effect = Effect(self._follow_locale)
        #: Where the user's light/dark choice is kept (a file holding `system`, `light` or `dark`); what it holds wins over `dark=` (AC-TH-4). A value that is not one of the three is ignored (AC-TH-6).
        self._theme_store = Path(theme_store) if theme_store is not None else None
        stored = self._stored_theme()
        if stored is not None:
            dark = stored
        #: "system" follows the OS; True/False is the app's own fixed choice (M38).
        self._dark_mode: bool | str = dark
        #: The appearance in use. "system" starts with the OS's, once the window
        #: exists to ask (M53), and dark where the OS can't say yet (M38 Q3).
        self._dark: bool = True if dark == "system" else bool(dark)
        #: The paper of `print_window` when it is given no setup (the `print_window()` of a view's handler never is): a `tess_ui.printing.PageSetup`, or None for A4.
        self.page_setup: PageSetup | None = None
        self._printing = False  # a handler's `print_window()` whose dialog has not answered
        self._default_theme_spec = _file_or_spec("App", "default_theme", default_theme, default_theme_spec, load_theme)
        self._custom_theme_spec = _file_or_spec("App", "custom_theme", custom_theme, custom_theme_spec, load_theme)
        #: The theme files, for `run(hot_reload=True)` to watch (M31).
        self._theme_files = {"default": default_theme, "custom": custom_theme}
        #: Every view the app made -- the ones a reload reaches.
        self._built: list[_Built] = []
        self._stylesheet_spec = _file_or_spec("App", "stylesheet", stylesheet, stylesheet_spec, load_stylesheet)
        #: The default stylesheet's file, for `run(hot_reload=True)`.
        self._stylesheet_file = stylesheet
        self._registered: dict[str, _Registered] = {}
        #: The navigation history (M66): each entry a screen's name and its
        #: params, and the index of the one showing (-1 before the first).
        self._history: list[tuple[str, dict[str, Any]]] = []
        self._at = -1
        #: Whether `back()`/`forward()` would move -- for a back button's
        #: `disabled` binding.
        self.can_go_back = Signal(False)
        self.can_go_forward = Signal(False)
        #: The params the screen showing was reached with (`{}` for none): for a view to read as `app.params.get('id')`, which a route like
        #: `notes/{id:int}` or `navigate_to('Note', {'id': 3})` fills, and back/forward restore.
        self._route_params: Signal = Signal({})
        self.params = Computed(self._route_params.get)
        self._routes: list[_Route] = []
        # M37: the app's one window exists from the start, so screens are built
        # straight into it. Like a `Window.from_view` root: no padding, and a
        # screen root with no size of its own is sized to its content.
        self._window: Window = Window(width=width, height=height, title=title, decorations=not borderless)
        self._window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0,
                              align_items="flex_start")
        if _direction.supported():
            self._window.root.set(direction=self._direction.get())
        # 0.3.0 M2: the window's own options, for a title bar the app draws
        # (`tess_re` 0.5.0). A borderless window resizes from a 6 px border
        # unless the app gives its own width (the design's Q6).
        self._resize_border: int | None = _non_negative("resize_border", resize_border, allow_none=True)
        #: Whether the user can resize the window (`Resizable`, `App(resizable=)`): not, and a borderless window has no resize border either.
        self._resizable = bool(reading.get("resizable"))
        self._icon_said = False
        self._window.set(resize_border=self._resize_for(bool(borderless)),
                         min_width=_non_negative("min_width", min_width),
                         min_height=_non_negative("min_height", min_height),
                         fullscreen=bool(fullscreen), system_menu=bool(system_menu))
        if not self._resizable:
            self._set_resizable(False)
        if reading.get("icon") is not None:
            self._apply_icon(reading.get("icon"), strict="icon" in explicit)
        #: Whether the window is centered when it first opens (`Start_Position: CENTER`): `run()` does it once the window is open, where the platform lets an app place one.
        self._center_first = reading.get("start_position") == "center"
        #: Whether the window is maximized, and whether it has the OS's
        #: focus (0.3.0 M2): read-only, following `tess_re`'s `maximized` and
        #: `active` events, for a title bar's bindings --
        #: `<| app.maximized.get() |>` swaps its maximize icon.
        self._maximized = Signal(bool(self._window.get("maximized")))
        self._active = Signal(bool(self._window.get("active")))
        self.maximized = Computed(self._maximized.get)
        self.active = Computed(self._active.get)
        listen_window(self._window, "maximized", lambda event: self._maximized.set(bool(event.maximized)))
        self._window.on("active", lambda event: self._active.set(bool(event.active)))
        #: The window's size in logical pixels and its MD3 size classes (#230), for a view to read as `app.window_width.get()` and so on, or
        #: `app.width_class` (`compact`, `medium`, `expanded`, `large`, `extra_large`) and `app.height_class` (`compact`, `medium`, `expanded`).
        self._size = Signal((float(self._window.get("width")), float(self._window.get("height"))))
        self.window_width = Computed(lambda: self._size.get()[0])
        self.window_height = Computed(lambda: self._size.get()[1])
        self.width_class = Computed(lambda: tokens.width_class(self._size.get()[0]))
        self.height_class = Computed(lambda: tokens.height_class(self._size.get()[1]))
        listen_window(self._window, "resize", lambda event: self._size.set((float(self._window.get("width")), float(self._window.get("height")))))
        #: macOS keeps its title bar, transparent, with the traffic lights
        #: (0.3.0 M3): `titlebar_inset` is `(height, width)` of the space
        #: they take -- `(0, 0)` elsewhere, decorated, and in fullscreen --
        #: and `native_controls` whether they're showing, for a title bar
        #: to leave room and hide its own buttons.
        self._titlebar_inset = Signal(_inset(self._window.get("titlebar_inset")))
        self._native_controls = Signal(bool(self._window.get("native_controls")))
        self.titlebar_inset = Computed(self._titlebar_inset.get)
        self.native_controls = Computed(self._native_controls.get)
        self._window.on("titlebar_inset", self._on_titlebar_inset)
        # what the user asked the OS for: less motion, more contrast. "system" follows it; True or False fixes it
        for name, value in (("reduced_motion", reduced_motion), ("high_contrast", high_contrast)):
            if value not in (True, False, "system"):
                raise ValueError(f'App: {name} must be True, False or "system", got {value!r}')
        self._stats_label: Any = None
        self._stats_frames = 0
        self._reduced_motion_mode: bool | str = reduced_motion
        self._high_contrast_mode: bool | str = high_contrast
        self._transition = "none"
        self._playing: Any = None  # the screen transition in progress (#231)
        self._one_shot: tuple[str, Any] | None = None
        self._arrivals: dict[int, tuple[str, Any]] = {}  # history index -> the transition (and origin) that navigated to it
        self.transition = transition
        self._reduced_motion: bool = self._wanted("reduced_motion", reduced_motion)
        self._high_contrast: bool = self._wanted("high_contrast", high_contrast)
        self._window.on("reduced_motion", self._on_reduced_motion)
        self._window.on("high_contrast", self._on_high_contrast)
        if os.environ.get("TESS_UI_STATS") == "1":
            self.stats_overlay = True
        # 0.3.0 M4 (the design's Q9): a borderless window's 1 px border,
        # built the first time it shows, and shown while borderless,
        # neither maximized nor fullscreen, and not on macOS (its frame).
        self._borderless = Signal(bool(borderless))
        self._fullscreen = Signal(bool(fullscreen))
        self._window_border = Signal(bool(window_border))
        self._border: Any = None
        self._border_effect = Effect(self._show_border)
        if dark == "system":  # M53: Linux answers now; macOS and Windows once the window opens (run())
            os_dark = _os_dark(self._window)
            if os_dark is not None:
                self._dark = os_dark
        self._current: str | None = None
        #: The window view (a `Window` root) once one is opened: its `Frame` (0.4.4)
        self._frame: Any = None
        self._windows: dict[str, Any] = {}
        self._guards: dict[str, list[Callable[[dict[str, Any]], Any]]] = {}
        self._frame_guards: dict[str, Callable[[dict[str, Any]], Any]] = {}
        self._redirects = 0
        #: The screen showing, as a value a binding can read: `<| app.current_screen.get() == 'Main' |>`.
        self._screen_name = Signal(None)
        self.current_screen = Computed(self._screen_name.get)
        self._tre_app: _TreApp | None = None
        #: The widgets made on this window with no `theme=`, which follow
        #: the app's theme (M50), in the order they were made (a dict as an
        #: ordered set, so a failed re-theme's rollback is predictable).
        self._followers: dict[Any, None] = {}
        register_app(self)
        #: Alt+Left and Alt+Right go back and forward (M66), and so do the
        #: mouse's side buttons (M72, on `tess_re` 0.4.1). Key presses and pointer
        #: events bubble to the window's root, wherever they happen.
        self._keys = Listeners()
        window_root = self._window.root  # one wrapper: `Listeners` keys a node by identity, and the engine keeps a single listener per node and event
        self._keys.listen(window_root, "key_down", self._history_key)
        self._keys.listen(window_root, "pointer_down", self._history_button)
        #: The app's named actions and their shortcuts (`tess_ui.actions`): one key listener at the window's root invokes the enabled action a press matches.
        self.actions = ActionTable()
        self._settings: list[Settings] = []
        self._notifier: Notifier | None = None
        self._portal: Portal | None = None
        self._dialogs: Dialogs | None = None
        self.native_dialogs = native_dialogs
        self.native_notifications = native_notifications
        self._trays: list[Tray] = []
        #: `App(single_instance=)`: the id, where its two files go, the lock while `run()` holds it, whether this is the first instance, and the two callbacks.
        self._single_id = _single.check_id(single_instance) if single_instance is not None else None
        self._runtime_dir = runtime_dir
        self._single: _single.SingleInstance | None = None
        self._single_primary = True
        self._on_activate: Callable[[list[str]], Any] | None = None
        self._on_open: Callable[[list[str]], Any] | None = None
        self.actions.attach(self, self._keys, window_root)
        tel._actions[0] = self.actions  # the `action_*` functions of an expression read the table of the app made last
        #: While `run(hot_reload=True)` runs: the loop's handle, every
        #: watcher started, and each component file's watcher (M51).
        self._hot_handle: Any = None
        #: The ViewModels that serve named views (`bind`) and the views opened against them (`open_view`), by name (0.5.0).
        self.bindings = Bindings()
        self._opened: dict[str, Any] = {}
        self._closed_views: dict[str, tuple[Any, Any, str | None]] = {}  # second windows' views that were closed: what `check()` reads
        self._inspector: Any = None
        self._inspector_panel: Any = None
        self._watchers: list[Any] = []
        self._window.on("color_scheme", self._on_color_scheme)
        # the window's display options: the engine's (`tess_re` 0.5.4)
        _set_up_window(self._window)
        self._set_window(dpi_scaling=bool(dpi_scaling), present_mode=present_mode, glyph_cache=bool(glyph_cache))
        if ripple not in ("nodes", "shader"):
            raise ValueError(f"App: ripple is 'nodes' (a circle per press) or 'shader' (one shader for them), got {ripple!r}")
        self._ripple = ripple
        _ripple.use_shader(self._window, ripple == "shader")
        if focus_ring not in ("solid", "gradient"):
            raise ValueError(f"App: focus_ring is 'solid' (the default) or 'gradient' (a turning gradient), got {focus_ring!r}")
        self._focus_ring = focus_ring
        _focusring.use_gradient(self._window, focus_ring == "gradient")
        if transparent:  # before the window opens: the OS fixes it then
            self._set_window(transparent=True)
            self._window.root.set(fill=(0, 0, 0, 0))
        if blur_behind:
            self._set_window(blur_behind=True)
        if click_through:
            self._set_window(click_through=True)
        if system_fonts:
            from tess_ui.fonts import set_system_fonts

            set_system_fonts(True)
        self._transparent = bool(transparent)

    def _set_window(self, **options: Any) -> None:
        """Sets window options, naming the option and the app when the platform can't do it."""
        for name, value in options.items():
            try:
                self._window.set(**{name: value})
            except (ValueError, TypeError) as exc:
                raise ValueError(f"App: {name}={value!r} isn't available here: {exc}") from None

    # -- the window's keys: `App()` arguments and the root `Window` block, which give the same settings (`tess_ui.window_keys`) --------

    @property
    def window_problems(self) -> list[str]:
        """What is wrong with the root `Window` block as it was last read: one line per value that is not allowed (the window kept the value it had) and per
        size written both as a key and in `Style`. Empty when the block is clean. Each line is also logged once, as an error."""
        return list(self._problems)

    def _peek_window_block(self) -> dict[str, Any]:
        """The window keys of the root `Window` in the project's `Window_View.tdl`, read from the file alone, so that `App(root=...)` has the title, the size
        and the theme before the window is made. Values written as expressions wait for the view to be opened; a file that does not read is reported then."""
        from tess_ui.tel import NestedTemplate, Template

        try:
            path = self.project.index("view").get("Window")
            if path is None:
                return {}
            doc, _ = self._composed_docs(path)
        except Exception as error:  # the view is read again, and a mistake in it reported, when it is opened
            logger.debug("Window_View was not read before the window was made: {}", error)
            return {}
        root = doc.root
        if root.widget != "Window":
            return {}
        raw = {key: value for key, value in root.props.items() if key in (*window_keys.KEYS, "min_width", "min_height") and not isinstance(value, (Template, NestedTemplate))}
        for axis in ("width", "height"):
            value = root.style.get(axis)
            value = value.unwrap() if hasattr(value, "unwrap") else value
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                raw[f"style_{axis}"] = float(value)
        return raw

    def _read_window_keys(self, raw: dict[str, Any], minimum: tuple[Any, Any]) -> window_keys.Reading:
        """Decides the window keys from `raw` (a `Window` block's keys, as `tess_ui.spec.window` leaves them) and the `App` arguments, and says in the log what
        is new: which side won where both gave a value, and each value that is not allowed. `minimum` is the window's least size when the block gives none."""
        from tess_ui.project import ProjectError

        try:
            themes = set(self.project.index("theme"))
        except ProjectError:
            themes = set()
        least = (raw.get("min_width", minimum[0]) or 0, raw.get("min_height", minimum[1]) or 0)
        reading = self._wk.read(raw, minimum=least, themes=themes, root=self.project.root)
        for line in reading.notes:
            if line not in self._wk_said:
                logger.info(line)
        for line in reading.problems:
            if line not in self._wk_said:
                logger.error(line)
        self._wk_said = {*reading.notes, *reading.problems}
        self._problems = list(reading.problems)
        return reading

    def _problem(self, line: str) -> None:
        """A value that could not be applied after it was read: one more problem, logged once."""
        if line not in self._problems:
            self._problems.append(line)
            self._wk_said.add(line)
            logger.error(line)

    def _apply_window_keys(self, options: dict[str, Any], *, first: bool) -> None:
        """The window keys of an opened or edited `Window` view. Only what changed is applied. Title, icon and resizable follow at once; theme seed, dark,
        density and theme re-theme every view, so after the view's own update has finished (the window's next turn) unless the window is just opening;
        width, height and start position are for the first opening only (`first`), where the remembered size and place still win."""
        raw = {key: value for key, value in options.items() if key in (*window_keys.KEYS, "style_width", "style_height", "min_width", "min_height")}
        reading = self._read_window_keys(raw, (self.min_width, self.min_height))
        for key in sorted(window_keys.LIVE):
            value = reading.get(key)
            if (key == "title" and value is None) or value == self._wk_applied.get(key):
                continue
            self._wk_applied[key] = value
            if key in ("title", "icon", "resizable") or first:
                self._apply_key(key, value)
            else:
                self._window.after(1, partial(self._apply_key, key, value))
        if not first:
            return
        width, height = reading.get("width"), reading.get("height")
        if width is not None or height is not None:
            now = (int(self._window.get("width")), int(self._window.get("height")))
            size = (int(width) if width is not None else now[0], int(height) if height is not None else now[1])
            if size != now:
                self._window.resize(*size)
        self._center_first = reading.get("start_position") == "center"

    def _apply_key(self, key: str, value: Any) -> None:
        """One window key that changed; a value the app cannot use after all (a theme file that does not read) is a problem, and the old one stays."""
        try:
            if key == "title":
                self._title = value
                self._default_title = False
                self._window.set(title=value)
            elif key == "icon":
                self._apply_icon(value, strict=False)
            elif key == "resizable":
                self.resizable = value
            elif key == "theme_seed":
                self.set_theme_seed(value)
            elif key == "dark":
                if self._stored_theme() is None:  # the person's own choice, kept in `theme_store`, is above the window's
                    self._set_dark_mode(value)
            elif key == "density":
                self.set_density(value or "")
            elif key == "direction":
                self.set_direction(value)
            elif key == "theme":
                self._set_window_theme(value)
        except Exception as error:
            self._problem(f"Window {window_keys.key_name(key)}: {value!r} could not be applied, {error}")

    def _set_window_theme(self, name: str | None) -> None:
        """The theme file `Theme` names (or none): read and applied to every view, and watched while hot reload runs."""
        path = self.project.find("theme", name) if name else None
        spec = load_theme(path) if path is not None else None
        previous = self._theme_files["custom"]
        self._theme_files["custom"] = path
        try:
            self.set_theme_specs(self._default_theme_spec, spec)
        except Exception:
            self._theme_files["custom"] = previous
            raise
        if self._hot_handle is not None:  # the file watched changes with the name
            for watcher in [w for w in self._watchers if isinstance(w, FileWatcher) and w.name == "theme"]:
                watcher.stop()
                self._watchers.remove(watcher)
            fresh = self._theme_watcher()
            if fresh is not None:
                fresh.start(self._hot_handle)
                self._watchers.append(fresh)

    def _place_window(self) -> None:
        """`Start_Position: CENTER`, once, when the window is open: where the platform lets an app place a window it is centered on its output. A remembered
        place (`Remember`) wins, and a platform that cannot (Wayland) says so in one line."""
        if not self._center_first:
            return
        self._center_first = False
        if getattr(self, "_remember_state", {}).get("x") is not None:
            return
        try:
            placed = bool(self._window.center())
        except (ValueError, TypeError, RuntimeError):
            placed = False
        if not placed:
            logger.warning("Start_Position CENTER has no effect here: {} does not let an app place its window", self.platform)

    def _wanted(self, name: str, mode: bool | str) -> bool:
        """The preference `name`: the app's own choice, or, following the OS, what it says (no, where it can't)."""
        if mode != "system":
            return bool(mode)
        try:
            return bool(self._window.get(name))
        except (ValueError, TypeError):
            return False

    # -- the window's display (tre 0.5.4) -------------------------------------------

    @property
    def scale_factor(self) -> float:
        """The display's scale (2.0 on a 2x screen); 1.0 until the window opens."""
        return float(self._window.get("scale_factor"))

    @property
    def dpi_scaling(self) -> bool:
        """Whether the window lays out in logical pixels and draws at the display's scale (on by default), so it is
        sharp on a HiDPI screen. Sizes you give are logical either way."""
        return bool(self._window.get("dpi_scaling"))

    @dpi_scaling.setter
    def dpi_scaling(self, on: bool) -> None:
        self._set_window(dpi_scaling=bool(on))

    @property
    def present_mode(self) -> str:
        """How frames are paced: `"vsync"` (one a display refresh, the default: an animating window uses a few percent
        of a core) or `"low_latency"` (the newest frame at once, and a whole core while something animates)."""
        return str(self._window.get("present_mode"))

    @present_mode.setter
    def present_mode(self, mode: str) -> None:
        self._set_window(present_mode=mode)

    @property
    def glyph_cache(self) -> bool:
        """Whether text is drawn from a glyph cache: about four times cheaper a label, with slightly different
        edge pixels. Off by default."""
        return bool(self._window.get("glyph_cache"))

    @glyph_cache.setter
    def glyph_cache(self, on: bool) -> None:
        self._set_window(glyph_cache=bool(on))

    @property
    def transparent(self) -> bool:
        """Whether the window was made see-through (`App(transparent=True)`); `transparent_active` says whether it took."""
        return self._transparent

    @property
    def transparent_active(self) -> bool | None:
        """Whether the window really is see-through (the platform may not allow it); `None` until it opens."""
        return self._window.get("transparent_active")

    @property
    def click_through(self) -> bool:
        """Whether the whole window ignores the pointer, so clicks reach what is behind it. Give the app another way to
        turn it off: the window can no longer be clicked."""
        return bool(self._window.get("click_through"))

    @click_through.setter
    def click_through(self, on: bool) -> None:
        self._set_window(click_through=bool(on))

    @property
    def blur_behind(self) -> bool:
        """Whether the compositor blurs what is behind a see-through window (Wayland with KDE, macOS; ignored elsewhere)."""
        return bool(self._window.get("blur_behind"))

    @blur_behind.setter
    def blur_behind(self, on: bool) -> None:
        self._set_window(blur_behind=bool(on))

    # -- what the frames cost ---------------------------------------------------------

    def frame_stats(self, reset: bool = False) -> dict[str, Any]:
        """What the window's frames cost: `frames`, `skipped`, `last` (the last frame's stage times in milliseconds)
        and `recent` (the last 240 frames: `fps`, and the mean, 95th percentile and maximum of the total and the CPU
        time). `reset=True` clears the history after reading it. Nothing is recorded before the window opens."""
        return self._window.frame_stats(reset=reset)

    @property
    def profile_nodes(self) -> bool:
        """Whether each node's drawing time is measured, so `frame_stats()["profile"]` says where it went."""
        return bool(self._window.get("profile_nodes"))

    @profile_nodes.setter
    def profile_nodes(self, on: bool) -> None:
        self._set_window(profile_nodes=bool(on))

    def start_trace(self, path: str | Path) -> None:
        """Writes every frame drawn from now on to `path`, for ui.perfetto.dev or chrome://tracing, until `stop_trace()`."""
        self._window.start_trace(str(path))

    def stop_trace(self) -> int:
        """Ends the trace `start_trace` began and returns how many frames it holds."""
        return int(self._window.stop_trace())

    def _clipboard(self) -> Any:
        """The engine's clipboard (`mimes`, `read`: any format, over Wayland data-control), or `None` before the app has an engine loop or on an engine without one."""
        return None if self._tre_app is None else getattr(self._tre_app, "clipboard", None)

    def on_file_drop(self, handler: Any) -> None:
        """Calls `handler(event)` when files are dropped anywhere on the window (`event.paths`); `None` stops it. A
        node's own `on_file_drop:` hears the ones dropped on it first. Not on Wayland, which gives a program no drops."""
        if handler is None:
            self._window.off("file_drop")
        else:
            self._window.on("file_drop", handler)

    @property
    def stats_overlay(self) -> bool:
        """Whether a small readout of the frame rate and what a frame costs shows in the window's top right corner. It is
        off unless turned on, here or by `TESS_UI_STATS=1` in the environment (for a run from a terminal)."""
        return self._stats_label is not None

    @stats_overlay.setter
    def stats_overlay(self, on: bool) -> None:
        if bool(on) == (self._stats_label is not None):
            return
        if not on:
            self._window.off("frame")
            try:
                self._stats_label.destroy()
            except ValueError:  # the window already took it down
                pass
            self._stats_label = None
            return
        label = self._window.create(
            "text", text="-- fps", font_size=12.0, fill=(255, 255, 255, 255),
            position="absolute", y=6.0, padding=4.0, hit_testable=False, a11y_hidden=True, z_index=1000,
            corner_radius=4.0)
        self._window.root.add_child(label)
        self._stats_label = label
        self._stats_frames = 0
        self._window.on("frame", self._on_frame)
        self._place_stats()

    def _place_stats(self) -> None:
        label = self._stats_label
        if label is None:
            return
        width, _ = self._window.measure_text(label.get("text"), font_size=12.0)
        label.set(width=float(width) + 8.0, x=max(0.0, float(self._window.get("width")) - float(width) - 14.0))

    def _on_frame(self, event: Any) -> None:
        """The stats readout, rewritten about four times a second: the frame rate, then the mean and the 95th
        percentile of the frame's total time."""
        self._stats_frames += 1
        if self._stats_frames % 15 or self._stats_label is None:
            return
        recent = self.frame_stats().get("recent") or {}
        total = recent.get("total_ms") or {}
        fps, mean, p95 = recent.get("fps"), total.get("mean"), total.get("p95")
        if fps is None:
            return
        self._stats_label.set(text=f"{fps:.0f} fps  {mean:.1f} ms  p95 {p95:.1f}" if mean is not None else f"{fps:.0f} fps")
        self._place_stats()

    def stats_handle(self) -> Any:
        """An object any thread can read the frame stats from: `handle.read()` is `frame_stats()` without the profile."""
        return self._window.stats_handle()

    # -- less motion, more contrast ---------------------------------------------------

    @property
    def reduced_motion(self) -> bool:
        """Whether the app is to reduce motion: the user asked the OS for it (or the app says so). Animations then take no time."""
        return self._reduced_motion

    @property
    def reduced_motion_mode(self) -> bool | str:
        """`"system"` (following the OS), or the app's fixed `True` or `False`."""
        return self._reduced_motion_mode

    def set_reduced_motion(self, value: bool | str) -> None:
        """`True` or `False` fixes the app's motion; `"system"` goes back to following the OS."""
        if value not in (True, False, "system"):
            raise ValueError(f'App.set_reduced_motion: must be True, False or "system", got {value!r}')
        self._reduced_motion_mode = value
        self._reduced_motion = self._wanted("reduced_motion", value)

    def _on_reduced_motion(self, event: Any) -> None:
        if self._reduced_motion_mode == "system":
            self._reduced_motion = bool(event.reduced_motion)

    @property
    def high_contrast(self) -> bool:
        """Whether the app uses MD3's highest-contrast colours: the user asked the OS for more contrast (or the app says so)."""
        return self._high_contrast

    @property
    def high_contrast_mode(self) -> bool | str:
        """`"system"` (following the OS), or the app's fixed `True` or `False`."""
        return self._high_contrast_mode

    def set_high_contrast(self, value: bool | str) -> None:
        """`True` or `False` fixes the app's contrast, re-theming every screen in place; `"system"` follows the OS."""
        if value not in (True, False, "system"):
            raise ValueError(f'App.set_high_contrast: must be True, False or "system", got {value!r}')
        self._high_contrast_mode = value
        self._apply_contrast(self._wanted("high_contrast", value))

    def _on_high_contrast(self, event: Any) -> None:
        if self._high_contrast_mode == "system":
            self._apply_contrast(bool(event.high_contrast))

    def _apply_contrast(self, on: bool) -> None:
        if on == self._high_contrast:
            return
        old_theme = self._view_theme()
        self._high_contrast = on
        try:
            self._retheme(old_theme, self._view_theme())
        except Exception:
            self._high_contrast = not on
            raise
        logger.info("switched to {} contrast", "high" if on else "standard")

    # -- light and dark (M38) ---------------------------------------------------

    @property
    def dark(self) -> bool:
        """Whether the app is showing its dark scheme right now."""
        return self._dark

    @property
    def dark_mode(self) -> bool | str:
        """`"system"` (following the OS), or the app's fixed `True`/`False`."""
        return self._dark_mode

    def set_density(self, level: str) -> None:
        """Changes the density of every view that follows the app's (`default`, `compact` or `dense`; `""` is the components' own Material sizes)."""
        if level and level not in tokens.DENSITY_LEVELS:
            raise ValueError(f"App.set_density: density must be one of {', '.join(tokens.DENSITY_LEVELS)}, got {level!r}")
        self._density.set(level)
        tel._app_density.set(level)
        from tess_ui.composed import ComposedView

        library = self._composed_docs_library()
        for built in self._built:  # the app level of `density` is read when a view is composed, not tracked: each view is composed again, keeping its state
            if isinstance(built.view, ComposedView):
                built.view.restyle(self._composed_rules(library, self._stylesheet_spec, built.view.handle.doc)[0])

    def set_direction(self, value: str) -> None:
        """Changes the way text runs for the whole app: `ltr`, `rtl`, or `locale` (the direction of the locale's language, followed through `set_locale`; `auto` is its old name). The window is laid out
        that way where the engine has right-to-left support; `app.direction` and `direction()` read the change either way."""
        value = _direction.ALIASES.get(value, value)
        resolved = _direction.resolve(value, i18n.translator.locale.get())
        self._direction_setting = value
        self._apply_direction(resolved)

    def _apply_direction(self, resolved: str) -> None:
        self._direction.set(resolved)
        tel._app_direction.set(resolved)
        if _direction.supported():
            self._window.root.set(direction=resolved)

    def _follow_locale(self) -> None:
        """A new locale turns the window the way its language runs, while the app's `direction` is `locale` (a fixed `ltr` or `rtl` ignores it)."""
        name = i18n.translator.locale.get()
        if name == self._locale_seen:
            return
        self._locale_seen = name
        window = getattr(self, "_window", None)
        if self._default_title and window is not None:  # the title nobody gave follows the language
            self._title = i18n.translate(_DEFAULT_TITLE)
            window.set(title=self._title)
        if self._direction_setting == "locale":
            self._apply_direction(_direction.locale_direction(name))

    def set_locale(self, name: str) -> None:
        """Changes the locale (`de`, `de_AT`, `de_AT.UTF-8`) the app's words are translated for; every bound `T(...)` runs again, and `app.locale` reads the change."""
        i18n.translator.set_locale(name)

    def set_theme_seed(self, theme_seed: tuple[int, int, int, int] | None) -> None:
        """Changes the color the theme is made from, re-theming every screen in place (`None` for no seed: the baseline palette). A seed the theme cannot
        be made from leaves the old one and raises."""
        old = self._view_theme()
        self._theme_seed = theme_seed
        try:
            self._retheme(old, self._view_theme())
        except Exception:
            self._theme_seed = old.get("theme_seed")
            raise

    def set_dark(self, dark: bool | str) -> None:
        """`True`/`False` fixes the app dark or light, re-theming every
        screen in place; `"system"` goes back to following
        the OS from its next switch."""
        if dark not in (True, False, "system"):
            raise ValueError(f'App.set_dark: dark must be True, False or "system", got {dark!r}')
        self._store_theme(dark)
        self._set_dark_mode(dark)

    def _set_dark_mode(self, dark: bool | str) -> None:
        """`set_dark` without keeping the choice in `theme_store`: the `Window` block's `Dark` is the app's setting, not the person's."""
        self._dark_mode = dark
        if dark != "system":
            self._apply_dark(bool(dark))
        else:  # back to following: the OS's answer now, not at its next switch (AC-TH-5)
            os_dark = _os_dark(self._window)
            if os_dark is not None:
                self._apply_dark(os_dark)

    _THEME_WORDS: dict[str, bool | str] = {"system": "system", "light": False, "dark": True}

    def _stored_theme(self) -> bool | str | None:
        if self._theme_store is None:
            return None
        try:
            return self._THEME_WORDS.get(self._theme_store.read_text(encoding="utf-8").strip())
        except OSError:
            return None

    def _store_theme(self, dark: bool | str) -> None:
        if self._theme_store is None:
            return
        word = next(w for w, v in self._THEME_WORDS.items() if v == dark)
        try:
            self._theme_store.parent.mkdir(parents=True, exist_ok=True)
            self._theme_store.write_text(word + "\n", encoding="utf-8")
        except OSError as error:
            logger.warning("the light/dark choice could not be kept in {}: {}", self._theme_store, error)

    def _on_color_scheme(self, event: Any) -> None:
        """The OS switched between light and dark: following the OS, the
        whole app follows; with a fixed choice, nothing changes."""
        if self._dark_mode == "system":
            self._apply_dark(bool(event.dark))

    def _adopt_os_appearance(self) -> None:
        """Following the OS, asks it again once the window is open (M53
        Q2): macOS and Windows can't say before, and the app re-themes then,
        as a `color_scheme` event would."""
        if self._dark_mode == "system":
            os_dark = _os_dark(self._window)
            if os_dark is not None:
                self._apply_dark(os_dark)
        if self._reduced_motion_mode == "system":
            self._reduced_motion = self._wanted("reduced_motion", "system")
        if self._high_contrast_mode == "system":
            self._apply_contrast(self._wanted("high_contrast", "system"))

    @contextlib.contextmanager
    def _in_light(self) -> Iterator[None]:
        """Shows the app's light scheme while the block runs, for a picture to print on white paper, and puts the dark one back after it (also when it raises). Nothing eases, neither the
        dark mode that was chosen nor the stored choice changes, and on the event-loop thread no frame is drawn in between. An app that is already light is left alone."""
        if not self._dark:
            yield
            return
        with transition.at_once():
            self._apply_dark(False)
        try:
            yield
        finally:
            with transition.at_once():
                self._apply_dark(True)

    def _apply_dark(self, dark: bool) -> None:
        if dark == self._dark:
            return
        old_theme = self._view_theme()
        self._dark = dark
        new_theme = self._view_theme()
        try:
            self._retheme(old_theme, new_theme)
        except Exception:
            self._dark = not dark
            raise
        logger.info("switched to the {} scheme", "dark" if dark else "light")

    def _retheme(self, old: dict[str, Any], new: dict[str, Any]) -> None:
        """Re-themes every view the app made, then every widget
        following the app, from the `old` theme arguments to `new`;
        if one fails, the ones done go back to `old` and it re-raises."""
        from tess_ui.theme import Theme

        old_theme, new_theme = Theme.resolve(**old), Theme.resolve(**new)
        for f in [f for f in self._followers if not alive(f)]:
            del self._followers[f]  # its node was destroyed under it
        steps: list[tuple[Any, Any]] = [
            (lambda view=b.view: view.set_theme(**new), lambda view=b.view: view.set_theme(**old)) for b in self._built
        ]
        steps += [(lambda f=f: retheme(f, new_theme, new), lambda f=f: retheme(f, old_theme, old))
                  for f in list(self._followers)]
        _apply_all(steps, lambda step: step[0](), lambda step: step[1]())

    def _view_theme(self) -> dict[str, Any]:
        """The app's theme as `View(...)`/`View.set_theme` arguments."""
        theme: dict[str, Any] = {"dark": self._dark, "contrast": 1.0 if self._high_contrast else 0.0}
        if self._theme_seed is not None:
            theme["theme_seed"] = self._theme_seed
        if self._default_theme_spec is not None:
            theme["default_theme_spec"] = self._default_theme_spec
        if self._custom_theme_spec is not None:
            theme["custom_theme_spec"] = self._custom_theme_spec
        return theme

    @property
    def theme(self) -> Any:
        """The app's resolved theme (`tess_ui.Theme`): roles, component
        shape and elevation, typography, and motion tokens."""
        from tess_ui.theme import Theme

        return Theme.resolve(**self._view_theme())

    def _read_theme_files(self) -> tuple[Any, Any]:
        """Re-reads the theme files (a watcher-thread job, M31); a theme
        given as a `*_spec=` dict is kept as it is."""
        files = self._theme_files
        default = load_theme(files["default"]) if files["default"] is not None else self._default_theme_spec
        custom = load_theme(files["custom"]) if files["custom"] is not None else self._custom_theme_spec
        return default, custom

    def set_theme_specs(self, default_theme_spec: Any, custom_theme_spec: Any) -> None:
        """Re-themes the running app in place: every view
        the app made. Both theme dicts
        are the complete new selection (`None` for none), as in `tess_re`,
        where each `set_theme` call is a fresh choice, not a patch; the
        seed and light/dark stay as they are. Bound values stay
        live (`tess_re` M91). Runs `tess_re` code, so call it on the event-loop
        thread -- `run(hot_reload=True)` does, for theme-file edits.
        """
        old_theme = self._view_theme()
        previous = (self._default_theme_spec, self._custom_theme_spec)
        self._default_theme_spec, self._custom_theme_spec = default_theme_spec, custom_theme_spec
        try:
            self._retheme(old_theme, self._view_theme())
        except Exception:
            self._default_theme_spec, self._custom_theme_spec = previous
            raise

    def set_stylesheet_spec(self, stylesheet_spec: dict[str, Any] | None) -> None:
        """Replaces the app's default stylesheet in place:
        every view the app made is re-styled, and views built
        later use it too. `None` means no stylesheet. Bound values stay
        live (`tess_re` M91). If `tess_re` rejects it, it raises and every screen
        keeps its old stylesheet. Call it on the event-loop thread;
        `run(hot_reload=True)` does, when the default stylesheet file
        changes.
        """
        from tess_ui.composed import ComposedView
        from tess_ui.spec.rules import is_rule_sheet

        previous = self._stylesheet_spec
        rules_now = is_rule_sheet(stylesheet_spec)
        rules_before = is_rule_sheet(previous)
        library = self._composed_docs_library()

        def restyle(view: Any, spec: Any, is_rules: bool, was_rules: bool) -> None:
            if isinstance(view, ComposedView):  # a view of `widget:` nodes: its rules are part of its composition, and an older-shape sheet is the view's own
                view.set_stylesheet(stylesheet_spec=None if is_rules else spec)
                if is_rules or was_rules:
                    view.restyle(self._composed_rules(library, spec, view.handle.doc)[0])  # the stylesheets of the widgets this view uses, under the new sheet
            elif not is_rules:  # an older view cannot take a sheet of rules
                view.set_stylesheet(stylesheet_spec=spec)

        _apply_all(
            [b.view for b in self._built],
            lambda view: restyle(view, stylesheet_spec, rules_now, rules_before),
            lambda view: restyle(view, previous, rules_before, rules_now),
        )
        self._stylesheet_spec = stylesheet_spec

    def bind(self, target: Any = None, *, factory: Any = None, views: Any = None) -> None:
        """Serves named views with a ViewModel: `bind(DataViewModel)` makes the one instance when its first view opens,
        `bind(instance)` uses yours, `bind(factory=DataViewModel)` makes one per view instance. The ViewModel's `views` lists the
        view names it serves; a view is named by its root `name:`."""
        self.bindings.bind(target, factory=factory, views=views)

    def open_view(self, view: str | Path, name: str | None = None) -> Any:
        """Opens a view written with `widget:` nodes against the ViewModel that serves its name, and registers it under
        `name` (default: its root `name:`, else its file's name) for `show(name)`. `view` is a path or a name found in the project;
        the views it calls are found in the project too. Returns the `ComposedView`; its `.handle` is what the ViewModel holds."""
        try:
            return self._open_view(view, name, self._window)
        except LoadError as exc:
            if os.environ.get("TESS_UI_TRACEBACK"):
                raise
            # A view the person wrote that cannot be read: the message names the file and the line. The frames of the toolkit's own reading (60 levels deep for a view
            # that nests itself) say nothing more, so the error is raised again from here, with only the frames above this one; TESS_UI_TRACEBACK=1 keeps them all.
            raise exc.with_traceback(None) from None

    def _composed_docs(self, path: Path) -> tuple[Any, Any]:
        """The parsed view file `path` and the library that found the views it calls (the project's, then the ones Tesserae ships). File work
        only, so a hot reload does it off the loop."""
        from tess_ui.shipped import ViewLibrary

        library = ViewLibrary(self.project.index("view"), self.project.index("stylesheet"))
        return library.parse(path), library

    def _composed_docs_library(self) -> Any:
        """A library of the project's views and Tesserae's, for what needs only its names."""
        from tess_ui.shipped import ViewLibrary

        return ViewLibrary(self.project.index("view"), self.project.index("stylesheet"))

    def _app_sheet_file(self) -> Path | None:
        """The file of the app's own stylesheet (`App(stylesheet=)`), which is not also a view's."""
        return Path(self._stylesheet_file).resolve() if self._stylesheet_file is not None else None

    def _composed_rules(self, library: Any, spec: Any = _SAME, doc: Any = None) -> tuple[list[Any], dict[str, Any]]:
        """The rules under a composed view: the stylesheets of the widgets `doc` uses (the shipped ones, then the project's: a view's sheet is read only when
        the view is used), then the app's stylesheet `spec`, by default the current one; and the theme arguments."""
        from tess_ui.spec.rules import RuleSheet, is_rule_sheet

        spec = self._stylesheet_spec if spec is _SAME else spec
        kwargs = self._view_theme()
        rules = library.sheets_of(library.used(doc), self._app_sheet_file())[0]
        if spec is not None:
            if is_rule_sheet(spec):  # the app's rules by widget, variant, part and state
                kwargs.pop("stylesheet_spec", None)
                rules.append(RuleSheet.of(spec, "<stylesheet>", parts_of=library.parts_of))
            else:
                kwargs["stylesheet_spec"] = spec
        return rules, kwargs

    def _open_view(self, view: str | Path, name: str | None, window: Any) -> Any:
        from tess_ui.composed import open_composed

        path = Path(self._named("view", view))
        doc, library = self._composed_docs(path)
        rules, kwargs = self._composed_rules(library, doc=doc)
        opened = open_composed(doc, self.bindings, library.doc, base_dir=path.parent, window=window, rules=rules, **kwargs)
        opened.source = path.resolve()  # the file a hot reload watches
        if self._hot_handle is not None:  # opened while the app runs with hot reload on
            watcher = self._composed_watcher(opened)
            watcher.start(self._hot_handle)
            self._watchers.append(watcher)
        key = name or doc.name or view_stem(path)
        if window is not self._window:  # another window's view is not a screen of the main one: it is kept, themed and checked with the rest
            self._built.append(_Built(opened))
            self._opened[key] = opened
            return opened
        self.register(key, opened, opened.handle.viewmodel)
        self._built.append(_Built(opened))
        self._opened[key] = opened
        if window_of(opened.spec) is not None:  # a `Window` root is the app's window
            self._adopt_window_view(key, opened)
        return opened

    def open_window(self, view: str | Path, name: str | None = None, *, parent: Any = None, modal: bool = False, center: bool = True) -> Any:
        """Opens `view` (a path or a name in the project, as `open_view` takes) in a new OS window and returns its `AppWindow`.

        The view's `widget: Window` root gives the window its title, size, minimum size, `borderless` and flags; without one it is 480 by 320. `modal=True` blocks
        the parent (the main window, or `parent`, an `AppWindow`) until it closes. `center` puts it in the middle of the screen where the system allows. Before
        `run()` the window opens with the main one; while it runs, on the loop's next turn. Closing it leaves the app running; closing the main window closes
        every window."""
        from tess_ui import appwindows

        win = Window(width=480, height=320, title=self._title or "")
        _set_up_window(win)
        register_window(self, win)
        win.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, align_items="flex_start")
        opened = self._open_view(view, name, win)
        key = name or opened.handle.name or view_stem(view)
        if key in self._windows:
            raise ValueError(f"open_window: a window named {key!r} is already open")
        options = window_of(opened.spec) or {}
        self._apply_window_to(win, options)
        if opened.root.parent() is None:
            win.root.add_child(opened.root)
        aw = appwindows.AppWindow(self, key, win, opened, parent=parent, modal=modal)
        self._windows[key] = aw
        listen_window(win, "closed", lambda event, aw=aw, key=key: self._window_closed(key, aw))
        listen_window(win, "maximized", lambda event, aw=aw: aw._maximized.set(bool(event.maximized)))
        if modal:
            aw._block_parent()
        if center:
            aw._centering = win.after(50, aw.center)  # a window can be placed once it is open
        if self._tre_app is not None:
            self._tre_app.add_window(win)
        return aw

    def _window_closed(self, key: str, aw: Any) -> None:
        """A second window has closed: it is told, and then everything the app and the toolkit kept for it is let go of, so a closed window can be collected."""
        if self._windows.get(key) is aw:
            del self._windows[key]
        try:
            aw._closed()  # the view is closed and the `on_close` functions run while the window is still the app's
        finally:
            self._release_window(aw)

    def _release_window(self, aw: Any) -> None:
        win = aw.window
        if aw._centering is not None:
            aw._centering.cancel()
            aw._centering = None
        for built in [b for b in self._built if b.view.window is win]:
            self._built.remove(built)
            with contextlib.suppress(ValueError, RuntimeError):  # nodes the engine has let go of, as `AppWindow._closed` allows for
                built.view._release()
        for name, opened in [(n, o) for n, o in self._opened.items() if o.window is win]:
            del self._opened[name]
            self._closed_views[name] = (opened.handle.doc, opened.handle.viewmodel, opened.handle.name)  # `check()` still speaks of it
        for watcher in [w for w in self._watchers if getattr(getattr(w, "_view", None), "window", None) is win]:
            watcher.stop()
            self._watchers.remove(watcher)
        forget_app_window(self, win)
        forget_listeners(win)
        mind.forget_window(win)
        for measurer in (breadcrumb, datatable, stepper):  # each holds the last window a view was made on
            measurer.forget_window(win, self._window)
        _ripple.use_shader(win, False)
        _focusring.use_gradient(win, False)

    def _apply_window_to(self, win: Any, options: dict[str, Any]) -> None:
        """A second window's own options (`_apply_window` is the main window's)."""
        raw = {key: value for key, value in options.items() if key in ("title", "width", "height", "icon", "resizable", "style_width", "style_height")}
        reading = window_keys.Keys({}).read(raw, minimum=(options.get("min_width", 0), options.get("min_height", 0)), root=self.project.root)
        for line in reading.problems:
            logger.error("{} (in a second window)", line)
        ignored = [window_keys.key_name(key) for key in ("start_position", "theme_seed", "dark", "density", "direction", "theme") if key in options]
        if ignored:
            logger.warning("a second window's Window block cannot set {}: they are the app's, and the app's window view sets them", ", ".join(ignored))
        if reading.get("title") is not None:
            win.set(title=reading.get("title"))
        if options.get("borderless"):
            win.set(decorations=False, resize_border=self.DEFAULT_RESIZE_BORDER if reading.get("resizable") else 0)
        if not reading.get("resizable"):
            win.set(resizable=False, resize_border=0)
        if reading.get("icon") is not None:
            try:
                win.set(icon=_icon_pixels(reading.get("icon")))
            except ValueError as error:
                logger.error("Window Icon: {!r} is not allowed, {} (in a second window)", str(reading.get("icon")), error)
        for key in ("min_width", "min_height"):
            if key in options:
                win.set(**{key: int(options[key])})
        for name in ("transparent", "blur_behind", "click_through"):
            if options.get(name):
                self._set_win(win, name)
        width, height = reading.get("width"), reading.get("height")
        if width is not None or height is not None:
            win.resize(int(width if width is not None else win.get("width")), int(height if height is not None else win.get("height")))
        if options.get("fullscreen"):
            win.set(fullscreen=True)
        if options.get("maximized"):
            win.maximize()

    def _set_win(self, win: Any, name: str) -> None:
        try:
            win.set(**{name: True})
        except (ValueError, TypeError) as exc:
            raise ValueError(f"open_window: {name} isn't available here: {exc}") from None

    @property
    def windows(self) -> dict[str, Any]:
        """The app's other windows by name (not the main one, `app.window`)."""
        return dict(self._windows)

    def window_of(self, name: str) -> Any:
        """The `AppWindow` named `name`."""
        try:
            return self._windows[name]
        except KeyError:
            raise KeyError(f"no window named {name!r} is open (open: {', '.join(self._windows) or 'none'})") from None

    def _appwindow_for(self, window: Any) -> Any:
        """The `AppWindow` whose tess_re window this is, or None for the main window."""
        return next((each for each in self._windows.values() if each.window == window), None)

    def close_window(self, name: str) -> None:
        """Closes the window `name` as the user's close would."""
        self.window_of(name).close()

    def _rule_sheet(self) -> Any:
        from tess_ui.spec.rules import RuleSheet

        return RuleSheet.of(self._stylesheet_spec, "<stylesheet>")

    def check(self) -> list[str]:
        """Problems between the views opened with `open_view` and their ViewModels (names, actions and `expects:`), and ViewModels that
        serve a view none of them has. An empty list is a clean bill."""
        checked = {**self._closed_views, **{key: (o.handle.doc, o.handle.viewmodel, o.handle.name) for key, o in self._opened.items()}}
        problems: list[str] = []
        for doc, viewmodel, _ in checked.values():
            problems.extend(check_view(doc, viewmodel))
        problems.extend(self.bindings.unserved(name for _, _, name in checked.values() if name))
        return problems

    def register(self, name: str, view: Any, viewmodel: Any) -> None:
        """Registers `view` (already loaded) and its already-`_attach`ed
        `viewmodel` (e.g. `FooViewModel(view)`) under `name`, for a later
        `show(name)` to display. Raises if `name` is already registered
        -- a real, load-bearing collision a caller should know about
        immediately, not silently overwrite.

        The caller builds `view` (a `View` of a spec, or one `open_view` made), so the caller themes it: a view
        built any other way keeps whatever theme it was built with.
        """
        if name in self._registered:
            raise ValueError(f"a view named {name!r} is already registered")
        if not isinstance(view, TesseraeView):
            raise TypeError(
                f"App.register({name!r}): the view must be a tesserae View (e.g. one `View(spec)` built), "
                f"got {type(view).__name__}"
            )
        view.move_to(self._window)  # a view built on its own is rebuilt in this app's window
        self._registered[name] = _Registered(view, viewmodel)

    def _named(self, kind: str, ref: Any) -> Any:
        """`ref` as a path: a bare name (`"Main"`) is found in the project, a path is left as it is."""
        return self.project.find(kind, ref) if is_name(ref) else ref

    def _adopt_window_view(self, name: str, view: Any) -> None:
        """An opened `Window` view becomes the app's frame: it sets the OS window, and is mounted in it for good."""
        if self._frame is not None:
            raise ValueError(f"the app already has a window view ({self._frame.name!r}); {name!r} is a second: "
                             "an app has one window")
        self._frame = Frame(self, name, view)
        self._apply_window(window_of(view.spec) or {})
        if view.root.parent() is None:
            self._window.root.add_child(view.root)
        self._current = name
        self._screen_name.set(name)
        self._frame.sync()

    def _register_screen(self, name: str, view: Any, viewmodel: Any, route: str) -> None:
        """A routed view of the window view is a screen: registered under `name`, and reached by `route`."""
        if name in self._registered:
            raise ValueError(f"a view named {name!r} is already registered: the routed view {name!r} can't be a second")
        self._registered[name] = _Registered(view, viewmodel)
        self.route(route, name)

    def _unregister_screen(self, name: str, *, rebuilt: bool = False) -> None:
        """Forgets the screen `name`. A `rebuilt` one (a hot reload made its view again) is registered again at once, so it stays the current screen if it was."""
        self._registered.pop(name, None)
        self._routes = [r for r in self._routes if r.name != name]
        if self._current == name and not rebuilt:
            self._current = self._frame.name if self._frame is not None else None
            self._screen_name.set(self._current)

    def _apply_window(self, options: dict[str, Any], *, resize: bool = True) -> None:
        """Sets the OS window from a window view's `window:`: its title, icon, borderless, min sizes and, as it first opens (`resize`), its size and place,
        and the theme keys, as `tess_ui.window_keys` decides them against the `App` arguments."""
        self._apply_window_keys(options, first=resize)
        self.borderless = bool(options.get("borderless", False))
        for key in ("min_width", "min_height"):
            if key in options:
                setattr(self, key, int(options[key]))
        for name in ("transparent", "blur_behind", "click_through"):  # before the window opens: the OS fixes these then
            if name in options:
                self._set_window(**{name: bool(options[name])})
        if "maximized" in options:
            self.maximize() if options["maximized"] else self.restore()
        if "fullscreen" in options:
            self.fullscreen = bool(options["fullscreen"])
        if resize and options.get("remember"):
            key = options["remember"] if isinstance(options["remember"], str) else (("Tesserae App" if self._default_title else self._title) or "app")
            self.remember_window(key)

    def remember_window(self, key: str) -> None:
        """Puts the window back as it was left under `key` (see `tess_ui.windowstate`) and keeps the file up to date as it changes: its size and, where
        the platform gives one, its place, while it is not maximized or fullscreen, and whether it is maximized."""
        from tess_ui import windowstate

        if getattr(self, "_remembered", None) == key:
            return
        self._remembered = key
        saved = windowstate.load(key)
        if "width" in saved:
            self._window.resize(int(saved["width"]), int(saved["height"]))
        if "x" in saved:
            try:
                self._window.set(x=int(saved["x"]), y=int(saved["y"]))
            except (ValueError, TypeError):
                pass  # a platform that cannot place a window (Wayland)
        if saved.get("maximized"):
            self.maximize()
        self._remember_state: dict[str, Any] = dict(saved)
        pending = [False]

        def write() -> None:
            pending[0] = False
            state = self._remember_state
            maximized = self._maximized.get()
            if not maximized and not self._window.get("fullscreen"):
                state["width"], state["height"] = float(self._window.get("width")), float(self._window.get("height"))
                x, y = self._window.get("x"), self._window.get("y")
                if x is not None and y is not None:
                    state["x"], state["y"] = float(x), float(y)
            state["maximized"] = maximized
            windowstate.save(key, state)

        def later(event: Any = None) -> None:
            if not pending[0]:
                pending[0] = True
                self._window.after(400, write)

        listen_window(self._window, "resize", later)
        listen_window(self._window, "maximized", later)
        self._window_write = write

    def settings(self, name: str, fields: Any, **options: Any) -> Settings:
        """The app's preferences (`tess_ui.settings.Settings`, which takes the same `fields` and `version`, `migrate`, `path`, `debounce_ms`): its
        writes are timed on this window's clock, and what is pending is written when the window closes or `run()` returns."""
        from tess_ui.settings import Settings

        store = Settings(name, fields, window=self._window, **options)
        self._settings.append(store)
        listen_window(self._window, "closed", lambda event: store.close())
        return store

    @property
    def notifier(self) -> Notifier:
        """The app's `tess_ui.notify.Notifier`, made on first use: it sends as the app's title, calls the notification service from a worker thread
        and runs the callbacks on the event-loop thread. Set `app.notifier.desktop_entry` to the name of the app's `.desktop` file so the desktop can
        group its notifications. Raises `ImportError` naming `tesserae-ui[desktop]` when `jeepney` is not installed."""
        if self._notifier is None:
            from tess_ui.notify import Notifier

            handle = self.thread_handle()  # taken here, on the event-loop thread
            self._notifier = Notifier(app_name=self._title or "", post=handle.call_soon, background=True, portal=self.portal, native=self._native_notifications,
                                      activate=self._activate_window)
        return self._notifier

    def notify(self, summary: str, body: str = "", *, icon: str = "", urgency: str = "normal", timeout_ms: int = -1, actions: Any = (),
               replace: Notification | int | None = None, on_action: Callable[[str], None] | None = None, on_close: Callable[[str], None] | None = None,
               transient: bool = False, key: str = "") -> Notification:
        """Shows a desktop notification through the freedesktop.org notification service or the Notification portal (`native_notifications` says which) and returns its handle (`id`, `update`, `close`, the `closed`
        signal). `body` is plain text; `icon` an icon name or a file path; `urgency` is `"low"`, `"normal"` or `"critical"`; `timeout_ms` is -1 for the
        server's default and 0 for never; `actions` are `(key, label)` pairs, and a click calls `on_action(key)` (the key `"default"` is a click on the
        notification itself); `on_close(reason)` gets `"expired"`, `"dismissed"`, `"closed"` or `"undefined"`; `replace` is a notification (or id) to
        show this one in place of. `key` is its id with the portal: give a stable one to replace it in a later run. With the portal `timeout_ms` is ignored and
        `on_close` only follows `close()`. An action key that starts with `app.` is a `ValueError`. Both callbacks run on the event-loop thread. Needs the extra
        `tesserae-ui[desktop]` (`ImportError` without it); with no notification service the handle does nothing and one debug line is logged."""
        return self.notifier.notify(summary, body, icon=icon, urgency=urgency, timeout_ms=timeout_ms, actions=actions, replace=replace, on_action=on_action,
                                    on_close=on_close, transient=transient, key=key)

    def notification_capabilities(self) -> frozenset[str]:
        """What the notification service can do, as its names (`"body"`, `"actions"`, `"body-markup"`, `"persistence"`, ...), so an app can leave out
        what the desktop does not show; an empty set when there is no service. It asks the service and waits for the answer (once; it is kept)."""
        return self.notifier.get_capabilities()

    @property
    def native_notifications(self) -> bool | str:
        """Which service `notify` talks to: `"auto"` (the portal inside a Flatpak or a Snap when it answers, `org.freedesktop.Notifications` otherwise), `True` (always
        the portal) or `False` (always the freedesktop service)."""
        return self._native_notifications

    @native_notifications.setter
    def native_notifications(self, mode: bool | str) -> None:
        if mode not in (True, False, "auto"):
            raise ValueError(f'App: native_notifications must be True, False or "auto", got {mode!r}')
        self._native_notifications = mode
        if self._notifier is not None:
            self._notifier.native = mode

    def _activate_window(self, token: str | None) -> None:
        """Focuses the window after a click on a notification that came with an activation token, where the engine can (`Window.activate`, not in the pinned engine)."""
        if token and hasattr(self._window, "activate") and not self._window.activate(token):
            logger.debug("the window was not activated: the engine sent no request")

    def portal_parent(self, window: Any = None) -> str:
        """The `parent=` string of a direct `app.portal` call, so that the portal's dialog belongs to a window: the main one, or `window`, an `AppWindow` from `open_window`.
        `""` (no parent) with an engine without `Window.export_handle` (the pinned one), a window that is not open yet, or a compositor that cannot export it.
        Call it on the event-loop thread."""
        from tess_ui.portal import window_handle

        return window_handle(self._window if window is None else getattr(window, "window", window))

    @property
    def native_dialogs(self) -> bool | str:
        """Which file dialog `choose_file`, `save_file_dialog` and `choose_folder` open: `"auto"` (the portal's inside a Flatpak or a Snap, the in-framework `FileDialog` elsewhere),
        `True` (always the portal's) or `False` (always the in-framework one)."""
        return self._native_dialogs

    @native_dialogs.setter
    def native_dialogs(self, mode: bool | str) -> None:
        if mode not in (True, False, "auto"):
            raise ValueError(f'App: native_dialogs must be True, False or "auto", got {mode!r}')
        self._native_dialogs = mode

    @property
    def portal(self) -> Portal:
        """The app's `tess_ui.portal.Portal`, made on first use: the desktop portals' file chooser (`open_file`, `save_file`, `select_folder`), `open_uri`, `open_directory`,
        `pick_color` and `screenshot`, and `available(name)`. Its answers (`on_result`, `on_cancel`, `on_error`) run on the event-loop thread, so read this first on that thread.
        Raises `ImportError` naming `tesserae-ui[desktop]` when `jeepney` is not installed."""
        if self._portal is None:
            from tess_ui.portal import Portal

            handle = self.thread_handle()  # taken here, on the event-loop thread
            self._portal = Portal(post=handle.call_soon, background=True)
        return self._portal

    def _native(self) -> Dialogs:
        if self._dialogs is None:
            from tess_ui.portal import Dialogs

            self._dialogs = Dialogs(self)
        return self._dialogs

    def choose_file(self, title: str = "", *, multiple: bool = False, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = "",
                    current_folder: str | Path | None = None, on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None,
                    on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle:
        """Asks for a file to open with the dialog `native_dialogs` picks (the desktop portal's, or the in-framework `FileDialog`, opened over the window) and calls
        `on_result(Result)` with the chosen files as `paths` and `uris`, `on_cancel()` when the person closes it, and `on_error(reason)` (`"unavailable"` or `"failed"`) when the
        portal gives no answer; the in-framework dialog is what `"auto"` falls back to when there is no portal. `filters` are `Filter` objects. Returns a handle (`cancel()`,
        `done`, `native`). One call serves both dialogs, so the app's code is written once. The portal's dialog belongs to `window` (the main window, or an `AppWindow`) where
        `portal_parent` has a handle for it; the in-framework dialog opens over the main window whatever `window` is. Needs `tesserae-ui[desktop]` for the portal (`ImportError` when `native_dialogs` is `True` without it)."""
        return self._native().run("open", title, multiple=multiple, filters=filters, accept_label=accept_label, current_folder=current_folder, on_result=on_result,
                                  on_cancel=on_cancel, on_error=on_error, window=window)

    def save_file_dialog(self, title: str = "", *, filters: Iterable[Filter | tuple[str, Iterable[str]]] = (), accept_label: str = "", current_folder: str | Path | None = None,
                         current_name: str = "", on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None,
                         on_error: Callable[[str], Any] | None = None, window: Any = None) -> DialogHandle:
        """Asks for a file name to save under, as `choose_file` does; `current_name` is the name it starts with. The answer has one path."""
        return self._native().run("save", title, filters=filters, accept_label=accept_label, current_folder=current_folder, current_name=current_name, on_result=on_result,
                                  on_cancel=on_cancel, on_error=on_error, window=window)

    def choose_folder(self, title: str = "", *, multiple: bool = False, accept_label: str = "", current_folder: str | Path | None = None,
                      on_result: Callable[[Result], Any], on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None,
                      window: Any = None) -> DialogHandle:
        """Asks for a folder, as `choose_file` does."""
        return self._native().run("folder", title, multiple=multiple, accept_label=accept_label, current_folder=current_folder, on_result=on_result, on_cancel=on_cancel,
                                  on_error=on_error, window=window)

    def print_window(self, setup: Any = None, *, title: str = "", nodes: Iterable[Any] | None = None, window: Any = None, light: bool = True,
                     on_done: Callable[[], Any] | None = None, on_cancel: Callable[[], Any] | None = None, on_error: Callable[[str], Any] | None = None, **options: Any) -> Any:
        """Prints what the main window draws, or `window` (an `AppWindow` from `open_window`), or `nodes` of that window (a page each): a PDF made in a temporary folder (see `tess_ui.printing`) is sent to the desktop's print dialog, and the folder is
        removed when the dialog has answered. `setup` is a `tess_ui.printing.PageSetup` (without one, `app.page_setup`, else A4). `on_done()` says the job was handed over, `on_cancel()` that the person closed the dialog, `on_error(reason)`
        that there is no portal (`"unavailable"`) or that the picture or the call failed (`"failed"`). A dark app is pictured in its light theme, for white paper; `light=False` keeps the dark one. The pages are pictures, not text. Needs `tesserae-ui[desktop]` (`ImportError` without it)."""
        from tess_ui import printing

        return printing.print_window(self, self.page_setup if setup is None else setup, title=title, nodes=nodes, window=window, light=light, on_done=on_done, on_cancel=on_cancel, on_error=on_error, **options)

    def _print_from_view(self, window: Any, nodes: Callable[[], list[Any] | None], title: str) -> None:
        """The `print_window()` of a handler on `window`: `print_window` on the loop's next turn, so that a menu the handler came from can close before the picture is taken. One at a time, until
        its dialog has answered. A failure of any kind is announced on `window`, as a handler has no `on_error` to hear it."""
        if self._printing:
            return
        self._printing = True

        def over() -> None:
            self._printing = False

        def failed(_reason: str = "") -> None:
            over()
            announce = getattr(window, "announce", None)
            if announce is not None:
                with contextlib.suppress(ValueError, RuntimeError):  # the window has closed meanwhile
                    announce(T("Could not print"), "polite")

        def go() -> None:
            try:
                other = None if window == self._window else self._appwindow_for(window)
                if other is None and window != self._window:  # closed since the handler ran: the main window is not printed in its place
                    logger.warning("print_window(): the window to print is closed")
                    failed()
                    return
                self.print_window(title=title, nodes=nodes(), window=other, on_done=over, on_cancel=over, on_error=failed)
            except Exception:  # a missing extra, a node that has gone: the person is told, and the next press works
                logger.exception("print_window() failed")
                failed()

        self._window.after(1, go)

    def tray(self, icon: str = "", title: str = "", tooltip: str = "", menu: Iterable[MenuItem] = (), *, on_activate: Callable[[int, int], Any] | None = None,
             on_secondary: Callable[[int, int], Any] | None = None, on_scroll: Callable[[int, str], Any] | None = None, category: str = "ApplicationStatus",
             status: str = "active", icon_pixmap: tuple[int, int, bytes] | None = None) -> Tray:
        """Puts an icon for the app in the desktop's tray (a StatusNotifierItem) and returns its handle (`set_icon`, `set_title`, `set_tooltip`, `set_status`,
        `set_menu`, `close`, the `visible` signal). `icon` is an icon name from the desktop's theme (the normal way; `icon_pixmap=(width, height, argb_bytes)`
        is for one the theme lacks), `title` defaults to the app's, `menu` is a list of `Item`, `Separator` (or `"-"`), `Submenu` and `ActionItem` (an action of
        `app.actions`). `on_activate(x, y)` is a click on the icon, `on_secondary(x, y)` a middle click and `on_scroll(delta, orientation)` the wheel; all run on
        the event-loop thread, as do menu handlers. Needs the extra `tesserae-ui[desktop]` (`ImportError` without it); with no tray host the handle shows
        nothing and one debug line is logged, and the icon appears when a host does (it is followed when it restarts too). Closed when `run()` returns."""
        from tess_ui.tray import Tray

        tray = Tray(None, self._title or "", icon, title, tooltip, menu, on_activate=on_activate, on_secondary=on_secondary, on_scroll=on_scroll,
                    category=category, status=status, icon_pixmap=icon_pixmap, actions=self.actions, post=self.thread_handle().call_soon, background=True)
        self._trays.append(tray)
        return tray

    def on_activate(self, fn: Callable[[list[str]], Any]) -> Callable[[list[str]], Any]:
        """Sets what happens in this, the first, instance when a later start hands over its command line (`App(single_instance=...)`): `fn(args)` gets that
        start's `sys.argv[1:]`, on the event-loop thread. Replaces the default, which restores a minimized window and otherwise leaves the window as it is (the
        engine has no call that raises one). Returns `fn`, so it can be a decorator."""
        self._on_activate = fn
        return fn

    def on_open(self, fn: Callable[[list[str]], Any]) -> Callable[[list[str]], Any]:
        """Sets what happens in the first instance for the files and URIs of a later start's command line: `fn(items)` gets the arguments that are a URI
        (`scheme://...`, as given) or an existing path (absolute, a relative one read against the folder that start came from), after `on_activate` has run;
        it is not called when there are none. Returns `fn`."""
        self._on_open = fn
        return fn

    @property
    def single_instance_primary(self) -> bool:
        """True unless the last `run()` found another instance holding the lock of `App(single_instance=...)`: then it is False, whether that instance
        took the command line (`run()` returned at once) or did not answer (this one ran as an ordinary second instance)."""
        return self._single_primary

    def _start_single_instance(self, max_frames: int | None) -> bool:
        """Takes the lock and starts listening, or hands this start's command line to the instance that has it. False when `run()` should return now."""
        self._single_primary = True
        if self._single_id is None or max_frames is not None:
            return True
        guard = _single.SingleInstance(self._single_id, self._runtime_dir)
        try:
            first = guard.acquire()
            if first:
                handle = self.thread_handle()  # taken here, on the event-loop thread
                guard.listen(lambda args, cwd: handle.call_soon(partial(self._activated, args, cwd)))
        except OSError as exc:
            guard.close()
            logger.warning("single instance is off for {}: {}", self._single_id, exc)
            return True
        if first:
            self._single = guard
            return True
        self._single_primary = False
        if guard.send(sys.argv[1:], os.getcwd()):
            logger.info("{} is already running and has been given this command line; this start ends", self._single_id)
            return False
        logger.warning("{} holds the lock of {} but did not answer; running as a second instance", self._single_id, guard.lock_path)
        return True

    def _stop_single_instance(self) -> None:
        if self._single is not None:
            self._single.close()
            self._single = None

    def _activated(self, args: list[str], cwd: str | None) -> None:
        """A later start's command line, on the event-loop thread: `on_activate(args)`, then `on_open(items)` for its files and URIs."""
        try:
            (self._on_activate or self._restore_if_minimized)(args)
        except Exception:
            logger.exception("on_activate failed")
        items = _single.open_items(args, cwd)
        if items and self._on_open is not None:
            try:
                self._on_open(items)
            except Exception:
                logger.exception("on_open failed")

    def _restore_if_minimized(self, args: list[str]) -> None:
        if self._window.get("minimized"):
            self.restore()

    def show(self, name: str) -> Window:
        """Shows the view registered under `name` in the app's window: its
        root is attached, and the screen shown before it is detached (kept
        alive, with its state and bindings). Returns the window, the same one
        every time.

        A jump, not a step in the history: it pushes nothing and calls
        no `on_navigated`, and it replaces the current history entry, so
        `back()` leaves it for the entry before. `navigate` records a step.
        """
        window = self._show(name)
        if self._at < 0:
            self._history, self._at = [(name, {})], 0
        else:
            self._history[self._at] = (name, {})
        self._sync_history()
        return window

    def navigate(self, name: str, /, **params: Any) -> Window:
        """Shows the screen registered under `name` as a step in the history
: `back()` returns from it. Its ViewModel's `on_navigated(params)`,
        if it has one, is called first with `params` (a dict). Forward
        entries are dropped, as a browser does; navigating to the entry
        already showing (the same screen and params) does nothing. `name`
        is positional-only, so a param can be called `name` too."""
        entry = (name, params)
        if 0 <= self._at and self._history[self._at] == entry:
            return self._window
        verdict = self._verdict(name, params)
        if verdict is not True:  # a guard refused: stay where we are, or go where it sends us
            if isinstance(verdict, str):
                if self._redirects >= 8:
                    raise ValueError(f"guards send the app round in a circle (at {name!r}, being sent to {verdict!r})")
                self._redirects += 1
                try:
                    return self.navigate_to(verdict)
                finally:
                    self._redirects -= 1
            return self._window
        window = self._arrive(entry)
        del self._history[self._at + 1:]
        self._history.append(entry)
        self._at = len(self._history) - 1
        self._arrivals[self._at] = self._one_shot or (self._transition, None)  # how it got here: back() undoes that, forward() repeats it
        for stale in [i for i in self._arrivals if i > self._at]:
            del self._arrivals[stale]
        self._sync_history()
        return window

    def guard(self, screen: str, check: Callable[[dict[str, Any]], Any]) -> None:
        """`check(params)` runs before the app goes to `screen` (by `navigate`, `navigate_to`, `back` or `forward`; `show` is a jump and skips it): `True` lets it in,
        `False` keeps the app where it is, and a route (a string) sends it there instead. A view's `route: {guard: ...}` is the same check, written in the view."""
        self._guards.setdefault(screen, []).append(check)

    def _set_guards(self, guards: dict[str, Callable[[dict[str, Any]], Any]]) -> None:
        self._frame_guards = guards

    def _verdict(self, name: str, params: dict[str, Any]) -> Any:
        for check in (*([self._frame_guards[name]] if name in self._frame_guards else []), *self._guards.get(name, [])):
            result = check(dict(params))
            if result is not True:
                return result if isinstance(result, str) else False
        return True

    def route(self, pattern: str, name: str) -> None:
        """Adds a route: a pattern like `"notes/{id}"` for the screen
        registered (now or later) under `name`. A `{param}` segment is a
        string param, `{param:int}` an `int`; the others must match
        exactly. Routes are tried in the order they were added."""
        segments: list[Any] = []
        seen: set[str] = set()
        for part in _route_parts(pattern):
            if part.startswith("{") and part.endswith("}"):
                param, _, converter = part[1:-1].partition(":")
                if not param.isidentifier() or converter not in ("", "int"):
                    raise ValueError(f"route {pattern!r}: {part!r} isn't {{name}} or {{name:int}}")
                if param in seen:
                    raise ValueError(f"route {pattern!r}: {param!r} appears twice")
                seen.add(param)
                segments.append((param, converter or None))
            elif not part or "{" in part or "}" in part:
                raise ValueError(f"route {pattern!r}: {part!r} isn't a segment")
            else:
                segments.append(part)
        self._routes.append(_Route(pattern, name, segments))

    def navigate_to(self, route: str) -> Window:
        """Navigates to the screen the first matching route names, with the
        params it reads from `route` (a deep link, say `"notes/42"`).
        Raises `KeyError` when no route matches."""
        parts = _route_parts(route)
        for candidate in self._routes:
            params = candidate.match(parts)
            if params is not None:
                return self.navigate(candidate.name, **params)
        raise KeyError(f"no route matches {route!r}")

    @property
    def location(self) -> str | None:
        """The screen showing, as a route string (for saving where the
        user was): from the first route of its screen that reads its
        params back exactly, or `None` if none does."""
        if self._at < 0:
            return None
        name, params = self._history[self._at]
        for candidate in self._routes:
            if candidate.name != name:
                continue
            text = "/".join(seg if isinstance(seg, str) else str(params.get(seg[0], "")) for seg in candidate.segments)
            if candidate.match(_route_parts(text)) == params:
                return text
        return None

    def back(self) -> bool:
        """Shows the history's previous entry, calling its ViewModel's
        `on_navigated` with that entry's params. Returns whether it moved."""
        return self._step(-1)

    def forward(self) -> bool:
        """Shows the entry `back()` left, if any. Returns whether it moved."""
        return self._step(1)

    @property
    def transition(self) -> str:
        """How `navigate`, `back` and `forward` change screens: `none` (the default, a swap), `fade_through`, `shared_axis_x`, `shared_axis_y`,
        `shared_axis_z` or `container_transform` (see `tess_ui.screen_transition`). `show()` is a jump and never animates."""
        return self._transition

    @transition.setter
    def transition(self, kind: str) -> None:
        from tess_ui.screen_transition import TRANSITIONS

        if kind not in TRANSITIONS:
            raise ValueError(f"App.transition: one of {', '.join(TRANSITIONS)}, not {kind!r}")
        self._transition = kind

    def navigate_with(self, name: str, *, transition: str, origin: Any = None, params: dict[str, Any] | None = None) -> Window:
        """`navigate(name, **params)` with this `transition` instead of the app's. For `container_transform`, `origin` is the node the new screen
        grows from (and, going back, shrinks into)."""
        from tess_ui.screen_transition import TRANSITIONS

        if transition not in TRANSITIONS:
            raise ValueError(f"App.navigate_with: transition is one of {', '.join(TRANSITIONS)}, not {transition!r}")
        self._one_shot = (transition, origin)
        try:
            return self.navigate(name, **(params or {}))
        finally:
            self._one_shot = None

    def _step(self, by: int) -> bool:
        to = self._at + by
        if not 0 <= to < len(self._history):
            return False
        if self._verdict(*self._history[to]) is not True:
            return False  # a guard now keeps that screen out
        # going back undoes how the screen being left was reached; going forward repeats how the next one was
        self._one_shot = self._arrivals.get(self._at if by < 0 else to)
        try:
            self._arrive(self._history[to], forward=by > 0, animate=True)
        finally:
            self._one_shot = None
        self._at = to
        self._sync_history()
        return True

    def _arrive(self, entry: tuple[str, dict[str, Any]], forward: bool = True, animate: bool = True) -> Window:
        name, params = entry
        registered = self._registered.get(name)
        if registered is None:
            raise KeyError(f"no view registered under {name!r} -- call register() first")
        hook = getattr(registered.viewmodel, "on_navigated", None)
        if hook is not None:
            hook(dict(params))  # a copy: the history's entry stays as it was
        kind, origin = getattr(self, "_one_shot", None) or (self._transition, None)
        return self._show(name, kind if animate else "none", forward, origin)

    def _history_key(self, event: Any) -> None:
        if not event.alt or event.ctrl or event.meta or event.shift or event.key not in ("arrow_left", "arrow_right"):
            return
        target = event.target
        if target is not None and target.get("kind") in ("text_input", "terminal"):
            return  # there Option+Left moves by word (macOS)
        if event.key == "arrow_left":
            self.back()
        else:
            self.forward()

    def _history_button(self, event: Any) -> None:
        if event.button == "back":
            self.back()
        elif event.button == "forward":
            self.forward()

    def _sync_history(self) -> None:
        def sync() -> None:  # together, so a follower never sees one updated and not the other
            self.can_go_back.set(self._at > 0)
            self.can_go_forward.set(self._at < len(self._history) - 1)
            self._route_params.set(dict(self._history[self._at][1]) if self._at >= 0 else {})
        batch(sync)

    def _show(self, name: str, transition: str = "none", forward: bool = True, origin: Any = None) -> Window:
        from tess_ui import screen_transition

        registered = self._registered.get(name)
        if registered is None:
            raise KeyError(f"no view registered under {name!r} -- call register() first")
        previous = self._registered[self._current].view.root if self._current not in (None, name) else None
        root = registered.view.root
        if self._playing is not None:
            self._playing.finish()  # a screen change while one is playing ends that one where it was going
            self._playing = None
        if self._current not in (None, name):
            tip_watch.drop_window(self._window)  # the screen left keeps its nodes, which hear no `pointer_leave`
        if self._frame is not None:  # a window view: its routed views are the screens (0.4.4)
            if name != self._frame.name:
                came_from = self._current if self._current not in (None, name, self._frame.name) else None
                self._frame.activate(name)
                if (came_from in self._frame.screens and name in self._frame.screens and transition != "none"
                        and self._frame.screens[came_from] is not None and self._frame.screens[name] is not None
                        and self._frame.parents.get(came_from) == self._frame.parents.get(name)):
                    outgoing = self._frame.view.node(self._frame.screens[came_from])
                    incoming = self._frame.view.node(self._frame.screens[name])
                    self._playing = screen_transition.play(
                        self._window, outgoing, incoming, transition, forward=forward, origin=origin,
                        reveal=lambda: incoming.set(visible=True), hide_outgoing=lambda: outgoing.set(visible=False))
                else:
                    self._frame.show_screen(name, came_from)
        else:
            self._playing = screen_transition.play(
                self._window, previous, root, transition, forward=forward, origin=origin,
                reveal=lambda: root.parent() is None and self._window.root.add_child(root),
                hide_outgoing=lambda: previous.remove())  # detached, kept alive with its state
        changed = self._current is not None and self._current != name
        self._current = name
        self._screen_name.set(name)
        logger.debug("showing {!r}", name)
        if changed:
            announce_screen(self._window, name)
        return self._window

    @property
    def window(self) -> Window:
        """The app's one window (it exists from the start)."""
        return self._window

    @property
    def inspector(self) -> Any:
        """The app's `tess_ui.inspector.Inspector`, the read-only view of its node tree for development. The module is imported when this is first read, so an app that
        never asks pays nothing; the inspector needs an engine with `dump_tree` and `pick` and says so when it is used on one without."""
        if self._inspector is None:
            from tess_ui.inspector import Inspector

            self._inspector = Inspector(self)
        return self._inspector

    @property
    def inspector_panel(self) -> Any:
        """The `tess_ui.inspector_panel.InspectorPanel` once the inspector is enabled (`run(inspector=True)`, `TESS_UI_INSPECTOR=1` or `enable_inspector()`), else `None`."""
        return self._inspector_panel

    def enable_inspector(self) -> Any:
        """Shows the developer inspector: a window beside the app with the tree of this window's nodes, what is known of the one chosen, a search, a pick mode and a damage overlay, and
        the action `toggle_inspector` (Ctrl+Shift+I) that shows and hides it. It is what `run(inspector=True)` does before it runs. Returns the `InspectorPanel`; calling it again returns the one
        there is. On an engine that cannot be inspected it raises `InspectorUnavailable`, which names what to install. Nothing of the inspector is imported until this is called."""
        if self._inspector_panel is None:
            from tess_ui.inspector_panel import InspectorPanel

            self._inspector_panel = InspectorPanel(self)
        return self._inspector_panel

    def screen(self, name: str) -> tuple[Any, Any]:
        """The `(view, viewmodel)` registered under `name` -- by `register`,
        `load` or an embedded view; `viewmodel` is `None` for a view with none."""
        registered = self._registered.get(name)
        if registered is None:
            raise KeyError(f"no view registered under {name!r} -- call register() first")
        return registered.view, registered.viewmodel

    @classmethod
    def of(cls, view: Any) -> "App | None":
        """The live app whose window `view` (a view, a component, or a
        window) is on, or `None`: for a ViewModel's constructor,
        before `super().__init__(view)` gives it `self.app`."""
        return app_of(getattr(view, "window", view))

    @property
    def current(self) -> str | None:
        """The name last passed to `show()`, or `None` before the first
        real call -- lets a registered handler ask "which screen is this,
        anyway" without the app keeping its own separate bookkeeping.
        """
        return self._current

    # -- the window (0.3.0 M2: custom windowing, `tess_re` 0.5.0) ----------------

    #: The resize border of a borderless window whose app gives none.
    DEFAULT_RESIZE_BORDER = 6

    def _resize_for(self, borderless: bool) -> int:
        if not self._resizable:
            return 0  # no resize band at all
        if self._resize_border is not None:
            return self._resize_border
        return self.DEFAULT_RESIZE_BORDER if borderless else 0

    @property
    def resizable(self) -> bool:
        """Whether the user can resize the window (`Resizable` in the `Window` block, `App(resizable=)`). `False` also takes away the maximize control and
        the resize border of a borderless window. It can change while the app runs."""
        return self._resizable

    @resizable.setter
    def resizable(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise ValueError(f"App: resizable is True or False, got {value!r}")
        self._resizable = value
        self._set_resizable(value)
        self._window.set(resize_border=self._resize_for(self.borderless))

    def _set_resizable(self, value: bool) -> None:
        try:
            self._window.set(resizable=bool(value))
        except (ValueError, TypeError) as error:  # a platform whose windows cannot be fixed in size
            logger.warning("Resizable: {} is not available here: {}", bool(value), error)

    @property
    def borderless(self) -> bool:
        """Whether the OS window has no title bar and borders of its own: the app draws its own, with a `TitleBar`
        (on macOS the title bar stays, transparent, with the traffic lights). It can change while the app runs."""
        return self._borderless.get()

    @borderless.setter
    def borderless(self, value: bool) -> None:
        self._window.set(decorations=not bool(value), resize_border=self._resize_for(bool(value)))
        self._borderless.set(bool(value))

    @property
    def resize_border(self) -> int:
        """How many pixels along each edge resize a borderless window
        (`tess_re` turns it off while maximized or fullscreen, and on macOS).
        Unless set, 6 while borderless and 0 otherwise."""
        return int(self._window.get("resize_border"))

    @resize_border.setter
    def resize_border(self, value: int | None) -> None:
        self._resize_border = _non_negative("resize_border", value, allow_none=True)
        self._window.set(resize_border=self._resize_for(self.borderless))

    @property
    def min_width(self) -> int:
        """The narrowest the user can resize the window to (0 for no limit)."""
        return int(self._window.get("min_width"))

    @min_width.setter
    def min_width(self, value: int) -> None:
        self._window.set(min_width=_non_negative("min_width", value))

    @property
    def min_height(self) -> int:
        """The shortest the user can resize the window to (0 for no limit)."""
        return int(self._window.get("min_height"))

    @min_height.setter
    def min_height(self, value: int) -> None:
        self._window.set(min_height=_non_negative("min_height", value))

    @property
    def fullscreen(self) -> bool:
        """Whether the window fills its monitor, borderless."""
        return bool(self._window.get("fullscreen"))

    @fullscreen.setter
    def fullscreen(self, value: bool) -> None:
        self._window.set(fullscreen=bool(value))
        self._fullscreen.set(bool(value))

    @property
    def window_border(self) -> bool:
        """Whether a borderless window gets its 1 px border (on by
        default): around the window, in the theme's `outline_variant`, a
        node of class `window_border` a theme or stylesheet can restyle.
        It's hidden while maximized or fullscreen, and on macOS, where the
        OS draws the window's frame."""
        return self._window_border.get()

    @window_border.setter
    def window_border(self, value: bool) -> None:
        self._window_border.set(bool(value))

    def _show_border(self) -> None:
        shown = (self._window_border.get() and self._borderless.get() and not self._maximized.get()
                 and not self._fullscreen.get() and self.platform != "macos")
        if shown and self._border is None:
            self._border = self._build_border()
        if self._border is not None:
            self._border.root.set(visible=shown)

    def _build_border(self) -> Any:
        from tess_ui.spec.rules import is_rule_sheet

        style: dict[str, Any] = {"position": "absolute", "x": 0, "y": 0, "width": "100%", "height": "100%",
                                 "z_index": 1000}
        theme = self._view_theme()
        if "theme_seed" not in theme and self._default_theme_spec is None and self._custom_theme_spec is None:
            # an unthemed app has no roles to resolve: MD3's baseline colour
            style.update(background="transparent", border_width=1,
                         border_color="#{:02X}{:02X}{:02X}{:02X}".format(*tokens.BASELINE["outline_variant"]))
        spec = {"id": "window_border", "kind": "Rect", "classes": ["window_border"], "style": style}
        if self._stylesheet_spec is not None and not is_rule_sheet(self._stylesheet_spec):
            theme["stylesheet_spec"] = self._stylesheet_spec  # the border is a plain Rect, which no `widget:` rule reaches, and the old reader refuses one
        view = TesseraeView(spec, window=self._window, **theme)
        view.root.set(hit_testable=False, a11y_hidden=True)  # drawn over the app, never in its way
        self._built.append(_Built(view))  # re-themed with the app's views
        self._window.root.add_child(view.root)
        return view

    @property
    def system_menu(self) -> bool:
        """Whether a secondary press on the title bar opens the OS's window
        menu (Windows, and Wayland compositors with one). Off by default,
        so a right-click there is the app's."""
        return bool(self._window.get("system_menu"))

    @system_menu.setter
    def system_menu(self, value: bool) -> None:
        self._window.set(system_menu=bool(value))

    @property
    def platform(self) -> str:
        """`"windows"`, `"macos"`, `"wayland"` or `"x11"`."""
        return str(self._window.get("platform"))

    def minimize(self) -> None:
        """Minimizes the window (before `run()`, it opens minimized)."""
        self._window.minimize()
        self._sync_maximized()

    def maximize(self) -> None:
        """Maximizes the window (before `run()`, it opens maximized)."""
        self._window.maximize()
        self._sync_maximized()

    def restore(self) -> None:
        """Restores the window from maximized or minimized."""
        self._window.restore()
        self._sync_maximized()

    def toggle_maximized(self) -> None:
        """Maximizes the window, or restores it if it's maximized: a title
        bar's maximize button."""
        if self._window.get("maximized"):
            self.restore()
        else:
            self.maximize()

    def _on_titlebar_inset(self, event: Any) -> None:
        self._titlebar_inset.set(_inset(event.titlebar_inset))
        self._native_controls.set(bool(self._window.get("native_controls")))

    def _sync_maximized(self) -> None:
        # Before `run()` these set how the window opens, and no event says
        # so; an open window's state is `tess_re`'s event's to report (it may
        # still read the old state here, and the event follows).
        self._maximized.set(bool(self._window.get("maximized")))

    def close(self) -> None:
        """Closes the window as the user's close would: `close_requested`
        fires first, so an app's "save changes?" check still runs and can
        cancel it. It happens on the loop's next turn."""
        self._window.close()

    def set_icon(self, icon: str | Path | None) -> None:
        """The window's icon, from an image file (a PNG, best square), or
        `None` for none. Shown on Windows and X11; Wayland and macOS take
        an app's icon from its desktop entry or bundle, as `tesserae build
        --installer` makes them: there the call is logged once and changes nothing the user sees."""
        if icon is None:
            self._window.set(icon=None)
            return
        self._window.set(icon=_icon_pixels(icon))
        if self.platform in ("wayland", "macos") and not self._icon_said:
            self._icon_said = True
            logger.warning("the window icon is not shown here: {} takes an app's icon from its desktop entry or bundle, not from the window", self.platform)

    def _apply_icon(self, icon: str | Path | None, *, strict: bool) -> None:
        """`set_icon` for the `Window` block's `Icon`: a file that is no image is a problem and the old icon stays (an `App(icon=)` that is none raises, as it did)."""
        try:
            self.set_icon(icon)
        except ValueError as error:
            if strict:
                raise
            self._problem(f"Window Icon: {str(icon)!r} is not allowed, {error}")

    def _screens_never_shown(self) -> bool:
        """The mistake `run()` reports (0.3.1): screens were registered and
        none was shown, with nothing else on the window. A window with no
        screens at all runs: an app built in Python starts empty and adds
        nodes to `app.window.root`. The window border a borderless app
        draws is a child of the root too, and doesn't count as content."""
        if self._current is not None or not self._registered:
            return False
        return len(self._window.root.children()) <= (1 if self._border is not None else 0)

    def thread_handle(self) -> Any:
        """`tess_re`'s thread-safe `LoopHandle` for this app: the one
        object that may cross threads. `handle.call_soon(fn)` runs `fn`
        (no arguments) on the event-loop thread at the next frame, waking
        an idle loop -- the way for a background thread to touch a view,
        since views may only be used from the thread that created them.
        Usable before `run()`; a callable queued then runs on the first
        frame.
        """
        if self._tre_app is None:
            self._tre_app = _TreApp()
        return self._tre_app.thread_handle()

    def _start_watchers(self, handle: Any) -> list[Any]:
        """Every hot-reload watcher `run(hot_reload=True)` needs, started
        on `handle`."""
        watchers: list[Any] = []
        for opened in self._opened.values():  # views written with `widget:` nodes, opened with `open_view` or `open_window`
            watchers.append(self._composed_watcher(opened))
        for name, registered in self._registered.items():
            if registered.view in self._opened.values() or hasattr(registered.view, "record"):  # watched with its view, or a routed call: a node of its window's view
                continue
            logger.info("hot reload: screen {!r} isn't watched -- it was built from a spec, not a file", name)
        if self._stylesheet_file is not None:
            path = Path(self._stylesheet_file).resolve()
            watchers.append(
                FileWatcher(
                    [path],
                    lambda path=path: load_stylesheet(path),
                    _from_file(path, "re-styled the screens using the default stylesheet", self.set_stylesheet_spec),
                    name="stylesheet",
                )
            )
        theme_watcher = self._theme_watcher()
        if theme_watcher is not None:
            watchers.append(theme_watcher)
        for watcher in watchers:
            watcher.start(handle)
        self._hot_handle, self._watchers = handle, watchers
        views = sum(isinstance(w, ComposedWatcher) for w in watchers)
        logger.info(
            "hot reload on: watching {} screen(s) and {} theme/stylesheet file(s)",
            views,
            sum(len(w.files) for w in watchers if not isinstance(w, ComposedWatcher)),
        )
        return watchers

    def _theme_watcher(self) -> FileWatcher | None:
        """A watcher of the theme files the app was given (`App(default_theme=, custom_theme=)`, or the `Window` block's `Theme`), or `None` when it has none."""
        theme_files = [f for f in self._theme_files.values() if f is not None]
        if not theme_files:
            return None
        return FileWatcher(theme_files, self._read_theme_files, self._apply_theme_files, name="theme")

    def _composed_watcher(self, opened: Any) -> Any:
        from tess_ui.shipped import SHIPPED
        return ComposedWatcher(opened, opened.source, self._composed_docs, lambda library, doc: self._composed_rules(library, doc=doc)[0], shipped=SHIPPED,
                                sheet_files=lambda library, used: library.sheets_of(used, self._app_sheet_file())[1])

    def _stop_watchers(self) -> None:
        """Stops every hot-reload watcher."""
        for watcher in self._watchers:
            watcher.stop()
        self._hot_handle, self._watchers = None, []

    def _apply_theme_files(self, specs: tuple[Any, Any]) -> None:
        self.set_theme_specs(*specs)
        files = ", ".join(str(f) for f in self._theme_files.values() if f is not None)
        logger.info("re-themed the app from {}", files)

    def run(self, max_frames: int | None = None, *, hot_reload: bool | None = None,
            keepalive: bool | float = False, inspector: bool | None = None) -> None:
        """The one blocking call -- opens the real `Window` and runs `tess_re`'s
        own real render loop, showing the screen `show()` made current and
        any nodes added to `app.window.root` by calls. Since 0.3.1 an app
        needs no screen: an empty window runs. Registering screens and not
        showing one is still the `RuntimeError` it was. `max_frames`
        is the identical headless-CI-safe convention `tess_re`'s own examples
        already use (TRE v1 finding #261) -- omit it for a real,
        interactive run that exits only when the window closes. With no
        display it returns at once; a window whose GPU can't be set up
        raises `RuntimeError` (`tess_re` 0.4.0).

        Live reload of the view files is ON by default: when the app has opened a view file (`open_view`, `open_window`) and runs normally, an edit of a
        file the window was built from shows at once. It is off with `hot_reload=False`, with `TESS_UI_HOT_RELOAD=0` (or `false`, `off`, `no`) in the
        environment (a shipped app can set it), when `max_frames` is given (a headless check), and in a built (frozen) app; an app that opened no view file
        has nothing to watch and says nothing. `hot_reload=True` asks for it regardless of the environment variable. It
        watches every view opened with `open_view` or `open_window` -- its view file and everything it was built from -- and
        reloads it in place while the app runs, its ViewModel and bindings kept. Each view gets a `ComposedWatcher` on a background thread
        (`watchfiles`), which hands its reloads to the event loop through `tess_re`'s thread-safe `App.thread_handle()`. A failed reload is
        logged; the app keeps running. A screen built from a spec dict has no file, so it isn't watched, and the log says so.

        M31: the theme files given to `App(default_theme=, custom_theme=)`
        are watched too. An edit re-reads them on the watcher thread and
        re-themes every view the app made with
        `set_theme_specs`. So is the default stylesheet file from
        `App(stylesheet=)` (re-applied, with `set_stylesheet_spec`, to every view).

        `keepalive` (0.3.1, #77) keeps the window ticking about 50 times a
        second (a number is the seconds between ticks), for code that wants
        the loop woken regularly. It is off by default since 0.3.2:
        `tess_re` 0.5.1 lets other Python threads run while the window sits
        idle, so a hot-reload watcher, or any thread calling
        `thread_handle().call_soon`, needs no tick (0.3.1 ticked by default
        with `hot_reload`, for `tess_re` 0.5.0.x). Each tick sleeps on the loop
        thread, so input can wait up to a tick, and an idle window costs
        about half a percent of one core.

        M77: `TESS_UI_MAX_FRAMES=n` in the environment stops a run with no
        `max_frames` after `n` frames -- how `tesserae build --check` and CI
        run a built executable and see it exit. A frozen app (one
        `tesserae build` made) has no source files to edit, so
        `hot_reload` does nothing there. `TESS_UI_FRAMES_REPORT=<file>`
        writes how many frames the run drew to that file, so a check can
        tell a run that drew from one that found no display and returned.

        `inspector=True` (or `TESS_UI_INSPECTOR=1` in the environment) shows the developer inspector beside the app (`enable_inspector`): off by default; `inspector=False` wins over
        the environment; a headless run (`max_frames`, `--check`) never shows it. On an engine that cannot be inspected it raises `InspectorUnavailable`, naming what to install.

        `single_instance="org.example.MyApp"` (see `tess_ui.single_instance`): the first run takes the app's lock and listens for later starts; a second start hands
        its command line to the first and `run()` returns at once, building nothing (`single_instance_primary` is then False). A headless run (`max_frames`) never
        takes the lock.
        """
        if self._screens_never_shown():
            raise RuntimeError("App.run() called before show(): screens are registered but none is showing -- "
                               "show(name) one, or add nodes to app.window.root")
        if max_frames is None and os.environ.get("TESS_UI_MAX_FRAMES"):
            try:
                max_frames = int(os.environ["TESS_UI_MAX_FRAMES"])
            except ValueError:
                raise ValueError(f"TESS_UI_MAX_FRAMES must be a whole number of frames, "
                                 f"got {os.environ['TESS_UI_MAX_FRAMES']!r}") from None
        if not self._start_single_instance(max_frames):
            return
        try:
            self._run(max_frames, hot_reload, keepalive, inspector)
        finally:
            self._stop_single_instance()

    def _run(self, max_frames: int | None, hot_reload: bool | None, keepalive: bool | float, inspector: bool | None) -> None:
        if hot_reload and getattr(sys, "frozen", False):
            logger.info("hot reload is off in a built app: there are no source files to watch")
            hot_reload = False
        if hot_reload is None:  # not said: on for a normal run of an app that opened a view file
            off = os.environ.get("TESS_UI_HOT_RELOAD", "").strip().lower() in ("0", "false", "off", "no")
            hot_reload = bool(self._opened) and max_frames is None and not off and not getattr(sys, "frozen", False)
        if inspector_wanted(inspector, max_frames):  # after `hot_reload` is decided: the panel's own view is not one the app opened
            self.enable_inspector()
        interval = _keepalive_interval(keepalive)
        if self._tre_app is None:
            self._tre_app = _TreApp()
        tre_app = self._tre_app
        tre_app.add_window(self._window)
        for each in list(self._windows.values()):  # windows opened before the run open with the main one
            tre_app.add_window(each.window)
        closed = [False]  # a callback that re-queues itself must stop with the last window: tess_re 0.5.9+ runs queued callbacks while no window is open, so one that never stops keeps run() from returning on macOS (#297)

        def on_closed(event: Any) -> None:
            closed[0] = True
            for each in list(self._windows.values()):
                each.window.close()

        listen_window(self._window, "closed", on_closed)
        tre_app.thread_handle().call_soon(self._adopt_os_appearance)  # on the first frame (M53 Q2)
        tre_app.thread_handle().call_soon(self._place_window)  # `Start_Position: CENTER`: a window can be placed once it is open
        report = os.environ.get("TESS_UI_FRAMES_REPORT")
        drawn = [0]
        if report:
            handle = tre_app.thread_handle()

            def count() -> None:  # once a frame, each call queuing the next
                if closed[0]:
                    return
                drawn[0] += 1
                handle.call_soon(count)

            handle.call_soon(count)
        ticking = [interval is not None]
        try:
            if interval is not None:
                tick_handle = tre_app.thread_handle()

                def tick() -> None:  # the sleep lets other threads take the GIL; each call queues the next
                    if ticking[0] and not closed[0]:
                        time.sleep(interval)
                        tick_handle.call_soon(tick)

                tick_handle.call_soon(tick)
            if hot_reload:
                self._start_watchers(tre_app.thread_handle())
            tre_app.run(max_frames=max_frames)
        finally:
            ticking[0] = False
            self._stop_watchers()
            for store in self._settings:
                store.flush()
            if self._notifier is not None:
                self._notifier.close()
                self._notifier = None
            if self._portal is not None:
                self._portal.close()
                self._portal = None
            for tray in self._trays:
                tray.close()
            self._trays.clear()
            if report:
                Path(report).write_text(str(drawn[0]), encoding="utf-8")
            # A later run() starts from a fresh tess_re App, as before
            # thread_handle() existed; a handle from this run is spent.
            self._tre_app = None
