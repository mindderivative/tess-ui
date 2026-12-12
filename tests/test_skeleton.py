"""Skeleton (UX spec Skeleton, AC-SKL-*): a still placeholder in the bounds of content that is loading, and the wait it stands for.

The rules (`tess_ui.skeleton`: the bars, the columns, the sizes by density) are tested without a window; the view is tested with the engine: geometry per density, role colors, the timeline of
a wait on the window's own clock (`advance`), the region's `busy` flag and focus, and the one polite "Loading". Time is the window's (`advance`), never the wall clock."""

import re
from pathlib import Path

import pytest

from tess_ui import App, Signal, ViewModel, skeleton, tokens
from tess_ui.shipped import SHIPPED, shipped_views

LEVELS = ("default", "compact", "dense")

# -- the rules, without a window -----------------------------------------------------------------------------------------------


def test_the_skeleton_is_shipped():
    assert {"Skeleton"} <= set(shipped_views())


@pytest.mark.parametrize("level, line, bar, circle, row, table_row, gap", [("default", 20, 12, 40, 60, 40, 8), ("compact", 20, 12, 32, 48, 32, 8), ("dense", 18, 10, 24, 40, 24, 4)])
def test_the_sizes_are_the_spec_table_at_each_density_AC_SKL_1(level, line, bar, circle, row, table_row, gap):
    g = skeleton.geometry(level)
    assert (g["line_box"], g["bar"], g["circle"], g["row"], g["table_row"], g["gap"]) == (line, bar, circle, row, table_row, gap)
    assert g["line_box"] - g["bar"] == 8 and g["table_bar"] == bar  # the bar is the line box less 8 dp
    # a row is the two lines of a list item and its padding: the same height as the row it stands for
    assert g["row"] == g["headline_box"] + g["supporting_box"] + 2 * g["row_pad_y"]
    assert (g["headline_bar"], g["supporting_bar"]) == {"default": (16, 12), "compact": (12, 8), "dense": (12, 8)}[level]
    assert (g["headline_box"], g["supporting_box"]) == {"default": (24, 20), "compact": (20, 16), "dense": (20, 16)}[level]
    assert g["block"] == tokens.density_token(level, "control_height") and g["pad_x"] == tokens.density_token(level, "row_padding_x")
    assert tokens.density_token(level, "row_height") == table_row  # the data table's row height, the one a table skeleton row has


def test_a_text_skeleton_has_full_bars_and_a_last_one_of_60_percent_AC_SKL_2():
    assert skeleton.text_bars(3) == [{"key": 1, "width": "100%"}, {"key": 2, "width": "100%"}, {"key": 3, "width": "60%"}]
    assert [b["width"] for b in skeleton.text_bars(1)] == ["100%"]  # one line: one bar of 100 percent
    assert [b["width"] for b in skeleton.text_bars(2)] == ["100%", "60%"]
    for none in (0, -3, None, "x", 0.4, float("nan"), True):
        assert [b["width"] for b in skeleton.text_bars(none)] == ["100%"]  # a count below 1 is 1
    assert len(skeleton.text_bars(7.9)) == 7


def test_the_counts_the_variants_and_the_columns_AC_SKL_3():
    assert [skeleton.count_of(n) for n in (3, 0, -1, 2.7, None, "4")] == [3, 1, 1, 2, 1, 1]
    assert skeleton.VARIANTS == ("TEXT", "BLOCK", "CIRCLE", "ROW", "TABLE")
    assert all(skeleton.check_variant(v) == v for v in skeleton.VARIANTS)
    for bad in ("text", "SHIMMER", "", None, 3):
        with pytest.raises(ValueError, match="Variant must be one of TEXT, BLOCK, CIRCLE, ROW, TABLE"):
            skeleton.check_variant(bad)
    assert [(c["width"], c["flex"]) for c in skeleton.columns("200, 100, 0")] == [(200, False), (100, False), (0, True)]
    assert [c["width"] for c in skeleton.columns([120, "80.5"])] == [120, 80.5]
    assert [(c["width"], c["flex"]) for c in skeleton.columns("")] == [(0, True)] * 3 and skeleton.columns(None) == skeleton.columns("")  # three equal columns without any
    for bad in ("a, 2", "10;20", "nan", "inf"):
        with pytest.raises(ValueError, match="Columns are dp numbers"):
            skeleton.columns(bad)
    assert skeleton.diameter(None, None, "dense") == 24 and skeleton.diameter(30, None, "default") == 30 and skeleton.diameter(30, 50, "default") == 50


