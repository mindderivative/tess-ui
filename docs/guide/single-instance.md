# Single Instance

An app that should run once (a mail client, a music player, an editor that opens files) gives `App` an id. The first start runs; a later start hands its
command line to it and ends, so a double-click on a file or a second launch from the menu shows the running app instead of a second window.

```python
app = App(title="Mail", single_instance="org.example.Mail")

@app.on_activate
def activated(args):
    ...   # a second start: args is its sys.argv[1:]

@app.on_open
def opened(items):
    for item in items:
        open_message(item)   # the file paths and URIs among the arguments

app.run()   # in the second start, this returns at once and the script ends
```

The id is a name for a file: letters, digits, `.`, `_` and `-`, at most 128 characters, not starting with a punctuation mark. Use the reverse-domain name of the
app, the same one as its `.desktop` file. Anything else is a `ValueError` when the `App` is made.

## What happens

`run()` does the work, not `App(...)`, so building views in a test or a tool costs nothing and takes no lock.

* The first start takes an exclusive lock on `<runtime dir>/<id>.lock` and listens on the Unix socket `<runtime dir>/<id>.sock` (readable and writable by its
  owner only). The app runs as usual.
* A later start finds the lock held, connects to the socket and sends one line of JSON, `{"cmd": "activate", "args": [...], "cwd": ...}`: its command line and
  the folder it was started in (at most 64 KB). It waits up to two seconds for `{"ok": true}`. Then `run()` returns at once. Nothing is built, no window opens,
  one line is logged at info level, and `app.single_instance_primary` is `False`. The script goes on after `app.run()` as after any run, so code after it
  runs in the second start too; check `app.single_instance_primary` if it must not.
* The first start reads the request on a thread of its own and hands it to the event-loop thread, as `App.notify` does for the desktop's answers. There
  `on_activate(args)` runs, and then `on_open(items)` when the arguments name something to open.

When the lock is released the next start is the first. The system releases it when the process ends, however it ends.

## Arguments and files

`on_activate(fn)` gets the second start's `sys.argv[1:]` exactly as given, as a list of strings. It runs for every second start, whatever the arguments, so it is
the place to show the window.

`on_open(fn)` gets the files and links among those arguments, as a list of strings, after `on_activate` has run:

* An argument of the form `scheme://...` (`https://example.org/a`, `file:///tmp/a.txt`, `myapp://inbox/3`) is passed as it is.
* An argument that names a path that exists is passed as an absolute, normalized path. A relative one is read against the folder the second start came from,
  not the first instance's own.
* Everything else (`--new`, `inbox`, a path that does not exist) is left out. `on_open` is not called when nothing is left.

The first instance's own command line is not handed to either: it is the app's to read at start.

Without `on_activate`, a second start restores the window if it is minimized and leaves it as it is otherwise: the engine has no call that raises or focuses a
window, so an app that must come to the front does what it can in its own handler (`app.restore()`, showing the screen the arguments name). A handler that
raises is logged and the next one still runs; the second start has already been told `{"ok": true}`.

## Where the files go

`$XDG_RUNTIME_DIR`, the per-session folder of a Linux desktop. Without it (macOS, Windows, a bare container) it is a folder `tess_ui-<user id>` under the temporary
folder, made with mode 0700; if that folder already exists and is not the user's own or is open to others, the feature is off for that run (see below), since
another user could put a socket there. `App(runtime_dir=...)` names another folder (mainly for tests and sandboxes).

## Stale files

* **A lock left by a crash** cannot happen: the lock is held on the open file, not on its existence, so the system lets go when the process dies. The `.lock` file
  itself stays after a run and is not an error. It is never deleted, because a lock file that is removed and made again can be held twice.
* **A socket left by a crash** is replaced by the next first start: the one that holds the lock owns the name, so it checks that nothing answers on the old file,
  removes it and binds again. A file somebody still answers on is not taken over; the feature is off for that run.
* A normal end of `run()` (and an error in it) closes the socket, removes the `.sock` file and releases the lock.

## When there is no answer

A launch is never lost. If the lock is held but the first instance does not answer within two seconds (it hangs, or it is still starting and has not bound its
socket; a second start retries until the timeout), the second logs a warning and runs as an ordinary second instance, with no lock and no socket of its own;
`single_instance_primary` is `False`. If the lock or the socket cannot be set up (a runtime folder that cannot be made, a socket path longer than the system's
limit of about 100 characters, a full disk), a warning says `single instance is off` and the app runs as if `single_instance` were not given.

## Headless runs

`run(max_frames=...)`, `TESS_UI_MAX_FRAMES` and `tesserae build --check` never take the lock and never talk to a running copy, so a CI check of an app that is
also open on the desktop does not hand its command line to it.

## Testing

`tess_ui.single_instance.SingleInstance(id, runtime_dir)` is the class behind the app, with no window: `acquire()` takes the lock, `listen(handler)` answers
requests with `handler(args, cwd)` on a thread of its own, `send(args, cwd)` is a second start (true when the first answered `{"ok": true}`), and `close()`
cleans up. A test gives it a folder of its own, such as pytest's `tmp_path`, and never the user's runtime folder. Test the app by replacing the engine's loop, as the
toolkit's own tests do, or call `on_activate` and `on_open` handlers directly.

## What it does not do

* D-Bus activation (`org.freedesktop.Application` `Activate` and `Open` on the app's name, so a `.desktop` file with `DBusActivatable=true` starts or shows the
  app through the bus) is not built; the socket does the work and needs no session bus.
* It puts no icon in the tray: that is [`App.tray`](tray.md), which is separate.
* Only `activate` exists: a second start cannot ask the first for anything else, and gets no data back.
* Raising or focusing the window: the engine has no call for it, so the default handler only restores a minimized window.
* The lock is `flock` on Linux and macOS, `msvcrt.locking` on Windows; the toolkit's CI runs on Linux only.
