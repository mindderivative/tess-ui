"""`focus(name)` in a handler reaches a composed control (a text field, a picker, a component of the app's own), which takes the focus at a node inside it."""

from pathlib import Path

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.forms import Field, Form, required

CARD = """---
TDL: 0.2
Name: Card
---
Container {
  Style { Flex_Direction: vertical, Width: 200, Height: 60 }
  Children {
    TextField { Name: inner, Label: Inner }
  }
}
"""

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 900 }
  Children {
SUMMARY
    TextField { Name: email, Label: Email, Text: <| form.email.value |> }
    Autocomplete { Name: fruit, Label: Fruit, Options: <| [{'value': 'a', 'label': 'Apple'}] |> }
    ChoicePicker { Name: size, Options: <| [{'value': 's', 'label': 'Small'}] |> }
    Card { Name: card }
    Checkbox { Name: agree, Label: Agree }
    TextField { Name: city, Label: City, Text: <| city |>, Suggestions: ["alpha", "alps"] }
    Container { Name: words, Style { Width: 20, Height: 20 } }
    Button { Name: go, Label: Go, Handlers { On_Click: "focus(target)" } }
  }
}
"""

# the summary is the block the Forms page shows, so that the page keeps loading and working
GUIDE = (Path(__file__).resolve().parent.parent / "docs" / "guide" / "forms.md").read_text(encoding="utf-8")
BLOCKS = GUIDE.split("## An error summary and the focus", 1)[1].split("```text\n")[1:]
SUMMARY = next(block.split("```", 1)[0] for block in BLOCKS if block.startswith("If "))  # the list written by hand


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("email", label="Email", validators=[required()])])
        self.target = Signal("")
        self.city = Signal("al")  # it has matching suggestions, in a menu under the field


def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Card_View.tdl").write_text(CARD)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW.replace("SUMMARY\n", SUMMARY))
    app = App(root=tmp_path, width=500, height=900)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    frames(view)
    return view, view.handle.viewmodel


def frames(view):
    for _ in range(6):
        view.window.advance(16)


def focused(view):
    return [key for key, node in view._built.nodes.items() if node.get("focused") is True]


def press(view, node):
    node.focus()
    view.window.simulate("key_down", key="enter")
    frames(view)


@pytest.mark.parametrize("name, landed", [
    ("email", "root.email.box.body.input"),
    ("city", "root.city.box.body.input"),  # not a row of its suggestions menu
    ("fruit", "root.fruit.field_box.field.box.body.input"),
    ("size", "root.size.button"),
    ("card", "root.card.inner.box.body.input"),
    ("agree", "root.agree"),
])
def test_focus_by_name_reaches_the_control(tmp_path, name, landed):
    view, vm = opened(tmp_path)
    vm.target.set(name)
    press(view, view._built.nodes["root.go"])
    assert focused(view) == [landed]


def test_an_entry_of_a_hand_written_error_summary_reaches_its_field(tmp_path):
    view, vm = opened(tmp_path)
    vm.form.touch_all()
    frames(view)
    entry = next(node for node in view._built.outer.values() if node.get("role") == "link" and node.get("focusable"))
    press(view, entry)
    assert focused(view) == ["root.email.box.body.input"]
    view.window.simulate("input", text="a@b")
    frames(view)
    assert vm.form.email.value.get() == "a@b"


def test_a_node_with_nothing_focusable_in_it_takes_the_focus_itself(tmp_path):
    view, vm = opened(tmp_path)
    vm.target.set("words")
    go = view._built.nodes["root.go"]
    press(view, go)
    assert focused(view) == ["root.words"]
