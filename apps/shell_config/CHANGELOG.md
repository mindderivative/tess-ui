# Changelog of tesserae-shell-config

Releases are GitHub Releases only (tag `config-vX.Y.Z`), never PyPI. The notes of a release are its `## X.Y.Z` section here.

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
