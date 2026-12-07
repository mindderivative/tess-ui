"""Stepper (UX spec Stepper, AC-STP-*): a marker, a label and a state for each step of an ordered sequence, horizontal or vertical, with a compact form.

The rules (`tess_ui.stepper`) are tested on known widths (8 dp a character); the view is tested with the engine's own measuring, against the same rules.
"""

import pytest

from tess_ui import App, Signal, ViewModel, stepper, tokens
from tess_ui.shipped import shipped_views

# -- the rules, on known widths --------------------------------------------------------------------------------------------------


class Eight:
    """A window that measures every character at 8 dp, so each width in these tests is a number worked out by hand."""

    def measure_text(self, text, **_):
        return (8.0 * len(text), 16.0)


@pytest.fixture(autouse=True)
def measuring():
    stepper._cache.clear()
    saved = stepper._window
    stepper._window = Eight()
    yield
    stepper._window = saved
    stepper._cache.clear()


def named(*labels, **extra):
    return [{"label": label, **extra} for label in labels]


THREE = named("Account", "Network", "Reviews")  # a label of 7 characters is 56 dp: a step is 8 + 28 + 8 + 8 + 56 = 108 dp, the connectors 16 + 2 * 8 = 32 dp each
THREE_WIDTH = 3 * 108 + 2 * 32


def test_the_steps_take_the_form_the_width_allows_in_order_AC_STP_12():
    assert stepper.form(THREE, 2, "HORIZONTAL", False, THREE_WIDTH, "default") == "full"
    assert stepper.form(THREE, 2, "HORIZONTAL", False, THREE_WIDTH - 1, "default") == "current"  # labels of 56 dp are under the 72 dp floor: there is no ellipsis step for them
    assert stepper.form(THREE, 2, "HORIZONTAL", False, 1, "default") == "compact"
    forms = [stepper.form(THREE, 2, "HORIZONTAL", False, width, "default") for width in range(THREE_WIDTH + 10, 0, -1)]
    order = ["full", "ellipsis", "current", "compact"]
    assert [order.index(f) for f in forms] == sorted(order.index(f) for f in forms)  # a narrower place never shows more than a wider one
    assert {"full", "current", "compact"} <= set(forms)


def test_labels_end_with_an_ellipsis_down_to_72_dp_then_only_the_current_label_stays_AC_STP_12():
    long = named("A label of some length", "Another long label", "A third long label")  # 22, 18 and 18 characters: 176, 144 and 144 dp
    sizes = stepper._sizes("default")
    natural = [stepper._natural(s, sizes) for s in stepper.steps_of(long, 2)]
    assert natural == [176, 144, 144]
    full = stepper._horizontal_total(sizes, natural)
    assert stepper.form(long, 2, "HORIZONTAL", False, full, "default") == "full"
    rows = stepper.rows(long, 2, True, "HORIZONTAL", False, full - 1, "default")
    assert all(r["show_label"] for r in rows) and [r["text_width"] for r in rows] == [175, 144, 144]  # only the widest gives, and just enough
    assert all(r["tooltip"] == "" for r in rows[1:]) and rows[0]["tooltip"] == "A label of some length"  # the cut label has a tooltip, a whole one none
    floor = stepper._horizontal_total(sizes, [72, 72, 72])
    squeezed = stepper.rows(long, 2, True, "HORIZONTAL", False, floor, "default")
    assert [r["text_width"] for r in squeezed] == [72, 72, 72] and all(r["tooltip"] for r in squeezed)
    only = stepper.rows(long, 2, True, "HORIZONTAL", False, floor - 1, "default")  # the labels are at their floor: only the current step keeps its label
    assert [r["show_label"] for r in only] == [False, True, False]
    assert only[0]["tooltip"] == "A label of some length" and only[2]["tooltip"] == "A third long label" and only[1]["tooltip"] == ""
    assert stepper.form(long, 2, "HORIZONTAL", False, stepper._horizontal_total(sizes, [None, 144, None]) - 1, "default") == "current"  # still: the label squeezes to what is left
    assert stepper.form(long, 2, "HORIZONTAL", False, stepper._horizontal_total(sizes, [None, None, None]) + sizes["gap"] + 71, "default") == "compact"


def test_a_step_is_as_wide_whether_or_not_it_is_the_current_one_AC_STP_12():
    before = stepper.rows(THREE, 1, True, "HORIZONTAL", False, 5000, "default")
    after = stepper.rows(THREE, 3, True, "HORIZONTAL", False, 5000, "default")
    assert [r["text_width"] for r in before] == [r["text_width"] for r in after] == [56, 56, 56]  # every label is measured in the prominent weight
    seen = []
    stepper._window.measure_text = lambda text, **kw: seen.append((text, kw["font_weight"])) or (8.0 * len(text), 16.0)
    stepper._cache.clear()
    stepper.rows(named("Only", state="COMPLETED"), 1, True, "HORIZONTAL", False, 5000, "default")
    assert seen == [("Only", 700.0)]


def test_a_vertical_stepper_never_degrades_and_only_compact_forces_the_compact_form_AC_STP_12():
    for width in (1, 50, 400, 5000):
        assert stepper.form(THREE, 2, "VERTICAL", False, width, "default") == "full"
        assert stepper.form(THREE, 2, "HORIZONTAL", True, width, "default") == "compact"
    assert stepper.form(THREE, 2, "HORIZONTAL", False, 0, "default") == "full"  # not laid out yet


