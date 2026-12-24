"""The small tess-ui application that `test_atspi_tree_list.py` runs on a private compositor and reads through AT-SPI.

`build(scenario, root)` makes the `App` and says which node holds the keyboard focus at the start: it is used by the live
test (`python tests/atspi_app.py <scenario> <folder>` runs it with `App.run()`) and by the headless tests, which read the
very same nodes without a compositor. Four scenarios:

- `tree`: a `Tree` named Files, with nested rows, one of them chosen, the first branch open.
- `lists`: two selectable lists built from `tess_ui.widgets`: Files (`selectable="multiple"`, two rows chosen) and Fruit
  (`selectable="single"`, one row chosen).
- `autocomplete`: an `Autocomplete` (a field that keeps the keyboard focus while a row of its list is the active one).
- `tooltip`: a button whose tooltip is bound and one whose tooltip is translated, and the two buttons that change them: `Cycle` (the bound text: words, then
  empty, words, `None`, words, whitespace, words) and `Language` (a locale whose translation of the word is blank, and back).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tess_ui import App, Signal, ViewModel, i18n
from tess_ui.i18n_tools import write_mo

HEADER = "---\nTDL: 0.2\nName: main\n---\n"

#: The rows of the tree, as `(value, label)`, and how they nest: Documents holds Letter and Reports (which holds Q1 and Q2),
#: Pictures holds Holiday, Readme is a leaf.
TREE_NODES = """Nodes {
  Item {
    Value: docs
    Label: Documents
    Children {
      Item { Value: a, Label: Letter }
      Item { Value: b, Label: Reports, Children { Item { Value: q, Label: Q1 } Item { Value: r, Label: Q2 } } }
    }
  }
  Item { Value: pics, Label: Pictures, Children { Item { Value: p, Label: Holiday } } }
  Item { Value: readme, Label: Readme }
}"""
TREE_VIEW = f"""Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 480, Height: 640 }}
  Children {{
    Tree {{
      Name: t
      Label: Files
      {TREE_NODES}
      Expanded: <| open |>
      Selected: <| sel |>
      Row_Position: true
    }}
  }}
}}
"""

FRUIT = ["Apple", "Avocado", "Banana", "Cherry", "Date", "Elder", "Fig", "Grape"]
OPTIONS = "[" + ", ".join(f"{{'value': '{name.lower()}', 'label': '{name}'}}" for name in FRUIT) + "]"
AUTOCOMPLETE_VIEW = f"""Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 480, Height: 640, Gap: 8 }}
  Children {{
    Autocomplete {{ Name: ac, Label: Fruit, Value: banana, Options: <| {OPTIONS} |> }}
  }}
}}
"""

#: The rows of the two lists.
FILES = ["Apple", "Banana", "Blueberry", "Cherry"]
COLORS = ["Red", "Green", "Blue"]


class TreeModel(ViewModel):
    views = "main"

    def __init__(self) -> None:
        super().__init__()
        self.open = Signal(["docs"])
        self.sel = Signal("a")


class AutocompleteModel(ViewModel):
    views = "main"


TOOLTIP_VIEW = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 480, Height: 640, Gap: 48 }
  Children {
    Button { Name: cycle, Label: Cycle, Handlers { On_Click { Call { Action: "cycle" } } } }
    Button { Name: language, Label: Language, Handlers { On_Click { Call { Action: "language" } } } }
    Button { Name: bound, Label: Bound, Tooltip: <| hint |> }
    Button { Name: translated, Label: Translated, Tooltip: <| T('Hint') |> }
  }
}
"""
#: What the bound tooltip reads after each press of `Cycle`.
HINTS = ["", "Hint", None, "Hint", "   ", "Hint"]


class TooltipModel(ViewModel):
    views = "main"

    def __init__(self) -> None:
        super().__init__()
        self.hint = Signal("Hint")
        self.presses = 0
        self.app: App | None = None

    def cycle(self) -> None:
        self.hint.set(HINTS[self.presses % len(HINTS)])
        self.presses += 1

    def language(self) -> None:
        assert self.app is not None
        self.app.set_locale("en" if i18n.translator.locale.get() == "de" else "de")


def _walk(node: Any):
    yield node
    for child in node.children():
        yield from _walk(child)


def row(app: App, role: str, label: str) -> Any:
    """The node of `role` whose accessible name is `label` (found as a reader finds it, never by an id)."""
    return next(n for n in _walk(app.window.root) if n.get("role") == role and n.get("label") == label)


def _project(root: Path, view: str) -> None:
    (root / "Views").mkdir(parents=True, exist_ok=True)
    (root / "Views" / "Main_View.tdl").write_text(HEADER + view, encoding="utf-8")


def _opened(root: Path, view: str, model: type[ViewModel], **options: Any) -> tuple[App, Any]:
    _project(root, view)
    app = App(root=root, width=480, height=640, title="atspi", **options)
    app.bind(model)
    opened = app.open_view("Main")
    app.show("main")
    return app, opened


def build(scenario: str, root: Path) -> tuple[App, Any, Callable[[], None]]:
    """The app of `scenario`, its opened view (`None` for `lists`, which has no view) and the function that gives its first row (its
    field, its first button) the keyboard focus."""
    if scenario == "tooltip":
        app, view = _opened(root, TOOLTIP_VIEW, TooltipModel, locale="en")
        write_mo(root / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", {"Hint": " \n "})
        i18n.translator.add_catalog_dir("tess_ui", root / "locale")  # after the App, which starts the translator over
        app.bindings.viewmodel_for("main").app = app
        return app, view, lambda: row(app, "button", "Cycle").focus()
    if scenario == "tree":
        app, view = _opened(root, TREE_VIEW, TreeModel)
        return app, view, lambda: row(app, "treeitem", "Letter").focus()
    if scenario == "autocomplete":
        app, view = _opened(root, AUTOCOMPLETE_VIEW, AutocompleteModel, density="compact")
        return app, view, lambda: next(n for n in _walk(app.window.root) if n.get("role") == "textbox").focus()
    if scenario == "lists":
        from tess_ui.widgets import list_, list_item

        app = App(width=480, height=640, title="atspi")
        window = app.window
        window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, align_items="flex_start", flex_direction="vertical")
        files = [list_item(window, text) for text in FILES]
        list_(window, files, 360.0, selectable="multiple", selected=[0, 2], label="Files")
        colors = [list_item(window, text) for text in COLORS]
        list_(window, colors, 360.0, selectable="single", selected=1, label="Colors")
        return app, None, lambda: files[0].node.focus()
    raise ValueError(f"no scenario {scenario!r}")


def main(scenario: str, root: str) -> None:  # pragma: no cover - runs in the child process of the live test
    app, _, focus = build(scenario, Path(root))
    window = app.window

    def start() -> None:
        focus()
        print(json.dumps({"kind": "ready"}), flush=True)

    window.after(400, start)
    app.run()


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv[1], sys.argv[2])
