# Findings while writing the Code Editor tutorial

Rough edges found while writing a section (the framework is the thing under test). One numbered note each: what, where, severity, status. Reported to the Orchestrator.

| # | Section | Finding | Status |
|---|---|---|---|
| F1 | 1 | `docs/getting-started.md` said "you import `tesserae`"; the package is imported as `tess_ui` (`docs/installation.md` says so, and warns that `tesserae` on PyPI is another project). A first-time reader following Getting Started gets the wrong module name. | fixed with the tutorial |
| F2 | 1 | The two first-window routes differ: Getting Started opens a view by file path (`app.open_view(HERE / "Counter_View.tdl")`, `show("Counter")`), the examples and the config app use `App(root=...)`, `open_view("Main")`, `show("main")` (the header `Name`, lower case). The case of the two names (`open_view("Main")` from the file name, `show("main")` from the header `Name`) is the first thing a newcomer trips over; there is no sentence in the docs that says which name is which. The tutorial says it; the guide should. | fixed: a note \"Two names\" in `docs/guide/apps-and-screens.md` |
