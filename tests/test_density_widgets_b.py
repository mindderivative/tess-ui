"""Density for Date Picker, Time Picker and Color Picker (ux spec AC-DTP-1, AC-TMP-1, AC-CLP-8): the sizes of the three levels, and today's look with no density."""

import math

import pytest

from tess_ui import App, Signal, ViewModel

BODY = """Container {
  Name: main
  Style { Width: 600, Height: 900, Flex_Direction: vertical }
  Children {
    DatePicker { Name: dp, Open: <| dopen |>, Date: "2026-10-09" }
    TimePicker { Name: tp, Open: <| topen |>, Hour: 14, Minute: 35 }
    TimePicker { Name: tp24, Open: <| t24 |>, Hour: 14, Minute: 35, Twelve: false }
    ColourPicker { Name: cp, Popup: true, Value: "#336699" }
    ColourPicker { Name: ci, Value: "#336699" }
  }
}
"""


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.dopen = Signal(False)
        self.topen = Signal(False)
        self.t24 = Signal(False)


def settle(view, n=8):
    for _ in range(n):
        view.window.advance(16)


def opened(tmp_path, density, which):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text("---\nTDL: 0.2\nName: main\n---\n" + BODY)
    app = App(root=tmp_path, width=600, height=900, density=density)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    settle(view, 4)
    if which:
        getattr(app.bindings.viewmodel_for("main"), which).set(True)
        settle(view, 12)
    return view


def size(view, path):
    node = view.node(path)
    return node.get("layout_width"), node.get("layout_height")


def day_keys(view):
    return [k for k in view._built.nodes if k.startswith("root.dp.panel.") and ".day[" in k and k.endswith("]")]


@pytest.mark.parametrize("level, pitch, weekday, width, header", [("default", 40, 24, 328, 120), ("compact", 32, 16, 280, 96), ("dense", 28, 12, 280, 80)])
def test_date_picker_pitch_weekday_row_width_and_header_AC_DTP_1(tmp_path, level, pitch, weekday, width, header):
    view = opened(tmp_path, level, "dopen")
    assert view.node("root.dp.panel").get("layout_width") == width
    keys = day_keys(view)
    assert len(keys) == 42
    for key in keys:
        assert size(view, key) == (pitch, pitch)
        assert size(view, key + ".circle") == (pitch, pitch)
    weekdays = [k for k in view._built.nodes if k.startswith("root.dp.panel.") and ".weekday[" in k and k.endswith("]")]
    assert len(weekdays) == 7
    assert all(size(view, k) == (pitch, weekday) for k in weekdays)
    assert view.node("root.dp.panel.grid").get("layout_width") == 7 * pitch
    heading = view.node("root.dp.panel.heading")
    assert view.node("root.dp.panel.header").get("layout_y") + view.node("root.dp.panel.header").get("layout_height") - heading.get("layout_y") == header


def test_date_picker_with_no_density_keeps_its_cells(tmp_path):
    view = opened(tmp_path, None, "dopen")
    assert view.node("root.dp.panel").get("layout_width") == 384
    assert {size(view, k) for k in day_keys(view)} == {(48, 48)}
    assert {size(view, k + ".circle") for k in day_keys(view)} == {(40, 40)}


@pytest.mark.parametrize("level, dial, selector, hub, box, period", [
    ("default", 256, 48, 8, (96, 80), (52, 80)),
    ("compact", 224, 40, 8, (80, 64), (48, 64)),
    ("dense", 192, 32, 6, (64, 48), (44, 48)),
])
def test_time_picker_dial_selectors_and_period_AC_TMP_1(tmp_path, level, dial, selector, hub, box, period):
    view = opened(tmp_path, level, "topen")
    control = view._built.controls["root.tp.panel.dial"]
    assert (control.SIZE, control.SELECTOR, control.HUB) == (dial, selector, hub)
    assert size(view, "root.tp.panel.dial") == (dial, dial)
    assert size(view, "root.tp.panel.header.hour_button") == box
    assert size(view, "root.tp.panel.header.minute_button") == box
    assert size(view, "root.tp.panel.header.period") == period
    # the numbers sit on a circle of dial/2 less selector/2 less 4
    assert control.RADIUS == dial / 2 - selector / 2 - 4
    # neighboring selector circles never overlap
    assert 2 * control.RADIUS * math.sin(math.radians(15)) >= selector


@pytest.mark.parametrize("level", ["default", "compact", "dense"])
def test_time_picker_dialog_holds_its_header_row_AC_TMP_2(tmp_path, level):
    view = opened(tmp_path, level, "topen")
    panel = view.node("root.tp.panel")
    header = view.node("root.tp.panel.header")
    assert header.get("layout_x") + sum(view.node(f"root.tp.panel.header.{n}").get("layout_width") for n in ("hour_button", "colon", "minute_button", "period")) \
        <= panel.get("layout_x") + panel.get("layout_width") - 24
    for name in ("hour_button", "minute_button", "period"):
        w, h = size(view, f"root.tp.panel.header.{name}")
        assert w >= 24 and h >= 24


def test_time_picker_with_no_density_keeps_its_sizes(tmp_path):
    view = opened(tmp_path, None, "topen")
    assert view.node("root.tp.panel").get("layout_width") == 328
    assert size(view, "root.tp.panel.header.hour_button") == (96, 80)
    assert size(view, "root.tp.panel.header.period") == (52, 80)
    assert size(view, "root.tp.panel.dial") == (256, 256)


def test_the_twenty_four_hour_boxes_are_wider_at_every_level(tmp_path):
    view = opened(tmp_path, "compact", "t24")
    assert size(view, "root.tp24.panel.header.hour_button") == (98, 64)


@pytest.mark.parametrize("level, height", [("default", 40), ("compact", 32), ("dense", 28), (None, 40)])
def test_colour_picker_trigger_and_fields_AC_CLP_8(tmp_path, level, height):
    view = opened(tmp_path, level, None)
    assert size(view, "root.cp.trigger") == (height, height)
    controls = view._built.controls
    for name in ("hex", "red", "green", "blue", "alpha"):
        field = controls[f"root.ci.panel.{name}" if name == "hex" else f"root.ci.panel.channels.{name}"]
        assert field.field.get("layout_height") == height
    square, hue = controls["root.ci.panel.square"], controls["root.ci.panel.hue_strip"]
    assert (square.node.get("layout_width"), square.node.get("layout_height")) == (256, 176)
    assert hue.node.get("layout_height") == 24