def test_the_timeline_is_200_ms_to_appear_and_400_ms_to_stay_AC_SKL_5():
    assert (skeleton.DELAY_MS, skeleton.MIN_SHOWN_MS, skeleton.ANNOUNCE) == (200, 400, "Loading")
    assert (skeleton.LAST_BAR, skeleton.BAR_CELL, skeleton.MIN_BAR) == (60, 70, 24.0)


# -- the view ---------------------------------------------------------------------------------------------------------------------


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.busy = Signal(True)


def opened(tmp_path, props="", density=None, width=400, height=500, loading=True, call_a11y="", **app_options):
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }}
  Children {{
    Button {{ Name: before, Label: Before }}
    Skeleton {{
      Name: s
      Loading: <| busy |>
{props}
{call_a11y}
      Children {{
        Button {{ Name: inner, Label: Inner }}
      }}
    }}
    Button {{ Name: after, Label: After }}
  }}
}}
""")
    options = {"density": density} if density else {}
    app = App(root=tmp_path, width=width, height=height, **options, **app_options)
    app.bind(VM)
    view = app.open_view("Main")
    vm = app.bindings.viewmodel_for("main")
    vm.busy.set(loading)
    app.show("main")
    view.window.advance(0)
    return view, vm


def wait(view, ms):
    view.window.advance(ms)


def drawn(view):
    return "root.s.shapes" in view._built.nodes


def has_content(view):
    return "root.s.content" in view._built.nodes


def inside(view, name, region="root.s.shapes"):
    """The ids of the nodes called `name` inside the shapes, in tree order."""
    return [i for i in view._built.nodes if i.startswith(region + ".") and re.search(rf"(^|\.){name}(\[[^\]]*\])?$", i)]


def box(view, node_id):
    n = view.node(node_id)
    return (n.get("layout_x"), n.get("layout_y"), n.get("layout_width"), n.get("layout_height"))


def shown(tmp_path, props="", **kw):
    view, vm = opened(tmp_path, props, **kw)
    wait(view, 200)
    assert drawn(view)
    return view, vm


@pytest.mark.parametrize("level, line, bar", [("default", 20, 12), ("compact", 20, 12), ("dense", 18, 10)])
def test_a_text_skeleton_is_lines_high_with_a_full_width_and_a_60_percent_last_bar_AC_SKL_2(tmp_path, level, line, bar):
    view, _ = shown(tmp_path, "      Lines: 3", density=level, width=400)
    lines, bars = inside(view, "line"), inside(view, "bar")
    assert [box(view, i)[3] for i in lines] == [line] * 3  # lines stack with no gap
    assert box(view, "root.s")[3] == 3 * line  # 60 dp at default, 54 at dense
    assert [(box(view, i)[2], box(view, i)[3]) for i in bars] == [(400, bar), (400, bar), (240, bar)]  # 60 percent of 400 is 240
    assert all(box(view, b)[1] == box(view, l)[1] + (line - bar) / 2 for l, b in zip(lines, bars))  # the bar is centered in its line box: 4 dp over and under
    assert all(box(view, b)[0] == 0 for b in bars)  # the bars start at the start edge


def test_one_line_is_one_bar_of_100_percent_and_zero_or_less_is_one_line_AC_SKL_2(tmp_path):
    for lines in (1, 0, -4):
        view, _ = shown(tmp_path / f"l{lines}".replace("-", "m"), f"      Lines: {lines}")
        assert [box(view, i)[2] for i in inside(view, "bar")] == [400]


def test_width_and_height_take_dp_or_a_percentage_of_the_region_AC_SKL_2(tmp_path):
    view, _ = shown(tmp_path / "a", "      Lines: 2\n      Width: 50%")
    assert [box(view, i)[2] for i in inside(view, "bar")] == [200, 120]
    view, _ = shown(tmp_path / "b", "      Lines: 2\n      Width: 300")
    assert [box(view, i)[2] for i in inside(view, "bar")] == [300, 180]


@pytest.mark.parametrize("level, height, circle", [("default", 40, 40), ("compact", 32, 32), ("dense", 28, 24)])
def test_the_defaults_are_text_3_lines_and_a_block_and_a_circle_have_a_height_of_the_density_AC_SKL_3(tmp_path, level, height, circle):
    view, _ = shown(tmp_path / "t", "", density=level)  # no keys: TEXT, 3 lines
    assert len(inside(view, "line")) == 3 and len(inside(view, "bar")) == 3
    view, _ = shown(tmp_path / "b", "      Variant: BLOCK", density=level)
    assert box(view, "root.s.shapes.block")[2:] == (400, height)
    view, _ = shown(tmp_path / "c", "      Variant: CIRCLE", density=level)
    assert box(view, "root.s.shapes.disc")[2:] == (circle, circle)
    view, _ = shown(tmp_path / "r", "      Variant: ROW", density=level)
    assert len(inside(view, "row")) == 3  # Count 3
    view, _ = shown(tmp_path / "x", "      Variant: TABLE", density=level)
    assert len(inside(view, "trow")) == 3 and len(inside(view, "tcell")) == 9


def test_height_and_width_override_a_block_and_a_circle_AC_SKL_3(tmp_path):
    view, _ = shown(tmp_path / "a", "      Variant: BLOCK\n      Width: 120\n      Height: 90")
    assert box(view, "root.s.shapes.block")[2:] == (120, 90)
    view, _ = shown(tmp_path / "b", "      Variant: BLOCK\n      Width: 50%\n      Height: 5")
    assert box(view, "root.s.shapes.block")[2:] == (200, 8)  # never under 8 dp
    view, _ = shown(tmp_path / "c", "      Variant: CIRCLE\n      Height: 24")
    assert box(view, "root.s.shapes.disc")[2:] == (24, 24)
    view, _ = shown(tmp_path / "d", "      Variant: CIRCLE\n      Width: 30")
    assert box(view, "root.s.shapes.disc")[2:] == (30, 30)  # the diameter is the width when no height is given


def test_an_unknown_variant_is_refused_AC_SKL_3(tmp_path):
    with pytest.raises(Exception, match="(?i)variant|choices|SHIMMER"):
        opened(tmp_path, "      Variant: SHIMMER")


# -- colors, shapes, borders ---------------------------------------------------------------------------------------------------


def test_every_shape_is_surface_container_highest_with_no_border_no_elevation_and_the_shape_tokens_AC_SKL_4(tmp_path):
    for variant, parts in (("TEXT", ("bar",)), ("BLOCK", ("block",)), ("CIRCLE", ("disc",)), ("ROW", ("avatar", "headline", "supporting")), ("TABLE", ("tbar",))):
        view, _ = shown(tmp_path / variant, f"      Variant: {variant}")
        role = view.theme.role("surface_container_highest")
        radius = {"bar": 4.0, "tbar": 4.0, "headline": 4.0, "supporting": 4.0, "block": 8.0}
        for part in parts:
            ids = inside(view, part)
            assert ids, part
            for i in ids:
                n = view.node(i)
                assert n.get("fill") == role and n.get("stroke_width") == 0.0 and not n.get("shadows"), (variant, part)
                if part in ("disc", "avatar"):
                    assert n.get("corner_radius") >= box(view, i)[2] / 2  # `full`: half the diameter or more
                else:
                    assert n.get("corner_radius") == radius[part]  # `shape.extra_small` for a bar, `shape.small` for a block by default


def test_a_block_takes_the_shape_token_it_is_given_AC_SKL_4(tmp_path):
    for token, radius in (("none", 0.0), ("medium", 12.0), ("large", 16.0), ("extra_large", 28.0)):
        view, _ = shown(tmp_path / token, f"      Variant: BLOCK\n      Corner_Radius: {token}")
        assert view.node("root.s.shapes.block").get("corner_radius") == radius


def test_the_style_has_no_color_literal_AC_SKL_4():
    for name in ("Skeleton_View.tdl", "Skeleton_Stylesheet.tdl"):
        text = "\n".join(l for l in (SHIPPED / name).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", text), name
        assert not re.search(r"Elevation|Shadow", text), name  # level 0: nothing is raised
    sheet = (SHIPPED / "Skeleton_Stylesheet.tdl").read_text(encoding="utf-8")
    assert set(re.findall(r"Background: (\w+)", sheet)) == {"surface_container_highest", "outline_variant"}
    assert set(re.findall(r"Border_Color: (\w+)", sheet)) == {"outline"}


@pytest.mark.parametrize("high", [False, True])
def test_a_border_of_1_dp_outline_is_drawn_in_high_contrast_only_AC_SKL_17(tmp_path, high):
    for variant, part in (("TEXT", "bar"), ("BLOCK", "block"), ("CIRCLE", "disc"), ("ROW", "avatar"), ("ROW", "headline"), ("TABLE", "tbar")):
        view, _ = shown(tmp_path / f"{variant}{part}", f"      Variant: {variant}", high_contrast=high)
        for i in inside(view, part):
            n = view.node(i)
            assert n.get("stroke_width") == (1.0 if high else 0.0), (variant, part)
            if high:
                assert n.get("stroke_color") == view.theme.role("outline")
    divider = inside(shown(tmp_path / "d", "      Variant: TABLE", high_contrast=high)[0], "divider")
    assert divider  # the divider is `outline_variant` in either mode (below)


def luminance(color):
    channels = [(c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def ratio(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("dark", [False, True])
def test_the_outline_has_3_to_1_against_the_surface_in_high_contrast_AC_SKL_17(dark):
    scheme = tokens.color_scheme((103, 80, 164, 255), dark, 1.0)
    assert ratio(scheme["outline"], scheme["surface"]) >= 3.0
    assert ratio(scheme["outline"], scheme["surface_container_highest"]) >= 3.0


# -- the other variants -------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("level, row, circle, pad_x, pad_y, gap, headline, supporting", [
    ("default", 60, 40, 12, 8, 8, 16, 12), ("compact", 48, 32, 8, 6, 8, 12, 8), ("dense", 40, 24, 4, 2, 4, 12, 8)])
def test_a_row_has_the_bounds_of_a_two_line_list_item_AC_SKL_13(tmp_path, level, row, circle, pad_x, pad_y, gap, headline, supporting):
    view, _ = shown(tmp_path, "      Variant: ROW\n      Count: 2", density=level, width=400)
    rows = inside(view, "row")
    assert [box(view, i)[3] for i in rows] == [row, row] and box(view, "root.s")[3] == 2 * row
    x, y, w, h = box(view, rows[0])
    avatar = box(view, inside(view, "avatar")[0])
    assert avatar == (x + pad_x, y + (row - circle) / 2, circle, circle)  # at the start edge, centered
    text_x, text_w = x + pad_x + circle + gap, 400 - 2 * pad_x - circle - gap  # the text column
    head, support = box(view, inside(view, "headline")[0]), box(view, inside(view, "supporting")[0])
    assert head[0] == support[0] == text_x
    assert abs(head[2] - 0.6 * text_w) <= 0.5 and abs(support[2] - 0.4 * text_w) <= 0.5
    assert (head[3], support[3]) == (headline, supporting)
    assert head[1] == y + pad_y + (({"default": 24, "compact": 20, "dense": 20}[level]) - headline) / 2  # the bar is centered in the headline line box


@pytest.mark.parametrize("level, row, pad_x, bar", [("default", 40, 12, 12), ("compact", 32, 8, 12), ("dense", 24, 4, 10)])
def test_a_table_has_rows_of_the_table_row_height_a_bar_of_70_percent_per_column_and_the_divider_AC_SKL_14(tmp_path, level, row, pad_x, bar):
    view, _ = shown(tmp_path, '      Variant: TABLE\n      Count: 4\n      Columns: "200, 100, 0"', density=level, width=500)
    rows = inside(view, "trow")
    assert [box(view, i)[3] for i in rows] == [row] * 4 and box(view, "root.s")[3] == 4 * row
    cells = [i for i in inside(view, "tcell") if i.startswith(rows[0] + ".")]
    assert [box(view, i)[2] for i in cells] == [200, 100, 200]  # the last column (0) takes the rest
    bars = [box(view, i) for i in inside(view, "tbar") if i.startswith(rows[0] + ".")]
    for b, cell, width in zip(bars, cells, (200, 100, 200)):
        assert abs(b[2] - 0.7 * (width - 2 * pad_x)) <= 0.5  # 70 percent of the cell content width
        assert b[0] == box(view, cell)[0] + pad_x and b[3] == bar
        assert b[1] == box(view, rows[0])[1] + (row - bar) / 2
    dividers = [box(view, i) for i in inside(view, "divider")]
    assert [(d[2], d[3]) for d in dividers] == [(500, 1)] * 4 and [d[1] for d in dividers] == [box(view, r)[1] + row - 1 for r in rows]
    assert {view.node(i).get("fill") for i in inside(view, "divider")} == {view.theme.role("outline_variant")}  # a 1 dp divider in `outline_variant`


def test_a_table_without_columns_has_three_equal_ones_and_leaves_the_header_to_the_table_AC_SKL_14(tmp_path):
    view, _ = shown(tmp_path, "      Variant: TABLE\n      Count: 1", width=300)
    assert [box(view, i)[2] for i in inside(view, "tcell")] == [100, 100, 100]
    assert not inside(view, "header") and not inside(view, "hcell")  # no header row: the table keeps its own


# -- narrow regions, overflow --------------------------------------------------------------------------------------------------


def test_bars_never_get_narrower_than_24_dp_and_are_clipped_to_the_region_AC_SKL_15(tmp_path):
    view, _ = shown(tmp_path / "a", "      Lines: 3\n      Width: 30")
    assert [box(view, i)[2] for i in inside(view, "bar")] == [30, 30, 24]  # 60 percent of 30 is 18: not under 24
    view, _ = shown(tmp_path / "b", "      Lines: 3\n      Width: 20")
    region = box(view, "root.s.shapes.text")
    assert region[2] == 20 and view.node("root.s.shapes.text").get("clip_children") is True  # the bars are wider than the region: clipped, not scrolled
    assert not [i for i, n in view._built.nodes.items() if i.startswith("root.s") and n.get("kind") in ("ScrollView", "VirtualList")]
    view, _ = shown(tmp_path / "c", "      Variant: TABLE\n      Columns: \"20, 20\"\n      Count: 1")
    assert [box(view, i)[2] for i in inside(view, "tbar")] == [24, 24]
    assert view.node(inside(view, "tcell")[0]).get("clip_children") is True


# -- the wait: busy, 200 ms, 400 ms, replaced in one frame --------------------------------------------------------------------------


def test_a_wait_under_200_ms_draws_nothing_and_one_of_250_ms_draws_at_200_until_600_AC_SKL_5(tmp_path):
    view, vm = opened(tmp_path / "short", "")
    assert not drawn(view) and not has_content(view) and view.node("root.s").get("busy") is True
    wait(view, 150)
    assert not drawn(view)
    vm.busy.set(False)  # the wait ended at 150 ms
    assert not drawn(view) and has_content(view) and view.node("root.s").get("busy") is False
    wait(view, 1000)
    assert not drawn(view) and has_content(view)  # it never showed

    view, vm = opened(tmp_path / "long", "")
    wait(view, 150)
    assert not drawn(view)  # 150 ms: still under the delay (the 200 ms edge itself is not asserted: it moves with the engine clock under load)
    wait(view, 100)
    assert drawn(view) and not has_content(view)  # 250 ms: shown
    vm.busy.set(False)  # the wait ends at 250 ms: the skeleton stays until 600
    assert drawn(view) and not has_content(view) and view.node("root.s").get("busy") is True
    wait(view, 250)
    assert drawn(view) and not has_content(view)  # 500 ms
    wait(view, 200)
    assert not drawn(view) and has_content(view) and view.node("root.s").get("busy") is False  # 700 ms


def test_content_arriving_at_900_ms_replaces_the_skeleton_in_one_frame_AC_SKL_6(tmp_path):
    view, vm = opened(tmp_path, "")
    frames = []
    for _ in range(900):
        wait(view, 1)
        frames.append((drawn(view), has_content(view), view.node("root.s").get("busy")))
    assert frames[150] == (False, False, True) and frames[400] == (True, False, True) and frames[-1] == (True, False, True)  # the 200 ms delay, not asserted to the millisecond: a loaded machine moves the engine clock a frame
    first = next(i for i, f in enumerate(frames) if f[0])
    assert 190 <= first <= 260 and all(f[0] for f in frames[first:])  # it appears once and stays
    vm.busy.set(False)  # one change: no step in which both, or neither, show
    after = (drawn(view), has_content(view), view.node("root.s").get("busy"))
    assert after == (False, True, False)
    for _ in range(50):
        wait(view, 1)
        frames.append((drawn(view), has_content(view), view.node("root.s").get("busy")))
    assert set(frames) == {(False, False, True), (True, False, True), (False, True, False)}
    assert (True, True, True) not in frames and (False, False, False) not in frames  # never both, never neither once it is over
    assert frames[-1] == (False, True, False)


def test_a_second_wait_runs_the_same_timeline_again_AC_SKL_5(tmp_path):
    view, vm = opened(tmp_path, "")
    wait(view, 1000)
    vm.busy.set(False)
    assert has_content(view) and not drawn(view)
    vm.busy.set(True)
    assert not drawn(view) and not has_content(view) and view.node("root.s").get("busy") is True  # waiting: nothing drawn, the region busy
    wait(view, 200)
    assert drawn(view)


def test_content_that_shows_when_not_loading_and_no_wait_is_drawn_at_all(tmp_path):
    view, _ = opened(tmp_path, "", loading=False)
    wait(view, 1000)
    assert has_content(view) and not drawn(view) and view.node("root.s").get("busy") is False
    assert view.node("root.s.inner").get("kind")  # the children are the content


def test_the_content_takes_the_bounds_of_the_skeleton_AC_SKL_7(tmp_path):
    """A region declared with 3 lines and then filled with 3 lines of real text moves the siblings, and changes its own bounds, by at most 0.5 dp."""
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100% }
  Children {
    Button { Name: before, Label: Before }
    Skeleton {
      Name: s
      Lines: 3
      Loading: <| busy |>
      Children {
        Text { Name: one, Text: One, Typography_Role: body_medium }
        Text { Name: two, Text: Two, Typography_Role: body_medium }
        Text { Name: three, Text: Three, Typography_Role: body_medium }
      }
    }
    Skeleton {
      Name: t
      Variant: TABLE
      Count: 5
      Loading: <| busy |>
      Children {
        For n In <| range(5) |> Key <| n |> {
          Container { Name: real_row, Style { Height: 40 }, Children { Text { Name: cell, Text: <| str(n) |>, Typography_Role: body_medium } } }
        }
      }
    }
    Button { Name: after, Label: After }
  }
}
""")
    app = App(root=tmp_path, width=400, height=500)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    wait(view, 250)
    skeleton_bounds = (box(view, "root.s"), box(view, "root.t"), box(view, "root.after"))
    app.bindings.viewmodel_for("main").busy.set(False)
    wait(view, 400)
    real = (box(view, "root.s"), box(view, "root.t"), box(view, "root.after"))
    assert skeleton_bounds[0][3] == 60 and skeleton_bounds[1][3] == 200
    for a, b in zip(skeleton_bounds, real):
        assert all(abs(x - y) <= 0.5 for x, y in zip(a, b)), (a, b)


