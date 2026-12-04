# Changelog of tesserae-shell-config

Releases are GitHub Releases only (tag `config-vX.Y.Z`), never PyPI. The notes of a release are its `## X.Y.Z` section here.

## Unreleased

- Needs `tesserae-shell` 0.3.5 (schema 1.60): the modules `Notes`, `CPU`, `Memory`, `Disk`, `Monitor` and `Run_Button`, the Clock's `Calendar`, `Week_Start` (a dropdown) and `Show_Week_Numbers`, the `Terminal` block and the `Run` action's arguments appear in the form from the shell's own export.
- Needs `tesserae-shell` 0.3.3 (schema 1.53): the module `Brightness_OSD`, the key `Tooltip_When_Cut` (State group) and `Class` on a module call appear in the module list and the Properties from the shell's own export.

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
