"""A control bound to a form field's `value` registers with the field, so `form.focus_field(name)` reaches it in any view, whatever it is called."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.forms import Field, Form, required

CARD = """---
TDL: 0.2
Name: Card
---
Container {
  Params {
    Text { Type: str, Default: "", Model: true }
  }
  Style { Flex_Direction: vertical, Width: 200, Height: 120 }
  Children {
    Checkbox { Name: other, Label: Other }
    TextField { Name: inner, Label: Inner, Text: <| text |> }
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
    TextField { Name: a, Label: Email, Text: <| form.email.value |> }
    Autocomplete { Name: b, Label: Fruit, Value: <| form.fruit.value |>, Options: <| [{'value': 'a', 'label': 'Apple'}] |> }
    ChoicePicker { Name: c, Value: <| form.size.value |>, Options: <| [{'value': 's', 'label': 'Small'}] |> }
    Card { Name: d, Text: <| form.note.value |> }
    Checkbox { Name: e, Label: Agree, Checked: <| form.agree.value |> }
    If <| shown |> {
      TextField { Name: f, Label: Extra, Text: <| form.extra.value |> }
    }
    Button { Name: go, Label: Go, Handlers { On_Click: "focus_field(form, target)" } }
  }
}
"""


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("email", validators=[required()]), Field("fruit"), Field("size"), Field("note"), Field("agree", False), Field("extra"),
                          Field("elsewhere")])
        self.target = Signal("")
        self.shown = Signal(True)


def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Card_View.tdl").write_text(CARD)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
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


@pytest.mark.parametrize("name, landed", [
    ("email", "root.a.box.body.input"),
    ("fruit", "root.b.field_box.field.box.body.input"),  # the value is held away from the input
    ("size", "root.c.button"),
    ("note", "root.d.inner.box.body.input"),  # a component of the app's own: the control inside that binds the value, not the first one
    ("agree", "root.e"),
])
def test_focus_field_reaches_the_control_bound_to_the_field(tmp_path, name, landed):
    view, vm = opened(tmp_path)
    assert vm.form.focus_field(name) is True
    frames(view)
    assert focused(view) == [landed]


def test_the_action_does_the_same_from_a_handler(tmp_path):
    view, vm = opened(tmp_path)
    vm.target.set("email")
    view._built.nodes["root.go"].focus()
    view.window.simulate("key_down", key="enter")
    frames(view)
    assert focused(view) == ["root.a.box.body.input"]


def test_a_field_with_no_control_on_screen_is_not_focused(tmp_path):
    view, vm = opened(tmp_path)
    assert vm.form.focus_field("elsewhere") is False
    vm.shown.set(False)
    frames(view)
    assert vm.form.focus_field("extra") is False and vm.form.extra._controls == {}
    vm.shown.set(True)
    frames(view)
    assert vm.form.focus_field("extra") is True
    view.node("root").set(visible=False)
    assert vm.form.focus_field("email") is False


def test_focus_first_invalid_needs_no_view(tmp_path):
    view, vm = opened(tmp_path)
    assert vm.form.focus_first_invalid() is True
    frames(view)
    assert focused(view) == ["root.a.box.body.input"]


def test_closing_the_view_takes_its_controls_out_of_the_form(tmp_path):
    view, vm = opened(tmp_path)
    assert all(field._controls for field in vm.form if field.name != "elsewhere")
    view.close()
    assert not any(field._controls for field in vm.form)
    assert vm.form.focus_field("email") is False