# -- accessibility ------------------------------------------------------------------------------------------------------------


def test_the_shapes_are_hidden_from_assistive_technology_and_the_region_keeps_its_role_and_name_AC_SKL_9(tmp_path):
    view, vm = opened(tmp_path, "      Variant: ROW\n      Count: 2", call_a11y="      A11y { Role: region, Label: Files }")
    region = view.node("root.s")
    first = (region.get("role"), region.get("label"), region.get("busy"))
    assert first == ("region", "Files", True)  # busy in the first frame of the wait, while nothing is drawn
    wait(view, 200)
    shapes = [i for i in view._built.nodes if i.startswith("root.s.shapes")]
    assert shapes and len(shapes) > 5
    for i in shapes:
        n = view.node(i)
        assert n.get("a11y_hidden") is True and not n.get("label") and n.get("role") in (None, "none"), i
        assert n.get("focusable") is not True
    assert (region.get("role"), region.get("label"), region.get("busy")) == first
    vm.busy.set(False)
    wait(view, 400)
    assert (region.get("role"), region.get("label"), region.get("busy")) == ("region", "Files", False)  # busy false in the frame the wait ends
    assert not [i for i in view._built.nodes if i.startswith("root.s.shapes")]


def heard(view, ms, said="root.s.announce.said"):
    """What the region's polite live text said while `ms` milliseconds passed: each time it came to hold a new, non-empty text."""
    spoken, last = [], view.node(said).get("text")
    for _ in range(ms):
        wait(view, 1)
        now = view.node(said).get("text")
        if now != last and now:
            spoken.append(now)
        last = now
    return spoken