def test_a_vertical_label_that_does_not_fit_has_a_tooltip_AC_STP_15():
    steps = named("A fairly long step label", "Short")
    rows = stepper.rows(steps, 1, True, "VERTICAL", False, 200, "default")  # 192 dp of label, 52 of marker, gap and padding
    assert rows[0]["tooltip"] == "A fairly long step label" and rows[1]["tooltip"] == ""
    assert [r["tooltip"] for r in stepper.rows(steps, 1, True, "VERTICAL", False, 400, "default")] == ["", ""]


# -- state -------------------------------------------------------------------------------------------------------------------------

FIVE = [{"label": "Account"}, {"label": "Network"}, {"label": "Review"}, {"label": "Extras"}, {"label": "Done"}]


def states(steps, current, linear=True):
    return [(s.state, s.selectable) for s in stepper.steps_of(steps, current, linear)]


def test_the_current_step_is_current_by_current_alone_and_the_host_sets_the_rest_AC_STP_5():
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b", "state": "CURRENT"}, {"label": "c", "state": "CURRENT"}, {"label": "d"}, {"label": "e", "state": "DISABLED"}]
    assert [s.state for s in stepper.steps_of(steps, 3)] == ["COMPLETED", "NOT_STARTED", "CURRENT", "NOT_STARTED", "DISABLED"]
    assert [s.state for s in stepper.steps_of(steps, 99)][-1] == "DISABLED"  # a current past the end is the last step
    assert [s.state for s in stepper.steps_of(FIVE, 0)][0] == "CURRENT"
    assert stepper.steps_of([], 1) == []


def test_with_linear_the_steps_before_the_current_and_the_current_can_be_chosen_AC_STP_5():
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b", "state": "SKIPPED"}, {"label": "c", "state": "ERROR"}, {"label": "d"}, {"label": "e"}]
    assert [ok for _, ok in states(steps, 4)] == [True, True, True, True, False]  # completed, skipped and error before the current one, and the current one
    assert [ok for _, ok in states(steps, 1)] == [True, False, False, False, False]
    disabled = [{"label": "a"}, {"label": "b", "state": "DISABLED"}, {"label": "c"}]
    assert [ok for _, ok in states(disabled, 3)] == [True, False, True]


def test_without_linear_every_step_but_a_disabled_one_can_be_chosen_AC_STP_5():
    steps = [{"label": "a"}, {"label": "b", "state": "DISABLED"}, {"label": "c"}, {"label": "d"}]
    assert [ok for _, ok in states(steps, 1, linear=False)] == [True, False, True, True]


def test_an_error_on_the_current_step_stays_an_error_and_current_stays_the_current_one_AC_STP_11():
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b", "state": "ERROR", "error_text": "Use 1 to 65535."}]
    rows = stepper.rows(steps, 2, True, "HORIZONTAL", False, 5000, "default")
    assert (rows[1]["state"], rows[1]["current"], rows[1]["invalid"], rows[1]["description"]) == ("ERROR", True, True, "Use 1 to 65535.")
    assert rows[1]["name"] == "Step 2 of 2: b, error"  # the state word is the error, not "current"


def test_the_accessible_names_say_the_place_the_label_and_the_state_AC_STP_9():
    steps = [{"label": "Account", "state": "COMPLETED"}, {"label": "Network"}, {"label": "Review"}, {"label": "Extras", "state": "SKIPPED"}, {"label": "Done", "state": "ERROR"},
             {"label": "Y", "state": "DISABLED"}, {"label": "Z", "optional": True}]
    names = [r["name"] for r in stepper.rows(steps, 2, False, "HORIZONTAL", False, 5000, "default")]
    assert names == ["Step 1 of 7: Account, completed", "Step 2 of 7: Network, current", "Step 3 of 7: Review, not started", "Step 4 of 7: Extras, skipped",
                     "Step 5 of 7: Done, error", "Step 6 of 7: Y, disabled", "Step 7 of 7: Z, not started, optional"]


def test_the_description_is_the_error_text_for_an_error_skipped_or_optional_for_the_rest_AC_STP_11():
    steps = [{"label": "a", "description": "Plain"}, {"label": "b", "state": "ERROR", "description": "ignored", "error_text": "Port 0 is not allowed."}, {"label": "c", "state": "SKIPPED"},
             {"label": "d", "optional": True}, {"label": "e", "optional": True, "description": "Mine"}, {"label": "f"}]
    assert [r["description"] for r in stepper.rows(steps, 1, True, "HORIZONTAL", False, 5000, "default")] == ["Plain", "Port 0 is not allowed.", "Skipped", "Optional", "Mine", ""]


def test_an_unknown_state_is_named_in_the_error():
    with pytest.raises(ValueError, match="step 2: State is one of NOT_STARTED, CURRENT, COMPLETED, ERROR, DISABLED, SKIPPED, got 'DONE'"):
        stepper.steps_of([{"label": "a"}, {"label": "b", "state": "DONE"}], 1)


