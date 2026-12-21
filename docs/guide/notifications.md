# Notifications

`App.notify` shows a desktop notification through the freedesktop.org notification service (the one GNOME, KDE, dunst, mako and others provide), and
tells the app when the person clicks an action or when the notification goes away.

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

An unknown `urgency` or a `timeout_ms` that is not a 32-bit integer is a `ValueError` when `notify` is called. The app's title is sent as the application
name. To let the desktop group and silence the app's notifications, set the name of its `.desktop` file (without the extension) once:

```python
app.notifier.desktop_entry = "my-app"
```

Both callbacks run on the event-loop thread, so they may touch views and signals. An action may be followed by a close: most servers close a notification
after an action, so `on_close` is called after `on_action`.

## The handle

`app.notify` returns a `Notification`:

* `id` is the server's number for it. It is 0 until the server has answered (the calls run on a worker thread, so `notify` never waits for the desktop) and
  stays 0 when there is no service.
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

`Notifier(connection, app_name)` is the class behind the app. `connection` is anything with `call(destination, path, interface, member, signature, args)` and
`subscribe(signal_name, callback)`; a test passes a fake that records the calls and emits `ActionInvoked` and `NotificationClosed`, so no bus is touched.
Put it on the app with `app._notifier = Notifier(fake, "name")`, or use `Notifier` directly.

## What it does not do

* The desktop portal (`org.freedesktop.portal.Notification`) that a Flatpak or Snap app has to use. Such an app can talk to the service only if the sandbox
  allows it.
* Inline reply, images and sounds (the `image-data`, `sound-file` and similar hints), progress bars.
* An in-app fallback when there is no service. Use a `Snackbar` or a `Banner` for what the person must see.
