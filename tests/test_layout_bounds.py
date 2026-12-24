"""Where things are laid out, headless: the RichEditor's color popup inside a low window, its toolbar inside a narrow editor, and the context menu of Swipe Actions inside
the window when it is asked for near each corner. A node outside the window or its editor cannot be reached by a pointer."""

import pytest

from tess_ui import App, Signal, ViewModel
from tess_ui.rich_images import FolderImages, inline_images_supported
from tess_ui.richtext_model import RichDoc

HEADER = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
"""

EDITOR = """Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 100%, Height: 100% }}
  Children {{
    Container {{ Name: above, Style {{ Width: 10, Height: {above}, Flex: none }} }}
    RichEditor {{
      Name: notes
      Document: <| doc |>
      Images: <| images |>
      Style {{ Width: {width}, Height: {height}, Flex: none }}
    }}
  }}
}}
"""

#: The buttons of the toolbar on every engine; an engine that draws pictures has `image` too.
BUTTONS = ("heading", "bold", "italic", "underline", "strike", "color", "link", "bulleted", "numbered", "quote", "code")


class EditorVM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.doc = Signal(RichDoc("see the terms"))
        self.images = Signal(None)


def settle(view, n=30):
    for _ in range(n):
        view.window.advance(16)


def rect(node):
    return tuple(float(node.get(name)) for name in ("layout_x", "layout_y", "layout_width", "layout_height"))


def assert_inside(node, box, what):
    x, y, w, h = rect(node)
    left, top, width, height = box
    assert w > 0 and h > 0, f"{what} has no size: {(x, y, w, h)}"
    assert x >= left - 0.5 and y >= top - 0.5 and x + w <= left + width + 0.5 and y + h <= top + height + 0.5, f"{what} at {(x, y, w, h)} is not inside {box}"


def open_page(tmp_path, body, viewmodel, size):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + body)
    app = App(root=tmp_path, width=size[0], height=size[1], dark=False)
    app.bind(viewmodel)
    view = app.open_view("Main")
    app.show("main")
    settle(view)
    return view


def click(view, path):
    view.window.simulate("click", view.node(path))
    settle(view)


PALETTE = "root.notes.color_popup.palette"


def open_custom_color(view):
    click(view, "root.notes.toolbar.color")
    click(view, f"{PALETTE}.custom_color")


@pytest.mark.parametrize("above", [0, 200, 300], ids=["editor at the top", "editor in the middle", "editor at the bottom"])
def test_the_color_popups_apply_is_inside_a_window_500_high(tmp_path, above):
    size = (760, 500)
    view = open_page(tmp_path, EDITOR.format(above=above, width=640, height=200), EditorVM, size)
    open_custom_color(view)
    assert_inside(view.node(f"{PALETTE}.custom_apply"), (0, 0, *size), "Apply")


class PaleVM(EditorVM):
    """A document whose color is hard to read, so the popup carries its warning too."""

    def __init__(self):
        super().__init__()
        doc = RichDoc("see the terms")
        doc.set_marks(0, 13, color="#fefefe")
        self.doc.set(doc)


def open_pale_picker(tmp_path, size):
    view = open_page(tmp_path, EDITOR.format(above=0, width=640, height=200), PaleVM, size)
    view.node("root.notes.body.editor").set(selection=(0, 4))
    settle(view)
    open_custom_color(view)
    return view


def assert_popup_inside(view, size):
    window = (0, 0, *size)
    assert_inside(view.node(PALETTE), window, "the popup")
    assert_inside(view.node(f"{PALETTE}.custom_apply"), window, "Apply")
    assert_inside(view.node(f"{PALETTE}.color_warning"), window, "the warning")


@pytest.mark.parametrize("height", [500, 360, 300])
def test_the_whole_color_popup_with_its_low_contrast_warning_is_inside_a_low_window_and_the_picker_scrolls(tmp_path, height):
    size = (760, height)
    view = open_pale_picker(tmp_path, size)
    assert_popup_inside(view, size)
    scroll = view._built.outer[f"{PALETTE}.custom_scroll"]
    assert 0 < rect(scroll)[3] < rect(view.node(f"{PALETTE}.custom_scroll"))[3], "the picker is not shortened"
    for _ in range(5):  # hue, hex and the channel fields are under the fold
        view.window.simulate("key_down", key="tab")
        settle(view, 5)
    assert float(scroll.get("scroll_offset")) > 0, "the field the keyboard is on is not scrolled to"


def test_the_color_popup_follows_the_window_when_it_is_resized(tmp_path):
    view = open_pale_picker(tmp_path, (760, 900))
    scroll = view._built.outer[f"{PALETTE}.custom_scroll"]
    whole = rect(scroll)[3]
    assert whole == rect(view.node(f"{PALETTE}.custom_scroll"))[3], "a tall window shows the whole picker"
    for height in (320, 900):
        view.window.simulate("resize", width=760.0, height=float(height))
        settle(view)
        assert_popup_inside(view, (760, height))
    assert rect(scroll)[3] == whole


@pytest.mark.parametrize("width", [160, 240, 320, 640])
def test_every_toolbar_button_is_inside_a_narrow_editor_and_above_the_text(tmp_path, width):
    size = (width, 600)
    class PicturesVM(EditorVM):
        def __init__(self):
            super().__init__()
            self.images.set(FolderImages(tmp_path))

    view = open_page(tmp_path, EDITOR.format(above=0, width=width, height=500), PicturesVM, size)
    buttons = BUTTONS + ("image",) * inline_images_supported(view.window)
    editor = (0, 0, width, 500)
    text_top = rect(view.node("root.notes.body.editor"))[1]
    placed = []
    for name in buttons:
        node = view.node(f"root.notes.toolbar.{name}")
        assert_inside(node, editor, name)
        x, y, w, h = rect(node)
        assert y + h <= text_top + 0.5, f"{name} covers the text"
        for other, (ox, oy, ow, oh) in placed:
            assert x + w <= ox + 0.5 or ox + ow <= x + 0.5 or y + h <= oy + 0.5 or oy + oh <= y + 0.5, f"{name} covers {other}"
        placed.append((name, (x, y, w, h)))


class RowsVM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.ends = Signal([{"key": "pin", "label": "Pin"}, {"key": "archive", "label": "Archive"}, {"key": "delete", "label": "Delete", "destructive": True}])


def rows_page(height, count):
    """`count` rows of Swipe Actions, each 56 high, in a list that fills a window `height` high (the last row is half visible when they do not fit)."""
    rows = "".join(f"""
          SwipeActions {{
            Name: row{i}
            End_Actions: <| ends |>
            Children {{ Container {{ Name: content{i}, Interaction: true, A11y {{ Role: button, Label: Item, Focusable: true }}, Style {{ Width: 100%, Height: 56 }} }} }}
          }}""" for i in range(count))
    return f"""Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 100%, Height: 100% }}
  Children {{
    ScrollView {{
      Name: list
      Style {{ Width: 100%, Height: {height} }}
      Children {{
        Container {{
          Name: inner
          Style {{ Flex_Direction: vertical, Width: 100%, Height: {56 * count} }}
          Children {{{rows}
          }}
        }}
      }}
    }}
  }}
}}
"""


@pytest.mark.parametrize("size", [(600, 400), (240, 200)], ids=["a window", "a small window"])
@pytest.mark.parametrize("corner", ["top left", "top right", "bottom left", "bottom right"])
def test_the_context_menu_is_inside_the_window_at_every_corner(tmp_path, size, corner):
    width, height = size
    count = height // 56 + 1  # the last row is cut by the window's edge
    view = open_page(tmp_path, rows_page(height, count), RowsVM, size)
    vertical, horizontal = corner.split()
    row = 0 if vertical == "top" else count - 1
    path = f"root.list.inner.row{row}"
    x = 2 if horizontal == "left" else width - 2
    y = 2 if vertical == "top" else height - 2 - row * 56  # in the row, two pixels above the window's bottom edge
    view.window.simulate("secondary_click", node=view.node(f"{path}.content{row}"), x=x, y=y)
    settle(view)
    menu = view.node(f"{path}.context_menu.surface")
    assert_inside(menu, (0, 0, width, height), "the menu")
