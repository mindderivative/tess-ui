# Changelog of tesserae-shell-config

Releases are GitHub Releases only (tag `config-vX.Y.Z`), never PyPI. The notes of a release are its `## X.Y.Z` section here.

## Unreleased

- **The Properties form's validation runs on `tess_ui.forms`:** a value that was refused or is not finished is a `Field`, checked by the same rules and touched when it is committed (Enter, or the focus leaving the field). Nothing changes in the window: the same values are refused, with the same messages, at the same moment, and a message already shown stays as it was said after a language switch.
- **Fixed: a language switch no longer writes a half-typed Properties field.** With text typed and not yet entered, `set_locale` rebuilt the field, which counted as leaving it: the text was written to the document and the focus was lost. The field now keeps its text, focus and caret, and Enter commits it.
- **The Properties list fits its panel:** it scrolls up and down only. It was as wide as its widest row on one line (524 px in a panel of 364 at the default size), which cut the unit choices and the reset arrows, never wrapped a refusal and, right to left, cut the other side. Value fields are narrower (160 px where they were 320), and a control that does not fit beside them (a unit, a theme token, a reset arrow) goes to the next line.
- **Translation groundwork:** the app has its catalog domain `tess_shell_config` (folder `locale/` in the package, with the extraction template) and passes it to the toolkit. No word is translated yet and no catalog ships, so the window reads as before.
- **The words of the window's view are translatable:** every label, tab title, tooltip, placeholder and screen-reader text of `Main_View.tdl` goes through `T` with named placeholders, and the extraction template lists them. The words the Python modules bind into the view are not yet. With no catalog the window reads as before, except that the count of syntax errors in the Editor tab reads "1 syntax error" or "3 syntax errors" where it read "syntax error(s)".
- **The menu bar, the toolbar and the Structure actions are translatable:** the menu titles (with their `&` mnemonics), the command labels, the Go to and Theme entries, the Structure menu and what its actions say (added, removed, moved, duplicated, and why one cannot run) go through `T`; the shortcuts are shown through `key_chords.display`. The open window follows `set_locale` with no rebuild. With no catalog the window reads exactly as before.
- **The status line and the files are translatable:** the status messages, the Files tree's group headings and file notes, the new, copy, rename and delete prompts and their refusals, the banner of a change on disk, the shell's state, the theme label, the errors of the `tesserae-shell` command and of saving go through `T` with named placeholders. What stays on the window follows `set_locale`; a message already in the status line stays as it was said. File names, paths and the shell's own messages are shown as given. With no catalog the window reads as before, except that a time limit of one second reads "1 second" where it read "1 seconds", and the refusal of a name already taken by a file of no type reads "A file called ... already exists." where the word for the type was missing.
- **The Properties form is translatable:** the group headings of the application, the notes about a block, the hints, the refusals of a value and its range, the Add and Open buttons of a block key, the descriptions in the Add list, the Details pane and the unit labels go through `T` with whole sentences and named placeholders. The open form follows `set_locale`; a refusal already shown under a field stays as it was said. Key names, block and module names and the shell's own descriptions are shown as given. With no catalog the window reads as before, except that a count of one reads "1 item" or "1 style key" where it read "1 items" or "1 style keys".
- **The rest of the application is translatable:** the problem list and its heading, the shell files menu of the View tab, the preview's messages, its note about the selected block and its text alternative, the selector builder, the refusals of a structure edit, the errors of the schema, the window's title and the `tesserae-shell-config` command's help go through `T` with named placeholders. What stays on the window follows `set_locale`; the command speaks the environment's language. TDL words (`If`, `For`, state names), file, block, module and screen names and the text of the shell's own checks are shown as given. With no catalog the window reads as before, except that the row about findings the check left out reads "1 more finding was left out by check." or "3 more findings were left out by check." where it read "finding(s) were".
- **The shell's newest modules** (Stopwatch, Timer, Power_Menu, Notification_Mirror, Screenshot, Weather, Bluetooth, Quick_Settings) have their parameters as rows. The `*_List` layouts of the shell's popups are not in the Add list: a module is hidden when its name ends in `_List` and a popup of the export shows it.
- **Events of a module call:** the Add list of a module call offers the events the module raises itself (a Timer's `On_Finished`), and the form of such a handler shows its Action and the action's arguments.
- **Values:** the form of a module call has a closed, read-only `Values` group that lists what the module sends (with type and doc) for use in expressions; its rows are built only when the group is opened.
- **The Editor tab colors the TDL text** (block names, keys, keywords, strings, numbers, constants, comments, punctuation, slot expressions, errors); it needs `tesserae-dl>=0.2.1` (the floor was 0.2.0).
- **One table of actions behind the menu bar and the toolbar:** every command is an action of the app (`app.actions`) with its label, icon, enabled and checked state, so a menu entry, its toolbar button and its key cannot disagree. Ctrl+N, Ctrl+Q, Ctrl+Shift+A, Ctrl+Shift+L, Ctrl+Shift+U and Alt+Z are run by the table; behavior is unchanged.

## 0.1.2

The Configuration Application follows the new modules of the shell. It needs `tesserae-shell` 0.3.5 (`>=0.3.5,<0.4`) and `tesserae-ui` 0.6.5; nothing else changed in the window.

- **New modules in the module list and the Properties,** all read from the shell's own export: `Notes`, `CPU`, `Memory`, `Disk`, `Monitor`, `Run_Button` and `Brightness_OSD`, with their parameters as the right kind of row (numbers, switches, the icon picker, dropdowns such as `Display` and `Format`).
- **The Clock's calendar:** `Calendar`, `Show_Week_Numbers` and `Week_Start` (a dropdown).
- **The `Terminal` block** (Shell, Cols, Rows, Scrollback_Lines, Font_Family, Font_Size) is in the Add list and its Properties.
- **Actions with arguments:** an event block such as `On_Click { Action: Run, ... }` has a row for the action and for its arguments; `Run`'s `Command` is a list editor.
- **Common keys:** `Tooltip_When_Cut` (State group) and `Class` on a module call.
- **Fixed:** a module with a parameter named like a common key (`Label` of CPU, Memory, Disk) made the Properties refuse to build; `Monitor` is the module inside a Bar or Panel and the shell's block elsewhere.

## 0.1.1

Fixes and changes from the first round of testing 0.1.0. It needs `tesserae-ui` 0.6.5 and `tesserae-shell` 0.3 (`>=0.3.0,<0.4`).

- **Files and Structure: a click selects.** A single click on a folder or a block row selects it and leaves it open or closed as it was; a double click, or a click on its chevron, opens or closes it. Enter still selects and toggles.
- **Slimmer dock gutters.** The gaps between the docks are 4 px with a thin handle that dims until the pointer is over it; the arrow keys, Home and End still resize a focused handle. The resize cursors point the way the handle moves.
- **The Shells control is on the toolbar,** right of Apply as I edit after a separator, and only while the View tab shows.
- **A Details pane under the Properties list** (about 150 px, resizable, remembered with the layout) says what the focused property is; the rows no longer shift when the focus moves.
- **The Shortcut input** has the dark box of the other inputs and the Record button is the outlined button of the Button specification, at the height of the other controls (widen the Properties dock, or scroll sideways, to see the button beside the box).

## 0.1.0

The first release of the Tesserae Shell configuration application: a graphical editor for the shell's `.tdl` files, built on Tesserae UI. Linux only for now (Windows and macOS are paused). It needs Python 3.14 and `tesserae-shell` 0.3 (installed with it from PyPI: `tesserae-shell>=0.3.0,<0.4`).

- **A docked window.** Files (the folder's shells, modules, styles, stylesheets, themes and settings by type), Structure (the open file's blocks as a tree), an Editor and a View tab in the centre, Properties on the right and Problems below.
- **Properties from the shell's own schema.** The form is built from `tesserae-shell schema --json`: every key of a block with its group, type, default and documentation, token pickers, a dropdown for choices (Density, Role, ...), a colour, font, icon, length and key-chord editor for the keys that need one, and a round `+` beside each list key. Keys a module sets are read-only in a shell file.
- **A live View.** A picture of the shell's surfaces (bars, panels, frames) drawn from the shell's own preview, following what you type, even before you save. The shell lays each surface out, so items have their real places and widths, with their resolved text and colours. A **Shells** dropdown draws the open shell file (the default), any of the folder's shell files, or all of them.
- **Edit as text or as a form.** The text view keeps comments, blank lines and order byte for byte; edits from the form change only what you touched. Undo and redo, Save, Apply as I edit, Check and Reload shell.
- **A menu bar and a toolbar,** with the command chooser (a combo box that completes as you type), keyboard access to every command, and menus whose submenus open on hover.
- **Dropdowns and combo boxes** for choices, tokens, fonts and icons; single-line inputs scroll with the caret; Enter confirms a field.
- **Desktop density.** The window uses the compact density of a desktop tool: smaller controls, 14 and 13 px text, dense file and structure panes.
- **Problems.** The findings of the shell's own `check`, each with its file, line and column, the message and what to write instead. The application does not start without a `tesserae-shell` that has the schema it knows (exit status 3).