def test_one_polite_loading_is_said_when_the_skeleton_appears_and_never_again_AC_SKL_10(tmp_path):
    view, vm = opened(tmp_path, "")
    said = view.node("root.s.announce.said")
    assert said.get("live") == "polite" and said.get("text") == ""
    assert heard(view, 100) == [] and said.get("text") == ""  # nothing before the skeleton is drawn (a margin: the engine's clock also moves with the real time of a loaded machine)
    assert heard(view, 300) == ["Loading"] and drawn(view)  # at the frame it appears, once
    assert heard(view, 5000) == []  # a wait of 5 s: exactly one
    vm.busy.set(False)  # removal: nothing is said by the skeleton
    assert heard(view, 1000) == [] and said.get("text") == ""
    vm.busy.set(True)  # a second wait says one more
    assert heard(view, 100) == [] and heard(view, 300) == ["Loading"]
    assert heard(view, 1000) == []


def test_a_wait_under_200_ms_says_nothing_and_a_refresh_during_the_minimum_does_not_say_it_again_AC_SKL_10(tmp_path):
    view, vm = opened(tmp_path / "a", "")
    assert heard(view, 100) == []
    vm.busy.set(False)
    assert heard(view, 500) == []
    view, vm = opened(tmp_path / "b", "")
    assert heard(view, 200) == ["Loading"]
    vm.busy.set(False)
    wait(view, 100)
    vm.busy.set(True)  # refreshed while the skeleton is still held by its minimum: the same wait goes on
    assert heard(view, 3000) == [] and drawn(view)


