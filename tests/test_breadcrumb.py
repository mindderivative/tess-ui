"""Breadcrumb (UX spec Breadcrumb, AC-BRC-*): a trail of links to the places above the current one, with the middle collapsing into an overflow menu.

The collapse rule is tested on `breadcrumb.layout` with a measuring function that makes every width a known number (8 dp per character), so the shown and hidden
lists at each width are exact; the view is tested with the engine's own measuring, against the same function.
"""

import pytest

from tess_ui import App, Signal, ViewModel, breadcrumb, tokens
from tess_ui.shipped import shipped_views

# -- the collapse rule, on known widths ----------------------------------------------------------------------------------------


def eight(text, size, weight):
    return 8.0 * len(text)


def shown(trail):
    """The trail left to right as the view draws it: item names, "…" for the overflow item."""
    return [r.name for r in trail.rows]


def crumbs(*labels):
    return [{"name": label, "value": "/" + label} for label in labels]


SIX = crumbs("Home", "Docs", "Work", "Code", "Test", "Last")  # each item is 4 * 8 + 2 * 12 = 56 dp wide; a separator row 18 + 2 + 56; the overflow item 40
#: Whole: 56 + 5 * (2 + 76) = 446. One hidden: 56 + (2 + 18 + 2 + 40) + 4 * 78 = 430; two: 352; three: 274; four: 196.
SIX_WIDTHS = [(1000, 0), (446, 0), (445, 1), (430, 1), (429, 2), (352, 2), (351, 3), (274, 3), (273, 4), (196, 4), (100, 4)]


@pytest.mark.parametrize("width, hidden", SIX_WIDTHS)
def test_the_overflow_item_hides_the_least_that_makes_the_rest_fit_AC_BRC_5(width, hidden):
    trail = breadcrumb.layout(SIX, width, measure=eight)
    assert [c.name for c in trail.hidden] == ["Docs", "Work", "Code", "Test"][:hidden]  # the ones after the first, in trail order
    assert shown(trail) == ["Home", *(["…"] if hidden else []), *["Docs", "Work", "Code", "Test", "Last"][hidden:]]


def test_nothing_is_hidden_when_the_trail_fits_and_when_its_width_is_not_known_yet_AC_BRC_5():
    for width in (446, 5000, 0, -1):
        trail = breadcrumb.layout(SIX, width, measure=eight)
        assert not trail.hidden and shown(trail) == ["Home", "Docs", "Work", "Code", "Test", "Last"]
        assert all(r.kind != "overflow" for r in trail.rows)


@pytest.mark.parametrize("count", [2, 3, 6, 10])
def test_the_first_and_the_last_item_show_at_every_width_AC_BRC_5(count):
    items = crumbs(*[f"Item{i}" for i in range(count)])
    for width in range(1, 900, 7):
        trail = breadcrumb.layout(items, width, measure=eight)
        assert trail.rows[0].name == "Item0" and trail.rows[0].kind == "link"
        assert trail.rows[-1].name == f"Item{count - 1}" and trail.rows[-1].kind == "current"
        if trail.hidden:  # the overflow item sits second, and what it hides is the run of items after the first
            assert trail.rows[1].kind == "overflow" and [c.index for c in trail.hidden] == list(range(1, 1 + len(trail.hidden)))
            assert [r.index for r in trail.rows[2:]] == list(range(1 + len(trail.hidden), count))
        else:
            assert [r.index for r in trail.rows] == list(range(count))


def test_the_trail_never_hides_more_as_it_grows_AC_BRC_5():
    items = crumbs(*[f"Item{i}" for i in range(10)])
    counts = [len(breadcrumb.layout(items, width, measure=eight).hidden) for width in range(1, 1200, 3)]
    assert counts == sorted(counts, reverse=True)


def test_two_items_have_nothing_to_hide_and_one_is_just_the_current_place_AC_BRC_5():
    two = breadcrumb.layout(crumbs("Home", "Here"), 40, measure=eight)
    assert not two.hidden and shown(two) == ["Home", "Here"]
    one = breadcrumb.layout(crumbs("Here"), 500, measure=eight)
    assert [(r.kind, r.separator) for r in one.rows] == [("current", "")]
    assert breadcrumb.layout([], 500, measure=eight).rows == []


