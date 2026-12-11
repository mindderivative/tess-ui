"""#201: a status bar -- items at the start, centre and end, pressable ones, a progress edge, announced politely."""

import pytest

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.shipped import shipped_views


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.clicked = Signal("")
        self.msg = Signal("Ready")
        self.pct = Signal(None)


ITEMS = """Items {
        Item { Text: Ready }
        Item { Text: "Ln 4, Col 2", Side: end, Value: goto, Tooltip: "Go to line" }
        Item { Text: UTF-8, Side: end, Icon: home, Value: encoding }
        Item { Text: Saved, Side: center }
      }"""


def opened(tmp_path, props="", items=ITEMS):
    (tmp_path / "Views").mkdir(exist_ok=True)
    props_lines = "\n      ".join(props.split(", ")) if props else ""
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 500, Height: 300 }}
  Children {{
    Container {{ Name: spacer, Style {{ Height: 276 }} }}
    StatusBar {{
      Name: s
      {items}
      Clicked: <| clicked |>
      {props_lines}
    }}
  }}
}}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


def test_it_is_shipped():
    assert "StatusBar" in shipped_views()


def text(view, path):
    return view.node(f"root.s.{path}")


def test_it_is_a_24_pixel_surface_container_strip_the_width_of_its_place(tmp_path):
    view, _ = opened(tmp_path)
    bar = view.node("root.s")
    assert (bar.get("layout_width"), bar.get("layout_height")) == (500.0, 24.0) and bar.get("fill") == role(view, "surface_container")
    assert bar.get("layout_y") == 276.0


def test_the_items_sit_at_the_start_the_centre_and_the_end(tmp_path):
    view, _ = opened(tmp_path)
    left, mid, right = text(view, "section[start].note[0].note_text"), text(view, "section[center].note[0].note_text"), text(view, "section[end].item[goto].text")
    assert left.get("layout_x") < 20
    assert abs((mid.get("layout_x") + mid.get("layout_width") / 2) - 250) < 3
    assert right.get("layout_x") + right.get("layout_width") <= 500 - 8 - 4 + 1 and right.get("layout_x") > 300


def test_the_text_is_label_small_in_on_surface_variant(tmp_path):
    view, _ = opened(tmp_path)
    t = text(view, "section[start].note[0].note_text")
    assert t.get("font_size") == 11.0 and t.get("fill") == role(view, "on_surface_variant")


def test_an_item_with_a_value_is_a_button_and_pressing_it_reports_it(tmp_path):
    view, vm = opened(tmp_path)
    goto = text(view, "section[end].item[goto]")
    assert goto.get("role") == "button" and goto.get("label") == "Ln 4, Col 2" and goto.get("focusable")
    view.window.simulate("click", node=goto)
    view.window.advance(16)
    assert vm.clicked.get() == "goto"
    view.window.simulate("click", node=text(view, "section[end].item[encoding]"))
    view.window.advance(16)
    assert vm.clicked.get() == "encoding"


def test_an_item_with_no_value_is_not_pressable(tmp_path):
    view, vm = opened(tmp_path)
    note = text(view, "section[start].note[0]")
    assert not note.get("focusable")
    view.window.simulate("click", node=note)
    view.window.advance(16)
    assert vm.clicked.get() == ""


def test_an_item_can_have_an_icon_and_a_tooltip(tmp_path):
    view, _ = opened(tmp_path)
    assert text(view, "section[end].item[encoding].icon").get("layout_width") == 16.0
    goto = text(view, "section[end].item[goto]")
    view.window.simulate("pointer_move", x=goto.get("layout_x") + 4, y=goto.get("layout_y") + 4)
    for _ in range(40):
        view.window.advance(16)
    assert [t.get("text") for layer in view._tips.values() for t in layer[0].children()] == ["Go to line"]


def test_the_message_and_the_items_are_announced_politely_each_by_its_own_text(tmp_path):
    view, _ = opened(tmp_path)
    bar = view.node("root.s")
    assert bar.get("role") == "group" and bar.get("label") == "Status" and bar.get("live") is None
    assert text(view, "section[start].note[0].note_text").get("live") == "polite" and text(view, "section[end].item[goto].text").get("live") == "polite"


def test_it_follows_the_items_it_is_given(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 100 }
  Children {
    StatusBar { Name: s, Items: <| [{'text': msg}] |> }
  }
}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    assert text(view, "section[start].note[0].note_text").get("text") == "Ready"
    app.bindings.viewmodel_for("main").msg.set("Saving")
    for _ in range(4):
        view.window.advance(16)
    assert text(view, "section[start].note[0].note_text").get("text") == "Saving"


def test_a_progress_edge_shows_while_busy_or_given_a_value(tmp_path):
    view, vm = opened(tmp_path)
    assert "root.s.edge.bar" not in view._built.specs
    view2, _ = opened(tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path, "Busy: true")
    bar = view2.node("root.s.edge.bar")
    assert (bar.get("layout_width"), bar.get("layout_height")) == (500.0, 4.0) and bar.get("layout_y") == 276.0
    (tmp_path / "c").mkdir()
    view3, _ = opened(tmp_path / "c", "Progress: 0.5")
    assert view3.node("root.s.edge").get("layout_height") == 4.0


