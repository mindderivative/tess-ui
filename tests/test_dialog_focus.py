"""The Dialog's focus rules and geometry (AC-DLG-3, 6, 8, 16): where the focus starts, where it goes when the dialog closes, an alert that stays, the full-screen
form below 600 dp and the largest height."""

from tess_ui import App, Signal, ViewModel


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.shown = Signal(False)
        self.result = Signal("")


ACTIONS = "Actions { Item { Label: Cancel, Value: cancel } Item { Label: Discard, Value: discard } }"
FIELD = "      TextField { Name: field, Label: Name }\n"
SWITCH = "      Switch { Name: remember, Label: Remember }\n"
TALL = "      Container { Name: tall, Style { Width: 100, Height: 1000 } }\n"


def opened(tmp_path, props="", children="", width=800, height=700):
    """A view with an `opener` button and one Dialog (`props` are TDL lines separated by `, `, `children` the TDL blocks of its content), in a `width` x `height` window."""
    lines = "\n".join(f"      {line}" for line in props.split(", ")) if props else ""
    content = f"      Children {{\n{children}      }}\n" if children else ""
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 300, Height: 300 }}
  Children {{
    Button {{ Name: opener, Label: Open }}
    Dialog {{
      Name: d
      Open: <| shown |>
      Result: <| result |>
      Headline: Discard draft?
      Text: This cannot be undone.
      {ACTIONS}
{lines}
{content}    }}
  }}
}}
""")
    app = App(root=tmp_path, width=width, height=height)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def node(view, part=""):
    return view.node("root.d" + (f".{part}" if part else ""))


def show(view, vm):
    """Focuses the opener, then opens the dialog and lets it settle."""
    view.node("root.opener").focus()
    view.window.advance(16)
    assert view.node("root.opener").get("focused") is True
    vm.shown.set(True)
    for _ in range(4):
        view.window.advance(16)


def focused(view, node_id):
    return view.node(node_id).get("focused") is True


FIELD_INPUT = "root.d.field.box.body.input"  # the node of a text field that takes the focus


def cancel(view):
    return focused(view, "root.d.panel.actions.action[cancel]")


# -- where the focus starts (AC-DLG-6) -----------------------------------------------------------------------------------------


def test_a_form_dialog_starts_on_its_first_field(tmp_path):
    view, vm = opened(tmp_path, children=FIELD + SWITCH)
    show(view, vm)
    assert focused(view, FIELD_INPUT) and not view.node("root.opener").get("focused")


def test_an_information_dialog_starts_on_its_first_action(tmp_path):
    view, vm = opened(tmp_path)
    show(view, vm)
    assert cancel(view) and not focused(view, "root.d.panel.actions.action[discard]")


def test_a_destructive_confirmation_starts_on_the_dismissing_action_not_the_field(tmp_path):
    view, vm = opened(tmp_path, "Destructive: true", children=FIELD)
    show(view, vm)
    assert cancel(view) and not focused(view, FIELD_INPUT)


def test_initial_focus_names_the_node_and_wins_over_the_rules(tmp_path):
    view, vm = opened(tmp_path, "Initial_Focus: remember", children=FIELD + SWITCH)
    show(view, vm)
    assert focused(view, "root.d.remember") and not focused(view, FIELD_INPUT)
    view2, vm2 = opened(tmp_path / "b", "Initial_Focus: remember, Destructive: true", children=FIELD + SWITCH)
    show(view2, vm2)
    assert focused(view2, "root.d.remember") and not cancel(view2)


def test_initial_focus_can_name_a_text_field(tmp_path):
    view, vm = opened(tmp_path, "Initial_Focus: field", children=SWITCH + FIELD)
    show(view, vm)
    assert focused(view, FIELD_INPUT) and not focused(view, "root.d.remember")


def test_an_initial_focus_that_names_nothing_falls_back_to_the_first_thing(tmp_path):
    view, vm = opened(tmp_path, "Initial_Focus: nowhere", children=FIELD)
    show(view, vm)
    assert focused(view, FIELD_INPUT)


def test_the_full_screen_form_starts_its_destructive_focus_on_the_close_button(tmp_path):
    view, vm = opened(tmp_path, "Fullscreen: true, Destructive: true", children=FIELD)
    show(view, vm)
    assert focused(view, "root.d.panel.bar.close")


# -- where the focus goes when it closes (AC-DLG-8, 16) ------------------------------------------------------------------------


def test_escape_returns_the_focus_to_the_opener_in_one_frame(tmp_path):
    view, vm = opened(tmp_path, children=FIELD)
    show(view, vm)
    view.window.simulate("key_down", key="escape")
    view.window.advance(16)
    assert vm.shown.get() is False and vm.result.get() == "" and focused(view, "root.opener")


def test_a_press_on_the_scrim_returns_the_focus_to_the_opener(tmp_path):
    view, vm = opened(tmp_path)
    show(view, vm)
    view.window.simulate("pointer_down", x=5, y=5)
    view.window.advance(16)
    assert vm.shown.get() is False and focused(view, "root.opener")


def test_an_action_returns_the_focus_to_the_opener_and_reports_its_value(tmp_path):
    view, vm = opened(tmp_path)
    show(view, vm)
    view.window.simulate("click", node=node(view, "panel.actions.action[discard]"))
    view.window.advance(16)
    assert vm.result.get() == "discard" and vm.shown.get() is False and focused(view, "root.opener")


def test_an_alert_dialog_stays_open_on_escape_and_a_scrim_press_and_keeps_the_focus_inside(tmp_path):
    view, vm = opened(tmp_path, "Dismissible: false", children=FIELD)
    show(view, vm)
    view.window.simulate("key_down", key="escape")
    view.window.simulate("pointer_down", x=5, y=5)
    view.window.advance(16)
    assert vm.shown.get() is True and focused(view, FIELD_INPUT) and not focused(view, "root.opener")
    view.window.simulate("click", node=node(view, "panel.actions.action[cancel]"))
    view.window.advance(16)
    assert vm.shown.get() is False and vm.result.get() == "cancel" and focused(view, "root.opener")


def test_the_full_screen_close_button_returns_the_focus_to_the_opener(tmp_path):
    view, vm = opened(tmp_path, "Fullscreen: true")
    show(view, vm)
    view.window.simulate("click", node=node(view, "panel.bar.close"))
    view.window.advance(16)
    assert vm.shown.get() is False and focused(view, "root.opener")


# -- geometry (AC-DLG-3) -------------------------------------------------------------------------------------------------------


def test_below_600_wide_the_dialog_is_the_full_screen_form_by_itself(tmp_path):
    view, vm = opened(tmp_path, width=500, height=700)
    show(view, vm)
    panel = node(view, "panel")
    assert panel.get("layout_width") == 500.0 and panel.get("layout_height") == 700.0
    assert "root.d.panel.bar" in view._built.specs and "root.d.panel.actions" not in view._built.specs


def test_a_600_wide_window_keeps_the_basic_form_and_an_explicit_choice_wins(tmp_path):
    view, vm = opened(tmp_path, width=600, height=700)
    show(view, vm)
    assert node(view, "panel").get("layout_width") == 312.0 and "root.d.panel.actions" in view._built.specs
    view2, vm2 = opened(tmp_path / "b", "Fullscreen: false", width=500, height=700)
    show(view2, vm2)
    assert node(view2, "panel").get("layout_width") == 312.0 and "root.d.panel.actions" in view2._built.specs
    view3, vm3 = opened(tmp_path / "c", "Fullscreen: true", width=800, height=700)
    show(view3, vm3)
    assert node(view3, "panel").get("layout_width") == 800.0 and "root.d.panel.bar" in view3._built.specs


def test_the_container_stays_24_from_the_window_edges(tmp_path):
    view, vm = opened(tmp_path, "Fullscreen: false, Width: 560", width=360, height=700)
    show(view, vm)
    panel = node(view, "panel")
    assert panel.get("layout_width") == 312.0
    assert panel.get("layout_x") >= 24.0 and panel.get("layout_x") + panel.get("layout_width") <= 360.0 - 24.0


def test_the_largest_height_is_560_in_a_tall_window_and_48_less_than_the_window_in_a_short_one(tmp_path):
    view, vm = opened(tmp_path, children=TALL, width=800, height=900)
    show(view, vm)
    assert abs(node(view, "panel").get("layout_height") - 560.0) <= 0.5
    view2, vm2 = opened(tmp_path / "b", children=TALL, width=800, height=400)
    show(view2, vm2)
    assert abs(node(view2, "panel").get("layout_height") - 352.0) <= 0.5
    assert view2._built.outer["root.d.panel.content"].get("layout_height") < 352.0  # the content (its viewport) is what gave way
    assert "root.d.panel.actions" in view2._built.specs


def test_a_given_max_height_still_caps_the_content(tmp_path):
    view, vm = opened(tmp_path, "Max_Height: 100", children=TALL, width=800, height=900)
    show(view, vm)
    assert view._built.outer["root.d.panel.content"].get("layout_height") == 100.0