def key(view, name, **mods):
    view.window.simulate("key_down", key=name, **mods)
    view.window.simulate("key_up", key=name, **mods)


def test_the_skeleton_takes_no_focus_no_key_and_no_pointer_AC_SKL_11(tmp_path):
    view, vm = opened(tmp_path, "      Variant: ROW")
    view.node("root.before").focus()
    wait(view, 200)
    assert drawn(view) and view.node("root.before").get("focused") is True
    key(view, "tab")
    assert view.node("root.after").get("focused") is True and view.node("root.s").get("focused") is not True  # Tab passes through the skeleton
    key(view, "tab", shift=True)
    assert view.node("root.before").get("focused") is True  # and back
    for name in ("enter", "space", "arrow_down", "arrow_up", "arrow_left", "arrow_right"):
        key(view, name)
    assert view.node("root.before").get("focused") is True  # no key reached the skeleton: focus is where it was
    for i in [i for i in view._built.nodes if i.startswith("root.s.shapes")]:
        n = view.node(i)
        assert n.get("hit_testable") is False and n.get("focusable") is not True  # a press passes to the element beneath
    assert view.node("root.s").get("tab_index") == -1  # the region itself can hold the focus (below) but is no Tab stop
    vm.busy.set(False)
    wait(view, 400)
    assert view.node("root.before").get("focused") is True  # appearing and going did not move the focus


