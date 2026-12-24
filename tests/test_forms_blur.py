"""A text field bound to a form field's `value` calls `touch()` itself when it loses the focus, and `form.<name>.value` is a two-way binding."""

from tess_ui import App, Signal, ViewModel
from tess_ui.forms import Field, Form, required

VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 600 }
  Children {
    TextField { Name: email, Label: Email, Text: <| form.email.value |>, Error: <| form.email.error |> }
    TextField { Name: nick, Label: Nick, Text: <| nick |>, Suggestions: ["alpha", "alps"] }
    Checkbox { Name: agree, Label: Agree, Checked: <| form.agree.value |> }
    TextField { Name: plain, Label: Plain, Text: <| title |> }
    If <| shown |> {
      TextField { Name: extra, Label: Extra, Text: <| form.extra.value |> }
    }
  }
}
"""


class VM(ViewModel):
    views = ["main"]

    def __init__(self):
        super().__init__()
        self.form = Form([Field("email", validators=[required()]), Field("nick", validators=[required()]),
                          Field("agree", False), Field("extra", validators=[required()])])
        self.nick = self.form.nick.value  # the same Signal under a bare name
        self.title = Signal("")
        self.shown = Signal(True)


def opened(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path, width=500, height=600)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    frames(view)
    return view, view.handle.viewmodel


def frames(view):
    for _ in range(6):
        view.window.advance(16)


def input_of(view, name):
    return view._built.nodes[f"root.{name}.box.body.input"]


def focus(view, name):
    input_of(view, name).focus()
    frames(view)


def type_into(view, name, text):
    focus(view, name)
    view.window.simulate("input", text=text)
    frames(view)


def test_typing_into_a_field_bound_by_its_path_writes_the_form(tmp_path):
    view, vm = opened(tmp_path)
    type_into(view, "email", "a@b")
    assert vm.form.email.value.get() == "a@b"
    vm.form.email.value.set("c@d")
    assert input_of(view, "email").get("text") == "c@d"


def test_leaving_a_field_shows_its_error(tmp_path):
    view, vm = opened(tmp_path)
    focus(view, "email")
    assert not vm.form.email.touched.get()
    assert vm.form.email.error.get() == ""
    focus(view, "plain")
    assert vm.form.email.touched.get()
    assert vm.form.email.error.get() == "This field is required"


def test_a_field_bound_by_a_bare_name_is_touched_too(tmp_path):
    view, vm = opened(tmp_path)
    type_into(view, "nick", "al")  # the suggestions menu opens: typing is not leaving
    assert not vm.form.nick.touched.get()
    focus(view, "plain")
    assert vm.form.nick.touched.get()


def test_a_field_removed_while_focused_is_not_touched(tmp_path):
    view, vm = opened(tmp_path)
    focus(view, "extra")
    vm.shown.set(False)
    frames(view)
    assert not vm.form.extra.touched.get()


def test_another_control_bound_by_the_path_is_two_way(tmp_path):
    view, vm = opened(tmp_path)
    view._built.nodes["root.agree"].focus()
    view.window.simulate("key_down", key="space")
    frames(view)
    assert vm.form.agree.value.get() is True