def test_text_and_width_are_for_a_bar_that_says_one_thing(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 500, Height: 100 }
  Children {
    StatusBar { Name: s, Text: Ready, Width: 300 }
  }
}
""")
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(16)
    assert text(view, "section[start].note[0].note_text").get("text") == "Ready" and view.node("root.s").get("layout_width") == 300.0


# the narrow-bar rule: the message shrinks first (to 120 dp), then the center items drop, then the end items, the last of a section first

LONG = "Check found 2 problems in 3 files while the project was loading"
NARROW_ITEMS = [
    {"text": LONG},
    {"text": "Saved", "side": "center"},
    {"text": "Spaces: 4", "side": "center"},
    {"text": "Ln 4, Col 2", "side": "end", "value": "goto"},
    {"text": "UTF-8", "side": "end", "value": "encoding"},
    {"text": "LF", "side": "end", "value": "eol"},
]


def shown(width, items=NARROW_ITEMS):
    from tess_ui import statusbar

    laid = statusbar.layout("", items, width)
    return {side: [e["text"] for e in laid[side]] for side in ("start", "center", "end")}, laid


@pytest.fixture(autouse=False)
def estimated():
    from tess_ui import breadcrumb

    breadcrumb.measure_with(None)  # the estimate stands: the model tests do not depend on a window's fonts
    yield
    breadcrumb.measure_with(None)


def test_a_bar_that_fits_shows_everything_and_a_bar_not_measured_yet_too(estimated):
    whole, laid = shown(2000)
    assert whole == {"start": [LONG], "center": ["Saved", "Spaces: 4"], "end": ["Ln 4, Col 2", "UTF-8", "LF"]}
    assert laid["start"][0]["width"] == 0 and laid["start"][0]["tooltip"] == ""
    assert shown(0)[0] == whole and shown(0)[1]["columns"] == "1fr auto 1fr"


def test_the_start_message_shrinks_first_and_keeps_its_whole_text_as_a_tooltip(estimated):
    # at 600 dp the message is cut to what is left beside the center and end; nothing is dropped yet
    whole, laid = shown(520)
    assert whole["center"] == ["Saved", "Spaces: 4"] and whole["end"] == ["Ln 4, Col 2", "UTF-8", "LF"]
    message = laid["start"][0]
    assert 120 <= message["width"] < 400 and message["tooltip"] == LONG


def test_then_the_center_items_drop_last_first_then_the_end_items_last_first(estimated):
    sets = []
    for width in range(560, 100, -4):
        names, _ = shown(width)
        sets.append((names["center"], names["end"]))
    center_gone = next(i for i, (c, _e) in enumerate(sets) if c == [])
    one_center = next(i for i, (c, _e) in enumerate(sets) if c == ["Saved"])
    assert 0 < one_center < center_gone
    assert all(e == ["Ln 4, Col 2", "UTF-8", "LF"] for c, e in sets[:center_gone] if c), "the end items hold while the center is not gone"
    assert any(e == ["Ln 4, Col 2", "UTF-8"] for _c, e in sets) and any(e == ["Ln 4, Col 2"] for _c, e in sets)
    # the first item of a section is dropped last: no set ever keeps a later item without the earlier ones
    for c, e in sets:
        assert c == ["Saved", "Spaces: 4"][:len(c)] and e == ["Ln 4, Col 2", "UTF-8", "LF"][:len(e)]
    # what is dropped only grows as the bar narrows
    assert all(len(a[0]) + len(a[1]) >= len(b[0]) + len(b[1]) for a, b in zip(sets, sets[1:]))


def test_the_message_never_goes_below_120_dp_while_items_are_dropped(estimated):
    for width in range(520, 130, -10):
        _, laid = shown(width)
        message = laid["start"][0]
        assert message["width"] == 0 or message["width"] >= 120


def test_the_center_stays_centered_whatever_the_sides_hold(estimated):
    _, laid = shown(520)
    sizes = [float(v) for v in laid["columns"].split()]
    assert sizes[0] == sizes[2] and sum(sizes) <= 520 - 16 + 0.01


def opened_narrow(tmp_path, width, items=NARROW_ITEMS):
    body = "\n".join("        Item { " + ", ".join(
        f"{k.capitalize()}: {v!r}".replace("'", '"') for k, v in item.items()) + " }" for item in items)
    return opened(tmp_path, f"Width: {width}", items="Items {\n" + body + "\n      }")


@pytest.mark.parametrize("width", [500, 420, 340, 260, 200])
def test_a_narrow_bar_overlaps_nothing_and_clips_nothing(tmp_path, width):
    view, _ = opened_narrow(tmp_path, width)
    bar = view.node("root.s")
    boxes = []
    for path in view._built.specs:
        if path.startswith("root.s.section[") and path.count(".") == 3 and (path.rsplit(".", 1)[1].startswith(("note[", "item["))):
            n = view.node(path)
            boxes.append((n.get("layout_x"), n.get("layout_x") + n.get("layout_width")))
    assert boxes
    boxes.sort()
    assert boxes[0][0] >= 0 and boxes[-1][1] <= width + 0.5
    for (_a0, a1), (b0, _b1) in zip(boxes, boxes[1:]):
        assert a1 <= b0 + 0.5
    assert bar.get("layout_height") == 24.0


def test_the_cut_message_has_an_ellipsis_and_a_tooltip_with_its_whole_text(tmp_path):
    view, _ = opened_narrow(tmp_path, 340)
    note = text(view, "section[start].note[0]")
    assert note.get("layout_width") < 340 and text(view, "section[start].note[0].note_text").get("text") == LONG
    view.window.simulate("pointer_move", x=note.get("layout_x") + 4, y=note.get("layout_y") + 4)
    for _ in range(40):
        view.window.advance(16)
    assert [t.get("text") for layer in view._tips.values() for t in layer[0].children()] == [LONG]
