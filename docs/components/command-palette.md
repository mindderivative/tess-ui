# Command palette

*Beyond MD3*

## In Material Design 3

Material Design 3 has no command palette (its nearest is the search view, which searches content). This is a keyboard-first modal layer for running a command by name: a search field over a list of commands (title, group,
shortcut), narrowed as the person types and closed by running one command or by Escape. It is for an application of more than about 15 commands that people work with by keyboard.

## In Tesserae

`CommandPalette` is a view Tesserae ships (`CommandPalette_View.tdl`, `CommandPalette_Stylesheet.tdl`) with a mind, the `Palette` widget (`palette_controls.py`), over the rules in `tess_ui/palette.py`, which hold the
matching and the keys with no window. It is a modal `Overlay`: a `scrim` at 32 percent over the window, a `surface_container_high` container with 28 dp corners at elevation 3, centered near the top. `Commands` are `{title}` and
optionally `{description, shortcut, group, icon, enabled, keywords}` (`keywords` comma separated); an item with no `title`, or a second one with the same `group` and `title`, is ignored with one warning. The list is a snapshot taken when
the palette opens, and the query is empty at every opening. The host binds `Open` to a name and opens it from its own keyboard map (the open chord is the host's, Ctrl+Shift+P by default, and must be a chord nothing else uses).
`Ran` holds the command run and `On_Run` is called once, after the palette has closed and the focus is back where it was.

A query is split at spaces into words; a command matches when every word is a substring of its title or of one of its keywords, in any order and any case (the group is not searched). A word is of class 0 when the title starts
with it, 1 when it starts a word inside the title (after a space, hyphen, underscore, slash, period, colon or opening parenthesis), 2 when it is elsewhere in the title, 3 when only a keyword holds it; the rows are ordered by the
largest class of the command's words, then the commands run recently (the last 5, kept while the app runs), then the order the host gave. The matched letters of the title are in weight 500 (the color does not change); a keyword-only
match emphasizes nothing. With no query the rows are a "Recent" header and up to 5 recent commands, then one header for each group in order of first appearance and "Other" for the commands with no group.

The focus stays in the field and the active row is its active descendant. Down and Up move the active row over the commands (headers are skipped, a disabled command is reached) and wrap; Page Down and Page Up go a viewport less a row
and do not wrap; Home and End are the first and last row with an empty query and the caret's with a query; Enter or a press on an enabled row runs it; Tab, Shift+Tab, F6 and Ctrl+Enter do nothing. Hovering a row makes it active; the first
enabled row is active after every edit. A disabled command is drawn at 38 percent, shows its `description` as a second line (or "Not available"), and Enter and a press on it run nothing. Escape, a press on the scrim and the host
closing it close the palette without running anything, and the focus goes back to where it was.

The container is 560, 480 and 420 dp wide at default, compact and dense (at most the window less 8 dp on each side), its top edge a tenth of the window's height (24 to 96 dp), and at most 60 percent of the window high; the field is 40, 32 and 28 dp,
rows 40, 32 and 24 dp (60, 48 and 40 with a reason line), headers 32, 28 and 24 dp. The list is as high as its rows, up to `Max_Results` (8) single-line rows and the room the window leaves, and scrolls beyond that; the active row is scrolled
into view by the least distance. The group label shows only with a query and goes before the title is cut; a cut title ends in an ellipsis and has its full text as a tooltip; the shortcut never shrinks. When any command has an `icon` every
row keeps the icon column.

For assistive technology the container is a modal `dialog` named "Command palette", the field a `textbox` named "Command" (`expanded`, `haspopup` listbox, `controls` the list, `active_descendant` the active row), the list a `listbox` named
"Commands" and each command an `option` named by its title, described by its group, its description (its reason when disabled) and its shortcut; headers are hidden. Once, 300 ms after the last edit, a polite live region says "5 results",
"1 result" or "No commands match", and "30 commands" for an emptied query; the arrow keys say nothing of the count.

`Actions: true` (or a list of action names) adds the enabled actions of `app.actions` after `Commands`, each as a command with the action's label as its title, its description, its shortcut text and its icon; picking one runs
the action (a disabled action is left out of the list). A command of `Commands` with an `action` key names an action it runs too. The action runs after the palette has closed and the focus is back, just before `On_Run`, which gets the command
in `Ran` (the generated command has the action's name under `action`).

Not built: the Go to modes (a leading `@` or `:` is an ordinary character), commands with arguments, recent commands kept across runs of the app, matching by subsequence, a per-command handler other than an action (`On_Run` hears the one `Ran`), a refusal
to open while a dialog is open and the closing of an open popup first (the host's: it opens the palette), the engine running no window shortcut but the open chord while the palette is up, the open chord itself, the 150 ms fade of the scrim and
the container (the scrim fades in over 500 ms as every modal scrim does), the 48 dp rows of a touch context, a pixel check at scale 2.0, and the configuration application's command table as the first source.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `CommandPalette { ... }`. A file of the same name in your project replaces it.

### `CommandPalette`

The command palette (ux spec Command Palette): a keyboard-first modal layer for running a command by name. A search field over a list of the host's `Commands`, narrowed as the person types, and closed by running one command or by Escape (or a press on the scrim). Bind `Open` to a name the host sets from its own keyboard map (the open chord is the host's, Ctrl+Shift+P by default); the field takes the focus when it opens and the focus goes back to where it was when it closes. Each command is {title} and optionally {description, shortcut, group, icon, enabled, keywords}; the list is a snapshot taken when the palette opens. A word of the query matches a title or a keyword by containing text, in any order; the matched letters are in weight 500; with no query the recent commands come first and then one header for each group. The focus stays in the field: Down and Up (wrapping), Page Down, Page Up and, with no query, Home and End move the active row, which is the field's active descendant; Enter or a press runs it. A disabled command ({enabled: false}) shows its description as the reason, can be reached by the keys and runs nothing. Running a command closes the palette, puts the command in `Ran`, then calls `On_Run`. `Actions` adds the app's actions to `Commands` as commands that run the action when picked (a command of `Commands` with an `Action` key names the action it runs too). Not built: the go to modes, commands with arguments, recents kept across runs of the app, matching by subsequence.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Open` | `bool` | `false` | Whether the palette is showing; Escape, a press on the scrim and running a command write false. Two-way: give it a bare reference and the view writes it back. |
| `Commands` | `list` | `[]` | The commands, each {title} and optionally {description, shortcut, group, icon, enabled, keywords}; read when the palette opens. |
| `Actions` | `any` | `false` | `true` lists every enabled action of `app.actions` as a command, a list of action names only those, in that order, after `Commands`. A command is {title: the label, description, shortcut: its text, icon, action: the name}; picking one runs the action (`invoke_action`) and puts the command in `Ran`. A disabled action is left out. |
| `Placeholder` | `str` |  | Shown in the empty field. Left out, it reads Type a command, in the app's language. |
| `Max_Results` | `int` | `8` | How many single-line rows show before the list scrolls; the list holds every match. |
| `Ran` | `any` |  | The command last run, as the host gave it, written before `On_Run` is called: bind it to a name the caller reads in its `On_Run`. Two-way: give it a bare reference and the view writes it back. |
| `On_Run` | `handler` |  | Called once, after the palette has closed and the focus is back, with the command in `Ran`. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `mind` (Palette), `layer` (Overlay), `surface` (Container), `field_row` (Container), `glass` (Icon), `input` (TextInput), `divider` (Container), `list` (ScrollView), `item` (Container), `header` (Text), `body` (Container), `icon_box` (Container), `lead_icon` (Icon), `texts` (Container), `title` (Text), `reason` (Text), `group` (Text), `shortcut` (Text), `empty` (Text), `live` (Text).

Its look is in [`CommandPalette_Stylesheet.tdl`](../stylesheets/command-palette/command-palette.md).

### `Palette`

The command palette's mind: it draws nothing. It holds the commands, the query, the rows and the active row, does what the keys mean and tells the view through the names it is bound to.

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Open` | `bool` |  | Whether the palette is showing: going true takes `Commands` and an empty query, and the first enabled row is active; going false stops it. |
| `Commands` | `list` | `[]` | The commands, each {title, description, shortcut, group, icon, enabled, keywords}; read when the palette opens, not while it is open. |
| `Max_Results` | `int` | `8` | How many single-line rows show before the list scrolls. |
| `Level` | `str` | `default` | The density level the sizes follow: `default`, `Compact` or `dense`. |
| `Text` | `str` |  | The query: the view's field writes it as the person types, and an opening clears it. Two-way. |
| `Command` | `str` |  | What to do, written as text that starts with a number that is new each time (`7 key arrow_down`): `key arrow_down`, `key enter`, `click 3`, `hover 3`. |
| `Scroll` | `float` |  | The list's scroll offset: bind the list's `Scroll_Offset` to the same name; moving the active row writes the offset that shows it. Two-way. |
| `Rows` | `list` |  | Output: written to the name it is bound to. What the list draws: a header {kind: header, label, height} or a command {kind: row, index, title, runs, group, shortcut, reason, description, icon, enabled, height}. Two-way. |
| `Active` | `int` |  | Output: written to the name it is bound to. The place of the active row among `Rows`, or -1 when there is none. Two-way. |
| `Count` | `int` |  | Output: written to the name it is bound to. How many commands match the query. Two-way. |
| `Geo` | `dict` |  | Output: written to the name it is bound to. The sizes of the container: width, top, max_height and list_height. Two-way. |
| `Icons` | `bool` |  | Output: written to the name it is bound to. Whether any command has an icon. Two-way. |
| `Announce` | `str` |  | Output: written to the name it is bound to. The count of the matches, set 300 ms after the last edit. Two-way. |
| `Ran` | `any` |  | Output: written to the name it is bound to. The command last run, as the host gave it, written just before `on_input` is called. Two-way. |

## Using it

```tdl
Container {
  Name: panel
  Style { Flex_Direction: vertical, Gap: 12, Width: 480, Height: 240, Padding: 16 }
  Children {
    Button {
      Label: Commands
      Handlers { On_Click: open_palette }
    }
    CommandPalette {
      Open: <| palette_open |>
      Ran: <| last_command |>
      On_Run: command_run
      Commands {
        Item { Title: Save, Group: File, Shortcut: "Ctrl+S", Keywords: "write, store" }
        Item { Title: Save as, Group: File, Shortcut: "Ctrl+Shift+S" }
        Item { Title: Reload shell, Group: Shell, Enabled: false, Description: "The shell is not running" }
      }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# CommandPalette_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: CommandPalette
    Part: surface
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Overlays](../guide/overlays.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
