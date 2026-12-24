# Notifications

`App.notify` shows a desktop notification and tells the app when the person clicks an action. It talks to the freedesktop.org notification service (the one
GNOME, KDE, dunst, mako and others provide), which also says when a notification goes away, or, in a Flatpak or Snap, to the desktop's Notification portal
(see [The two services](#the-two-services)).

A notification is for what happens while the person may not be looking. For something they just did and are looking at, use a
[`Snackbar`](../components/snackbars.md): it is drawn inside the app's window, and nothing routes one to the other.

```python
note = app.notify(
    "Export finished",
    "3 files written",
    icon="document-save",
    actions=[("open", "Open folder")],
    on_action=lambda key: open_folder(),
    on_close=lambda reason: print("gone:", reason),
)
note.update(body="4 files written")   # the same notification, with the new text
note.close()
```

## The extra

Notifications talk to the session bus with [`jeepney`](https://pypi.org/project/jeepney/), which is pure Python and is not a dependency of the toolkit.
Install the extra when the app uses them:

```text
pip install 'tesserae-ui[desktop]'
```

It is imported when the first notification is sent, so `import tess_ui` works without it. Without it `app.notify` raises `ImportError` with that command in
its message. The extra was first called `notify`, which still installs the same thing.

## What a notification says

| Argument | Meaning |
| --- | --- |
| `summary` | The title: one line of plain text. |
| `body` | The message, plain text. A server that reads markup (`body-markup`) gets `&`, `<` and `>` escaped, so the text shows as written. |
| `icon` | An icon name from the desktop's theme (`"document-save"`) or the path of an image file. Empty: none. |
| `urgency` | `"low"`, `"normal"` (the default) or `"critical"`. A critical one usually stays until it is dismissed. |
| `timeout_ms` | How long it shows: `-1` (the default) is the server's choice, `0` never expires. |
| `actions` | Buttons: `(key, label)` pairs, or a `{key: label}` dict. The key `"default"` is a click on the notification itself. |
| `replace` | A notification (or its id) to show this one in place of. |
| `on_action(key)` | Called with the key of the action the person chose. |
| `on_close(reason)` | Called when it goes away, with `"expired"`, `"dismissed"` (the person closed it), `"closed"` (`close()`) or `"undefined"`. |
| `transient` | Do not keep it in the desktop's notification history. |
| `key` | Its id with the portal; see [The two services](#the-two-services). |

An unknown `urgency`, a `timeout_ms` that is not a 32-bit integer or an action key that starts with `app.` is a `ValueError` when `notify` is called. The app's title is sent as the application
name. To let the desktop group and silence the app's notifications, set the name of its `.desktop` file (without the extension) once:

```python
app.notifier.desktop_entry = "my-app"
```

Both callbacks run on the event-loop thread, so they may touch views and signals. An action may be followed by a close: most servers close a notification
after an action, so `on_close` is called after `on_action`.

## The two services

`App(native_notifications=...)`, also `app.native_notifications = ...` at any time, says which service a notification goes to:

| Value | Service |
| --- | --- |
| `"auto"` (the default) | The portal (`org.freedesktop.portal.Notification`) when the app is sandboxed (`tess_ui.portal.sandboxed()`) and the portal answers; the freedesktop service otherwise, or when the portal call fails. |
| `True` | Always the portal. Without one the handle does nothing and one debug line is logged. |
| `False` | Always the freedesktop service. |

The app's code is the same with both. A notification keeps the service it was first shown with, so changing the setting affects the ones shown from then on. A
sandboxed app needs no extra permission for the portal.

| `notify` | With the portal |
| --- | --- |
| `summary`, `body` | The title and the body, as plain text. |
| `icon` | A theme icon name. The path of a PNG, JPEG or SVG file is sent only to a portal that takes files; an older one shows no icon. |
| `urgency` `low`, `normal`, `critical` | Priority `low`, `normal`, `urgent`. |
| `actions` | Buttons; the key `"default"` is the click on the notification itself. |
| `timeout_ms` | Ignored: the desktop decides. |
| `transient` | Sent as the `transient` display hint to a portal that knows it. |
| `key` | The notification's id. |
| `replace` | The new one takes the replaced one's `key`. The integer id of a freedesktop notification cannot be replaced: a new one is shown. |
| `on_action(key)` | The portal's `ActionInvoked` signal. |
| `on_close(reason)`, `closed` | Only after the app's own `close()`, with `"closed"`. |

`note.key` is the id: what `key=` gave, the key of the replaced notification, or one made for this run. An app that gives a stable one (`"export-job-7"`) can
replace the notification in a later run, or withdraw it with `app.portal.remove_notification("export-job-7")`. Two running copies of an app that use the same key
replace each other's notification. `note.id` stays 0 with the portal, and `app.notification_capabilities()` is `{"body", "actions"}`.

## A click on a portal notification

While the app runs, a click reaches it as `on_action`, over the toolkit's own bus connection; no second process starts. A click does not raise the window by
itself: call `app.restore()` in the handler to restore a minimized window. With an engine that has `Window.activate` (the development engine; the pinned release
does not) a click on the notification itself that comes with an activation token also asks the compositor to focus the main window, before `on_action("default")`.
The compositor may refuse. A click on a button does not, and neither does a desktop that sends no token.

After the app has ended its `on_action` is gone with it, and a click cannot start it again (that needs D-Bus activation, which is not built). Before the app
exits, `close()` a notification whose action makes no sense without it.

## A click on a freedesktop notification

A desktop may send an activation token (the `ActivationToken` signal) with a click. With an engine that has `Window.activate` (the development engine; the
pinned release does not) a click on the notification itself then asks the compositor to focus the main window: before `on_action("default")` when the token
came first, right after it when it came later. The app declares the `"default"` action to be told about that click. A click on a button does not focus the
window, and neither does a desktop that sends no token. The compositor may refuse. To restore a minimized window, call `app.restore()` in the handler.

## The handle

`app.notify` returns a `Notification`:

* `id` is the freedesktop server's number for it. It is 0 until the server has answered (the calls run on a worker thread, so `notify` never waits for the
  desktop) and stays 0 with the portal or when there is no service. `key` is its id with the portal.
* `update(summary=None, body=None, *, icon=None, urgency=None, timeout_ms=None, actions=None, transient=None)` shows the notification again with what is
  given changed and the rest kept, in place of the one shown (the id is sent as `replaces_id`). If it has already gone away, a new one is shown. The handle
  of a notification that was replaced with `replace=` stops reporting; use the newer handle.
* `close()` asks the server to remove it.
* `closed` is a `Signal` that turns true when the notification has gone away, and `closed_reason` says why (`None` while it is shown), so a view can bind
  to it.

Calls are sent in the order they were made: an `update` or `close` right after `notify` follows it.

## Capabilities

Servers differ. `app.notification_capabilities()` returns the names the server lists, as a `frozenset`:

```python
caps = app.notification_capabilities()
if "actions" not in caps:
    ...   # do not rely on a button being there
```

Common names are `body`, `actions`, `body-markup`, `persistence` and `icon-static`. It asks the service once and waits for the answer, then keeps it. A
server without `actions` shows no buttons, and one without `persistence` may remove the notification after a few seconds.

## When there is no service

With `jeepney` installed but no session bus (a container, an SSH session) or no notification service running, `notify` returns a handle whose methods do
nothing, `notification_capabilities()` is empty, and one line is logged at debug level for the app's run. A missing service is never an error at run time. A
service that starts later is used by the next call.

## Testing

`Notifier(connection, app_name, portal=None, native="auto")` is the class behind the app. `connection` is anything with `call(destination, path, interface, member, signature, args)` and
`subscribe(signal_name, callback)`; a test passes a fake that records the calls and emits `ActivationToken`, `ActionInvoked` and `NotificationClosed`, so no
bus is touched.
Put it on the app with `app._notifier = Notifier(fake, "name")`, or use `Notifier` directly. For the portal, pass `portal=Portal(fake_bus)` (see
[Desktop Portals](portals.md#testing)); without a `portal` a `Notifier` only uses the freedesktop service.

## Not tried on a real desktop

Both paths are tested against a fake bus only. Not checked: that a click reaches the app on GNOME and KDE, which desktops send a token, that the token focuses the window, how a portal shows an icon file, a built
Flatpak or Snap (which may need its own permission), an app outside a sandbox with `native_notifications=True` (the portal may not know which app it is, which is
why `"auto"` leaves it on the freedesktop service), and what a desktop does with a click after the app has ended.

## What it does not do

* Start the app for a click (D-Bus activation), or use the portal's markup body, sounds, categories and button targets.
* Inline reply, images and sounds (the `image-data`, `sound-file` and similar hints), progress bars.
* An in-app fallback when there is no service. Use a `Snackbar` or a `Banner` for what the person must see.
