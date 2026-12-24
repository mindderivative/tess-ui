"""`FormSummary`: empty until a failed submit, then a heading and a link for each error that takes the person to the field; each failed submit is announced once."""

import pytest

from tess_ui import App, Signal, ViewModel, form_summary
from tess_ui.forms import Field, Form, required

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 900 }
  Children {
    FormSummary { Name: summary, Form: <| form |>, Take_Focus: <| take |>, Picked: <| wanted |>, On_Reveal: "shown = True" }
    TextField { Name: a, Label: Email, Text: <| form.email.value |> }
    Checkbox { Name: b, Label: Agree, Checked: <| form.agree.value |> }
    If <| shown |> {
      TextField { Name: c, Label: City, Text: <| form.city.value |> }
    }
  }
}
"""


def ticked(value, form):
    return None if value else "Tick the box"


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("email", label="Email", validators=[required()]), Field("agree", False, validators=[ticked], label="Terms"),
                          Field("city", label="City", validators=[required()])])
        self.take = Signal(False)
        self.shown = Signal(False)
        self.wanted = Signal("")


@pytest.fixture
def opened(tmp_path, monkeypatch):
    said = []
    monkeypatch.setattr(form_summary, "announce", lambda view, text: said.append(text))
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=500, height=900)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    frames(view)
    return view, view.handle.viewmodel, said


def frames(view):
    for _ in range(6):
        view.window.advance(16)


def submit(view, vm):
    vm.form.submit(lambda values: None)
    frames(view)


def links(view):
    return [node for node in view._built.outer.values() if node.get("role") == "link"]


def focused(view):
    return [key for key, node in view._built.nodes.items() if node.get("focused") is True]


def press(view, label):
    node = next(node for node in links(view) if node.get("label") == label)
    node.focus()
    view.window.simulate("key_down", key="enter")
    frames(view)


def test_it_is_empty_until_a_submit_was_tried(opened):
    view, vm, said = opened
    vm.form.touch_all()
    frames(view)
    assert links(view) == [] and said == []


def test_a_failed_submit_lists_the_errors_and_says_so_once(opened):
    view, vm, said = opened
    submit(view, vm)
    assert [node.get("label") for node in links(view)] == ["Email: This field is required", "Terms: Tick the box", "City: This field is required"]
    assert said == ["There is a problem, 3 errors"]
    vm.form.email.value.set("a@b")
    frames(view)
    assert len(links(view)) == 2 and len(said) == 1  # a fixed field leaves the list, which is not said again
    submit(view, vm)
    assert said[1:] == ["There is a problem, 2 errors"]


def test_an_entry_moves_the_focus_to_its_field(opened):
    view, vm, _ = opened
    submit(view, vm)
    press(view, "Terms: Tick the box")
    assert focused(view) == ["root.b"]
    press(view, "Email: This field is required")
    assert focused(view) == ["root.a.box.body.input"]


def test_an_entry_for_a_field_that_is_not_shown_asks_to_reveal_it_first(opened):
    view, vm, _ = opened
    submit(view, vm)
    press(view, "City: This field is required")
    assert vm.wanted.get() == "city" and vm.shown.get() is True
    assert focused(view) == ["root.c.box.body.input"]


def test_take_focus_moves_the_focus_to_the_heading(opened):
    view, vm, _ = opened
    submit(view, vm)
    assert focused(view) == []
    vm.take.set(True)
    frames(view)
    submit(view, vm)
    assert focused(view) == ["root.summary.panel.head.title"]


def test_rejected_counts_only_the_failed_submits(opened):
    view, vm, _ = opened
    submit(view, vm)
    submit(view, vm)
    assert vm.form.rejected.get() == 2
    vm.form.email.value.set("a@b")
    vm.form.agree.value.set(True)
    vm.form.city.value.set("Oslo")
    submit(view, vm)
    assert vm.form.rejected.get() == 2 and links(view) == []
