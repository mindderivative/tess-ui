# Design: a Tree row's place in the whole tree ("row k of N")

Status: built, with the open questions settled as recommended (below); see [Trees](../components/trees.md#row-k-of-n). The tooltip wiring treats an empty declared description as none. A view's `T()` does pass named values. `TreeTable` took the same parameter later (see [Tree table](../components/tree-table.md#row-k-of-n)). The note below is as written before it was built. It adds the count of all the rows that show to what a screen reader hears on a [`Tree`](../components/trees.md) row, without changing `pos_in_set` or `set_size`, which count siblings.

Three kinds of statement are marked:

- A fact about this repository or the engine stubs was read there. The engine stubs read are those of the newer development wheel of `tesserae-engine` at hand, not of the release `pyproject.toml` pins.
- A choice is a proposal of this note.
- **UNVERIFIED** needs a screen reader or a real window. Nothing here was run.

## Why

A screen reader says a row's place among its siblings ("2 of 7"). That follows the WAI-ARIA tree pattern and this project's acceptance criteria (AC-TRE-12, and `set_size` per sibling set in ADR-0028), and it stays. It does
not say where the row is in the whole tree, which matters most in a large windowed tree, where only about the rows in view have a node and a reader cannot count the rest.

## Facts

- `tel._tree_rows(nodes, expanded)` is every row that shows, in order, built or not. `tel._tree_window` already knows each built row's place in it.
- `TreeNode` sets `level`, `pos_in_set` and `set_size` from its parameters. It sets no `description`.
- The tree node's `description` is "Alt and arrow keys move a row" on a `Movable` tree, else none.
- The engine's nodes have `description`, and `Window.announce(text, politeness)` raises one live announcement (stubs).
- AT-SPI: `posinset` is read from the row; `setsize` is read from the nearest **ancestor** that has a `set_size`, never from the row (`tests/test_atspi_tree_list.py`). So a row's sibling `set_size` is not read on Linux today.
- AccessKit's adapter is expected to give a node's `description` as the AT-SPI `Description` property, apart from the `Name`. **UNVERIFIED**: its source was not read and no test reads it yet.
- `TreeNode` can be used alone, with a `Tooltip`. A tooltip's text becomes the node's `description` only when the view declares none (`composed._wire_tooltips`).

## The choice: a description on each built row

Each built row of a `Tree` gets the description `Row {k} of {n}`: `k` is its place among all the rows that show, from 1 (disabled rows count), and `n` is how many show. `pos_in_set`, `set_size`, `level` and the name do not change.

| Way | What a reader gets | Verdict |
| --- | --- | --- |
| Description on the row | Read with the focused row, after its name, if the reader reads descriptions (**UNVERIFIED** for Orca, NVDA, VoiceOver). It can be read again on demand and is silent for those who turned descriptions off. | **Chosen.** |
| Description or help text on the tree node | Heard on entering the tree: it can say how many rows there are, not which one has the focus. | Not enough alone. |
| In the row's name ("Plan.txt, row 4 of 40") | Always read. It puts changing numbers into the name, which apps, tests and voice control use to find a row. | Rejected. |
| A live announcement on each focus move | Competes with the focus speech (either may cut the other off), cannot be read again, and repeats while a key is held. | Rejected. |
| `set_size` = N on the tree node | A reader would pair it with the sibling `posinset` and say a wrong "2 of 40". | Rejected. |

### API

One parameter on `Tree`, and one on `TreeNode` that the tree fills in:

```text
Tree     { Row_Position: false }   # true: each row is described "Row k of N"
TreeNode { Position_Text: "" }     # the row's description; empty: none
```

`Position_Text` must add no `description` when empty, so that a tooltip on a `TreeNode` used alone still describes it. A plain `Description: <| None |>` in the view would count as declared and stop that
(`"description" not in inst.a11y`), so the build sets the property only when there is text, or the tooltip wiring learns to treat an empty one as none. A test covers the tooltip case.

### Words

`T('Row {k} of {n}', k=..., n=...)`, a new msgid in the toolkit's catalog. No plural form: both numbers are places, not a count of things. Translators may reorder `{k}` and `{n}`. Digits are written as they are (no grouping
or locale digits), as in the move announcements. **UNVERIFIED**: that a view's `T()` passes named values as `tess_ui.i18n.T` does from Python; if not, a `tel` function makes the text.

### Cost and windowing

`k` and `n` come from `_tree_rows`, never from nodes. `_tree_window` adds two numbers to each row it returns, so a windowed tree of 10000 rows computes some 60 texts. A row that comes into view gets its text when it is built, and
the focused row stays built (`keep`). Opening or closing a branch changes `n`, so every **built** row's text changes: the rows in view when windowed, all of them with `Virtual: false` (the case to measure when building). No new
pass over the rows is added.

A reader may speak the focused row again when its description changes (on Right or Left). **UNVERIFIED**.

### Right to left, `TreeTable`

Right to left changes nothing: the text follows the catalog and the numbers follow the row order. `TreeTable` keeps its behavior: rows say their sibling place, and this note adds nothing to it. If the hand check finds the text useful,
the same parameter could be added there later.

## Tests (CI, no window)

- A new `tests/test_tree_row_count.py`, listed in `.forgejo/workflows/ci.yml`: the description of rows in a small and a windowed tree, after opening and closing a branch, after `End` on a row that was not built, off by default,
  `pos_in_set` and `set_size` unchanged, a tooltip on a lone `TreeNode` still describing it, and a translated catalog.
- `tests/test_atspi_tree_list.py` (the CI job with a private accessibility bus): read the `Description` property of the rows. `tests/atspi_env.py` needs a `description()` beside `name()`.
- Cost, if a budget is wanted: `tests.helpers.timed_against_workload`, as `tests/test_tree_perf.py` does.

## Docs

`tools/component_docs.yaml` (then `docs/components/trees.md`), the view's parameter docs and the generated schema, `docs/changelog.md`, and this note's status.

## Engine requests

None is needed to build this. Related and already known: AccessKit's AT-SPI adapter reads neither a row's own `set_size` nor its `level`. Those are what would let a reader say the sibling place and the depth on Linux; this note does
not depend on them.

## Open questions

1. **On by default?** Recommended: **off** (`Row_Position: false`). With it on, a reader that speaks descriptions says two places on every arrow press ("2 of 7", "Row 14 of 40"). Turn it on by default only after a hand check says it helps.
2. **Only for windowed trees?** Recommended: no. One rule for every tree; the app chooses with the parameter.
3. **Say the number of rows on the tree node too?** Recommended: no. Its description already carries the `Movable` hint, and the row text gives `N`.
4. **Disabled rows in the count?** Recommended: yes. They show, and the arrows' skipping them does not change where a row is.
5. **`TreeTable` as well?** Recommended: not now; its grid already has a row structure a reader can walk.

## Hand check (before changing the default)

With Orca: whether the description is spoken on each arrow move, after the name; that it is not cut off or said twice; what is said on Right and Left; and the same for a windowed tree after `End`.
