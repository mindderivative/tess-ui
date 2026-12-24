"""A control bound to a form field's value touches the field when the focus leaves the whole of it, its popups included: not only a text field."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.forms import Field, Form

PAIR = """---
TDL: 0.2
Name: Pair
---
Container {
  Params {
    First { Type: str, Default: "", Model: true }
    Second { Type: str, Default: "", Model: true }
  }
  Style { Flex_Direction: vertical, Width: 300, Height: 140 }
  Children {
    TextField { Name: one, Label: One, Text: <| first |> }
    TextField { Name: two, Label: Two, Text: <| second |> }
  }
}
"""

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 2000 }
  Children {
    Checkbox { Name: agree, Label: Agree, Checked: <| form.agree.value |> }
    Autocomplete { Name: fruit, Label: Fruit, Value: <| form.fruit.value |>, Options: <| [{'value': 'a', 'label': 'Apple'}, {'value': 'b', 'label': 'Banana'}] |> }
    ChoicePicker { Name: size, Value: <| form.size.value |>, Options: <| [{'value': 's', 'label': 'Small'}, {'value': 'l', 'label': 'Large'}] |> }
    SegmentedButton { Name: plan, Selected: <| form.plan.value |>, Options: <| [{'value': 'a', 'label': 'Basic'}, {'value': 'b', 'label': 'Full'}] |> }
    Pair { Name: pair, First: <| form.first.value |>, Second: <| form.second.value |> }
    DatePicker { Name: day, Date: <| form.day.value |>, Open: <| picking |> }
    DateRangePicker { Name: span, Start: <| form.start.value |>, End: <| form.end.value |> }
    TimeInput { Name: clock, Hour: <| form.hour.value |>, Minute: <| form.minute.value |> }
    SpinBoxField { Name: count, Label: Count, Value: <| form.count.value |> }
    Switch { Name: news, Label: News, Selected: <| form.news.value |> }
    Slider { Name: level, Label: Level, Value: <| form.level.value |> }
    Button { Name: away, Label: Away }
  }
}
"""


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("agree", False), Field("fruit"), Field("size"), Field("plan", "a"), Field("first"), Field("second"),
                          Field("day"), Field("start"), Field("end"), Field("hour", 0), Field("minute", 0), Field("count", 0.0), Field("news", False), Field("level", 0.0)])
        self.picking = Signal(False)


@pytest.fixture
def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Pair_View.tdl").write_text(PAIR)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=500, height=2000)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    frames(view)
    return view, view.handle.viewmodel


def frames(view):
    for _ in range(8):
        view.window.advance(16)


def focused(view):
    return [key for key, node in view._built.nodes.items() if node.get("focused") is True]


def key(view, name):
    view.window.simulate("key_down", key=name)
    frames(view)


def leave(view):
    view._built.nodes["root.away"].focus()
    frames(view)


def touched(vm):
    return [field.name for field in vm.form if field.touched.get()]


@pytest.mark.parametrize("name", ["agree", "fruit", "size", "plan", "news", "level", "count"])
def test_leaving_a_control_touches_its_field(opened, name):
    view, vm = opened
    assert vm.form.focus_field(name) is True
    frames(view)
    assert touched(vm) == []
    leave(view)
    assert touched(vm) == [name]


def test_moving_between_the_parts_of_a_spin_box_is_not_leaving(opened):
    view, vm = opened
    assert vm.form.focus_field("count") is True
    frames(view)
    key(view, "tab")
    assert touched(vm) == []
    leave(view)
    assert touched(vm) == ["count"]


def test_moving_into_a_popup_is_not_leaving(opened):
    view, vm = opened
    vm.form.focus_field("size")
    frames(view)
    key(view, "arrow_down")  # opens the menu, and the focus goes to a row of it
    assert focused(view) and focused(view) != ["root.size.button"]
    assert touched(vm) == []
    key(view, "escape")
    assert focused(view) == ["root.size.button"] and touched(vm) == []
    leave(view)
    assert touched(vm) == ["size"]


def test_typing_and_arrows_in_an_autocomplete_are_not_leaving(opened):
    view, vm = opened
    vm.form.focus_field("fruit")
    frames(view)
    view.window.simulate("input", text="a")
    frames(view)
    key(view, "arrow_down")
    assert touched(vm) == []
    leave(view)
    assert touched(vm) == ["fruit"]


def test_moving_inside_a_group_is_not_leaving(opened):
    view, vm = opened
    vm.form.focus_field("plan")
    frames(view)
    first = focused(view)
    key(view, "arrow_right")
    assert focused(view) != first and touched(vm) == []


@pytest.mark.parametrize("name, fields", [("span", ["start", "end"]), ("clock", ["hour", "minute"])])
def test_a_date_or_time_control_is_touched_only_when_all_of_it_is_left(opened, name, fields):
    view, vm = opened
    inside = [key for key, node in view._built.nodes.items() if key.startswith(f"root.{name}.") and node.get("focusable")]
    assert len(inside) > 1, inside  # it has several places for the focus
    for part in inside[:2]:
        view._built.nodes[part].focus()
        frames(view)
        assert touched(vm) == [], part
    leave(view)
    assert sorted(touched(vm)) == sorted(fields)


def test_a_date_dialog_is_left_when_it_closes(opened):
    view, vm = opened
    vm.picking.set(True)
    frames(view)
    assert focused(view)  # the dialog takes the focus
    key(view, "tab")
    assert touched(vm) == []
    vm.picking.set(False)
    frames(view)
    assert touched(vm) == ["day"]


def test_a_component_with_two_fields_touches_each_as_it_is_left(opened):
    view, vm = opened
    vm.form.focus_field("first")
    frames(view)
    vm.form.focus_field("second")
    frames(view)
    assert touched(vm) == ["first"]
    leave(view)
    assert touched(vm) == ["first", "second"]
