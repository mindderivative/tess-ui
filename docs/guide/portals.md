# Desktop Portals

The desktop portals (`org.freedesktop.portal.*`) are the services a Flatpak or Snap app uses to reach things outside its sandbox, and that many desktops offer
to every app: a file chooser the desktop draws, opening a link or a folder, picking a color from the screen, taking a screenshot, showing a notification. `app.portal` talks to them;
`app.choose_file`, `app.save_file_dialog` and `app.choose_folder` use the portal's dialog or the toolkit's own `FileDialog` and answer the same way, so the app's
code is written once.

```python
from tess_ui.portal import Filter

def load(result):
    print(result.paths)          # ('/home/me/a.png', '/home/me/b.png')

app.choose_file(
    "Open pictures",
    multiple=True,
    filters=[Filter("Images", ["*.png", "image/jpeg"])],
    on_result=load,
    on_cancel=lambda: print("never mind"),
    on_error=lambda reason: print("no dialog:", reason),
)
```

## The extra

The portals are on the session bus, which the toolkit reaches with [`jeepney`](https://pypi.org/project/jeepney/), pure Python and not a dependency of the toolkit. It is
the same extra as for [notifications](notifications.md) and the [tray icon](tray.md):

```text
pip install 'tesserae-ui[desktop]'
```

`jeepney` is imported when `app.portal` is first read, so `import tess_ui` and `import tess_ui.portal` work without it. Without it `app.portal` raises `ImportError` with that
command in its message, and so do the three dialog calls when `native_dialogs` is `True`. With `native_dialogs="auto"` (the default) the dialog calls use the toolkit's own
dialog instead, without a word.

## Choosing the dialog

`App(native_dialogs=...)`, also `app.native_dialogs = ...` at any time, says which dialog `choose_file`, `save_file_dialog` and `choose_folder` open:

| Value | Dialog |
| --- | --- |
| `"auto"` (the default) | The portal's when the app runs sandboxed, the toolkit's `FileDialog` otherwise. When the app is sandboxed but there is no bus or no portal answers, the toolkit's dialog opens instead. |
| `True` | Always the portal's. When there is no portal, `on_error("unavailable")` is called; without `jeepney`, `ImportError`. |
| `False` | Always the toolkit's `FileDialog`. The portal is never touched. |

The app counts as sandboxed when `/.flatpak-info` exists or `FLATPAK_ID` is set (Flatpak), or when `SNAP` and `SNAP_NAME` are both set (Snap). `tess_ui.portal.sandboxed()`
returns the same answer.

The toolkit's dialog is opened over the window, so it needs no view in the app: the first call makes a hidden view that holds one `FileDialog`. One such dialog shows
at a time; a second call replaces the first, whose callbacks are not called.

### The three calls

| Call | Asks for |
| --- | --- |
| `app.choose_file(title="", *, multiple=False, filters=(), accept_label="", current_folder=None, on_result, on_cancel=None, on_error=None)` | One or more files to open. |
| `app.save_file_dialog(title="", *, filters=(), accept_label="", current_folder=None, current_name="", on_result, on_cancel=None, on_error=None)` | A file name to save under (the name of the file is `current_name` at first). |
| `app.choose_folder(title="", *, multiple=False, accept_label="", current_folder=None, on_result, on_cancel=None, on_error=None)` | One or more folders. |

Each returns a handle: `handle.cancel()` closes the dialog and drops its answer (no callback is called afterwards), `handle.done` is true once a callback has been called
or the dialog was cancelled, and `handle.native` says whether the portal's dialog is the one in use.

## What comes back

`on_result(result)` gets a `Result`:

| Field | Meaning |
| --- | --- |
| `paths` | The chosen files or folders as absolute paths (a tuple of strings). |
| `uris` | The same as `file://` URIs. |
| `filter` | The name of the `Filter` that was selected, when the portal says; `None` otherwise, and always with the toolkit's dialog. |
| `cancelled`, `error` | Always false and `None` here: a cancel goes to `on_cancel()` and a failure to `on_error(reason)`. |

`reason` is `"unavailable"` (no bus, no portal, or one that has no such call) or `"failed"` (the portal refused or answered with something unreadable). Every callback
runs on the event-loop thread, so it may touch views and signals.

A portal returns `file://` URIs. They become paths by decoding the percent-escapes (`file:///home/me/a%20b.txt` is `/home/me/a b.txt`); only `file://` with no host or
`localhost` is accepted. A URI of another kind stays in `uris` and has no entry in `paths`. `tess_ui.portal.uri_to_path(uri)` and `path_to_uri(path)` do the conversion
(`uri_to_path` raises `ValueError` for what it rejects).

### Filters

`Filter(name, patterns)` is a file type with a name the person sees. A pattern is a glob (`"*.png"`) or, with a `/` in it, a MIME type (`"image/png"`, `"image/*"`). The portal
gets both kinds. The toolkit's dialog matches globs only, so a MIME type is turned into the extensions Python knows for it (`image/png` into `*.png`), and a filter left with
no pattern is left out there. A `(name, patterns)` pair is accepted in place of a `Filter`.

## The portal itself

`app.portal` has the calls under the dialogs, and the others:

| Call | Does |
| --- | --- |
| `open_file(...)`, `save_file(...)`, `select_folder(...)` | The three dialogs above (`FileChooser`), with the same arguments. |
| `open_uri(uri, on_result=None, ...)` | Hands a URI (a web address, a file) to the program the person has for it (`OpenURI`). |
| `open_directory(path, on_result=None, ...)` | Shows a folder in the file manager (`OpenURI.OpenDirectory`). |
| `pick_color(on_result, ...)` | Lets the person click any pixel on the screen; `on_result(color)` gets the color as text, `"#rrggbb"`, as the color picker views hold it. |
| `screenshot(on_result, *, interactive=False, ...)` | Takes a picture; `on_result(result)` has its file in `paths` and `uris`. |
| `add_notification(id, title, body="", *, icon="", priority="normal", default_action="", buttons=(), on_action=None, on_error=None)` | Shows a notification (`Notification`); the same `id` again replaces it. `priority` is `"low"`, `"normal"`, `"high"` or `"urgent"`, `buttons` are `(action, label)` pairs, and a click calls `on_action(action)`. |
| `remove_notification(id, on_error=None)` | Withdraws it. |
| `available(name)` | Whether a portal answers: `available("FileChooser")`, `"OpenURI"`, `"Screenshot"` (or a whole interface name). It reads the portal's version once, keeps the answer, and returns false with no bus or no such portal; it blocks for that one call, so ask before the first dialog rather than in a frame. |

Every dialog call returns at once with a handle (`path`, `done`, `cancel()`); the answer comes later. The two notification calls return nothing: there is no answer to
wait for. None of them raises when there is no bus or no portal: `on_error("unavailable")` is called instead. An action name that starts with `app.` is a `ValueError`.
Most apps call [`app.notify`](notifications.md) instead, which picks the portal or the freedesktop service.

## How it works

A call to a portal returns an `org.freedesktop.portal.Request` object path at once, and the answer arrives later as the signal `Response(u, a{sv})` on that object: 0 is the
answer, 1 the person closing the dialog, 2 anything else. The client makes the Request path itself (from its bus name and a `handle_token` that is new for each call) and
subscribes to the signal before it makes the call, so an answer that is already there is not missed. `handle.cancel()` calls `Request.Close`.

The blocking D-Bus calls run on one worker thread, in order, and the answers are read on another and handed to the event-loop thread, as notifications and the tray do.

## Testing

`Portal(connection, post=None, background=False)` is the class behind `app.portal`. `connection` is anything with `unique_name()`, `request_call(destination, path, interface,
member, signature, args)` (it returns the reply's body, and raises `tess_ui.notify.ServiceUnavailable` when there is no bus or no portal) and `watch(path, member, callback)`
(it returns the function that stops watching); a test passes a fake that records the calls and calls the watchers with `(response_code, results)` the way the portal would, so no
bus is touched. A variant in the arguments or the results is a `(signature, value)` pair.  `App(native_dialogs=False)` keeps a test on the toolkit's dialog.

## What it does not do

The first point has a [spec](../design/portal-tails.md), not built.

* Give the dialog a parent window. The portals take an `x11:<id>` or `wayland:<handle>` string for the window a dialog belongs to; the engine offers neither, so the portal's
  dialog is not tied to the app's window (a desktop may show it behind, or not centered over it).
* Handle the Documents portal. A file chosen inside a Flatpak may come back as `/run/user/.../doc/...`; that is an ordinary path and it works as one, but it is not mapped back to
  the path outside the sandbox.
* Inhibit, Camera and Location.
* Tell which file type was selected in the toolkit's own dialog (`Result.filter` is `None` there).