def test_the_current_item_is_the_last_and_the_only_one_that_is_not_a_link_AC_BRC_3():
    trail = breadcrumb.layout(SIX, 1000, measure=eight)
    assert [r.kind for r in trail.rows] == ["link"] * 5 + ["current"]
    assert [r.separator for r in trail.rows] == ["", "icon", "icon", "icon", "icon", "icon"]  # a separator never starts the trail


def test_the_last_item_is_measured_in_the_prominent_weight_and_the_rest_in_the_body_weight():
    seen = {}

    def spy(text, size, weight):
        seen[text] = (size, weight)
        return 8.0 * len(text)

    breadcrumb.layout(crumbs("Home", "Here"), 1000, measure=spy)
    assert seen["Home"] == (14.0, 400.0) and seen["Here"] == (14.0, 500.0)
    seen.clear()
    breadcrumb.layout(crumbs("Home", "Here"), 1000, density="dense", measure=spy)
    assert seen["Home"] == (13.0, 400.0)  # the dense body role


# -- truncation ------------------------------------------------------------------------------------------------------------------

LONG = "L" * 50  # 400 dp of label, 424 with the padding


def test_a_label_wider_than_the_maximum_ends_with_an_ellipsis_and_has_a_tooltip_with_the_whole_label_AC_BRC_8():
    trail = breadcrumb.layout(crumbs("Home", LONG, "Here"), 5000, measure=eight)
    long = trail.rows[1]
    assert (long.width, long.truncated, long.tooltip) == (160.0, True, LONG)
    assert [(r.truncated, r.tooltip) for r in (trail.rows[0], trail.rows[2])] == [(False, ""), (False, "")]  # a short item has none
    wide = breadcrumb.layout(crumbs("Home", LONG, "Here"), 5000, max_item_width=500, measure=eight)
    assert (wide.rows[1].truncated, wide.rows[1].tooltip) == (False, "")


def test_the_overflow_item_has_the_tooltip_more_items_and_a_count_AC_BRC_8():
    trail = breadcrumb.layout(SIX, 300, measure=eight)
    more = trail.rows[1]
    assert (more.kind, more.tooltip, more.description) == ("overflow", "More items", "3 hidden items")
    assert breadcrumb.layout(SIX, 300, overflow_label="Mehr", measure=eight).rows[1].tooltip == "Mehr"
    assert breadcrumb.layout(SIX, 430, measure=eight).rows[1].description == "1 hidden item"


def test_when_only_the_first_the_overflow_item_and_the_last_fit_the_last_label_truncates_first_AC_BRC_6():
    items = crumbs("Home", "Docs", "Work", "Code", LONG)
    # the first is 56 wide, the overflow row 18 + 2 + 40, the last row 18 + 2 + its width, which is 160 at most; the three parts are 2 apart
    base = 56 + 60 + 20 + 2 * 2
    whole = breadcrumb.layout(items, base + 160, measure=eight)
    assert shown(whole) == ["Home", "…", LONG] and whole.rows[-1].width == 160.0 and whole.rows[-1].tooltip == LONG  # truncated to the maximum, as it always is
    narrower = breadcrumb.layout(items, base + 100, measure=eight)
    assert shown(narrower) == ["Home", "…", LONG] and narrower.rows[-1].width == 100.0 and narrower.rows[-1].tooltip == LONG
    assert narrower.rows[0].width == 56.0 and not narrower.rows[0].truncated  # the first keeps its label while the last has room to give


def test_a_squeezed_item_keeps_a_label_of_48_dp_and_then_the_first_item_gives_way_AC_BRC_6():
    items = crumbs(LONG, "Docs", LONG)
    floor = 48 + 24  # a label of 48 dp and the padding
    trail = breadcrumb.layout(items, 330, measure=eight)  # 160 + 60 + (20 + 160) + 4 = 404 with the overflow item: the last gives the 74 that do not fit
    assert shown(trail) == [LONG, "…", LONG] and [r.width for r in (trail.rows[0], trail.rows[-1])] == [160.0, 160.0 - 74]
    for width in (100, 50, 1):  # below the floor the container clips at its end edge
        trail = breadcrumb.layout(items, width, measure=eight)
        assert [r.width for r in (trail.rows[0], trail.rows[-1])] == [floor, floor]
        assert trail.rows[0].truncated and trail.rows[-1].truncated and trail.rows[0].tooltip == LONG