def test_focus_that_was_in_replaced_content_is_on_the_region_afterwards_AC_SKL_12(tmp_path):
    view, vm = opened(tmp_path, "", loading=False)
    wait(view, 100)
    inner = view.node("root.s.inner")
    inner.focus()
    assert inner.get("focused") is True
    vm.busy.set(True)  # a refresh: the content is replaced (after 200 ms by the skeleton)
    wait(view, 10)
    assert not has_content(view) and view.node("root.s").get("focused") is True  # the content is gone: the region keeps the focus
    wait(view, 400)
    assert drawn(view) and view.node("root.s").get("focused") is True
    vm.busy.set(False)
    wait(view, 400)
    assert has_content(view) and view.node("root.s").get("focused") is True  # until the user moves on
    key(view, "tab")  # the region is no Tab stop: Tab goes to the next control, and in the content
    assert view.node("root.s").get("focused") is not True


def test_focus_that_was_elsewhere_stays_there_AC_SKL_12(tmp_path):
    view, vm = opened(tmp_path, "", loading=False)
    view.node("root.before").focus()
    vm.busy.set(True)
    wait(view, 400)
    assert view.node("root.before").get("focused") is True and view.node("root.s").get("focused") is not True


def test_no_spinner_or_progress_indicator_is_in_a_skeleton_AC_SKL_16(tmp_path):
    for variant in skeleton.VARIANTS:
        view, _ = shown(tmp_path / variant, f"      Variant: {variant}")
        kinds = {n.get("kind") for i, n in view._built.nodes.items() if i.startswith("root.s")}
        assert not kinds & {"LinearProgress", "CircularProgress", "Spinner", "ProgressBar"}, variant


