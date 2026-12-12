"""Carousel: the caption band is `scrim` at 0.60, an item has a state layer and lifts on hover, and a disabled item is dimmed and inert (AC-CRS-1, 10, 11, 14)."""

from test_carousel import item, opened, role, settle


def test_the_caption_band_is_scrim_at_60_percent(tmp_path):
    view, _ = opened(tmp_path)
    fill = view.node("root.c.item[i0].caption").get("fill")
    assert fill[:3] == role(view, "scrim")[:3] and fill[3] == round(0.60 * 255)


def test_an_item_has_a_state_layer_and_no_shadow_at_rest(tmp_path):
    view, _ = opened(tmp_path)
    assert view.interaction("root.c.item[i0]") is not None
    assert not item(view, 0).get("shadows")


def test_an_item_lifts_while_the_pointer_is_over_it_and_is_flat_when_it_leaves(tmp_path):
    view, _ = opened(tmp_path)
    view.window.simulate("pointer_enter", node=item(view, 1))
    settle(view, 20)
    assert item(view, 1).get("shadows") and not item(view, 0).get("shadows")
    view.window.simulate("pointer_leave", node=item(view, 1))
    settle(view, 20)
    assert not item(view, 1).get("shadows")


def test_a_disabled_item_is_dimmed_and_takes_no_focus_and_no_press(tmp_path):
    items = "Items { Item { Value: a, Title: A } Item { Value: b, Title: B, Disabled: true } Item { Value: c, Title: C } }"
    view, vm = opened(tmp_path, items=items)
    off, on = view.node("root.c.item[b]"), view.node("root.c.item[a]")
    assert off.get("disabled") is True and abs(view._built.outer["root.c.item[b]"].get("opacity") - 0.38) < 0.01 and not off.get("focusable")
    assert on.get("focusable") and on.get("opacity") == 1.0
    view.window.simulate("click", node=off)
    settle(view, 4)
    assert vm.chosen.get() == ""
    view.window.simulate("click", node=on)
    settle(view, 4)
    assert vm.chosen.get() == "a"
