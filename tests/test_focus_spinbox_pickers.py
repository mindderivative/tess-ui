"""`focus(name)` and its relatives reach the input of a `SpinBoxField`, and a popup that had the focus and closes leaves its control, so that the control's fields are touched."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.forms import Field, Form

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 600, Height: 900 }
  Children {
    TimePicker { Name: at, Hour: <| form.hour.value |>, Minute: <| form.minute.value |>, Open: <| timing |> }
    ColourPicker { Name: tint, Popup: true, Value: <| form.color.value |>, Open: <| tinting |> }
    SpinBoxField { Name: count, Label: Count, Value: <| form.count.value |> }
    Button { Name: away, Label: Away }
  }
}
"""


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("hour", 0), Field("minute", 0), Field("color", "#000000"), Field("count", 0.0)])
        self.timing = Signal(False)
        self.tinting = Signal(False)


@pytest.fixture
def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=600, height=900)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    frames(view)
    return view, view.handle.viewmodel


def frames(view):
    for _ in range(10):
        view.window.advance(16)


def key(view, name):
    view.window.simulate("key_down", key=name)
    frames(view)


def away(view):
    view._built.nodes["root.away"].focus()
    frames(view)


def focused_in(view, root):
    nodes, found = [root], []
    while nodes:
        node = nodes.pop()
        nodes.extend(node.children())
        if node.get("focused") is True:
            found.append(node.get("role"))
    return found


def touched(vm):
    return [field.name for field in vm.form if field.touched.get()]


@pytest.mark.parametrize("how", ["focus", "focus_name", "focus_first"])
def test_the_focus_goes_to_the_input_of_a_spin_box_field(opened, how):
    view, _ = opened
    away(view)
    if how == "focus_name":
        assert view.focus_name("count") is True
    else:
        getattr(view, how)(None, "count")
    frames(view)
    assert focused_in(view, view._built.outer["root.count"]) == ["spinbutton"]


@pytest.mark.parametrize("signal, fields", [("timing", ["hour", "minute"]), ("tinting", ["color"])])
@pytest.mark.parametrize("close", ["escape", "open_false"])
def test_closing_a_popup_that_gives_the_focus_back_touches_its_fields(opened, signal, fields, close):
    view, vm = opened
    away(view)  # where the focus returns to
    getattr(vm, signal).set(True)
    frames(view)
    key(view, "tab")
    assert touched(vm) == []
    if close == "escape":
        key(view, "escape")
    else:
        getattr(vm, signal).set(False)
        frames(view)
    if close == "escape":
        assert view._built.nodes["root.away"].get("focused") is True
    assert touched(vm) == fields


def test_closing_a_popup_back_to_its_own_trigger_is_not_leaving(opened):
    view, vm = opened
    view._built.nodes["root.tint.trigger"].focus()
    frames(view)
    key(view, "enter")
    assert vm.tinting.get() is True
    key(view, "escape")
    assert view._built.nodes["root.tint.trigger"].get("focused") is True and touched(vm) == []
    away(view)
    assert touched(vm) == ["color"]


def test_leaving_the_trigger_of_a_popup_picker_touches_its_field(opened):
    view, vm = opened
    view._built.nodes["root.tint.trigger"].focus()
    frames(view)
    away(view)
    assert touched(vm) == ["color"]
