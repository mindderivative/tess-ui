"""The scrim of a modal layer (the Scrim foundation note): the role `scrim` at 32 percent over the whole window, faded in over 500 ms and out over 150 ms
(linear), at once under reduced motion, pressed to dismiss only where the modal is dismissible, and never in the accessibility tree."""

import math

import tess_re

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.overlays import Dialog, NavigationDrawer, SideSheet
from tess_ui.scrim import FADE_IN_MS, FADE_OUT_MS, FILL, OPACITY

BASE = tokens.baseline_scheme()
FULL = round(OPACITY * 255)  # the 8-bit alpha of the scrim at its full opacity


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.shown = Signal(False)


def opened(tmp_path, props="", modal=True, **app_options):
    """The view with one Overlay (`Name: d`, a card in it); `props` are more TDL lines for the Overlay."""
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 600, Height: 500 }}
  Children {{
    Overlay {{
      Name: d
      Open: <| shown |>
      Modal: {"true" if modal else "false"}
      {props}
      Children {{
        Container {{
          Name: card
          Style {{ Width: 200, Height: 100, Background: surface }}
        }}
      }}
    }}
  }}
}}
""")
    app = App(root=tmp_path, **app_options)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return view, app.bindings.viewmodel_for("main")


def advance(view, ms):
    for _ in range(math.ceil(ms / 16)):
        view.window.advance(16)


def alpha(node):
    return node.get("fill")[3]


def frames_until(view, done, limit=80):
    """How many 16 ms frames until `done()`; None if it takes more than `limit`."""
    for n in range(1, limit + 1):
        view.window.advance(16)
        if done():
            return n
    return None


def test_the_scrim_is_the_role_at_32_percent():
    assert FILL == "scrim@32%" and OPACITY == 0.32 and (FADE_IN_MS, FADE_OUT_MS) == (500, 150)


def test_it_fades_in_over_500_ms_linearly(tmp_path):
    view, vm = opened(tmp_path)
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    view.window.advance(16)
    seen = [alpha(layer)]
    assert 0 < seen[0] < FULL // 4  # the first frame is nearly clear
    n = 1
    while alpha(layer) < FULL and n < 80:
        view.window.advance(16)
        seen.append(alpha(layer))
        n += 1
    assert seen == sorted(seen) and 500 <= n * 16 <= 533  # AC-SCR-9: the opacity is whole between 500 and 533 ms
    assert layer.get("fill") == (*view._scheme["scrim"][:3], FULL)
    mid = seen[len(seen) // 2]
    assert abs(mid - FULL / 2) <= 4  # linear


def test_it_leaves_with_the_modal_and_fades_out_over_150_ms(tmp_path):
    view, vm = opened(tmp_path)
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    advance(view, 600)
    view.window.simulate("key_down", key="escape")
    view.window.advance(16)
    assert vm.shown.get() is False and not view._shown_layers  # the modal is gone in one frame: input and focus are back
    ghost = view._scrims["root.d"]._ghost
    assert ghost is not None and 0 < alpha(ghost) < FULL  # what is left is the scrim alone, fading
    assert (ghost.get("hit_testable"), ghost.get("a11y_hidden")) == (False, True)
    assert not ghost.get("role") and not ghost.get("focusable")
    n = 1 + (frames_until(view, lambda: view._scrims["root.d"]._ghost is None) or 99)
    assert 150 <= n * 16 <= 183 + 16  # AC-SCR-9: gone between 150 and 183 ms (the press frame counts)
    assert layer.get("fill")[3] == FULL  # the layer is whole again for the next opening


def test_a_modal_closed_before_it_has_faded_in_opens_whole_again(tmp_path):
    view, vm = opened(tmp_path)
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    advance(view, 80)
    assert 0 < alpha(layer) < FULL
    vm.shown.set(False)
    advance(view, 400)
    vm.shown.set(True)
    advance(view, 600)
    assert alpha(layer) == FULL


def test_opening_again_while_it_fades_out_leaves_one_scrim(tmp_path):
    view, vm = opened(tmp_path)
    vm.shown.set(True)
    advance(view, 600)
    vm.shown.set(False)
    advance(view, 32)
    assert view._scrims["root.d"]._ghost is not None
    vm.shown.set(True)
    advance(view, 16)
    assert view._scrims["root.d"]._ghost is None


def test_under_reduced_motion_it_is_there_in_one_frame_and_gone_in_one(tmp_path):
    view, vm = opened(tmp_path, reduced_motion=True)
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    view.window.advance(16)
    assert alpha(layer) == FULL  # AC-SCR-9 / AC-DLG-17
    vm.shown.set(False)
    view.window.advance(16)
    assert not view._shown_layers and view._scrims["root.d"]._ghost is None


def test_a_theme_that_changes_the_role_changes_the_scrim(tmp_path):
    view, vm = opened(tmp_path)
    view.set_theme(theme_seed=(103, 80, 164, 255), dark=False, custom_theme_spec={"colors": {"scrim": "#101010"}})
    vm.shown.set(True)
    advance(view, 600)
    assert view._built.nodes["root.d"].get("fill") == (0x10, 0x10, 0x10, FULL)  # AC-SCR-3: the opacity is applied to the role


def test_it_covers_the_whole_window_and_is_not_a_role_or_a_tab_stop(tmp_path):
    view, vm = opened(tmp_path)
    vm.shown.set(True)
    advance(view, 600)
    layer = view._built.nodes["root.d"]
    root = view.window.root
    assert (layer.get("layout_x"), layer.get("layout_y")) == (0.0, 0.0)
    assert (layer.get("layout_width"), layer.get("layout_height")) == (root.get("layout_width"), root.get("layout_height"))  # AC-SCR-4
    assert not layer.get("role") and not layer.get("label") and not layer.get("focusable")  # nothing for a screen reader to announce


def test_a_press_on_the_scrim_closes_a_dismissible_modal_and_a_press_on_the_card_does_not(tmp_path):
    view, vm = opened(tmp_path)
    vm.shown.set(True)
    advance(view, 100)
    card = view.node("root.d.card")
    x, y = card.get("layout_x") + 50, card.get("layout_y") + 50
    view.window.simulate("pointer_down", x=x, y=y)
    view.window.simulate("pointer_up", x=x, y=y)
    view.window.advance(16)
    assert vm.shown.get() is True
    view.window.simulate("pointer_down", x=5, y=5)
    view.window.simulate("pointer_up", x=5, y=5)
    view.window.advance(16)
    assert vm.shown.get() is False


def test_a_modal_that_is_not_dismissible_keeps_its_scrim_on_a_press_and_on_escape(tmp_path):
    view, vm = opened(tmp_path, "Dismissible: false")
    vm.shown.set(True)
    advance(view, 600)
    view.window.simulate("pointer_down", x=5, y=5)
    view.window.simulate("pointer_up", x=5, y=5)
    view.window.simulate("key_down", key="escape")
    advance(view, 200)
    layer = view._built.nodes["root.d"]
    assert vm.shown.get() is True and view._shown_layers and alpha(layer) == FULL  # AC-SCR-7


def test_a_modal_in_view_that_is_not_modal_draws_no_scrim(tmp_path):
    view, vm = opened(tmp_path, modal=False)
    vm.shown.set(True)
    advance(view, 600)
    layer = view._built.nodes["root.d"]
    assert view._shown_layers and not view._scrims  # AC-SCR-5: no scrim, no fade
    assert not layer.get("fill") or alpha(layer) == 0


# -- the overlays written in Python ------------------------------------------------------------------------------------------

def window_with_anchor():
    window = tess_re.Window(width=800, height=600)
    window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, gap=0, align_items="flex_start")
    anchor = window.create("box", width=100, height=40, focusable=True, role="button")
    window.root.add_child(anchor)
    window.advance(16)
    return window, anchor


def frames(window, ms):
    for _ in range(math.ceil(ms / 16)):
        window.advance(16)


def press(window, x, y):
    window.simulate("pointer_down", x=x, y=y)
    window.simulate("pointer_up", x=x, y=y)
    window.advance(16)


def test_a_python_dialog_fades_its_scrim_in_and_out():
    window, anchor = window_with_anchor()
    anchor.focus()
    d = Dialog(window, "Hi", "There", actions=[("OK", None)])
    d.open()
    window.advance(16)
    assert 0 < d.node.get("fill")[3] < FULL
    frames(window, 600)
    assert d.node.get("fill") == (*BASE["scrim"][:3], FULL)  # the role, at 32 percent
    d.close()
    window.advance(16)
    assert not d.is_open and anchor.get("focused")  # the dialog is gone and the focus is back at once
    ghost = d._scrim._ghost
    assert ghost is not None and 0 < ghost.get("fill")[3] < FULL
    frames(window, 200)
    assert d._scrim._ghost is None and d.node.get("fill")[3] == FULL


def test_a_press_on_the_scrim_closes_the_python_side_sheet_and_the_drawer():
    window, _ = window_with_anchor()
    sheet = SideSheet(window, label="Filters")  # at the window's end
    sheet.open()
    frames(window, 600)
    press(window, 790, 300)  # on the sheet: it stays
    assert sheet.is_open
    press(window, 10, 300)  # on the scrim
    assert not sheet.is_open
    drawer = NavigationDrawer(window, ["One", "Two"], ["home", "star"])  # at the window's start
    drawer.open()
    frames(window, 600)
    press(window, 790, 300)
    assert not drawer.is_open


def test_fade_in_sets_the_overlays_scrim_and_card_fade_to_150_ms(tmp_path):
    view, vm = opened(tmp_path, props="Fade_In_Ms: 150")
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    view.window.advance(16)
    card = view.node("root.d.card")
    assert 0 < alpha(layer) < FULL and 0.0 <= card.get("opacity") < 1.0  # the first frame is mid-fade
    advance(view, 48)
    assert 0 < alpha(layer) < FULL  # still under way at 64 ms of 150
    advance(view, 160)
    assert alpha(layer) == FULL and card.get("opacity") == 1.0
    assert layer.get("fill") == (*view._scheme["scrim"][:3], FULL)


def test_a_default_overlay_still_takes_500_ms_and_its_card_is_not_faded(tmp_path):
    view, vm = opened(tmp_path)
    layer = view._built.nodes["root.d"]
    vm.shown.set(True)
    advance(view, 200)
    card = view.node("root.d.card")
    assert 0 < alpha(layer) < FULL and card.get("opacity") == 1.0


def test_fade_in_is_immediate_under_reduced_motion(tmp_path):
    view, vm = opened(tmp_path, props="Fade_In_Ms: 150", reduced_motion=True)
    vm.shown.set(True)
    advance(view, 32)
    assert alpha(view._built.nodes["root.d"]) == FULL and view.node("root.d.card").get("opacity") == 1.0
