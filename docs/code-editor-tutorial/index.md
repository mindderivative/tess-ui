# Tutorial: build a Code Editor

You will build a real application, **Tesserae Editor**, from an empty folder: a code editor with a file list, tabs of
open files, syntax colors, line numbers, folding, commands and shortcuts, remembered settings, docks, and a way to
install and start it like any other program. You learn the framework by using it for something that matters.

Who this is for: you know Python and have never used Tesserae. Nothing is assumed to be installed.

## How it works

- **Sections of 30 to 60 minutes.** Each has a goal, what you will have at the end, numbered steps with the *complete*
  code, what you should see, the concepts at the point where you need them, the three most likely mistakes with
  their error text, a check-yourself list, and what comes next.
- **Every code block runs.** The code of each section lives in
  [`docs/code-editor-tutorial/code/`](https://github.com/mindderivative/tess-ui/tree/main/docs/code-editor-tutorial/code)
  and the project's tests install the *released* `tesserae-ui` into a fresh environment and run each section's
  `app.py --check` (it draws 20 frames and exits). When a section's page shows a file, it is that file.
- **Released versions only.** A section that needs a feature that is not on PyPI yet is written when it is.
- **Your app lives in your own folder**, not in this repository. The project is `tess-editor` (in the
  author's case `/home/phil/Projects/pyDev/projects/tess-editor`, an empty folder); the application is called **Tesserae Editor**. If you follow along on
  your own, any folder works and `tess-editor` is the name the text assumes.
- **Tell us where it hurts.** Keep a notes file in your project (section 1 shows a three-line helper) and say what
  confused you, what broke, what was missing. Your notes change the next section and fix the last one.

## Outline

The sections below are planned; each is written after you have finished the one before it.

| # | Goal | Needs |
|---|---|---|
| 1 | From nothing to a first window: Python and uv on Arch/CachyOS, a virtual environment, `tesserae-ui`, an `App` and a view | works with the released toolkit |
| 2 | **Version control and Forgejo**, by hand: `git init`, your identity, `.gitignore`, the first commit, creating the repository on the homelab Forgejo in its web page, the remote, the first push (token or SSH key), branches, a pull request, a squash merge, pulling `main` | git, the homelab Forgejo |
| 3 | The project and the app shell: the folder layout, a menu bar and a toolbar, themes and dark mode, the window title | works with the released toolkit |
| 4 | Layout: the composed view tree, `Container` and `Style`, a three-area window (files, editor, status bar) | works with the released toolkit |
| 5 | State: the ViewModel, `Signal`s and bindings, commands (actions), a status bar that reacts | works with the released toolkit |
| 6 | The file list: a folder as a tree, selecting a file, opening it into a multi-line text field | works with the released toolkit |
| 7 | Saving: the dirty flag, Ctrl+S, the file dialogs, "save changes?" | works with the released toolkit |
| 8 | **Forgejo Actions**: write your own `.forgejo/workflows/ci.yml` (checkout, uv, ruff, the app's `--check`), read a run on the Actions tab, what a failed run looks like, what the shared runner is | the homelab Forgejo and its runner |
| 9 | The editor widget and its settings: font, caret, selection, word wrap, line numbers and the current-line band | needs the next toolkit release (wrap, line numbers, the current-line band, the I-beam and the blinking caret are not in the released one) |
| 10 | Syntax colors with `tess_dl` or your own language provider | needs the next toolkit release (`Syntax_Spans`); `tesserae-dl` with its tokenizer is released |
| 11 | Folding and the gutter | needs the next toolkit release (folding) and the next engine release (folds that follow edits) |
| 12 | Commands and shortcuts: one command table for the menu bar, the toolbar and the keyboard | works with the released toolkit |
| 13 | Settings that survive a restart: the state folder, what to remember | works with the released toolkit |
| 14 | Docks and panels: files on the left, problems at the bottom, tabs, the saved layout | works with the released toolkit |
| 15 | Packaging, tags and releases: an entry point, `uv tool install`, a desktop file, a tag and a release on Forgejo | works with the released toolkit |

Every section from 3 on ends with a **Checkpoint**: what to commit, a suggested commit message, whether to use a branch and a pull request, and the push. You do the git work
by hand; the text says what to do and why. The tutorial's own tests never push or touch a repository.


## Sections

1. [From nothing to a first window](s01-first-window.md)
2. [Version control and Forgejo](s02-version-control.md)

## Names

The application is **Tesserae Editor**. For the package you will publish at the end (section 13) the plan is the distribution name
`tesserae-editor` (like `tesserae-ui`, `tesserae-dl` and the other `tesserae-*` packages), the import package `tess_editor` (like `tess_ui`) and the
command `tesserae-editor`; PyPI has no project of that name today (checked 2026-12-07). Nothing is published until the owner decides.