def test_a_short_item_is_never_squeezed():
    trail = breadcrumb.layout(crumbs("Hi", "Here"), 30, measure=eight)
    assert [r.truncated for r in trail.rows] == [False, False]


# -- the path variant ------------------------------------------------------------------------------------------------------------


def test_the_path_variant_separates_with_a_slash_and_none_follows_the_root_AC_BRC_13():
    trail = breadcrumb.layout(crumbs("/", "data", "projects", "Docs"), 1000, variant="PATH", measure=eight)
    assert [r.name for r in trail.rows] == ["/", "data", "projects", "Docs"]
    assert [r.separator for r in trail.rows] == ["", "", "text", "text"]
    home = breadcrumb.layout(crumbs("~", "src", "Docs"), 1000, variant="PATH", measure=eight)
    assert [r.separator for r in home.rows] == ["", "text", "text"]  # a path under the home folder starts with ~, which is an item like any other


def test_the_path_variant_collapses_after_the_root_with_no_separator_before_the_overflow_item():
    items = crumbs("/", "data", "projects", "work", "Docs")
    trail = breadcrumb.layout(items, 120, variant="PATH", measure=eight)
    assert shown(trail) == ["/", "…", "Docs"] and [r.separator for r in trail.rows] == ["", "", "text"]


# -- the numbers -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("level, padding, icon, height", [("default", 12, 18, 40), ("compact", 8, 18, 32), ("dense", 8, 16, 28)])
def test_the_tokens_are_the_specs_AC_BRC_1(level, padding, icon, height):
    assert tokens.density_token(level, "crumb_padding_x") == padding and tokens.density_token(level, "crumb_icon") == icon
    assert tokens.density_token(level, "control_height") == height
    trail = breadcrumb.layout(crumbs("Home", "Here"), 1000, density=level, measure=eight)
    assert trail.rows[0].width == 32 + 2 * padding  # the label and the item padding


def test_no_density_means_default():
    default = breadcrumb.layout(crumbs("Home", "Here"), 1000, measure=eight)
    assert default.rows[0].width == breadcrumb.layout(crumbs("Home", "Here"), 1000, density="default", measure=eight).rows[0].width == 56


# -- the host functions ----------------------------------------------------------------------------------------------------------


def test_the_expression_functions_give_the_rows_and_the_hidden_items_as_plain_mappings():
    breadcrumb.measure_with(None)
    rows = breadcrumb.rows(SIX, 5000, "TRAIL", 160, "", "More items")
    assert [r["kind"] for r in rows] == ["link"] * 5 + ["current"]
    assert set(rows[0]) >= {"key", "kind", "index", "name", "value", "disabled", "width", "truncated", "separator", "tooltip", "description"}
    hidden = breadcrumb.hidden_items(SIX, 140, "TRAIL", 160, "")
    assert hidden and [h["value"] for h in hidden] == list(range(1, 1 + len(hidden))) and hidden[0]["label"] == "Docs"
    assert breadcrumb.rows(None, 100, "TRAIL", 160, "", "More items") == []


def test_it_is_shipped():
    assert "Breadcrumb" in shipped_views()


# -- the view ----------------------------------------------------------------------------------------------------------------------

TRAIL = [{"name": n, "value": "/" + n} for n in ("Home", "Documents", "Projects", "Tesserae", "src", "views")]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.items = Signal(list(TRAIL))
        self.where = Signal("")
        self.at = Signal(-1)
        self.navigated = Signal(0)
        self.log = []
        self.trim = False  # the host of a real trail goes to the item chosen: the trail ends there

    def went(self):
        self.navigated.set(self.navigated.get() + 1)
        self.log.append((self.where.get(), self.at.get()))
        if self.trim:
            self.items.set(self.items.get()[: self.at.get() + 1])


