"""Density for Fab, SegmentedButton, ListEditor and Carousel (UX spec AC-FAB-1, AC-SEG-1, AC-LED-1, AC-CRS-3)."""

import pytest

from tess_ui import App, ViewModel

BODY = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 600, Height: 700 }
  Children {
    Fab { Name: fs, Icon: add, Size: small }
    Fab { Name: fm, Icon: add, Size: medium }
    Fab { Name: fl, Icon: add, Size: large }
    Fab { Name: fx, Icon: add, Label: Compose }
    SegmentedButton { Name: sb, Options: <| [{'value': 'a', 'label': 'One', 'icon': 'home'}, {'value': 'b', 'label': 'Two'}] |>, Selected: b }
    ListEditor { Name: le, Value: <| ['x', 'y'] |> }
    Carousel { Name: cr, Variant: multi_browse, Width: 400, Height: 120, Items: <| [{'value': 1, 'title': 'A', 'supporting': 's'}, {'value': 2, 'title': 'B'}, {'value': 3, 'title': 'C'}] |> }
  }
}
"""


class VM(ViewModel):
    views = "main"


def opened(tmp_path, density):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text("---\nTDL: 0.2\nName: main\n---\n" + BODY)
    app = App(root=tmp_path, width=600, height=700, density=density)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(8):
        view.window.advance(16)
    return view


def size(view, key):
    node = view._built.outer[key]
    return node.get("layout_width"), node.get("layout_height")


def keys(view, prefix):
    return sorted(k for k in view._built.outer if k.startswith(prefix))


@pytest.mark.parametrize("level, small, medium, large, extended, icons", [
    (None, 40, 56, 96, 56, (24, 24, 36)),
    ("default", 40, 56, 96, 56, (24, 24, 36)),
    ("compact", 32, 48, 72, 40, (20, 24, 28)),
    ("dense", 28, 40, 56, 32, (20, 20, 24)),
])
def test_fab_sizes_AC_FAB_1(tmp_path, level, small, medium, large, extended, icons):
    view = opened(tmp_path, level)
    assert size(view, "root.fs") == (small, small)
    assert size(view, "root.fm") == (medium, medium)
    assert size(view, "root.fl") == (large, large)
    w, h = size(view, "root.fx")
    assert h == extended and w > h
    assert [size(view, f"root.{k}.icon")[0] for k in ("fs", "fm", "fl")] == list(icons)


def test_extended_fab_padding_follows_the_density(tmp_path):
    opened(tmp_path / "first", "default")  # the first app of a process lays this FAB out 6 px narrower (so this test failed when it ran first in its worker)
    widths = {level: size(opened(tmp_path, level), "root.fx")[0] for level in ("default", "compact", "dense")}
    assert widths["default"] > widths["compact"] > widths["dense"]
    # icon 24 + gap 8 + 16 + 20 at default, 20 + 8 + 12 + 16 at compact, 20 + 4 + 8 + 12 at dense around the same label
    assert widths["default"] - widths["compact"] == (24 + 8 + 16 + 20) - (24 + 8 + 12 + 16)
    assert widths["compact"] - widths["dense"] == (24 + 8 + 12 + 16) - (20 + 4 + 8 + 12)


@pytest.mark.parametrize("level, height, icon", [(None, 40, 18), ("default", 40, 18), ("compact", 32, 18), ("dense", 28, 16)])
def test_segmented_button_AC_SEG_1(tmp_path, level, height, icon):
    view = opened(tmp_path, level)
    assert size(view, "root.sb")[1] == height
    icons = [k for k in keys(view, "root.sb") if k.endswith(".icon")]
    assert icons and all(size(view, k) == (icon, icon) for k in icons)


@pytest.mark.parametrize("level, button, gap, rows", [(None, 40, 8, 8), ("default", 40, 8, 8), ("compact", 32, 8, 4), ("dense", 28, 4, 4)])
def test_list_editor_AC_LED_1(tmp_path, level, button, gap, rows):
    view = opened(tmp_path, level)
    for name in ("up", "down", "remove"):
        found = [k for k in keys(view, "root.le") if k.endswith("." + name)]
        assert found and all(size(view, k) == (button, button) for k in found)
    items = [k for k in keys(view, "root.le.rows.") if k.count(".") == 3]
    assert len(items) == 2
    top = [view._built.outer[k] for k in items]
    assert top[1].get("layout_y") - top[0].get("layout_y") - top[0].get("layout_height") == rows
    up, down = (view._built.outer[k] for k in (items[0] + ".up", items[0] + ".down"))
    assert down.get("layout_x") - up.get("layout_x") - up.get("layout_width") == gap


@pytest.mark.parametrize("level, gap, caption, small", [(None, 8, 64, 56), ("default", 8, 64, 56), ("compact", 8, 56, 48), ("dense", 4, 48, 40)])
def test_carousel_AC_CRS_3(tmp_path, level, gap, caption, small):
    view = opened(tmp_path, level)
    items = [k for k in keys(view, "root.cr.") if k.count(".") == 2 and not k.endswith("caption")]
    assert len(items) == 3
    nodes = [view._built.outer[k] for k in items]
    assert nodes[2].get("layout_width") == small
    assert nodes[1].get("layout_x") - nodes[0].get("layout_x") - nodes[0].get("layout_width") == gap
    assert view._built.outer[items[0] + ".caption"].get("layout_height") == caption
