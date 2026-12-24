# Design: the portal tails (UI-7), a parent window and the Notification portal

Status: parts 1 and 2 are built (see [the parent window](../guide/portals.md#the-parent-window) and [Notifications](../guide/notifications.md#the-two-services)); part 3 is not.
The facts and the text below are as written before they were built. The engine's calls differ from the requests here: `Window.export_handle() -> str | None`
answers at once, so there is no callback, 500 ms wait or late answer, and `app.portal_parent(window=None)` returns the string; `Window.activate(token: str) -> bool`
is called only when the click carries a token. It covers what [Desktop Portals](../guide/portals.md#what-it-does-not-do) left out:
a parent window for the portal dialogs (part 1) and the Notification portal (part 2). Inhibit and Documents are later (part 3).

Three kinds of statement are marked:

- A fact about this repository or the engine stubs was read there. The engine stubs read are those of the `tesserae-engine` release that `pyproject.toml` pins ("pinned") and of the newer development wheel at hand ("dev").
- A fact about a portal was read in the interface definitions of `flatpak/xdg-desktop-portal` (branch `main`, 2026-12-23). A desktop may run an older version.
- **UNVERIFIED** means it needs a real desktop, a sandbox or an engine answer. Nothing here was run against any of them.

## Facts on main

- Every portal call that takes a `parent_window` sends `""`: the three `FileChooser` calls, `OpenURI`, `OpenDirectory`, `PickColor`, `Screenshot`, `PreparePrint` and `Print` (`tess_ui.portal`).
- Neither set of stubs has a call that returns or exports a window handle: no X11 window id, no Wayland `xdg_foreign` export. The pinned binary holds the names `zxdg_exporter_v1` and `zxdg_exporter_v2`, probably from a library it links; that is not a Python API.
- Both have `Window.request_activation_token(callback, app_id)`, which makes a token to hand to a program the app launches. Neither has a call that focuses the app's own window with a token it received (`Toplevel.activate` in the dev stubs is for the compositor's window list, a different thing).
- `App.notify` talks to `org.freedesktop.Notifications` only (`tess_ui.notify`). The Flatpak that `tesserae build` makes has `finish-args` with no `--talk-name=org.freedesktop.Notifications`, so by that reading `notify` does nothing inside it (**UNVERIFIED** in a real Flatpak).
- `overlays.Snackbar` (and the shipped `Snackbar` view) is drawn inside the app's window and shares nothing with `tess_ui.notify`.
- `App(single_instance=)` hands a second start's command line over a Unix socket. D-Bus activation is not built ([Single Instance](../guide/single-instance.md#what-it-does-not-do)).

## 1. A parent window for portal dialogs

A portal takes `x11:<XID in hexadecimal>` or `wayland:<handle from xdg_foreign>`; an empty string means no parent. Without one a desktop may open the dialog behind the app, or away from it.

### What the engine must provide (a request, E1)

Only the engine can do this. The Wayland handle is an export of the window's own surface, and finding an X11 window by title or process id would be guesswork, so the toolkit does not try.

```python
Window.export_handle(callback: Callable[[str | None], object]) -> None
```

- `callback` runs once, on the loop's thread, with `"x11:2a00007"`, `"wayland:<handle>"` or `None` (headless, not open yet, macOS, Windows, a compositor without `xdg_foreign`).
- A callback, like `request_activation_token`, because a Wayland export takes a round trip.
- The engine keeps the export alive until the window closes, so the toolkit has nothing to release. A second call answers with the same handle.

The toolkit feature-detects with `callable(getattr(window, "export_handle", None))`, never by comparing version numbers. Until an engine has the call, every dialog stays unparented, as today. The name is a proposal; if the engine chooses another, only one function of the toolkit changes.

### Public API

- `Portal.open_file`, `save_file`, `select_folder`, `open_uri`, `open_directory`, `pick_color`, `screenshot`, `prepare_print` and `print_file` take `parent: str = ""`. A string that is neither empty nor starts with `x11:` or `wayland:` is a `ValueError`. This needs no engine change.
- `App.choose_file`, `App.save_file_dialog` and `App.choose_folder` take `window=None`: the main window, or an `AppWindow` from `open_window`. The toolkit asks that window for its handle and passes it on. The toolkit's own `FileDialog` fallback ignores `window` and opens over the main window, as today.
- `app.portal_parent(callback, window=None)` gives an app the string for a direct `app.portal` call: `callback(handle)`, with `""` where there is none.
- `tess_ui.printing` passes the parent in the two print calls it makes.

### When it is missing

No method, a `None` answer, an exception, or no answer in 500 ms (a timer on the window): the call goes out with `""`, one debug line is logged and no callback sees an error. A dialog is never lost or held back beyond that wait. `handle.cancel()` while the handle is awaited makes no portal call. `handle.native` is true from the start, as today.

### Tests without a desktop

With the fake connection of `tests/test_portal.py` and a fake window:

- `parent` reaches argument 0 of each of the calls above; a bad string raises; the default is still `""`.
- A window without `export_handle`, one that answers `None`, one that raises and one that never answers (the fake clock runs the timer) all send `""`.
- A late answer after the timeout sends nothing twice.
- Cancel before the handle arrives: no call. Fallback to the in-framework dialog on `unavailable` is unchanged.
- `window=` picks the second window's handle, not the main one.

### Docs and changelog

`docs/guide/portals.md` (the three calls, "What it does not do", Testing), `docs/guide/printing.md`, the generated API pages (`tools/generate_api_docs.py`) and `docs/changelog.md`.

### Risks

- The dialog now waits for one round trip before it is asked for.
- A handle exported for a window that closes while the portal reads it; the desktop should then open an unparented dialog (**UNVERIFIED**).
- A desktop may make a parented dialog modal to the window; `FileChooser` has a `modal` option that the toolkit does not set today.

### UNVERIFIED

That KDE, GNOME and others center and stack the dialog over the window; that an XWayland window's `x11:` handle is accepted; what a Flatpak and a Snap do with the handle.

## 2. The Notification portal

`org.freedesktop.portal.Notification` is the way a sandboxed app is meant to notify. It needs no `finish-args`, and its notifications are expected to outlast the app.

### What the portal has

- `AddNotification(s id, a{sv} notification)`: an id the app chooses; the same id again replaces the notification. Keys, all optional: `title`, `body`, `icon` (`themed` names; a file descriptor from version 2), `priority` (`low`, `normal`, `high`, `urgent`), `default-action`, `default-action-target`, `buttons` (`label`, `action`, `target`). From version 2 also `markup-body`, `sound`, `display-hint` (`transient`, `persistent`, ...) and `category`.
- `RemoveNotification(s id)`.
- Signal `ActionInvoked(s id, s action, av parameter)`: `parameter` holds the target if there is one, and from version 2 `platform-data` with an `activation-token`.
- An action whose name starts with `app.` is not signaled: it is activated through `org.freedesktop.Application.ActivateAction`, which needs D-Bus activation.
- There is **no closed or dismissed signal**, no timeout, and no way to learn whether the notification was shown.

### Relation to what exists

- `app.notify` keeps its signature and returns the same `Notification` handle; only the service behind it changes. The app's code is written once, as with the dialogs.
- The snackbar stays separate, and nothing routes one to the other. A snackbar is for something the person just did and is looking at; a notification is for what happens while they may not be. The guides say so and link to each other.
- The tray and `tess_ui.notify`'s freedesktop calls are unchanged.

### Public API

`App(native_notifications="auto")`, also `app.native_notifications = ...`, mirrors `native_dialogs`:

| Value | Service |
| --- | --- |
| `"auto"` (the default) | The portal when the app is sandboxed (`tess_ui.portal.sandboxed()`) and `available("Notification")`; the freedesktop service otherwise, or when the portal does not answer. |
| `True` | Always the portal. Without one the handle does nothing and one debug line is logged. |
| `False` | Always the freedesktop service, as today. |

Under the app, `Portal` gets the two calls with the portal's names:

```python
app.portal.add_notification(id, title, body="", *, icon="", priority="normal", default_action="",
                            buttons=(("open", "Open folder"),), on_action=None, on_error=None)
app.portal.remove_notification(id, on_error=None)
```

These have no `Request` object, so they do not return a `PortalRequest`. `app.notify` gains `key=""`, the notification's id: an app that gives a stable one (`"export-job-7"`) can replace or remove it in a later run. Without it the toolkit makes one that is unique to the run. `Notification.key` reads it. `Notification.id`, the freedesktop service's number, stays 0 with the portal.

How `app.notify`'s arguments map:

| `notify` | Portal | Note |
| --- | --- | --- |
| `summary`, `body` | `title`, `body` | Plain text; `markup-body` is not used. |
| `icon` | `themed` for a name; a file descriptor for a path from version 2 | A path is dropped on version 1, with a debug line. |
| `urgency` `low`, `normal`, `critical` | `priority` `low`, `normal`, `urgent` | |
| `actions` | `buttons`; the key `"default"` becomes `default-action` | A key starting with `app.` is a `ValueError` before anything is sent, with either service. |
| `timeout_ms` | none | Ignored; the desktop decides. |
| `transient` | `display-hint: ["transient"]` | Version 2 only. |
| `replace` | the replaced handle's `key` | An integer from the other service cannot be replaced; a new one is shown. |
| `on_action(key)` | `ActionInvoked` | On the event-loop thread. The signal is watched before the first `AddNotification`. |
| `on_close(reason)`, `closed` | only after the app's own `close()`, reason `"closed"` | `"dismissed"` and `"expired"` never come. |

`notification_capabilities()` returns `{"body", "actions"}` with the portal.

### Sandboxed apps

- Flatpak: `org.freedesktop.portal.*` is reachable without extra permissions, and the app id is the Flatpak's. `tesserae build` already installs a `.desktop` file and an icon under that id, so no manifest change is needed (**UNVERIFIED** in a built bundle).
- Snap: what interface the portal needs is **UNVERIFIED**.
- Not sandboxed: how the portal learns the app id (the desktop file, the systemd scope, or `org.freedesktop.host.portal.Registry`) is not stated in the interface definitions and is **UNVERIFIED**. That is why `"auto"` leaves unsandboxed apps on the freedesktop service.

### A click, and single instance

- While the app runs, a click reaches it as `ActionInvoked` over the toolkit's own bus connection. The single-instance socket is not involved, and no second process starts.
- A click does not raise the window by itself. The app calls `app.restore()` in its handler, which restores a minimized window; focusing needs engine request E2, `Window.activate(token: str | None)`, fed the `activation-token` from the signal. With it (feature-detected) the toolkit would call it before `on_action("default")`. The freedesktop service sends the token in a signal of its own, `ActivationToken`; `Notifier` pairs it with `ActionInvoked` by id, in either order (**UNVERIFIED** which desktops send it, and in which order).
- After the app has ended, its `on_action` is gone with it. What a desktop does with a click then is **UNVERIFIED**. Starting the app again for a click needs D-Bus activation (`org.freedesktop.Application` with `Activate`, `Open` and `ActivateAction`, `DBusActivatable=true` in the `.desktop` file, the bus name being the single-instance id). That is its own piece of work, not part of this spec. Until then the guide tells an app to remove on exit a notification whose action makes no sense without it.

### When it is missing

As the freedesktop path does: no bus, no portal or a refused call never raises from `app.notify`; with `"auto"` the freedesktop service is tried, and if that is missing too the handle does nothing. Only a missing `jeepney` raises `ImportError`, as today. The choice is made on the notification worker thread, so `notify` does not block. `add_notification` on its own calls `on_error("unavailable")` or `on_error("failed")`.

### Tests without a desktop

A fake with `unique_name`, `request_call` and `watch`, plus the fake `Connection` of `tests/test_notify.py`:

- Each row of the mapping table, asserted on the `a{sv}` that is sent, for version 1 and version 2.
- `ActionInvoked` with and without `platform-data`, for a known id, an unknown id and a removed one.
- `replace`, `update`, `close` and `key` reuse the same id; `on_close` fires once, only after `close()`.
- `"auto"` sandboxed with a portal, sandboxed without one (falls back), unsandboxed (never touches the portal); `True` and `False`.
- No bus: nothing raises. Nothing connects to a real bus.

### Docs and changelog

`docs/guide/notifications.md` (the two services, the table, the differences), `docs/guide/portals.md`, the snackbar's page, the generated API pages and `docs/changelog.md` with a **Behavior change** note: a sandboxed app moves to the portal and no longer gets `"dismissed"` or `"expired"`.

### Risks

- A Flatpak whose manifest does grant `--talk-name=org.freedesktop.Notifications` loses `on_close` reasons and `timeout_ms` under `"auto"`; `False` brings them back.
- A stable `key` used by two running copies replaces the other's notification.
- `JeepneyConnection.watch` matches on object path and member only. All portals share one path, so a signal of the same name from another interface would reach the handler; the handler checks the argument types and that the id is one of its own.

### UNVERIFIED

That a click delivers `ActionInvoked` to the sending connection on KDE and GNOME; which desktops have version 2; icons from a file; what happens to a notification and its click after exit; the Snap and unsandboxed cases; that the activation token focuses the window once E2 exists.

## 3. Later

**Inhibit.** `org.freedesktop.portal.Inhibit.Inhibit(s window, u flags, a{sv} options)` keeps the session from logging out (1), switching user (2), suspending (4) or going idle (8), with a `reason` the person sees; closing the returned `Request` lifts it. It would fit a long export or a video player, as `app.portal.inhibit(reason, *, suspend=False, idle=False, ..., parent="")`. It needs its own handle: `PortalRequest.cancel()` does nothing once the answer has come, and here closing afterwards is the point.

**Documents.** Inside a sandbox a chosen file may be a path under `/run/user/$UID/doc/`. It works as it is. From version 5, `org.freedesktop.portal.Documents.GetHostPaths(as doc_ids)` gives the path outside, which an app would only want to show to the person (a title bar, a recent list). A `app.portal.host_paths(paths, on_result)` could do that; the app would still open the path it was given.

## PR plan (if approved; at most 2 open)

1. Part 2, the Notification portal. It needs nothing from the engine.
2. Part 1: `parent=` on `Portal`, `window=` and `portal_parent` on `App`, the feature detection and the tests with a fake window. It can ship before the engine has E1 and does nothing until then; or wait for E1, so that no `window=` argument is documented that has no effect.

## Engine requests

| Id | Call | For | Without it |
| --- | --- | --- | --- |
| E1 | `Window.export_handle(callback)` | a parent for portal dialogs | dialogs stay unparented |
| E2 | `Window.activate(token)` | focusing the window on a notification click | the app can only restore a minimized window |

## Open questions

1. Should `native_notifications` default to `"auto"` (recommended: inside the Flatpak `tesserae build` makes, notifications likely do nothing today), or to `False` for one release?
2. Should `tesserae build` also add `--talk-name=org.freedesktop.Notifications` to the Flatpak? Recommended: no, the portal makes it unneeded.
3. May E1 and E2 be filed with the engine now, under these names?
4. Part 1 before E1 exists, or after? Recommended: after.
5. Is D-Bus activation wanted as a later task, so that a click can start the app?
