# Design: the app's menu bar in the desktop's global menu (UI-20), one page

Status: a spec only. Nothing here is built, and no public API ships with this page. Every statement about the engine (tre) is **UNVERIFIED** against it: it is a request for tess-re, not a description of what the engine does.

## Facts on main
- `MenuBar` is a shipped view: `Menus` is a list of `{label, items, disabled}`, and `items` are the rows of a `Menu` (`value`, `label`, and optionally `icon`, `shortcut`, `checked`, `disabled`, `submenu`, `divider`). A `&` in a label marks the mnemonic. A shortcut in a row is only text; the app binds the key.
- `tess_ui.tray` already serves `com.canonical.dbusmenu` (`GetLayout`, `GetGroupProperties`, `Event`, `AboutToShow`, `LayoutUpdated`, `ItemsPropertiesUpdated`) for a tray icon, over the optional `desktop` extra (`jeepney`), with a worker thread and a thread-safe hand-off to the event loop. Its menu model (`Item`, `Submenu`, `Separator`, `ActionItem`) maps to the same properties a global menu needs.
- Actions (`app.actions`, UI-5) own label, enabled, checked and shortcut as Signals, so a menu that follows them stays in step with the toolbar and the palette.
- `T` is reactive through the `locale` Signal; `app.direction` follows the locale; `app.platform` names `windows`, `macos` or `wayland` (Linux under X11 is not named there: UNVERIFIED how it is told apart).

## Goal
One menu description, drawn in the window as today, and also offered to the desktop that has a global menu: the macOS menu bar, the KDE Plasma and other DBusMenu "appmenu" hosts (an applet or a panel, Unity-style) on Linux. Windows has no global menu: it keeps the in-window bar.

## Toolkit-side model
1. One source of truth: a Python `MenuModel` (plain frozen dataclasses: `Menu(label, items)`, `Entry(id, label, enabled, checked, icon, shortcut, submenu)`, `Divider`), built from either the TDL `Menus` list the app already passes to `MenuBar` or from `ActionItem`s of the action table. The tray's `Item`, `Submenu` and `Separator` convert to it; the tray and the global menu share one DBusMenu serializer rather than two copies.
2. Opt in per window, off by default: `App.global_menu(model_or_menubar_node, window=None)` returns a handle with `set_model`, `visible` (Signal, True once a host has the menu) and `close`. TDL form: `MenuBar { Global: true }` (a Param, default false), so the one `Menus` list feeds the bar and the global menu. Names are proposals; the owner decides them (open question 1).
3. State follows Signals, not rebuilds: enabled, checked and label changes send `ItemsPropertiesUpdated`; a changed structure sends `LayoutUpdated`. `ActionItem` rows read the Action's Signals, so a disabled action is disabled in the global menu at once.
4. Activation: `Event(id, "clicked")` (D-Bus) or the native callback (macOS) is handed to the event-loop thread (as the tray does) and runs the row's `value` through `Chosen` / `On_Pick`, or `actions.invoke(name)`. Same code path as a click on the in-window bar, so the app has one handler.
5. Shortcuts: the global menu shows the shortcut and does not bind it. On Linux the host sends no key; the app's root key listener (UI-5) stays the owner. On macOS the system menu may also try to claim the chord: the toolkit must not double fire (open question 4).
6. i18n: labels are resolved with `T` before they go out, and the model is rebuilt (one `LayoutUpdated`) when the `locale` Signal changes. Mnemonics: the in-window `&` becomes `_` on DBusMenu (an underscore that is a literal one is written `__`, as the tray does) and is dropped on macOS, which has none.
7. Standard rows (macOS): the system expects About, Preferences and Quit in the application menu. The model carries an optional `role` (`about`, `preferences`, `quit`, `services`, `hide`) on an entry; where the host has no such slot the role is ignored and the entry stays where the app put it.

