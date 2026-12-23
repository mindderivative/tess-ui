# Windows, Docks and Embedded Views

An app's whole frame can be written in the same TDL as any other view: the window, its title bar, a dock of panels, and the
screens inside it, each a view of its own.

| You want | Write |
| --- | --- |
| The OS window, its title and its size | [`Window`](#the-window) at the root of `Window_View.tdl` |
| A title bar of your own | [`Title_Bar`](#the-title-bar) on the window, or a `TitleBar` anywhere |
| Another view shown inside this one | [a call](#embedded-views): `Name { }` |
| Screens you navigate between | [a call with `Route`](#routed-views) |
| Panels around the content, in tabs, that the user can drag | [`Dock`](#docks) with `DockPanel` |
| A second window | [`app.open_window`](#several-windows) |

`tesserae new notes --window` makes a project with a window, a rail and routed screens ([The `tesserae` command](cli.md)), and
`examples/window_dock/` in the repository is a studio with all of it: a title bar, a rail, docked panels, routed screens and a status
bar, in one `Window_View.tdl`. Both are written in the language on this page.

## The window

A `Window` is the root of a `Window_View.tdl`. There is one per app, it can't be nested inside another view, and it
needs no ViewModel.

```tdl
Window {
  Name: window
  Title: Notes                # required: the OS window's title
  Borderless: true            # no OS title bar or borders: the title bar below is the window's
  Min_Width: 480
  Min_Height: 320
  Style { Width: 960, Height: 600, Background: surface, Flex_Direction: vertical }   # the window's size, and what it is painted with
  Title_Bar { Title: Notes, Icon: home, Buttons: [minimize, maximize, close] }
  Children {
    Text {
      Name: content
      Text: Hello
      Typography_Role: headline_small
      Style { Foreground: on_surface }
    }
  }
}
```

```python
app = App(title="Notes", root=HERE, theme_seed=(0x67, 0x50, 0xA4, 0xFF))
app.open_view("Window")      # Views/Window_View.tdl
app.run()
```

- `Style`'s `Width` and `Height` are the window's size, and `Background` its fill. The rest of `Style` lays out the content: the
  content is a column when you write `Flex_Direction: vertical` (a title bar above a body), and a row otherwise (a rail beside the
  screens).
- `Borderless: true` is the same as `App(borderless=True)`: the OS window has no title bar or borders, and the title bar is
  the window's.
- A window with a `Title_Bar` that isn't `Borderless` has a plain header: the OS draws the window's own buttons, so the bar has none of
  its own unless it lists some in `Buttons`.
- The window's other keys are `Min_Width`, `Min_Height`, `Remember`, `Fullscreen`, `Maximized`, `Transparent`, `Blur_Behind` and
  `Click_Through`. The yes/no options (`Fullscreen`, `Maximized`, ...) are applied only when written, so one the user changed is not undone by a later
  edit. `Transparent`, `Blur_Behind` and `Click_Through` are fixed before the window opens, and the platform may refuse one and
  say so ([Window Options](window-options.md)). `Remember: true` (or a name) keeps the window's size, its place where the platform lets
  an app say (not Wayland) and whether it is maximized between runs.
- `app.open_view("Window")` is what an app opens as its frame. A Window is the app's one window: another `Window` inside a
  view is an error. A window view is opened with `open_view`.
- The ids of everything in it are paths from the root: a `Dock` named `dock` that is a child of the window is `root.dock`.

The window's view is served by a ViewModel as any named view is. The screens in it have no ViewModel of their own: they read the names
of the one that serves the window view (see [Components & Embedding](components.md)). A window view with no ViewModel is fine too; its
title bar's buttons still work.

### Window keys and App arguments

The window's size, title, icon, color scheme, density and theme are settings of the window, so they can be written in the `Window` block, where a designer
finds them, as well as passed to `App(...)`. They are the same settings under the same names, and `App(root=HERE)` alone is enough: the app reads the `Window`
of `Window_View.tdl` before it makes the OS window, so the first frame already has its size, title and scheme.

```tdl
Window {
  Name: window
  Title: Notes
  Width: 960                  # dp, when the window first opens
  Height: 600
  Min_Width: 480
  Min_Height: 320
  Icon: Assets/notes.png      # a PNG, relative to the project (or an absolute path)
  Resizable: true
  Start_Position: CENTER      # CENTER or DEFAULT
  Theme_Seed: "#6750A4"       # the color the theme is made from
  Dark: SYSTEM                # SYSTEM, LIGHT or DARK
  Density: COMPACT            # DEFAULT, COMPACT or DENSE
  Theme: Brand                # Themes/Brand_Theme.tdl of the project
  Children {
    Text { Name: content, Text: Hello, Typography_Role: headline_small, Style { Foreground: on_surface } }
  }
}
```

```python
app = App(root=HERE)         # title, size, seed, scheme and density come from the Window block
app.open_view("Window")
app.run()  # live reload of the view files is on by default
```

| Key | Values | Default | `App()` argument | Applies |
| --- | --- | --- | --- | --- |
| `Title` | text that is not empty | `Tesserae App` (in the app's language, see [Translation](translation.md)) | `title` | live |
| `Width`, `Height` | a whole number of dp, at least the minimum size | 480 and 320 | `width`, `height` | when the window first opens |
| `Icon` | the path of an image file | none | `icon` | live |
| `Resizable` | `true` or `false` | `true` | `resizable` | live |
| `Start_Position` | `CENTER` or `DEFAULT` | `DEFAULT` | `start_position` | when the window first opens |
| `Theme_Seed` | a color, `"#RRGGBB"` | none | `theme_seed` | live |
| `Dark` | `SYSTEM`, `LIGHT` or `DARK` | `SYSTEM` | `dark` | live |
| `Density` | `DEFAULT`, `COMPACT` or `DENSE` | the components' own Material sizes | `density` | live |
| `Direction` | `LOCALE` (the locale's language, followed through `app.set_locale`), `LTR` or `RTL`; `AUTO` is the deprecated name of `LOCALE` | `LOCALE` | `direction` | live |
| `Theme` | the name of a `*_Theme.tdl` file of the project | none | `custom_theme` | live |

**Which one wins.** For each key an explicit argument of `App(...)` beats the `Window` block, and the block beats the default. When both are given and differ, the
app logs one line naming the key and both values (`App(width=640) wins over Window Width: 800`). `Style`'s `Width` and `Height` stay valid and a window written
with only `Style` opens as it always did; when `Width` and `Style`'s `Width` are both written, the key wins and the app reports the duplicate. A `theme_store`
file (the user's own light/dark choice) is above both for the scheme.

**A value that is not allowed** (`Dark: PURPLE`, `Width: -5`, `Theme_Seed: "red"`, `Theme: Missing`, an empty `Title`) never raises and never blanks or closes the
window. The window keeps the value it had (the default when there was none), the app logs one `ERROR` line naming the key, the value and what is allowed, and the line
is in `app.window_problems`. The editor's schema also flags the keys that take a fixed list of values (`Dark`, `Density`, `Start_Position`) or a least value (`Width`, `Height`) as you type.

**Hot reload.** `app.run()` (live reload is on by default; see [Hot Reload](hot-reload.md)) applies an edit of the `Window` block to the open window; the window keeps its place, its size and its focus:

| Keys | When you save the file |
| --- | --- |
| `Title`, `Min_Width`, `Min_Height`, `Theme_Seed`, `Dark`, `Density`, `Direction`, `Theme`, `Resizable`, `Icon` | applied at once, without reopening the window; a key taken out of the block gives way to the argument or the default |
| `Width`, `Height`, `Start_Position` | only when the window first opens, so a reload never resizes or moves a window the person has resized or moved; with `Remember` the remembered size and place win from the second run on |

**What the platform does.**

- `Icon` shows on X11 and Windows. Wayland and macOS take an app's icon from its desktop entry or bundle (`tesserae build --installer` makes them), so there the key sets
  the value and the app logs one line saying the icon is not shown.
- `Start_Position: CENTER` centers the window on its output once it is open, where the platform lets an app place a window. Wayland gives an app no position: the
  window stays where the compositor puts it and the app logs one line saying so. A place that `Remember` kept wins.
- `Resizable: false` also takes away the resize border of a borderless window; the OS's maximize control goes where the platform has one to take away.
- In a second window (`app.open_window`) the keys `Width`, `Height`, `Resizable`, `Icon` and `Title` apply; `Theme_Seed`, `Dark`, `Density`, `Direction`, `Theme` and
  `Start_Position` belong to the app, so a second window that writes one gets a warning in the log and nothing else.

## The title bar

`Title_Bar` on a window, and a `TitleBar` anywhere, make the same bar: it drags the window, maximizes on a
double-click, and holds the icon and title, your own `Children`, and the buttons. Its buttons need no ViewModel method:
`window.minimize`, `window.maximize`, `window.restore`, `window.toggle_maximized` and `window.close` are handlers anyone
can use, on any node, in any view (`Handlers { On_Click: window.close }`).

A dialog or a sheet takes one too, with a close button that dismisses it:

```text
TitleBar {
  Name: bar
  Title: Rename
  Buttons: [dismiss]
}
```

`surface.dismiss` is the handler behind it. It closes the overlay the bar is in, the nearest one up the tree (an `Overlay` of the view, else one made by
`tess_ui.overlays`), and does nothing when the bar is in none. [Custom Title Bars](custom-title-bars.md) has the rest.

## Embedded views

Another view is shown where it is called, as a part of this one:

```text
Left { Name: left, Size: 3, Style { Width: 220 } }      # Left_View.tdl, found by name
```

It takes the keys of any call: the view's params (`Size: 3`), `Name`, `Style`, `Classes`, `A11y`, `Handlers`, `Route` and the rest. A view
found by name is in `Views/` (or a folder the app searches, [Projects](projects.md)) or is one of the views Tesserae ships. Its ids sit under the
call's name (`root.left`), and the host's theme and stylesheet apply to it.

This is the same thing as using a [component](component-fragments.md): a view that is called is part of the view that calls it, with
its params and slots. [Components & Embedding](components.md) says what each can read, and how a ViewModel serves views you open
rather than call.

## Routed views

Give a call a `Route` in the window view and it is a screen of the app:

```tdl
Window {
  Name: window
  Title: Notes
  Style { Width: 900, Height: 600 }
  Children {
    NavigationRailScreens {
      Name: nav
      Items {
        Item { Label: Notes, Icon: home, Screen: Main }
        Item { Label: Settings, Icon: settings, Screen: Settings }
      }
    }
    Container {
      Name: screens
      Style { Flex: fill }
      Children {
        Main { Name: main, Route: "", Style { Flex: fill } }
        Settings { Name: settings, Route: settings, Style { Flex: fill } }
      }
    }
  }
}
```

- The screen's name is the name of the view it calls: `app.navigate("Settings")`, `app.navigate_to("settings")` (by route),
  `app.show("Settings")` and `app.screen("Settings")` all work.
- Only the current screen shows; the others are hidden, out of the layout, with their state kept.
- `Handlers { On_Click: navigate.Settings }` goes to a screen from any node, `navigate.back` and `navigate.forward` move in the history, and
  `app.current_screen` is a value a binding can read.
- `navigate_to('Note', {'id': 3})` goes to a screen by name with params, and `navigate_route('notes/' + str(id))` goes to a route by its
  path. A route can read params from the path (`Route: "notes/{id:int}"`), and the screen showing reads the ones it was reached with as
  `app.params` (`<| app.params.get('id') |>`). Going back or forward restores each step's params, and `show()` clears them.
- `NavigationRailScreens` is a rail whose destinations navigate and fill while their screen is current.
- A `Route` only means something in the window view: elsewhere it is ignored, and the view is not a screen. A view can be routed once.
- The app's `transition` plays between screens ([The View Language](view-language.md#moving-between-screens)).

A route can be a block, `Route { Path: admin, Guard: signed_in, Redirect: "", Lazy: true }`:

| Key | Meaning |
| --- | --- |
| `Path` | the route (`""` for the home screen) |
| `Guard` | an expression read when the app goes to the screen; false keeps the app where it is. `show()` is a jump and skips it |
| `Redirect` | a route to go to when the guard says no |
| `Lazy` | the view is built when the screen is first reached, then kept |

A routed call inside a routed call is a nested screen, with its path under its parent's.

Call `app.navigate_to("")` after opening the window; nothing shows until a screen is current.

## Several windows

`app.window` is the main window. `app.open_window("Prefs")` builds `Prefs_View.tdl` in a new OS window and returns its `AppWindow` (also
`app.windows`, `app.window_of("Prefs")`, `app.close_window("Prefs")`: a window is found by its view's name, and opening one whose name is already open raises `ValueError`). The view's `Window` root gives that window its title, size,
minimum size, `Borderless` and flags (without one it is 480 by 320). The view has the ViewModel that serves its name, and the app's theme,
stylesheet and `app`. From a handler: `open_window('Prefs')`, and `open_window('Prefs', True)` for a modal one.

```python
prefs = app.open_window("Prefs", modal=True)   # blocks the window it was opened from until it closes
prefs.on_close(save)
prefs.center()                                 # where the system lets an app place a window
```

- Before `run()` the window opens with the main one; while it runs, on the loop's next turn.
- `window.close`, `window.minimize` and the other window handlers act on the window their view is in.
- `modal=True` puts a dimming layer over the parent (the main window, or `parent=` another `AppWindow`) that takes its clicks and keys
  until the child closes. The operating system is not told the child belongs to the parent (tess_re has no owner window), so the two can
  still be raised and minimized separately.
- Closing a second window leaves the app running; closing the main window closes every window.
- A second window has no screens or routes (those belong to the main window's frame), and its title bar's maximize button reads
  `app.maximized`, which is the main window's.
- Positions are the system's to give: Wayland does not let an app place or centre a window.

## Docks

A `Dock` holds `DockPanel`s around the content. Each panel says where it docks with `Zone`, a style field:

```text
Dock {
  Name: dock
  Style { Flex: fill }
  Children {
    DockPanel {
      Name: files
      Title: Files                          # the panel's tab, when its zone has several
      Closable: true                        # a close button on the tab
      Style { Zone: left, Width: 220 }
      Children {
        FileTree { Name: tree }
      }
    }
    DockPanel {
      Name: editor
      Title: Editor
      Style { Zone: center }
      Children { }                          # the editor's content
    }
    DockPanel {
      Name: output
      Title: Output
      Style { Zone: bottom, Height: 160 }
      Children { }                          # the output's content
    }
  }
}
```

- The zones are `left`, `right`, `top`, `bottom` and `center`. A left or right zone's size is its panel's `Width`; a top or
  bottom one's is its `Height`.
- Panels in one zone are its tabs. A panel alone has no tab strip. The user drags a tab to another zone, and drags the handles
  between zones to resize them.
- A `DockPanel` inside a `DockPanel` is a split of it: side by side (the parent's `Flex_Direction: horizontal`, the default)
  or top and bottom (`vertical`), with a handle between the halves. A half with a `Width` (or `Height`) of its own keeps it, and
  the others share what is left. A panel has either splits or content, not both. Each half is a small zone of its own: a tab
  strip over it, with a tab for the half's own content (titled by the `DockPanel`'s `Title`, else its name).
- `Zone` is an error on anything but a `DockPanel` in a `Dock`; a window has one `Dock`.
- A panel's content is whatever its children are, including a call of a view of your own (`FileTree` above).
- A panel with `Closable: true` has a close button on its tab. A Dock's `Closed` (a list, two-way) holds the names of the closable panels
  that are shut:

```text
Dock {
  Name: dock
  Closed: <| shut |>          # a list Signal of panel names
}
```

  The close button adds its panel's `name` to `shut`; taking a name out opens the panel again, as the last tab of its zone; putting a
  name in shuts a panel without the button. A panel that is not `closable` is not shut by the list.

```python
view = app.open_view("Window")
dock = view.dock_host("root.dock")          # the node's id: its path from the root
dock.set_size("left", 280)
saved = dock.layout()      # plain data: where every panel is, which one shows, the sizes, the halves
dock.restore(saved)        # ...put back later, e.g. when the app starts
dock.close("root.dock.files")     # shut a closable panel from code; dock.reopen(id) opens it, dock.closed() lists the shut ones
```

`close()` and `reopen()` act on the dock, not on the `closed` list: write the Signal to change what the list says.

### Dropping a panel on a half of a split

Drag a tab over a half and the highlight shows what a drop will do. The outer quarter of each side of a half is an **edge**: dropping
there splits the half, the panel taking a new half on that side with a handle between the two. The rest, strip included, is the
**middle**: dropping there adds the panel to the half as another tab, and the half shows it. A tab in a half is dragged like any
other, to a zone, to another half or to the edge of one; a half made by a drop that loses its last panel disappears and its neighbour
takes the room back. In the tab menu (right click, the Menu key or Shift+F10), "Move to ..." lists the halves too. You cannot drop
a panel on the halves inside it.

A half is named by its node's id, like a panel.

```python
dock.halves()                       # the panels in each half: {"root.dock.editor.source": {"panels": [...], "shown": None}, ...}
dock.show_in_half("root.dock.editor.source", None)   # show the half's own content; or pass a panel id
dock.half_of("root.dock.outline")   # the half a panel is in, or None if it is in a zone
dock.move("root.dock.outline", "root.dock.editor.source")   # into a half, from code; or "left" for a zone
```

`layout()` records the halves too, so the arrangement the user made survives a restart: `halves` has, for each half, the panels in
it and the tab it shows (`None`: its own content), and `made` has, for each half of the view that the user split, the tree of the
splits, as plain data you can write to a file:

```python
{"version": 2,
 "zones": {"left": {"ids": ["root.dock.files"], "panels": ["Files"], "shown_id": "root.dock.files", "shown": "Files", "size": 220.0}, ...},
 "halves": {"root.dock.editor.source": {"ids": [], "panels": [], "shown_id": None, "shown": None},
            "root.dock.editor.source.split1": {"ids": ["root.dock.output"], "panels": ["Output"], "shown_id": "root.dock.output", "shown": "Output"}, ...},
 "made": {"root.dock.editor.source": {"axis": "x", "size": 62.0, "first": {"half": "root.dock.editor.source"},
                                      "second": {"half": "root.dock.editor.source.split1"}}},
 "splits": {}}
```

`restore()` takes the user's splits apart (the panels in them go back to their zones), makes the ones in the layout and puts the panels
in their halves. A split's `size` is its first part's width (`x`) or height (`y`). Halves and panels this dock does not have are
skipped, and a split none of whose panels come back is not made. A half of the view is found by its id, so renaming one in the file means
a saved layout no longer finds it.

### Tab ids and saved layouts

A tab is named by an id that does not change with its title or with the app's language. In a view the id is the `DockPanel`'s node id (its
`Name` with the path to it, such as `root.dock.files`); a half's own content tab has the half's id. Renaming a `DockPanel` in the file
gives it a new id. ([Docking from Python](docking.md#tab-ids) says what the id is there.)

- **What is saved.** Version 2 of `layout()` has `"version": 2`, and each zone and half has `ids` and `shown_id` beside `panels` and
  `shown`, which are the titles in the language of the moment. `restore()` goes by the ids.
- **Older layouts load.** A layout with no `version` names its tabs by title only. Each title is matched against the tabs' current titles
  and then against their English ones (the message a `T(...)` title is the translation of), so a layout saved in English is put back in any
  language. A title written in some other language than the current one is not found, and that panel stays where it is. The next
  `layout()` writes version 2. The English title is known for a `T(...)` message with no plural and no parameters.
- **Ids first.** Every id is matched before any title. A panel whose id the dock does not have is matched by its title. A shut panel stays
  shut. Two tabs with one title are told apart by their ids; in an old layout they are taken one each, a tab already in that zone first.
- **An older program reading a version 2 layout** ignores `version`, `ids` and `shown_id` and goes by the titles as it always did: it does
  not fail, and it finds the tabs when it runs in the language the layout was saved in. When it saves, the ids are gone and the layout is
  version 1 again.
- **Reveal.** `dock.reveal(key)` shows the tab named by an id, a title or an English title, and returns `False` when no docked tab is named
  so (a shut panel is not opened).

On a locale switch the tabs take their `T(...)` titles again, and the accessible names of the tab strips, the close buttons and the resize
handles follow.

Not supported: dragging a half's own content (what the view put in it) to another place, and tabs of a zone or a half cannot be put in a
different order.

The docks you build in Python, without a view, are in [Docking from Python](docking.md).
