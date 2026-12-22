"""A tooltip and a style-anchored node, placed `below` their anchor, line up with the anchor's start edge in a right-to-left layout (UI-2), as a popup does (`test_direction_popup.py`): their
right edge is the anchor's right edge in `rtl`, their left edge the anchor's in `ltr`. The sizes make each wider than its anchor, so the two edges tell. Needs an engine with right-to-left support."""

import pytest

from tess_ui import App, Signal, ViewModel
from tests._engine import needs_direction

pytestmark = needs_direction


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.x = Signal(150)


def opened(tmp_path, body, way):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        f"---\nTDL: 0.2\nName: main\n---\nContainer {{\n  Name: main\n  Style {{ Width: 500, Height: 300, Background: surface }}\n  Children {{\n{body}  }}\n}}\n")
    app = App(root=tmp_path, width=500, height=300, direction=way)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(50)
    return view


def box(node):
    x, w = float(node.get("layout_x")), float(node.get("layout_width"))
    return x, x + w


@pytest.mark.parametrize("way", ["ltr", pytest.param("rtl", marks=pytest.mark.xfail(strict=True, reason="on the dev engine (0.6.18.dev11) an rtl node's tooltip (the toolkit shifts it by the anchor's width, likely now on top of the engine's own start edge) is the tooltip is x 240 to 440 under a node at 240 to 300 (its right edge should be 300); the toolkit follows the engine in a separate change"))])
def test_a_tooltip_lines_up_with_the_start_edge_of_its_node(tmp_path, way):
    view = opened(tmp_path / way, "    Container { Name: b, Style { Width: 60, Height: 40, Background: primary, Margin_Start: 200 }, Tooltip: A tooltip that is much longer than its node }\n", way)
    anchor = box(view.node("root.b"))
    view._show_tip(next(i for i in view.handle.composition.walk() if i.id == "root.b"))
    for _ in range(4):
        view.window.advance(16)
    layer = next(iter(view._tips.values()))[0]
    left, right = box(layer)
    assert right - left > 60
    assert abs((right - anchor[1]) if way == "rtl" else (left - anchor[0])) <= 1.0, (way, anchor, (left, right))


@pytest.mark.parametrize("way", ["ltr", pytest.param("rtl", marks=pytest.mark.xfail(strict=True, reason="on the dev engine (0.6.18.dev11) a node anchored by its style to an rtl anchor (shifted by the toolkit, likely now on top of the engine's own start edge) is x 240 to 380 under an anchor at 240 to 300 (its right edge should be 300); the toolkit follows the engine in a separate change"))])
def test_a_node_anchored_by_its_style_lines_up_with_the_start_edge_of_its_anchor(tmp_path, way):
    body = ("    Container { Name: target, Style { Width: 60, Height: 40, Background: primary, Margin_Start: 200 } }\n"
            "    Container { Name: pop, Style { Anchor: target, Placement: below, Width: 140, Height: 30, Background: secondary } }\n")
    view = opened(tmp_path / way, body, way)
    anchor = box(view.node("root.target"))
    left, right = box(view.node("root.pop"))
    assert abs((right - anchor[1]) if way == "rtl" else (left - anchor[0])) <= 1.0, (way, anchor, (left, right))