def test_each_state_looks_different_without_color_AC_STP_4():
    steps = [{"label": "n"}, {"label": "c", "state": "COMPLETED"}, {"label": "e", "state": "ERROR", "error_text": "Bad"}, {"label": "s", "state": "SKIPPED"}, {"label": "d", "state": "DISABLED"}]
    rows = {r["state"]: r for r in stepper.rows(steps, 1, False, "HORIZONTAL", False, 5000, "default")}
    rows["NOT_STARTED"] = rows.get("NOT_STARTED") or stepper.rows([{"label": "n"}, {"label": "m"}], 1, False, "HORIZONTAL", False, 5000, "default")[1]
    assert set(rows) == set(stepper.STATES)
    marks = {state: (r["glyph"], r["weight"], r["description"], r["selectable"]) for state, r in rows.items()}
    assert marks["CURRENT"] == ("number", 700, "", True) and marks["COMPLETED"][0] == "check" and marks["ERROR"] == ("alert", 500, "Bad", True) and marks["SKIPPED"][:3] == ("minus", 500, "Skipped")
    assert marks["DISABLED"][3] is False and marks["NOT_STARTED"][0] == "number"
    assert len(set(marks.values())) == len(marks)  # no two states share glyph, weight, text and whether they can be chosen


def test_the_color_roles_of_each_state_are_the_ones_of_the_spec_AC_STP_3():
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b"}, {"label": "c", "state": "ERROR"}, {"label": "d", "state": "SKIPPED"}, {"label": "e", "state": "DISABLED"}, {"label": "f"}]
    by_state = {r["state"]: r for r in stepper.rows(steps, 2, False, "HORIZONTAL", False, 5000, "default")}
    wanted = {  # fill, ring, mark, label
        "NOT_STARTED": ("", "outline", "on_surface_variant", "on_surface_variant"), "CURRENT": ("primary", "", "on_primary", "on_surface"),
        "COMPLETED": ("primary", "", "on_primary", "on_surface"), "ERROR": ("error", "", "on_error", "error"),
        "SKIPPED": ("", "outline", "on_surface_variant", "on_surface_variant"), "DISABLED": ("", "outline", "on_surface", "on_surface")}
    assert {s: (r["fill"], r["ring"], r["mark"], r["label_color"]) for s, r in by_state.items()} == wanted


def test_a_connector_is_primary_after_a_completed_step_and_before_the_current_one_AC_STP_3():
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b", "state": "COMPLETED"}, {"label": "c"}, {"label": "d"}, {"label": "e"}]
    rows = stepper.rows(steps, 4, True, "HORIZONTAL", False, 5000, "default")
    assert [r["before"] for r in rows] == ["outline_variant", "primary", "primary", "primary", "outline_variant"]  # before the 2nd (after a completed one), 3rd, 4th (the current)
    assert [r["connector"] for r in rows] == ["primary", "primary", "primary", "outline_variant", "outline_variant"]


def test_the_compact_text_the_bar_and_the_announcements_AC_STP_13_AC_STP_10():
    steps = [{"label": "Account", "state": "COMPLETED"}, {"label": "Network", "state": "ERROR", "error_text": "No route."}, {"label": "Review"}]
    got = stepper.info(steps, 2)
    assert got == {"text": "Step 2 of 3", "label": "Network", "name": "Step 2 of 3: Network", "value": 2 / 3, "current": "Step 2 of 3: Network, current",
                   "errors": "Step 2 of 3: Network, error: No route."}
    assert stepper.info(steps, 3)["errors"] == "Step 2 of 3: Network, error: No route." and stepper.info(steps, 3)["current"] == "Step 3 of 3: Review, current"
    assert stepper.info([], 1)["name"] == "" and stepper.info([], 1)["value"] == 0.0
    assert stepper.info(FIVE, 5)["value"] == 1.0


def test_the_tokens_are_the_ones_of_the_spec_AC_STP_1():
    table = {"control_height": (40, 32, 28), "stepper_height_description": (40, 36, 34), "stepper_marker": (28, 24, 20), "stepper_glyph": (18, 16, 16), "stepper_connector": (2, 2, 1),
             "stepper_connector_min": (16, 16, 12), "icon_label_gap": (8, 8, 4), "stepper_pad_x": (8, 8, 4)}
    for token, values in table.items():
        assert [tokens.density_token(level, token) for level in tokens.DENSITY_LEVELS] == [float(v) for v in values]


def test_it_is_shipped():
    assert {"Stepper", "StepperStep"} <= set(shipped_views())


# -- the view ---------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.steps = Signal([dict(s) for s in FIVE])
        self.at = Signal(2)
        self.log = []

    def chose(self, place):
        self.log.append(place)