def opened(tmp_path, props="", width=600, density=None, items=None):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 300 }}
  Children {{
    Breadcrumb {{
      Name: b
      Items: <| items |>
      Value: <| where |>
      Index: <| at |>
      On_Navigate: went
{props}    }}
    Button {{ Name: after, Label: After }}
  }}
}}
""")
    options = {"density": density} if density else {}
    app = App(root=tmp_path, width=width, height=300, **options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    if items is not None:
        vm.items.set(items)
    app.show("main")
    settle(view)
    return view, vm


def settle(view, n=12):
    for _ in range(n):
        view.window.advance(16)


def parts(view, name):
    """The ids of the nodes called `name` inside the trail, left to right."""
    ids = [i for i in view._built.nodes if i.startswith("root.b.trail.") and i.rsplit(".", 1)[-1].split("[")[0] == name]
    return sorted(ids, key=lambda i: view.node(i).get("layout_x"))


def drawn(view):
    """What the trail shows, left to right: the link and current item names, and "…" for the overflow item."""
    cells = [(view.node(i).get("layout_x"), view.node(i).get("label")) for i in parts(view, "link")]
    cells += [(view.node(i).get("layout_x"), "…") for i in parts(view, "more")]
    cells += [(view.node(i).get("layout_x"), view.node(i).get("label")) for i in parts(view, "entry") if view.node(i).get("current") == "page"]
    return [label for _, label in sorted(cells)]


def right_edge(view):
    return max(view.node(i).get("layout_x") + view.node(i).get("layout_width") for i in parts(view, "entry"))


def click(view, node_id):
    view.window.simulate("click", node=view.node(node_id))
    settle(view, 6)


def press_space(view):
    view.window.simulate("key_down", key="space")
    view.window.simulate("key_up", key="space")
    settle(view, 8)


def focused(view):
    return [i for i, n in view._built.nodes.items() if n.get("focused") is True]


def test_the_trail_is_a_navigation_with_a_list_of_listitems_and_the_last_is_the_current_page_AC_BRC_12(tmp_path):
    view, _ = opened(tmp_path, width=900)
    root = view.node("root.b")
    assert (root.get("role"), root.get("label")) == ("navigation", "Breadcrumb")
    assert view.node("root.b.trail").get("role") == "list"
    entries = parts(view, "entry")
    assert len(entries) == 6 and all(view.node(i).get("role") == "listitem" for i in entries)
    assert [view.node(i).get("current") for i in entries] == [False] * 5 + ["page"]
    assert [view.node(i).get("role") for i in parts(view, "link")] == ["link"] * 5
    assert [view.node(i).get("label") for i in parts(view, "link")] == ["Home", "Documents", "Projects", "Tesserae", "src"]
    seps = parts(view, "separator_icon")
    assert len(seps) == 5 and all(view.node(i).get("a11y_hidden") is True for i in seps)


def test_the_accessible_name_of_the_trail_is_the_label_given(tmp_path):
    view, _ = opened(tmp_path, "      Label: Settings path\n")
    assert view.node("root.b").get("label") == "Settings path"


def test_the_whole_trail_shows_when_it_fits_in_trail_order_AC_BRC_5(tmp_path):
    view, _ = opened(tmp_path, width=900)
    assert drawn(view) == ["Home", "Documents", "Projects", "Tesserae", "src", "views"]
    assert not parts(view, "more")


@pytest.mark.parametrize("width", [900, 520, 420, 330, 250, 190, 140])
def test_the_view_draws_the_collapse_the_rule_gives_at_its_width_and_stays_inside_it_AC_BRC_5_AC_BRC_6(tmp_path, width):
    view, vm = opened(tmp_path, width=width)
    expected = breadcrumb.layout(TRAIL, width)
    assert drawn(view) == [("…" if r.kind == "overflow" else r.name) for r in expected.rows]
    assert drawn(view)[0] == "Home" and drawn(view)[-1] == "views"
    assert (len(parts(view, "more")) == 1) == bool(expected.hidden)
    assert right_edge(view) <= width or width < 250  # no pixel outside the container, while the three always-shown parts can fit
    vm.items.set(TRAIL[:3])
    settle(view)
    assert drawn(view)[-1] == "Projects"


def test_a_long_last_label_ends_with_an_ellipsis_when_only_the_first_the_overflow_item_and_the_last_fit_AC_BRC_6(tmp_path):
    long = "The current place has a name that is four hundred dp wide and more " * 2 + "end"
    items = TRAIL[:4] + [{"name": long, "value": "x"}]
    view, _ = opened(tmp_path, width=280, items=items)
    expected = breadcrumb.layout(items, 280)
    assert [r.kind for r in expected.rows] == ["link", "overflow", "current"] and expected.rows[-1].width < 160
    current, text = (view.node(parts(view, p)[0]) for p in ("current", "current_text"))
    assert current.get("layout_width") == expected.rows[-1].width
    assert text.get("overflow") == "ellipsis" and text.get("max_lines") == 1 and text.get("layout_width") == current.get("layout_width") - 24
    assert right_edge(view) <= 280  # zero pixels outside the container
    assert view.node(parts(view, "current")[0]).get("description") == long  # the tooltip is the whole label, as the node's description


def test_widening_the_window_shows_the_hidden_items_again(tmp_path):
    view, _ = opened(tmp_path, width=300)
    assert parts(view, "more")
    view.window.resize(900, 300)
    view.window.simulate("resize", width=900, height=300)
    settle(view)
    assert drawn(view) == ["Home", "Documents", "Projects", "Tesserae", "src", "views"]


@pytest.mark.parametrize("level, height", [("default", 40), ("compact", 32), ("dense", 28)])
def test_the_trail_and_its_items_are_as_high_as_a_button_of_the_density_AC_BRC_1(tmp_path, level, height):
    view, _ = opened(tmp_path, density=level, width=900)
    assert view.node("root.b").get("layout_height") == height
    for part in ("link", "current"):
        node = view.node(parts(view, part)[0])
        assert node.get("layout_height") == height and node.get("layout_width") >= 24


@pytest.mark.parametrize("level, padding, icon", [("default", 12, 18), ("compact", 8, 18), ("dense", 8, 16)])
def test_an_item_is_padded_and_the_separator_sized_by_the_density_AC_BRC_1(tmp_path, level, padding, icon):
    view, _ = opened(tmp_path, density=level, width=900)
    link, text = view.node(parts(view, "link")[0]), view.node(parts(view, "link_text")[0])
    assert text.get("layout_x") - link.get("layout_x") == padding
    assert link.get("layout_width") - text.get("layout_width") == 2 * padding
    assert view.node(parts(view, "separator_icon")[0]).get("layout_width") == icon


def test_the_gap_between_parts_is_2_dp_AC_BRC_1(tmp_path):
    view, _ = opened(tmp_path, width=900)
    first, second = (view.node(i) for i in parts(view, "entry")[:2])
    assert second.get("layout_x") - (first.get("layout_x") + first.get("layout_width")) == 2
    sep, link = view.node(parts(view, "separator_icon")[0]), view.node(parts(view, "link")[1])
    assert link.get("layout_x") - (sep.get("layout_x") + sep.get("layout_width")) == 2


def test_no_two_interactive_boxes_overlap_and_each_is_at_least_24_dp_AC_BRC_2(tmp_path):
    view, _ = opened(tmp_path, width=300)
    boxes = [view.node(i) for i in parts(view, "link") + parts(view, "more")]
    assert len(boxes) >= 3
    spans = sorted((n.get("layout_x"), n.get("layout_x") + n.get("layout_width")) for n in boxes)
    assert all(b - a >= 24 for a, b in spans) and all(spans[k][1] <= spans[k + 1][0] for k in range(len(spans) - 1))
    assert all(n.get("layout_height") >= 24 for n in boxes)
    link, label = view.node(parts(view, "link")[0]), view.node(parts(view, "link_text")[0])
    assert abs((label.get("layout_y") + label.get("layout_height") / 2) - (link.get("layout_y") + link.get("layout_height") / 2)) <= 0.5


def test_the_look_follows_the_roles_AC_BRC_10(tmp_path):
    view, _ = opened(tmp_path, width=900)
    scheme = view._scheme or tokens.BASELINE
    assert view.node(parts(view, "link_text")[0]).get("fill") == scheme["primary"]
    assert view.node(parts(view, "current_text")[0]).get("fill") == scheme["on_surface"]
    assert view.node(parts(view, "separator_icon")[0]).get("fill") == scheme["on_surface_variant"]


def test_the_current_item_differs_from_a_link_by_weight_and_by_being_inert_AC_BRC_11(tmp_path):
    view, _ = opened(tmp_path, width=900)
    link, current = (view.node(parts(view, p)[0]) for p in ("link_text", "current_text"))
    assert link.get("font_weight") == 400 and current.get("font_weight") == 500
    box = parts(view, "current")[0]
    assert view.node(box).get("focusable") is not True and view.interaction(box) is None
    assert view.node(parts(view, "link")[0]).get("focusable") is True


def test_a_press_on_a_link_raises_one_on_navigate_with_its_value_and_place_AC_BRC_4(tmp_path):
    view, vm = opened(tmp_path, width=900)
    click(view, parts(view, "link")[2])
    assert vm.log == [("/Projects", 2)] and vm.navigated.get() == 1
    click(view, parts(view, "link")[0])
    assert vm.log == [("/Projects", 2), ("/Home", 0)]


def test_the_current_item_and_a_separator_take_no_click_AC_BRC_4(tmp_path):
    view, vm = opened(tmp_path, width=900)
    for node_id in (parts(view, "current")[0], parts(view, "current_text")[0], parts(view, "separator_icon")[0]):
        click(view, node_id)
    assert vm.log == []


def test_a_press_that_leaves_the_item_before_release_does_not_activate_AC_BRC_4(tmp_path):
    view, vm = opened(tmp_path, width=900)
    first, second = (view.node(i) for i in parts(view, "link")[1:3])
    view.window.simulate("pointer_down", node=first)
    view.window.simulate("pointer_up", node=second)
    settle(view, 6)
    assert vm.log == []


def test_a_disabled_link_takes_no_click_focus_or_key_AC_BRC_4(tmp_path):
    items = [dict(item) for item in TRAIL[:4]]
    items[1]["disabled"] = True
    view, vm = opened(tmp_path, width=900, items=items)
    disabled = view.node(parts(view, "link")[1])
    assert disabled.get("disabled") is True and disabled.get("focusable") is not True
    click(view, parts(view, "link")[1])
    assert vm.log == [] and len(drawn(view)) == 4
    click(view, parts(view, "link")[0])
    assert vm.log == [("/Home", 0)]


def test_enter_and_space_each_activate_a_focused_link_once_AC_BRC_3(tmp_path):
    view, vm = opened(tmp_path, width=900)
    view.node(parts(view, "link")[2]).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="enter")
    settle(view, 6)
    assert vm.log == [("/Projects", 2)]
    press_space(view)
    assert vm.log == [("/Projects", 2), ("/Projects", 2)]


def test_tab_visits_the_links_in_order_and_leaves_the_trail_AC_BRC_3(tmp_path):
    view, vm = opened(tmp_path, width=900)
    links = parts(view, "link")
    visited = []
    for _ in range(6):
        view.window.simulate("key_down", key="tab")
        settle(view, 2)
        visited.append((focused(view) or [None])[0])
    assert visited[:5] == links and visited[5] == "root.after"  # the current item is no stop
    for key in ("arrow_left", "arrow_right", "home", "end"):  # the trail binds none of them
        before = focused(view)
        view.window.simulate("key_down", key=key)
        settle(view, 2)
        assert focused(view) == before
    assert vm.log == []


def test_after_choosing_the_item_next_to_the_current_one_the_focus_is_on_the_nearest_link_before_it_AC_BRC_9(tmp_path):
    view, vm = opened(tmp_path, width=900)
    vm.trim = True
    links = parts(view, "link")
    view.node(links[4]).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="enter")
    settle(view, 8)
    assert drawn(view)[-1] == "src" and not parts(view, "more")
    assert focused(view) == [parts(view, "link")[3]]  # "Tesserae", the link before the new current item


def test_with_no_link_left_the_focus_goes_to_the_next_control_after_the_trail_AC_BRC_9(tmp_path):
    view, vm = opened(tmp_path, width=900)
    vm.trim = True
    view.node(parts(view, "link")[0]).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="enter")
    settle(view, 8)
    assert drawn(view) == ["Home"] and focused(view) == ["root.after"]


def test_a_link_that_stays_a_link_keeps_the_focus_AC_BRC_9(tmp_path):
    view, vm = opened(tmp_path, width=900)
    links = parts(view, "link")
    view.node(links[1]).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="enter")  # the host does not rebuild the trail
    settle(view, 8)
    assert focused(view) == [links[1]]


def test_a_click_that_takes_the_focus_to_a_link_that_goes_gives_it_to_the_link_before_AC_BRC_9(tmp_path):
    view, vm = opened(tmp_path, width=900)
    vm.trim = True
    view.node("root.after").focus()
    settle(view, 2)
    click(view, parts(view, "link")[3])
    assert drawn(view)[-1] == "Tesserae" and focused(view) == [parts(view, "link")[2]]


def test_after_choosing_a_hidden_item_the_focus_is_never_lost_to_the_window_AC_BRC_9(tmp_path):
    view, vm = opened(tmp_path, width=300)
    vm.trim = True
    more = parts(view, "more")[0]
    view.node(more).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="arrow_down")
    settle(view, 8)
    view.window.simulate("key_down", key="enter")  # the first hidden item, "Documents"
    settle(view, 12)
    assert vm.log == [("/Documents", 1)] and drawn(view) == ["Home", "Documents"]
    assert focused(view) == [parts(view, "link")[0]]  # the one link before it


def test_a_double_click_activates_twice_and_opens_no_editor_AC_BRC_13(tmp_path):
    view, vm = opened(tmp_path, width=900)
    link = view.node(parts(view, "link")[1])
    view.window.simulate("click", node=link)
    view.window.simulate("click", node=link)
    settle(view, 6)
    assert len(vm.log) == 2 and not any(n.get("role") == "textbox" for n in view._built.nodes.values())


# -- the overflow item and its menu --------------------------------------------------------------------------------------------------


def menu_rows(view):
    return [i for i in view._built.nodes if i.endswith(".item") and ".menu." in i]


def test_the_overflow_item_is_a_button_named_more_items_with_the_count_as_its_description_AC_BRC_12(tmp_path):
    view, _ = opened(tmp_path, width=300)
    more = view.node(parts(view, "more")[0])
    hidden = len(breadcrumb.layout(TRAIL, 300).hidden)
    assert (more.get("role"), more.get("label"), more.get("expanded")) == ("button", "More items", False)
    assert more.get("description") == f"{hidden} hidden items" and more.get("focusable") is True


def test_the_overflow_label_is_settable(tmp_path):
    view, _ = opened(tmp_path, "      Overflow_Label: Show more\n", width=300)
    assert view.node(parts(view, "more")[0]).get("label") == "Show more"


def test_a_click_on_the_overflow_item_opens_a_menu_of_the_hidden_items_in_trail_order_AC_BRC_7(tmp_path):
    view, vm = opened(tmp_path, width=300)
    hidden = [c.name for c in breadcrumb.layout(TRAIL, 300).hidden]
    more = parts(view, "more")[0]
    click(view, more)
    assert sorted(view._shown_layers) == [f"{more}.menu"]
    assert [view.node(i).get("label") for i in menu_rows(view)] == hidden and view.node(more).get("expanded") is True


def test_choosing_a_hidden_item_raises_on_navigate_once_with_its_value_and_place_and_closes_the_menu_AC_BRC_7(tmp_path):
    view, vm = opened(tmp_path, width=300)
    click(view, parts(view, "more")[0])
    click(view, menu_rows(view)[1])
    assert vm.log == [("/Projects", 2)] and vm.navigated.get() == 1
    assert not view._shown_layers


def test_down_opens_the_menu_with_the_first_hidden_item_highlighted_and_escape_returns_the_focus_AC_BRC_7(tmp_path):
    view, vm = opened(tmp_path, width=300)
    more = parts(view, "more")[0]
    view.node(more).focus()
    settle(view, 2)
    view.window.simulate("key_down", key="arrow_down")
    settle(view, 8)
    assert sorted(view._shown_layers) == [f"{more}.menu"]
    assert focused(view) and focused(view)[0].endswith("row[0].item")
    view.window.simulate("key_down", key="escape")
    settle(view, 8)
    assert not view._shown_layers and focused(view) == [more]


@pytest.mark.parametrize("key", ["enter", "space"])
def test_enter_and_space_open_the_menu_with_the_first_hidden_item_highlighted_AC_BRC_7(tmp_path, key):
    view, _ = opened(tmp_path, width=300)
    more = parts(view, "more")[0]
    view.node(more).focus()
    settle(view, 2)
    view.window.simulate("key_down", key=key)
    view.window.simulate("key_up", key=key)
    settle(view, 8)
    assert sorted(view._shown_layers) == [f"{more}.menu"]
    assert focused(view) and focused(view)[0].endswith("row[0].item")


def test_the_overflow_item_is_a_tab_stop_between_the_first_item_and_the_rest_AC_BRC_3(tmp_path):
    view, _ = opened(tmp_path, width=300)
    links = parts(view, "link")
    order = []
    for _ in range(len(links) + 1):
        view.window.simulate("key_down", key="tab")
        settle(view, 2)
        order.append((focused(view) or [None])[0])
    assert order == [links[0], parts(view, "more")[0], *links[1:]]


# -- tooltips -----------------------------------------------------------------------------------------------------------------------


def hover(view, node_id):
    node = view.node(node_id)
    view.window.simulate("pointer_move", x=node.get("layout_x") + node.get("layout_width") / 2, y=node.get("layout_y") + node.get("layout_height") / 2)


def tip_texts(view):
    return [t.get("text") for layer in view._tips.values() for t in layer[0].children()]


def rest(view, ms=700):
    for _ in range(ms // 16):
        view.window.advance(16)


def test_a_truncated_label_has_a_tooltip_with_the_whole_label_and_a_short_one_none_AC_BRC_8(tmp_path):
    whole = "A very long folder name that does not fit the item at all"
    items = [{"name": "Home", "value": "h"}, {"name": whole, "value": "l"}, {"name": "Here", "value": "e"}]
    view, _ = opened(tmp_path, width=900, items=items)
    long, short = parts(view, "link")[1], parts(view, "link")[0]
    assert view.node(long).get("layout_width") == 160
    hover(view, long)
    rest(view)
    assert tip_texts(view) == [whole]
    hover(view, "root.after")
    rest(view)
    assert tip_texts(view) == []
    hover(view, short)
    rest(view)
    assert tip_texts(view) == []
    view.window.simulate("pointer_move", x=800, y=20)  # on the trail itself, beyond its items
    rest(view)
    assert tip_texts(view) == []


def test_max_item_width_is_settable_AC_BRC_8(tmp_path):
    items = [{"name": "Home", "value": "h"}, {"name": "A folder with a fairly long name", "value": "l"}, {"name": "Here", "value": "e"}]
    narrow, _ = opened(tmp_path, "      Max_Item_Width: 90\n", width=900, items=items)
    assert narrow.node(parts(narrow, "link")[1]).get("layout_width") == 90
    (tmp_path / "wide").mkdir()
    wide, _ = opened(tmp_path / "wide", "      Max_Item_Width: 400\n", width=900, items=items)
    assert wide.node(parts(wide, "link")[1]).get("layout_width") > 90


def test_the_overflow_item_shows_more_items_as_its_tooltip_AC_BRC_8(tmp_path):
    view, _ = opened(tmp_path, width=300)
    hover(view, parts(view, "more")[0])
    rest(view)
    assert tip_texts(view) == ["More items"]


# -- the path variant, in the view ----------------------------------------------------------------------------------------------------

PATH = [{"name": "/", "value": "/"}, {"name": "data", "value": "/data"}, {"name": "projects", "value": "/data/projects"}, {"name": "Docs", "value": "/data/projects/Docs"}]


def test_the_path_variant_shows_the_root_a_slash_between_the_rest_and_none_after_the_root_AC_BRC_13(tmp_path):
    view, vm = opened(tmp_path, "      Variant: PATH\n", width=900, items=PATH)
    assert drawn(view) == ["/", "data", "projects", "Docs"]
    seps = parts(view, "separator_text")
    assert len(seps) == 2 and all(view.node(i).get("a11y_hidden") is True for i in seps)
    assert not parts(view, "separator_icon")
    links = [view.node(i).get("layout_x") for i in parts(view, "link")]
    xs = [view.node(i).get("layout_x") for i in seps]
    assert links[0] < links[1] < xs[0] < links[2] < xs[1]  # no separator between the root and the first folder
    click(view, parts(view, "link")[2])
    assert vm.log == [("/data/projects", 2)]


def test_a_single_item_is_only_the_current_place(tmp_path):
    view, _ = opened(tmp_path, width=900, items=[{"name": "Here", "value": "e"}])
    assert drawn(view) == ["Here"] and not parts(view, "link") and not parts(view, "separator_icon")
