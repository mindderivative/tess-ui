# Tray Icon

`App.tray` puts an icon for the app in the desktop's tray (the notification area, the system tray) with a tooltip, a menu and callbacks for a click, a middle
click and the wheel. It is a StatusNotifierItem, the way KDE Plasma, GNOME (with its AppIndicator extension), Xfce, Cinnamon, waybar and the other desktops with
a tray host show one.

```python
from tess_ui.tray import ActionItem, Item

tray = app.tray(
    icon="mail-unread",
    title="Mail",
    tooltip="3 unread",
    menu=[Item("Open", on_click=show_window), "-", ActionItem("quit")],
    on_activate=lambda x, y: show_window(),
)
tray.set_tooltip("4 unread")
tray.set_status("needs_attention")
tray.close()
```

## The extra

The icon talks to the session bus with [`jeepney`](https://pypi.org/project/jeepney/), which is pure Python and is not a dependency of the toolkit. It is the
same extra as for [notifications](notifications.md):

```text
pip install 'tesserae-ui[desktop]'
```

`jeepney` is imported when `app.tray` is called, so `import tess_ui` and `import tess_ui.tray` work without it. Without it `app.tray` raises `ImportError` with
that command in its message.

## What the icon says

| Argument | Meaning |
| --- | --- |
| `icon` | A theme icon name (`"mail-unread"`): the normal way, since the host draws it at its own size and in its own style. |
| `icon_pixmap` | `(width, height, data)` for an icon the theme does not have: the pixels as ARGB32, four bytes each in the order alpha, red, green, blue, row by row. `data` must be `width * height * 4` bytes. A host shows it when the name is empty or not in its theme. |
| `title` | The icon's name in the host's lists. Default: the app's title. |
| `tooltip` | The text of the tooltip. `set_tooltip(text, title="")` also takes a bold first line. |
| `menu` | The entries of the context menu (below). |
| `on_activate(x, y)` | A primary click (usually the left button), with the position on screen the host reports. |
| `on_secondary(x, y)` | A secondary activation (usually the middle button). |
| `on_scroll(delta, orientation)` | The wheel over the icon; `orientation` is `"vertical"` or `"horizontal"`. |
| `category` | `"ApplicationStatus"` (the default), `"Communications"`, `"SystemServices"` or `"Hardware"`. |
| `status` | `"active"` (the default), `"passive"` (a host may hide the icon) or `"needs_attention"` (a host may draw it more prominently). |

An unknown `category` or `status`, and a pixmap of the wrong size, is a `ValueError`. Every callback runs on the event-loop thread, so it may touch views and
signals.

A host opens the menu on a secondary click (usually the right button). When the tray has a menu and no `on_activate`, the primary click opens it too.

## Changing the icon

`tray.set_icon(icon="", pixmap=None)`, `set_title(title)`, `set_tooltip(text="", title="")` and `set_status(status)` change what the host shows and tell it
(`NewIcon`, `NewTitle`, `NewToolTip`, `NewStatus`). `tray.set_menu(items)` replaces the menu. `tray.close()` takes the icon away; the app's tray is also closed
when `run()` returns. `tray.visible` is a `Signal` that is `True` while a host has been told about the icon and `False` when there is no host and after `close()`.

## The menu

The entries of `menu=` are:

| Entry | What it is |
| --- | --- |
| `Item(label, on_click=None, enabled=True, checked=None, icon="", shortcut="")` | A command. `on_click()` is called on the event-loop thread. `checked` is `None` for a plain entry and `True` or `False` for one with a check mark. An underscore in the label is shown as it is: there are no accelerators. `shortcut` is a key chord as text (`"Ctrl+Q"`) that the host shows beside the label; the tray does not listen for it. |
| `Separator()` or `"-"` | A line between groups. |
| `Submenu(label, items)` | An entry that opens more entries, which may hold submenus too. |
| `ActionItem(name)` | The action `name` of `app.actions` (see below). |

Anything else is a `TypeError` when the menu is made. An entry is not changed after it is made: `set_menu` replaces the whole menu, and the host reads it again.

```python
def build():
    return [
        Item("Mute", checked=muted.get(), on_click=toggle_mute),
        Submenu("Status", [Item("Online", checked=online), Item("Away", checked=not online)]),
        "-",
        ActionItem("quit"),
    ]

tray = app.tray("mail", "Mail", menu=build())
tray.set_menu(build())   # again, when the state the entries show has changed
```

### Actions

An `ActionItem` takes its label, enabled state, checked state, icon and shortcut from the [action](actions.md) of that name, and choosing it runs
`app.actions.invoke(name)`: a toggle flips and its handler gets the new value, a disabled action does nothing. The menu follows the action's signals: when a
label, the enabled state or the checked state changes, the host is told and reads the menu again. The same actions drive the window's menu bar, its toolbar
and its keys, so the tray never shows a different state.

```python
app.actions.add(name="quit", label="Quit", shortcut="Ctrl+Q", icon="application-exit", handler=app.close)
tray = app.tray("mail", menu=[ActionItem("quit")])
```

An `ActionItem` for a name that is not in `app.actions` is a `KeyError` when the menu is made. `ActionItem` needs the app's table, so make the tray with
`App.tray`.

## When there is no tray host

There is no tray host when the session has no bus (a container, an SSH session) or nobody owns `org.kde.StatusNotifierWatcher` (a desktop without a tray, such
as GNOME without the AppIndicator extension). `app.tray` then returns a `Tray` that shows nothing: its methods change what it holds and send nothing,
`visible` is `False`, and one line is logged at debug level. A missing tray is never an error at run time, so an app should keep a way to reach everything
the tray offers.

## A tray host that starts late or restarts

The tray follows the owner of `org.kde.StatusNotifierWatcher` (the bus signal `NameOwnerChanged`), so there is nothing for the app to do:

* A watcher that appears after `app.tray` was called (an app started at login, before the panel) gets the icon as it is by then, and `visible` turns `True`.
* When the watcher goes, the app gives its bus name back and stops serving the objects, and `visible` turns `False`.
* A watcher that restarts, or another that takes over, is registered with again.

Until `close()` the tray keeps its connection to the session bus, also while there is no watcher. Without a session bus there is nothing to follow, and a bus
that starts later is not looked for.

## How it works

The app owns a bus name `org.kde.StatusNotifierItem-<pid>-<n>`, serves `org.kde.StatusNotifierItem` at `/StatusNotifierItem` (the properties `Category`, `Id`,
`Title`, `Status`, `IconName`, `IconPixmap`, `ToolTip`, `ItemIsMenu`, `Menu` and `WindowId`, the methods `Activate`, `SecondaryActivate`, `ContextMenu` and
`Scroll`, and the signals `NewIcon`, `NewTitle`, `NewStatus` and `NewToolTip`) and `com.canonical.dbusmenu` at `/MenuBar` (`GetLayout`, `GetGroupProperties`,
`GetProperty`, `Event`, `AboutToShow` and the signal `LayoutUpdated`), and calls `RegisterStatusNotifierItem` on the watcher. The D-Bus calls are blocking and
run on one worker thread in order; what the host sends is read on the connection's own thread and handed to the event-loop thread, as notifications do.
The watcher is followed with a `NameOwnerChanged` match on the same connection.

## Testing

`Tray(connection, app_name, ...)` is the class behind `App.tray` (it takes the same arguments and `actions`, `post` and `background`). `connection` is anything
with `call(destination, path, interface, member, signature, args)`, `export(path, interface, introspection, handler)`, `unexport(path)`, `own_name(name)`,
`release_name(name)` and `emit(path, interface, member, signature, args)`; a test passes a fake that records the calls and the signals and calls the exported
handlers the way a host would, so no bus is touched. It may also have `watch_name(name, callback)`, which calls `callback(new_owner)` (`""`: nobody) when the
name changes hands and returns a function that stops it; without it the icon is registered once and a later watcher is not followed.

## What it does not do

* Find a session bus that starts after `app.tray` was called, or connect again to one that restarts.
* D-Bus activation (`org.freedesktop.Application`), so that a click on the icon starts a closed app.
* Make a pixmap from the toolkit's own icons: a theme icon name is the normal way, and a pixmap is bytes the app has to supply.
* The legacy XEmbed tray, and the desktop portal for sandboxed apps.
* Menu icons as pixmaps, radio entries, and entries with their own shortcut handling.
