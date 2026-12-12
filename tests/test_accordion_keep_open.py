"""The accordion content is a region (AC-ACC-07), and `Keep_One_Open` keeps one section open (AC-ACC-08)."""

from test_accordion import ITEMS, VM, head, settle, single, start


def group(tmp_path, props):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 400, Height: 500 }}
  Children {{
    AccordionGroup {{
      Name: g
      Items {{ {ITEMS} }}
      {props or 'Open: <| open |>'}
    }}
  }}
}}
""")
    return start(tmp_path)


def test_the_content_is_a_region_named_by_the_title(tmp_path):
    view, _ = single(tmp_path)
    content = view.node("root.ac.content")
    assert content.get("role") == "region" and content.get("label") == "Details"


def test_without_the_option_the_open_header_closes_as_before(tmp_path):
    view, vm = group(tmp_path, "")
    assert head(view, "b").get("disabled") is False
    view.window.simulate("click", node=head(view, "b"))
    settle(view, 6)
    assert vm.open.get() == ""


def test_the_open_header_is_disabled_and_a_press_does_not_close_it(tmp_path):
    view, vm = group(tmp_path, "Open: <| open |>\n      Keep_One_Open: true")
    assert [head(view, k).get("disabled") for k in "abc"] == [False, True, False]
    view.window.simulate("click", node=head(view, "b"))
    settle(view, 6)
    assert vm.open.get() == "b" and head(view, "b").get("expanded") is True


def test_enter_and_space_on_the_open_header_do_nothing(tmp_path):
    view, vm = group(tmp_path, "Open: <| open |>\n      Keep_One_Open: true")
    head(view, "b").focus()
    settle(view, 2)
    for key in ("enter", "space"):
        view.window.simulate("key_down", key=key)
        settle(view, 6)
    assert vm.open.get() == "b"


def test_opening_another_moves_the_disabled_state_with_it(tmp_path):
    view, vm = group(tmp_path, "Open: <| open |>\n      Keep_One_Open: true")
    view.window.simulate("click", node=head(view, "c"))
    settle(view, 6)
    assert vm.open.get() == "c" and [head(view, k).get("disabled") for k in "abc"] == [False, False, True]
    assert [head(view, k).get("expanded") for k in "abc"] == [False, False, True]


def test_multiple_mode_ignores_the_option(tmp_path):
    view, _ = group(tmp_path, "Mode: multiple\n      Keep_One_Open: true\n      Open: <| many |>")
    assert [head(view, k).get("disabled") for k in "abc"] == [False, False, False]