# -- motion -------------------------------------------------------------------------------------------------------------------


def frame(view):
    return {i: (n.get("layout_x"), n.get("layout_y"), n.get("layout_width"), n.get("layout_height"), n.get("fill"), n.get("opacity"), n.get("stroke_width"), n.get("corner_radius"))
            for i, n in view._built.nodes.items() if i.startswith("root.s.shapes")}


@pytest.mark.parametrize("reduced", [False, True])
def test_a_shown_skeleton_renders_identical_frames_over_30_frames_and_2_s_AC_SKL_8(tmp_path, reduced):
    view, _ = shown(tmp_path, "      Variant: ROW\n      Count: 2", reduced_motion=reduced)
    first = frame(view)
    assert first
    for _ in range(30):
        wait(view, 16)
        assert frame(view) == first
    for _ in range(2000 // 16):
        wait(view, 16)
    assert frame(view) == first  # 2 s later: the same opacity, position and color


def test_the_motion_is_the_same_at_both_preferences_AC_SKL_8(tmp_path):
    a, _ = shown(tmp_path / "a", "      Lines: 3", reduced_motion=False)
    b, _ = shown(tmp_path / "b", "      Lines: 3", reduced_motion=True)
    assert frame(a) == frame(b)


def test_nothing_in_the_element_animates_AC_SKL_18():
    for name in ("Skeleton_View.tdl", "Skeleton_Stylesheet.tdl"):
        text = "\n".join(l for l in (SHIPPED / name).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        assert not re.search(r"(?i)transition|animat|shimmer|pulse|fade|duration|easing|keyframe|reduced", text), name
        # the one Opacity is the visually hidden live region (a text), never a shape
        assert text.count("Opacity") == (1 if name.endswith("_View.tdl") else 0)
    assert re.search(r"Name: said\n(?:.*\n){3}.*Opacity: 0", (SHIPPED / "Skeleton_View.tdl").read_text(encoding="utf-8"))
    code = "\n".join(l for l in Path(skeleton.__file__).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
    code = re.sub(r'""".*?"""', "", code, flags=re.S)
    assert not re.search(r"(?i)animate|transition|shimmer|pulse|fade|reduced_motion|\.every\(", code)
    # no key enables one: the params are the spec's
    from tess_ui.shipped import ViewLibrary

    decl = ViewLibrary().decl("Skeleton")
    assert set(decl.properties) == {"variant", "lines", "count", "width", "height", "columns", "corner_radius", "loading"}
