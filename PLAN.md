# PLAN

Where tess-ui stands and what comes next. History is in `LOG.md` and `docs/changelog.md`; the plan of the September building-block program (M34-M53) is archived in `PLAN_ARCHIVE_M34-M53.md`. Work items are GitHub issues on the board "Tesserae UI Framework" (`python3 tools/board.py status`).

## Where it stands (2026-11-20)

- Released: tesserae-ui 0.6.4 (PyPI, import `tess_ui`); 0.6.5 is prepared, on `tesserae-engine` 0.6.17 (`tess_re`), `tesserae-el` 0.2.0 (expressions), `tesserae-dl` 0.2 (TDL files) and `tesserae-utils` 0.2.2 (colours, images). Python 3.14 is the floor.
- Views, stylesheets and themes are TDL (`*_View.tdl`, `*_Stylesheet.tdl`, `*_Theme.tdl`); YAML is no longer read. The switch is finished: `design/tdl-switch-plan.md` (history).
- Releases run through `release.yml` when a `v*` tag (made on Forgejo after green CI) reaches GitHub; the maintainer approves the `pypi` environment. See `DEVELOPING.md`, section 6.
- Every shipped stylesheet has a generated docs page (#291).

## Next

1. Cutover leftovers: YAML-era wording in comments, docstrings and tools (a `{{ }}` or `.yaml` that should say `<| |>` or `.tdl`), and the JSON schema's `{{ parameter }}` pattern for a theme's style values (to check: it may be dead since YAML went).
2. Speed of one sync: step 1 (validate only what changed) and a kept instance walk are done and the shell-config select is about 11 ms, edit about 5 ms on a quiet machine (budget 16). A dirty flag for the `_wire_*` passes is not planned: see `LOG.md` 2026-11-20 for why. Measure with `apps/shell_config/tools/perf.py`.
3. `COMPONENT_LIST.md`: the Material 3 components still to audit; it has no status marks yet.

## Not planned

- Windows and macOS: dropped for now (owner decision, 2026-12-02), for every Tesserae project. Tesserae is Linux only (Wayland and X11). The code paths for the other platforms (installers, `.exe` naming, platform checks in `tess_ui.build` and `windowstate`) stay in the tree but are unsupported: no CI covers them, nothing is promised for them, and a design that mentions them (the OS frame of a window, the title bar's button layout) is written for Linux first.