def opened(tmp_path, props="", width=700, density=None, steps=None, current=2):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 400 }}
  Children {{
    Button {{ Name: before, Label: Before }}
    Stepper {{
      Name: s
      Steps: <| steps |>
      Current: <| at |>
      On_Select: "chose(event)"
{props}    }}
    Button {{ Name: after, Label: After }}
  }}
}}
""")
    stepper._window = None  # the view measures with the engine's own text measuring
    options = {"density": density} if density else {}
    app = App(root=tmp_path, width=width, height=400, **options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if steps is not None:
        vm.steps.set(steps)
    vm.at.set(current)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=12):
    for _ in range(n):
        view.window.advance(16)


def last(node_id):
    return node_id.rsplit(".", 1)[-1].split("[")[0]


def inside(view, *names, by="x"):
    """The nodes called `names` in the stepper, left to right (top to bottom with `by="y"`)."""
    ids = [i for i in view._built.nodes if i.startswith("root.s.") and last(i) in names]
    where = (lambda i: (view.node(i).get("layout_y"), view.node(i).get("layout_x"))) if by == "y" else (lambda i: (view.node(i).get("layout_x"), view.node(i).get("layout_y")))
    return sorted(ids, key=where)


def buttons(view):
    return [i for i in inside(view, "step", "cstep")] or [i for i in inside(view, "vstep", "vcstep", by="y")]


def key(view, name):
    view.window.simulate("key_down", key=name)
    view.window.simulate("key_up", key=name)
    settle(view, 6)


def focused(view):
    return [i for i, n in view._built.nodes.items() if n.get("focused") is True]


def click(view, node_id):
    view.window.simulate("click", node=view.node(node_id))
    settle(view, 6)


def focus(view, node_id):
    view.node(node_id).focus()
    settle(view, 2)


def test_the_steps_are_a_list_of_listitems_each_holding_a_named_button_AC_STP_9(tmp_path):
    view, _ = opened(tmp_path)
    assert (view.node("root.s.list").get("role"), view.node("root.s.list").get("label")) == ("list", "Steps")
    items = inside(view, "item")
    assert len(items) == 5 and all(view.node(i).get("role") == "listitem" for i in items)
    names = [view.node(i).get("label") for i in buttons(view)]
    assert names == ["Step 1 of 5: Account, not started", "Step 2 of 5: Network, current", "Step 3 of 5: Review, not started", "Step 4 of 5: Extras, not started", "Step 5 of 5: Done, not started"]
    assert all(view.node(i).get("role") == "button" for i in buttons(view))
    assert [view.node(i).get("current") for i in buttons(view)] == [False, "step", False, False, False]  # exactly one is the current step
    for hidden in inside(view, "marker", "connector", "number", "label"):
        assert view.node(hidden).get("a11y_hidden") is True
    assert [view.node(i).get("disabled") for i in buttons(view)] == [False, False, True, True, True]  # linear: the later steps are unavailable


def test_the_list_takes_the_name_the_host_gives_it(tmp_path):
    view, _ = opened(tmp_path, "      Label: Setup\n")
    assert view.node("root.s.list").get("label") == "Setup"


def test_an_error_step_is_invalid_with_the_error_text_as_its_description_AC_STP_11(tmp_path):
    steps = [dict(s) for s in FIVE]
    steps[1].update(state="ERROR", error_text="Use a number from 1 to 65535.")
    view, _ = opened(tmp_path, steps=steps)
    error = view.node(buttons(view)[1])
    assert (error.get("invalid"), error.get("description"), error.get("current")) == (True, "Use a number from 1 to 65535.", "step")
    assert error.get("label") == "Step 2 of 5: Network, error"
    text = view.node(inside(view, "description")[0])
    assert text.get("text") == "Use a number from 1 to 65535." and text.get("fill") == view.theme.role("error")  # the line under the label is in `error`
    glyph = view.node(inside(view, "glyph")[0])
    assert glyph.get("fill") == view.theme.role("on_error")
    assert view.node(inside(view, "marker")[1]).get("fill") == view.theme.role("error")
    assert view.node(buttons(view)[0]).get("invalid") is False


def test_a_marker_shows_a_number_an_icon_a_check_an_alert_or_a_dash_AC_STP_4(tmp_path):
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b", "icon": "sync"}, {"label": "c"}, {"label": "d", "state": "ERROR"}, {"label": "e", "state": "SKIPPED"}]
    view, _ = opened(tmp_path, "      Linear: false\n", steps=steps, current=2)
    numbers = [view.node(i).get("text") for i in inside(view, "number")]
    assert numbers == ["3"]  # the current step has an icon of its own, so it has no number
    assert len(inside(view, "glyph")) == 4
    assert [view.node(i).get("text") for i in inside(view, "description")] == ["Skipped"]  # the error step has no text, the skipped step says so


@pytest.mark.parametrize("level, height, described, marker, glyph, thickness, minimum, gap", [("default", 40, 40, 28, 18, 2, 16, 8), ("compact", 32, 36, 24, 16, 2, 16, 8), ("dense", 28, 34, 20, 16, 1, 12, 4)])
def test_the_sizes_follow_the_density_AC_STP_1(tmp_path, level, height, described, marker, glyph, thickness, minimum, gap):
    steps = [{"label": "Account", "state": "COMPLETED"}, {"label": "Network"}, {"label": "Review", "optional": True}, {"label": "Done", "state": "SKIPPED"}]
    view, _ = opened(tmp_path, "      Linear: false\n", width=2000, density=level, steps=steps, current=2)
    plain, described_step = view.node(buttons(view)[1]), view.node(buttons(view)[2])
    assert plain.get("layout_height") == height and described_step.get("layout_height") == described
    markers = [view.node(i) for i in inside(view, "marker")]
    assert {(m.get("layout_width"), m.get("layout_height")) for m in markers} == {(marker, marker)}
    check = view.node(inside(view, "glyph")[0])
    assert (check.get("layout_width"), check.get("layout_height")) == (glyph, glyph)
    connectors = [view.node(i) for i in inside(view, "connector")]
    assert {c.get("layout_height") for c in connectors} == {thickness}
    text = view.node(inside(view, "text")[0])
    first = markers[0]
    assert text.get("layout_x") - (first.get("layout_x") + first.get("layout_width")) == gap
    sizes = stepper._sizes(level)
    assert (sizes["connector_min"], sizes["gap"]) == (minimum, gap)


@pytest.mark.parametrize("level, minimum", [("default", 16), ("compact", 16), ("dense", 12)])
def test_a_connector_is_never_shorter_than_its_minimum_AC_STP_1(tmp_path, level, minimum):
    view, vm = opened(tmp_path, width=2000, density=level, steps=named("Ab", "Cd", "Ef"), current=1)
    total = stepper._horizontal_total(stepper._sizes(level), [stepper._natural(s, stepper._sizes(level)) for s in stepper.steps_of(vm.steps.get(), 1)])
    view.window.resize(int(total), 400)
    view.window.simulate("resize", width=int(total), height=400)
    settle(view)
    assert [view.node(i).get("layout_width") for i in inside(view, "connector")] == [minimum, minimum]
    view.window.resize(int(total) + 40, 400)
    view.window.simulate("resize", width=int(total) + 40, height=400)
    settle(view)
    assert [view.node(i).get("layout_width") for i in inside(view, "connector")] == [minimum + 20, minimum + 20]  # the connectors share the rest equally


@pytest.mark.parametrize("level, label, number, size", [("default", 14, 12, 14), ("compact", 14, 12, 14), ("dense", 13, 11, 13)])
def test_the_fonts_follow_the_density_and_the_current_label_is_prominent_AC_STP_1(tmp_path, level, label, number, size):
    steps = [{"label": "Account"}, {"label": "Network", "optional": True}, {"label": "Review"}]
    view, _ = opened(tmp_path, width=2000, density=level, steps=steps, current=2)
    labels = [view.node(i) for i in inside(view, "label")]
    assert {n.get("font_size") for n in labels} == {float(label)} and [n.get("font_weight") for n in labels] == [500, 700, 500]
    assert {view.node(i).get("font_size") for i in inside(view, "number")} == {float(number)}
    assert view.node(inside(view, "description")[0]).get("font_size") == 12.0


def test_marker_label_and_connector_share_the_middle_line_and_steps_do_not_overlap_AC_STP_2(tmp_path):
    steps = [{"label": "Account"}, {"label": "Network", "description": "Two lines"}, {"label": "Review"}]
    view, _ = opened(tmp_path, width=900, steps=steps, current=2)
    middle = lambda n: n.get("layout_y") + n.get("layout_height") / 2  # noqa: E731
    boxes = [view.node(i) for i in buttons(view)]
    for step, marker in zip(boxes, [view.node(i) for i in inside(view, "marker")]):
        assert abs(middle(marker) - middle(step)) <= 0.5
    for text_box, step in zip([view.node(i) for i in inside(view, "text")], [boxes[0], boxes[1], boxes[2]]):
        assert abs(middle(text_box) - middle(step)) <= 0.5
    markers = [view.node(i) for i in inside(view, "marker")]
    for connector, after in zip((view.node(i) for i in inside(view, "connector")), markers[1:]):
        assert abs(middle(connector) - middle(after)) <= 0.5  # the connector meets the marker's center line
    spans = sorted((b.get("layout_x"), b.get("layout_x") + b.get("layout_width")) for b in boxes)
    assert all(spans[k][1] <= spans[k + 1][0] for k in range(len(spans) - 1))
    assert all(b.get("layout_width") >= 24 and b.get("layout_height") >= 24 for b in boxes)


def test_every_color_is_a_role_of_the_scheme_AC_STP_3(tmp_path):
    steps = [{"label": "a", "state": "COMPLETED"}, {"label": "b"}, {"label": "c"}, {"label": "d", "state": "SKIPPED"}]
    view, _ = opened(tmp_path, "      Linear: false\n", width=900, steps=steps, current=2)
    role = view.theme.role
    markers, numbers = [view.node(i) for i in inside(view, "marker")], inside(view, "number")
    assert [m.get("fill") for m in markers] == [role("primary"), role("primary"), (0, 0, 0, 0), (0, 0, 0, 0)]
    assert [m.get("stroke_width") for m in markers] == [0, 0, 1, 1] and markers[2].get("stroke_color") == role("outline")
    assert view.node(numbers[0]).get("fill") == role("on_primary") and view.node(numbers[1]).get("fill") == role("on_surface_variant")
    labels = [view.node(i).get("fill") for i in inside(view, "label")]
    assert labels == [role("on_surface"), role("on_surface"), role("on_surface_variant"), role("on_surface_variant")]
    connectors = [view.node(i).get("fill") for i in inside(view, "connector")]
    assert connectors == [role("primary"), role("outline_variant"), role("outline_variant")]  # before the 2nd (after a completed step) and between the not started ones


def test_a_disabled_step_is_dimmed_to_38_percent_and_takes_no_focus_AC_STP_3(tmp_path):
    steps = [{"label": "a"}, {"label": "b"}, {"label": "c", "state": "DISABLED"}]
    view, _ = opened(tmp_path, "      Linear: false\n", steps=steps, current=1)
    step = view.node(buttons(view)[2])
    assert step.get("opacity") == 0.38 and step.get("disabled") is True and step.get("focusable") is not True
    assert view.node(buttons(view)[1]).get("opacity") == 1 and view.node(buttons(view)[1]).get("focusable") is True


# -- choosing ---------------------------------------------------------------------------------------------------------------------


def test_with_linear_only_the_current_and_earlier_steps_raise_on_select_AC_STP_5(tmp_path):
    view, vm = opened(tmp_path, current=3)
    for node_id in buttons(view):
        click(view, node_id)
    assert vm.log == [1, 2]  # the current step (3) raises nothing, the later ones are unavailable
    for node_id in buttons(view)[3:]:
        focus(view, node_id)
        key(view, "enter")
    assert vm.log == [1, 2]


def test_without_linear_every_step_but_a_disabled_one_raises_on_select_AC_STP_5(tmp_path):
    steps = [dict(s) for s in FIVE]
    steps[3]["state"] = "DISABLED"
    view, vm = opened(tmp_path, "      Linear: false\n", steps=steps, current=2)
    for node_id in buttons(view):
        click(view, node_id)
    assert vm.log == [1, 3, 5]  # not the current step (2) and not the disabled one (4)


def test_the_stepper_never_changes_current_or_a_state_itself_AC_STP_8(tmp_path):
    view, vm = opened(tmp_path, current=3)
    click(view, buttons(view)[0])
    assert vm.log == [1] and vm.at.get() == 3 and vm.steps.get() == FIVE
    assert [view.node(i).get("current") for i in buttons(view)] == [False, False, "step", False, False]  # still the third until the host writes it


def test_press_move_out_release_and_a_click_on_the_current_step_raise_nothing_AC_STP_8(tmp_path):
    view, vm = opened(tmp_path, current=3)
    first, second = (view.node(i) for i in buttons(view)[:2])
    view.window.simulate("pointer_down", node=first)
    view.window.simulate("pointer_up", node=second)
    settle(view, 6)
    click(view, buttons(view)[2])
    assert vm.log == []


def test_after_the_host_writes_current_the_markers_connectors_and_flag_follow_AC_STP_8(tmp_path):
    view, vm = opened(tmp_path, current=2)
    assert [view.node(i).get("current") for i in buttons(view)] == [False, "step", False, False, False]
    steps = [dict(s) for s in FIVE]
    steps[0]["state"] = "COMPLETED"
    vm.steps.set(steps)
    vm.at.set(3)
    settle(view, 4)
    assert [view.node(i).get("current") for i in buttons(view)] == [False, False, "step", False, False]
    assert [view.node(i).get("label") for i in buttons(view)][:3] == ["Step 1 of 5: Account, completed", "Step 2 of 5: Network, not started", "Step 3 of 5: Review, current"]
    assert [view.node(i).get("disabled") for i in buttons(view)] == [False, False, False, True, True]  # the later steps are unavailable as the current one moved
    assert [view.node(i).get("fill") for i in inside(view, "connector")][:2] == [view.theme.role("primary"), view.theme.role("primary")]
    assert vm.log == []


# -- keyboard --------------------------------------------------------------------------------------------------------------------


def test_the_steps_are_one_tab_stop_and_tab_enters_on_the_current_step_AC_STP_6(tmp_path):
    view, _ = opened(tmp_path, current=3)
    assert [view.node(i).get("tab_index") for i in buttons(view)][:3] == [-1, -1, 0]
    key(view, "tab")  # from nothing, to the first control
    assert focused(view) == ["root.before"]
    key(view, "tab")
    assert focused(view) == [buttons(view)[2]]
    key(view, "tab")
    assert focused(view) == ["root.after"]  # the next Tab leaves
    key(view, "tab")
    key(view, "tab")  # round again: the one tab stop is where the focus left it
    assert focused(view) == [buttons(view)[2]]


def test_horizontal_arrows_move_among_the_available_steps_without_wrapping_AC_STP_6(tmp_path):
    steps = [dict(s) for s in FIVE]
    steps[2]["state"] = "DISABLED"
    view, vm = opened(tmp_path, "      Linear: false\n", steps=steps, current=2)
    ids = buttons(view)
    focus(view, ids[1])
    seen = []
    for name in ("arrow_right", "arrow_right", "arrow_right", "arrow_right", "arrow_left", "home", "arrow_left", "end", "arrow_right"):
        key(view, name)
        seen.append(focused(view)[0])
    assert seen == [ids[3], ids[4], ids[4], ids[4], ids[3], ids[0], ids[0], ids[4], ids[4]]  # the disabled step is skipped and the ends hold
    for name in ("arrow_up", "arrow_down"):
        key(view, name)
        assert focused(view) == [ids[4]]
    assert vm.log == []  # moving the focus chooses nothing


def test_enter_and_space_choose_the_focused_step_once_and_the_focus_stays_AC_STP_6(tmp_path):
    view, vm = opened(tmp_path, current=4)
    ids = buttons(view)
    focus(view, ids[0])
    key(view, "enter")
    assert vm.log == [1] and focused(view) == [ids[0]]
    key(view, "space")
    assert vm.log == [1, 1] and focused(view) == [ids[0]]
    focus(view, ids[3])
    key(view, "enter")
    assert vm.log == [1, 1]  # the current step


def test_typing_a_letter_moves_no_focus_in_the_stepper_AC_STP_6(tmp_path):
    view, _ = opened(tmp_path, "      Linear: false\n", current=1)
    focus(view, buttons(view)[0])
    key(view, "n")
    assert focused(view) == [buttons(view)[0]]


def test_vertical_arrows_are_up_and_down_and_left_and_right_do_nothing_AC_STP_7(tmp_path):
    view, vm = opened(tmp_path, "      Orientation: VERTICAL\n      Linear: false\n", width=300, current=3)
    ids = buttons(view)
    assert len(ids) == 5 and view.node("root.s.vlist").get("role") == "list"
    assert [view.node(i).get("tab_index") for i in ids][:3] == [-1, -1, 0]
    focus(view, ids[2])
    for name, want in (("arrow_left", 2), ("arrow_right", 2), ("arrow_up", 1), ("arrow_up", 0), ("arrow_up", 0), ("arrow_down", 1), ("end", 4), ("arrow_down", 4), ("home", 0)):
        key(view, name)
        assert focused(view) == [ids[want]], name
    key(view, "enter")
    assert vm.log == [1]


def test_vertical_steps_stack_with_the_connector_below_the_marker_AC_STP_7(tmp_path):
    view, _ = opened(tmp_path, "      Orientation: VERTICAL\n", width=300, current=2)
    ids = buttons(view)
    ys = [view.node(i).get("layout_y") for i in ids]
    assert ys == sorted(ys) and len(set(view.node(i).get("layout_x") for i in ids)) == 1
    connectors = [view.node(i) for i in inside(view, "vconnector")]
    markers = [view.node(i) for i in inside(view, "marker")]
    assert len(connectors) == 4
    for connector, marker, step in zip(connectors, markers, ids):
        assert abs((connector.get("layout_x") + connector.get("layout_width") / 2) - (marker.get("layout_x") + marker.get("layout_width") / 2)) <= 0.5  # on the marker's center line
        assert connector.get("layout_y") >= marker.get("layout_y") + marker.get("layout_height")
        assert connector.get("layout_height") == 16 and connector.get("layout_width") == 2
    assert all(view.node(i).get("layout_width") <= 300 for i in ids)


def test_a_vertical_label_ends_with_an_ellipsis_and_has_a_tooltip_AC_STP_12(tmp_path):
    steps = named("A fairly long step label that cannot fit in a narrow place", "Short")
    view, _ = opened(tmp_path, "      Orientation: VERTICAL\n", width=160, steps=steps, current=1)
    label = view.node(inside(view, "label")[0])
    assert label.get("overflow") == "ellipsis" and label.get("max_lines") == 1 and label.get("layout_x") + label.get("layout_width") <= 160
    hover(view, buttons(view)[0])
    rest(view)
    assert tip_texts(view) == ["A fairly long step label that cannot fit in a narrow place"]
    hover(view, "root.before")  # the tooltip is drawn below the step, over the next one
    rest(view)
    assert tip_texts(view) == []
    hover(view, buttons(view)[1])  # a whole label has none
    rest(view)
    assert tip_texts(view) == []


# -- width and the forms ---------------------------------------------------------------------------------------------------------


def test_the_steps_degrade_as_the_place_narrows_and_stay_inside_it_AC_STP_12(tmp_path):
    steps = named("Account details", "Network settings", "Review everything", "Finish up")
    seen = {}
    for width in (900, 520, 380, 300, 160):
        (tmp_path / str(width)).mkdir()
        view, _ = opened(tmp_path / str(width), width=width, steps=steps, current=2)
        form = stepper.form(steps, 2, "HORIZONTAL", False, width, "default")
        seen[width] = form
        assert len(inside(view, "summary")) == (form == "compact")
        if form == "compact":
            continue
        assert len(buttons(view)) == 4
        assert len(inside(view, "label")) == {"full": 4, "ellipsis": 4, "current": 1}[form]
        right = max(view.node(i).get("layout_x") + view.node(i).get("layout_width") for i in buttons(view))
        assert right <= width  # no pixel outside the container
    assert seen[900] == "full" and seen[160] == "compact" and set(seen.values()) <= set(stepper.FORMS)


def test_a_step_keeps_its_width_when_it_becomes_current_AC_STP_12(tmp_path):
    view, vm = opened(tmp_path, width=900, current=1)
    widths = [view.node(i).get("layout_width") for i in buttons(view)]
    vm.at.set(4)
    settle(view, 4)
    assert [view.node(i).get("layout_width") for i in buttons(view)] == widths


def narrowed(tmp_path, steps, current, want):
    """A view of `steps` in a place as wide as the widest the stepper still takes the form `want` in (measured with the engine, so found by looking)."""
    view, _ = opened(tmp_path, width=2000, steps=steps, current=current)
    width = next(w for w in range(2000, 0, -1) if stepper.form(steps, current, "HORIZONTAL", False, w, "default") == want)
    view.window.resize(width, 400)
    view.window.simulate("resize", width=width, height=400)
    settle(view)
    return view, width


def test_a_step_that_shows_only_its_marker_has_the_label_as_a_tooltip_AC_STP_15(tmp_path):
    steps = named("Account details", "Network settings", "Review everything", "Finish up")
    view, width = narrowed(tmp_path, steps, 2, "current")
    ids = buttons(view)
    assert len(inside(view, "label")) == 1 and view.node(ids[0]).get("layout_width") >= 24


def hover(view, node_id):
    node = view.node(node_id)
    view.window.simulate("pointer_move", x=node.get("layout_x") + node.get("layout_width") / 2, y=node.get("layout_y") + node.get("layout_height") / 2)


def tip_texts(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def rest(view, ms=700):
    for _ in range(ms // 16):
        view.window.advance(16)


def test_a_cut_label_shows_its_tooltip_after_a_rest_and_a_whole_one_shows_none_AC_STP_15(tmp_path):
    steps = named("Account details", "Network settings", "Review everything", "Finish up")
    view, _ = narrowed(tmp_path, steps, 2, "current")
    ids = buttons(view)
    hover(view, ids[0])
    rest(view)
    assert tip_texts(view) == ["Account details"]
    hover(view, "root.before")
    rest(view)
    assert tip_texts(view) == []
    hover(view, ids[1])  # the current step keeps its whole label
    rest(view)
    assert tip_texts(view) == []


# -- compact form ------------------------------------------------------------------------------------------------------------------


def test_the_compact_form_shows_the_step_the_label_and_a_bar_and_no_step_buttons_AC_STP_13(tmp_path):
    view, vm = opened(tmp_path, "      Compact: true\n", width=400, current=2)
    assert not buttons(view) and not inside(view, "list")
    box = view.node("root.s.summary")
    assert (box.get("role"), box.get("live"), box.get("label")) == ("status", "polite", "Step 2 of 5: Network")
    assert view.node("root.s.summary.summary_text").get("text") == "Step 2 of 5" and view.node("root.s.summary.summary_label").get("text") == "Network"
    bar = view.node("root.s.summary.summary_bar")
    assert bar.get("a11y_hidden") is True and view.node("root.s.summary.summary_text").get("a11y_hidden") is True
    assert abs(bar.get("value") - 0.4) < 1e-9 and bar.get("layout_height") == 4
    vm.at.set(5)
    settle(view, 4)
    assert view.node("root.s.summary").get("label") == "Step 5 of 5: Done" and abs(view.node("root.s.summary.summary_bar").get("value") - 1.0) < 1e-9
    key(view, "tab")
    key(view, "tab")
    assert focused(view) == ["root.after"]  # no Tab stop in the compact form
    assert not view.node("root.s.summary.summary_text").get("focusable")


def test_a_narrow_place_chooses_the_compact_form_too_AC_STP_13(tmp_path):
    view, _ = opened(tmp_path, width=140, current=2)
    assert not buttons(view) and view.node("root.s.summary").get("label") == "Step 2 of 5: Network"


# -- announcements -----------------------------------------------------------------------------------------------------------------


def live_texts(view):
    return [(view.node(i).get("text"), view.node(i).get("live")) for i in inside(view, "announce_current", "announce_errors")]


def test_changing_current_changes_the_one_polite_announcement_and_nothing_else_AC_STP_10(tmp_path):
    view, vm = opened(tmp_path, current=2)
    assert live_texts(view) == [("Step 2 of 5: Network, current", "polite"), ("", "polite")]
    focus(view, buttons(view)[0])
    key(view, "arrow_right")
    assert live_texts(view)[0][0] == "Step 2 of 5: Network, current"  # moving the focus announces nothing
    vm.at.set(2)
    settle(view, 4)
    assert live_texts(view)[0][0] == "Step 2 of 5: Network, current"  # the same value announces nothing
    vm.at.set(3)
    settle(view, 4)
    assert live_texts(view) == [("Step 3 of 5: Review, current", "polite"), ("", "polite")]


def test_a_step_turning_error_announces_its_error_text_once_and_current_stays_the_same_AC_STP_10(tmp_path):
    view, vm = opened(tmp_path, current=2)
    steps = [dict(s) for s in FIVE]
    steps[1].update(state="ERROR", error_text="Use a number from 1 to 65535.")
    vm.steps.set(steps)
    settle(view, 4)
    assert live_texts(view) == [("Step 2 of 5: Network, current", "polite"), ("Step 2 of 5: Network, error: Use a number from 1 to 65535.", "polite")]
    assert view.node(buttons(view)[1]).get("label") == "Step 2 of 5: Network, error"


# -- the language ----------------------------------------------------------------------------------------------------------------


def test_the_params_are_the_ones_of_the_spec():
    from tess_ui.shipped import ViewLibrary

    decl = ViewLibrary().decl("Stepper")
    assert set(decl.properties) >= {"steps", "current", "orientation", "linear", "compact", "label", "on_select"}
    assert decl.properties["orientation"].choices == ("HORIZONTAL", "VERTICAL") and decl.properties["linear"].default is True and decl.properties["current"].default == 1