## What the engine must provide (a request for tess-re, UNVERIFIED)
All of it is UNVERIFIED against the engine; none is known to exist.
1. `Window.native_handle()` returning the platform window: the X11 window id, the Wayland surface or `xdg_toplevel` handle (a protocol such as the KDE appmenu one needs the surface), the macOS `NSWindow`; `None` where there is none.
2. The app's identity: a way to read and set the application id (Wayland `app_id`, X11 `WM_CLASS`) so a host can match the menu to a window. UNVERIFIED whether the engine sets it.
3. X11: setting the window properties `_KDE_NET_WM_APPMENU_SERVICE_NAME` and `_KDE_NET_WM_APPMENU_OBJECT_PATH` (and the GTK ones, `_GTK_MENUBAR_OBJECT_PATH`, if the owner wants GNOME-style hosts): a generic `Window.set_x11_property(name, type, value)`, or the two calls specific to the menu.
4. Wayland: the KDE `org_kde_kwin_appmenu_manager` / `org_kde_kwin_appmenu` protocol, bound for the window's surface (`set_address(service, path)`), or a generic way to bind and call a protocol object from the app. UNVERIFIED whether the engine's Wayland layer exposes the registry at all.
5. macOS: a native menu API (`NSMenu` build and replace, item callbacks on the main thread, key equivalents shown but not bound), or a hook that lets the toolkit reach `NSApp` itself.
6. Events: a main-thread call-back for "a global menu was activated", so the toolkit does not need its own thread there (on Linux the toolkit's D-Bus thread and `call_soon` are enough).
7. A query `Window.has_global_menu()` is not requested: a host appearing or leaving is learned from D-Bus (the `com.canonical.AppMenu.Registrar` name on the session bus), not the engine.
8. Hiding the in-window bar: nothing from the engine. The toolkit sets the bar's `Visible` from its own `visible` Signal.

## Fallback when there is no global menu
- No session bus, no registrar, a window id that is `None`, or Windows: the handle logs once at debug level and does nothing, as `App.tray` does, and the in-window `MenuBar` stays. A missing global menu is never an error.
- With a host, `MenuBar { Global: true }` hides the in-window bar (`Visible: false` keeps the nodes, so tests and Alt/F10 mnemonics are still addressable; F10 and Alt+letter then ask the host, which Linux hosts do not support, so they do nothing and the app is told by a Signal). The bar reappears when the host goes away (registrar name owner lost) and a late host is picked up.
- Missing `jeepney` raises `ImportError` naming the `desktop` extra, only when the handle is requested.
- Wayland without the appmenu protocol (GNOME, others): no global menu, bar stays.

## Accessibility
- The global menu is read by the host's own accessibility (AT-SPI through the panel, VoiceOver on macOS), so the toolkit must send real labels, enabled and checked state, and the mnemonic-free label.
- The in-window bar, when hidden, must be out of the accessibility tree (not just transparent), so a screen reader does not read two menus. `Visible: false` is assumed to do that (UNVERIFIED).
- Keyboard users keep Alt, F10 and the shortcuts; on a host that takes the menu, say in the guide which of them still work (open question 5).

## Right to left
- DBusMenu has a `TextDirection` property (`ltr` or `rtl`): the model sends `app.direction` and updates it on a locale change. Titles are ordered by the host; the toolkit never reverses the list.
- Shortcut text is written with `key_chords.display` so its words follow the language; the host places it.

## Tests that run in CI without a desktop
1. Model: build a `MenuModel` from a `Menus` list and from `ActionItem`s; assert labels, ids, nesting, mnemonic conversion, `checked` and `shortcut` properties. Pure Python.
2. DBusMenu: drive the shared serializer with the tray's fake `ExportingConnection` (no bus): `GetLayout`, `GetGroupProperties`, `Event` (activation reaches `On_Pick` and `actions.invoke`), `AboutToShow`, and that an Action's `enabled`/`checked`/`label` change sends `ItemsPropertiesUpdated` with only the changed property.
3. i18n and rtl: `set_locale` re-sends the layout with translated labels; `TextDirection` flips with `app.direction`.
4. Fallback: a fake connection with no registrar, and a window whose `native_handle()` is `None` (a stub), leave the in-window bar visible and log once. The registrar appearing later shows the global menu and hides the bar; leaving brings the bar back.
5. Engine calls: a fake `Window` that records the property or protocol calls of section "What the engine must provide", so the toolkit's side is tested without a compositor. Nothing here runs a compositor, per the CI rules; a real host is checked by hand on a desktop and is not a CI test.
6. The pinned list: a test that fails when a `MenuBar` entry kind (`divider`, `submenu`, `icon`) has no mapping, so the model cannot drift from `Menu`.

## PR plan (if the owner approves; max 2 open)
- PR 1: `MenuModel`, the shared DBusMenu serializer (the tray moves onto it with its tests unchanged), tests 1 to 3.
- PR 2: `App.global_menu`, `MenuBar { Global }`, registrar watching, the fallback, tests 4 to 6, a guide page. The engine calls are a stub until tess-re answers.
- macOS: separate, after the engine answers.

## Open questions for the owner
1. Names and place: `App.global_menu(...)` plus `MenuBar { Global: true }`, or only the Param? Is `Global` the right word (the desktops call it the global menu, the appmenu or the system menu bar)?
2. Linux only first (KDE DBusMenu), or wait for the macOS side so the model is not shaped by one host? Recommended: Linux first, since the tray gives most of it.
3. GNOME-style hosts (`_GTK_MENUBAR_OBJECT_PATH`, `org.gtk.Menus`) are a different protocol; in scope or not?
4. Shortcuts on macOS: let the system menu bind the chord and drop the app's listener there, or keep one listener and show the text only?
5. Hiding the in-window bar when a host takes the menu: automatic (default), or the app's choice with a Param? What of Alt and F10 then?
6. Standard roles (About, Preferences, Quit) on macOS: a `role` on entries as above, or the app writes the menu per platform?
7. Should `jeepney` stay an optional extra (as for the tray and notifications), and is a global menu on Linux wanted in the default install?
