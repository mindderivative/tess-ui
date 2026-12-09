"""Command Palette (ux spec Command Palette, AC-CMD-1 to 17 and 19): the rules with no window, then the view: geometry, tokens, the keys, running, the accessibility tree, the announcement, scrolling and rows."""

import math

import pytest
from loguru import logger

from tess_ui import App, Signal, ViewModel, palette, tokens
from tess_ui.palette import PaletteModel, announcement, geometry, prepare, row_height, runs_of, words_of
from tess_ui.palette_controls import ANNOUNCE_MS

# -- the rules ----------------------------------------------------------------------------------------------------------------


def commands(*titles, **extra):
    return [{"title": t, **extra} for t in titles]


def opened_model(items, level="default"):
    from tess_ui import breadcrumb

    breadcrumb.measure_with(None)  # the text measure is module state (the last window a view was made on): the model tests use the same estimate wherever they run
    model = PaletteModel(level)
    model.begin(items, level)
    return model


def titles(model):
    return [r["title"] for r in model.rows if r["kind"] == "row"]


def shown(model):
    """The rows as the list draws them: a header as `[Name]`, a command as its title."""
    return [f"[{r['label']}]" if r["kind"] == "header" else r["title"] for r in model.rows]


def test_a_command_with_no_title_is_ignored_with_one_warning_and_a_repeated_pair_is_ignored_after_the_first():
    said = []
    sink = logger.add(lambda m: said.append(str(m)), level="WARNING", format="{message}")
    try:
        model = PaletteModel()
        items = [{"title": "Save", "group": "File"}, {"group": "File"}, {"title": " "}, {"title": "Save", "group": "File", "description": "later"}, {"title": "Save", "group": "Edit"}]
        model.begin(items, "default")
        model.begin(items, "default")  # an opening again says nothing more
    finally:
        logger.remove(sink)
    assert [(c.group, c.title) for c in model.commands] == [("File", "Save"), ("Edit", "Save")]
    assert model.commands[0].description == ""  # the first of a pair stays
    assert len([s for s in said if "no Title" in s]) == 2 and len([s for s in said if "given twice" in s]) == 1


def test_the_fields_of_a_command_have_their_defaults_and_keywords_are_split_at_commas():
    got = prepare([{"title": "Check", "keywords": "Lint, validate , ,re-run"}, {"title": "X", "enabled": False, "keywords": ["A b", "c"]}])
    assert got[0].enabled is True and got[0].keywords == ("lint", "validate", "re-run") and got[0].shortcut == "" and got[0].group == ""
    assert got[1].enabled is False and got[1].keywords == ("a b", "c")
    assert prepare(None) == [] and prepare("nope") == []


def test_matching_is_by_words_in_any_order_and_case_and_by_keyword_but_not_by_group_AC_CMD_4():
    items = [{"title": "Save", "keywords": "write, store", "group": "File"}, {"title": "Save as"}, {"title": "Reload shell", "group": "Shell"}, {"title": "Go to: Files"}]
    model = opened_model(items)
    for query, want in [("sa", ["Save", "Save as"]), ("sh rel", ["Reload shell"]), ("REL SH", ["Reload shell"]), ("  rel   sh ", ["Reload shell"]), ("store", ["Save"]),
                        ("zz", []), ("@sa", []), (":10", []), ("shell", ["Reload shell"]), ("file", ["Go to: Files"])]:
        model.type(query)
        assert titles(model) == want, query
    model.type("zz")
    assert model.count == 0 and model.active == -1


def test_ranking_is_class_then_recency_then_the_order_given_AC_CMD_5():
    items = [{"title": "Redo"}, {"title": "Reload shell"}, {"title": "Format result"}, {"title": "Check", "keywords": "re-run"}, {"title": "Undo"}]
    model = opened_model(items)
    model.type("re")
    assert titles(model) == ["Redo", "Reload shell", "Format result", "Check"]
    model.type("")
    model.run(model.reachable()[1])  # Reload shell
    assert model.recent == [("", "Reload shell")]
    model.begin(items, "default")
    model.type("re")
    assert titles(model) == ["Reload shell", "Redo", "Format result", "Check"]  # recent first inside the class, never ahead of a better class
    model.type("res")
    assert titles(model) == ["Format result"]


def test_the_class_of_a_word_is_where_it_is_found_in_the_title():
    model = opened_model([{"title": "Open file"}, {"title": "Reopen"}, {"title": "go-open"}, {"title": "Close", "keywords": "open"}, {"title": "Pen"}])
    model.type("open")
    assert titles(model) == ["Open file", "go-open", "Reopen", "Close"]  # 0 the start, 1 after a hyphen, 2 elsewhere, 3 only a keyword


def test_every_word_must_match_and_the_class_is_the_largest_of_the_words():
    model = opened_model([{"title": "Reload shell"}, {"title": "Shell reload"}, {"title": "Reset"}, {"title": "Unshell reload"}])
    model.type("shell reload")
    assert titles(model) == ["Reload shell", "Shell reload", "Unshell reload"]  # both words start a word in the first two (class 1); "Unshell" has one inside a word (class 2)


def test_the_matched_runs_are_weight_500_and_a_keyword_match_emphasizes_nothing_AC_CMD_6():
    model = opened_model([{"title": "Reload shell", "keywords": "restart"}, {"title": "Format result"}])
    model.type("sh re")
    assert model.rows[0]["runs"] == [{"text": "Re", "weight": 500}, "load ", {"text": "sh", "weight": 500}, "ell"]
    model.type("restart")
    assert model.rows[0]["runs"] == ["Reload shell"]
    model.type("re")
    assert model.rows[0]["runs"] == [{"text": "Re", "weight": 500}, "load shell"] and model.rows[1]["runs"] == ["Format ", {"text": "re", "weight": 500}, "sult"]
    model.type("rel oad")  # touching runs are one
    assert model.rows[0]["runs"] == [{"text": "Reload", "weight": 500}, " shell"]
    assert runs_of("abc", []) == ["abc"]


def test_the_leftmost_word_start_occurrence_is_emphasized_and_else_the_leftmost():
    model = opened_model([{"title": "ab: tab"}, {"title": "xab"}])
    model.type("ab")
    assert model.rows[0]["runs"] == [{"text": "ab", "weight": 500}, ": tab"]
    assert model.rows[1]["runs"] == ["x", {"text": "ab", "weight": 500}]
    model.type("t")
    assert model.rows[0]["runs"] == ["ab: ", {"text": "t", "weight": 500}, "ab"]
    assert words_of("  A  b ") == ["a", "b"]


def test_an_empty_query_lists_the_last_5_run_then_each_group_in_order_with_other_last_and_no_command_twice_AC_CMD_7():
    items = [{"title": f"C{i}", "group": "B" if i % 2 else "A"} for i in range(8)] + [{"title": "Loose"}]
    model = opened_model(items)
    assert shown(model) == ["[A]", "C0", "C2", "C4", "C6", "[B]", "C1", "C3", "C5", "C7", "[Other]", "Loose"]
    for title in ["C0", "C1", "C2", "C3", "C4", "C5"]:
        model.begin(items, "default")
        model.run(next(i for i, r in enumerate(model.rows) if r["kind"] == "row" and r["title"] == title))
    model.begin(items, "default")
    assert shown(model) == ["[Recent]", "C5", "C4", "C3", "C2", "C1", "[A]", "C0", "C6", "[B]", "C7", "[Other]", "Loose"]
    assert sorted(titles(model)) == sorted(c["title"] for c in items)  # none twice
    assert model.reachable() == [i for i, r in enumerate(model.rows) if r["kind"] == "row"]


def test_a_recent_command_that_the_snapshot_lacks_is_not_shown_and_comes_back_with_it():
    items = commands("A", "B")
    model = opened_model(items)
    model.run(2)  # B
    model.begin(commands("A"), "default")
    assert shown(model) == ["[Other]", "A"]
    model.begin(items, "default")
    assert shown(model)[:3] == ["[Recent]", "B", "[Other]"]


def test_the_group_label_shows_only_with_a_query():
    model = opened_model([{"title": "Save", "group": "File"}])
    model.fit(560.0)
    assert model.rows[1]["group"] == ""
    model.type("sa")
    model.fit(560.0)
    assert model.rows[0]["group"] == "File"


def test_down_and_up_wrap_over_the_reachable_rows_and_skip_headers_AC_CMD_8():
    model = opened_model([{"title": "A", "group": "g"}, {"title": "B", "group": "g"}, {"title": "C", "group": "h", "enabled": False}])
    assert shown(model) == ["[g]", "A", "B", "[h]", "C"] and model.active == 1
    seen = [model.active]
    for _ in range(4):
        model.key("arrow_down")
        seen.append(model.active)
    assert seen == [1, 2, 4, 1, 2]  # the disabled row is reached; the last wraps to the first
    model.active = 1
    model.key("arrow_up")
    assert model.active == 4
    model.key("arrow_up")
    assert model.active == 2


def test_no_row_is_active_when_none_is_enabled_and_down_reaches_the_first_and_up_the_last():
    model = opened_model([{"title": "A", "enabled": False}, {"title": "B", "enabled": False}])
    assert model.active == -1
    model.key("arrow_down")
    assert model.active == 1
    model.active = -1
    model.key("arrow_up")
    assert model.active == 2
    model.type("zz")
    assert model.key("arrow_down") and model.active == -1  # nothing to move to


def test_home_and_end_move_the_row_only_with_an_empty_query_and_are_the_texts_otherwise():
    model = opened_model(commands("A", "B", "C"))
    assert model.key("end") and model.active == 3
    assert model.key("home") and model.active == 1
    model.type("b")
    model.active = 0
    assert model.key("end") is False and model.key("home") is False and model.active == 0


def test_page_down_and_page_up_go_a_viewport_less_a_row_and_do_not_wrap_AC_CMD_8():
    model = opened_model(commands(*[f"C{i:02d}" for i in range(30)]), "default")
    viewport = 8 * 40.0
    model.key("page_down", viewport)
    assert model.active == 1 + 7  # the Other header is row 0, the first command row 1: seven rows further
    model.key("page_up", viewport)
    assert model.active == 1
    model.key("page_up", viewport)
    assert model.active == 1  # no wrap
    model.active = len(model.rows) - 1
    model.key("page_down", viewport)
    assert model.active == len(model.rows) - 1
    model.key("page_up", viewport)
    assert model.active == len(model.rows) - 1 - 7


def test_enter_runs_the_active_enabled_row_once_and_a_disabled_row_or_none_runs_nothing_AC_CMD_9_AC_CMD_11():
    model = opened_model([{"title": "A"}, {"title": "B", "enabled": False, "description": "Because"}])
    model.key("arrow_down")
    assert model.rows[model.active]["title"] == "B" and model.rows[model.active]["reason"] == "Because"
    assert model.key("enter") and model.result is None and model.open
    assert model.run(2) is None and model.run(0) is None  # a header too
    model.key("arrow_up")
    model.key("enter")
    assert model.result.title == "A" and model.open is False and model.recent == [("", "A")]
    model.result = None
    model.key("enter")
    assert model.result is None  # a second Enter after it closed runs nothing
    assert opened_model([{"title": "A", "enabled": False}]).rows[1]["reason"] == "Not available"
    assert opened_model([{"title": "A", "enabled": False, "description": "  "}]).rows[1]["reason"] == "Not available"


def test_hover_makes_a_row_active_but_not_a_header():
    model = opened_model([{"title": "A", "group": "x"}, {"title": "B", "group": "x"}])
    model.hover(2)
    assert model.active == 2
    model.hover(0)
    model.hover(9)
    assert model.active == 2


def test_the_row_a_typed_query_makes_active_is_the_first_enabled_one():
    model = opened_model([{"title": "Save", "enabled": False}, {"title": "Save as"}, {"title": "Saved"}])
    model.type("sav")
    assert model.rows[model.active]["title"] == "Save as"


def test_the_rows_carry_the_group_then_the_reason_then_the_shortcut_as_the_description():
    model = opened_model([{"title": "Save", "group": "File", "description": "Writes the file", "shortcut": "Ctrl+S"}, {"title": "Close", "group": "File", "enabled": False}, {"title": "Quit"}])
    descriptions = {r["title"]: r["description"] for r in model.rows if r["kind"] == "row"}
    assert descriptions == {"Save": "File, Writes the file, Ctrl+S", "Close": "File, Not available", "Quit": ""}


@pytest.mark.parametrize("level, width, row, reason, header, field", [("default", 560, 40, 60, 32, 40), ("compact", 480, 32, 48, 28, 32), ("dense", 420, 24, 40, 24, 28)])
def test_the_sizes_of_the_tables_AC_CMD_2(level, width, row, reason, header, field):
    assert (tokens.density_token(level, "palette_width"), row_height(level), row_height(level, reason=True), palette.header_height(level), tokens.density_token(level, "control_height")) == (width, row, reason, header, field)


@pytest.mark.parametrize("height", [300, 700, 1400])
def test_the_container_is_placed_by_the_window_AC_CMD_1(height):
    for level, width in (("default", 560), ("compact", 480), ("dense", 420)):
        geo = geometry(1000, height, level, 5000.0, 8)
        assert geo["width"] == width and geo["top"] == min(96, max(24, height * 0.1))
        assert geo["max_height"] <= 0.6 * height and geo["top"] + geo["max_height"] <= height - 8
        assert 0 <= geo["list_height"] <= geo["max_height"]
    assert geometry(300, 700, "default", 0.0)["width"] == 284  # the window less 8 dp on each side


def test_the_list_is_the_smaller_of_its_content_max_results_rows_and_the_room():
    assert geometry(1000, 1400, "default", 100.0, 8)["list_height"] == 100.0
    assert geometry(1000, 1400, "default", 9999.0, 8)["list_height"] == 8 * 40
    assert geometry(1000, 1400, "default", 9999.0, 3)["list_height"] == 3 * 40
    room = geometry(1000, 300, "default", 9999.0, 8)
    assert room["list_height"] == room["max_height"] - 16 - 40 - 1 - 16 and room["list_height"] < 8 * 40


def test_the_count_is_announced_as_the_spec_words_it():
    assert announcement("re", 5, 30) == "5 results" and announcement("re", 1, 30) == "1 result"
    assert announcement("zz", 0, 30) == "No commands match"
    assert announcement("", 30, 30) == "30 commands" and announcement("  ", 1, 1) == "1 command" and announcement("", 0, 0) == "No commands available"


def test_the_group_label_hides_before_the_title_is_cut_and_a_cut_title_has_its_full_text_as_the_tip():
    long = "A very long command title that cannot possibly fit in the width"
    model = opened_model([{"title": "Save", "group": "A group name", "shortcut": "Ctrl+S"}, {"title": long, "group": "File", "shortcut": "Ctrl+Shift+Alt+L"}], "default")
    model.type("a")
    model.fit(560.0)
    by = {r["title"]: r for r in model.rows}
    assert by["Save"]["group"] == "A group name" and by["Save"]["tip"] == ""
    assert by[long]["group"] == "" and by[long]["tip"] == long  # the label went first, the title is still too long
    model.fit(200.0)
    assert {r["title"]: r for r in model.rows}["Save"]["group"] == ""
    model.fit(900.0)
    assert {r["title"]: r for r in model.rows}[long]["tip"] == ""


def test_a_leading_at_or_colon_is_an_ordinary_query_character_and_ctrl_enter_is_not_a_key_of_the_model_AC_CMD_19():
    model = opened_model([{"title": "@sa"}, {"title": ":10"}, {"title": "Sa"}])
    model.type("@sa")
    assert titles(model) == ["@sa"]
    model.type(":10")
    assert titles(model) == [":10"]
    assert not model.key("ctrl+enter")


# -- the view -----------------------------------------------------------------------------------------------------------------

HEADER = """---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
"""
BODY = """Container {
  Name: main
  Style { Flex_Direction: vertical, Align_Content: top_left, Width: 100%, Height: 100%, Gap: 8 }
  Children {
    TextField { Name: before, Label: Before }
    TextField { Name: other, Label: Other }
    Button { Name: under, Label: Under, Handlers { On_Click: tick } }
    CommandPalette { Name: pal, Open: <| shown |>, Commands: <| cmds |>, Ran: <| ran |>, On_Run: run, Max_Results: <| max_results |> }
  }
}
"""
ITEMS = [
    {"title": "Save", "group": "File", "shortcut": "Ctrl+S", "keywords": "write, store"},
    {"title": "Save as", "group": "File", "shortcut": "Ctrl+Shift+S"},
    {"title": "Reload shell", "group": "Shell", "description": "The shell is not running", "enabled": False},
    {"title": "Go to: Files", "group": "View"},
    {"title": "Check", "group": "Shell", "keywords": "lint, validate"},
]
BASE = tokens.baseline_scheme()
P = "root.pal"
LAYER = P + ".layer"
S = LAYER + ".surface"
FIELD = S + ".field_row.input"


def make_vm(items, max_results):
    class VM(ViewModel):
        views = "main"

        def __init__(self):
            super().__init__()
            self.shown = Signal(False)
            self.cmds = Signal(list(items))
            self.ran = Signal("")
            self.max_results = Signal(max_results)
            self.pressed = Signal(0)
            self.calls = []
            self.probe = None

        def tick(self):
            self.pressed.set(self.pressed.get() + 1)

        def run(self):
            self.calls.append(self.ran.get())
            if self.probe is not None:
                self.probe()

    return VM


class Rig:
    def __init__(self, tmp_path, items=None, density="compact", width=800, height=600, max_results=8, focus="before"):
        (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
        (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + BODY)
        self.app = App(root=tmp_path, width=width, height=height, density=density, dark=False)
        self.app.bind(make_vm(ITEMS if items is None else items, max_results))
        self.view = self.app.open_view("Main")
        self.app.show("main")
        self.settle(6)
        self.vm = self.app.bindings.viewmodel_for("main")
        if focus:
            self.view.node(f"root.{focus}.box.body.input").focus()
            self.settle(2)

    def settle(self, n=8):
        for _ in range(n):
            self.view.window.advance(16)

    def wait(self, ms):
        for _ in range(math.ceil(ms / 16)):
            self.view.window.advance(16)

    def open(self):
        self.vm.shown.set(True)
        self.settle(8)

    def close(self):
        self.vm.shown.set(False)
        self.settle(4)

    @property
    def is_open(self):
        return LAYER in self.view._shown_layers

    def node(self, node_id):
        return self.view._built.nodes[node_id]

    def outer(self, node_id):
        return self.view._built.outer[node_id]

    def field(self):
        return self.node(FIELD)

    def control(self):
        return self.view._built.controls[P + ".mind"]

    def model(self):
        return self.control().model

    def key(self, key, n=1, **mods):
        for _ in range(n):
            self.view.window.simulate("key_down", key=key, **mods)
        self.settle()

    def type(self, text):
        for ch in text:
            self.view.window.simulate("input", text=ch)
        self.settle(4)

    def focused(self):
        return [i for i, n in self.view._built.nodes.items() if n.get("focused") is True]

    def rows(self):
        return self.model().rows

    def row_id(self, index):
        return f"{S}.list.item[{self.rows()[index]['kind']}_{index}]"

    def index_of(self, title):
        return next(i for i, r in enumerate(self.rows()) if r.get("title") == title)

    def titles(self):
        return [r["title"] for r in self.rows() if r["kind"] == "row"]

    def active_title(self):
        active = self.model().active
        return self.rows()[active]["title"] if active >= 0 else None

    def rect(self, node_id):
        n = self.outer(node_id)
        return tuple(float(n.get(k)) for k in ("layout_x", "layout_y", "layout_width", "layout_height"))

    def center_of(self, node_id):
        x, y, w, h = self.rect(node_id)
        return x + w / 2, y + h / 2

    def click(self, node_id):
        self.view.window.simulate("click", node=self.outer(node_id))
        self.settle()

    def press_at(self, x, y):
        self.view.window.simulate("pointer_down", x=x, y=y)
        self.view.window.simulate("pointer_up", x=x, y=y)
        self.settle()


@pytest.fixture
def rig(tmp_path):
    r = Rig(tmp_path)
    r.open()
    return r


def test_opening_focuses_the_empty_field_makes_the_first_enabled_row_active_and_shows_the_scrim_AC_CMD_3(tmp_path):
    r = Rig(tmp_path)
    assert r.focused() == ["root.before.box.body.input"]
    r.open()
    assert r.is_open and r.focused() == [FIELD] and r.field().get("text") == ""
    assert r.active_title() == "Save" and r.model().rows[0] == {**r.model().rows[0], "kind": "header", "label": "File"}
    r.wait(700)
    fill = r.node(LAYER).get("fill")
    assert fill == (*BASE["scrim"][:3], round(0.32 * 255))


def test_the_background_gets_no_pointer_and_the_press_on_the_scrim_closes_it_AC_CMD_3_AC_CMD_10(rig):
    x, y = rig.center_of("root.under")
    rig.press_at(x, y)  # over the button, under the scrim
    assert rig.vm.pressed.get() == 0 and not rig.is_open and rig.vm.calls == []
    assert rig.focused() == ["root.before.box.body.input"]


def test_the_wheel_is_not_passed_to_what_is_beneath(rig):
    before = rig.focused()
    rig.view.window.simulate("wheel", x=5, y=5, delta_y=3)
    rig.settle()
    assert rig.is_open and rig.focused() == before and rig.vm.pressed.get() == 0


@pytest.mark.parametrize("level, width", [("default", 560), ("compact", 480), ("dense", 420)])
def test_the_container_is_centered_near_the_top_and_as_wide_as_the_density_says_AC_CMD_1(tmp_path, level, width):
    r = Rig(tmp_path, density=level, width=1000, height=700)
    r.open()
    x, y, w, h = r.rect(S)
    assert w == width and abs((x + w / 2) - 500) <= 0.5 and y == 70
    assert h <= 0.6 * 700 and y + h <= 700 - 8


@pytest.mark.parametrize("height, top", [(300, 30), (700, 70), (1400, 96), (200, 24)])
def test_the_top_edge_and_the_height_follow_the_window_AC_CMD_1(tmp_path, height, top):
    r = Rig(tmp_path, items=commands(*[f"Command {i}" for i in range(40)]), density="default", width=1000, height=height)
    r.open()
    x, y, w, h = r.rect(S)
    assert y == top and h <= 0.6 * height + 0.5 and y + h <= height - 8


def test_the_width_is_at_most_the_window_less_8_dp_on_each_side_AC_CMD_1(tmp_path):
    r = Rig(tmp_path, density="default", width=400, height=500)
    r.open()
    x, y, w, h = r.rect(S)
    assert w == 384 and x == 8


def test_the_container_is_placed_again_when_the_window_is_resized_and_the_query_and_row_stay_AC_CMD_1(tmp_path):
    r = Rig(tmp_path, density="default", width=1000, height=700)
    r.open()
    r.type("sa")
    r.key("arrow_down")
    before = (r.field().get("text"), r.active_title())
    r.view.window.simulate("resize", width=500.0, height=400.0)
    r.settle()
    assert r.field().get("text") == before[0] and r.active_title() == before[1]
    x, y, w, h = r.rect(S)
    assert w == 484 and y == 40 and abs((x + w / 2) - 250) <= 0.5


def test_the_container_is_the_surface_with_the_dialog_shape_and_elevation_AC_CMD_2(rig):
    surface = rig.outer(S)
    assert tuple(surface.get("fill")) == tuple(BASE["surface_container_high"]) and surface.get("corner_radius") == 28


@pytest.mark.parametrize("level, field, row, reason, header, size", [("default", 40, 40, 60, 32, 14), ("compact", 32, 32, 48, 28, 14), ("dense", 28, 24, 40, 24, 13)])
def test_the_field_rows_headers_text_padding_and_divider_follow_the_density_AC_CMD_2(tmp_path, level, field, row, reason, header, size):
    r = Rig(tmp_path, density=level)
    r.open()
    assert r.rect(S + ".field_row")[3] == field
    assert r.rect(S + ".field_row")[0] - r.rect(S)[0] == 8 and r.rect(S + ".field_row")[1] - r.rect(S)[1] == 8  # the container's padding
    assert r.rect(S + ".divider")[3] == 1 and tuple(r.outer(S + ".divider").get("fill")) == tuple(BASE["outline_variant"])
    by = {r.rows()[i].get("title") or r.rows()[i]["label"]: i for i in range(len(r.rows()))}
    assert r.rect(r.row_id(by["File"]))[3] == header and r.rect(r.row_id(by["Save"]))[3] == row and r.rect(r.row_id(by["Reload shell"]))[3] == reason
    assert r.outer(r.row_id(by["Save"]) + ".body.texts.title").get("font_size") == size and r.node(FIELD).get("font_size") == size
    assert r.outer(r.row_id(by["Save"]) + ".body.texts.title").get("font_weight") == 400


def test_the_title_and_the_field_are_on_surface_and_the_rest_on_surface_variant_AC_CMD_2_AC_CMD_6(rig):
    by = {row.get("title") or row["label"]: i for i, row in enumerate(rig.rows())}
    save = rig.row_id(by["Save"])
    assert tuple(rig.outer(save + ".body.texts.title").get("fill")) == tuple(BASE["on_surface"])
    for part in (".body.shortcut", ):
        assert tuple(rig.outer(save + part).get("fill")) == tuple(BASE["on_surface_variant"])
    assert tuple(rig.outer(rig.row_id(by["File"]) + ".header").get("fill")) == tuple(BASE["on_surface_variant"])
    assert tuple(rig.outer(rig.row_id(by["Reload shell"]) + ".body.texts.reason").get("fill")) == tuple(BASE["on_surface_variant"])
    # the matched run is weight, not color: the title's color is the same with a match
    rig.type("sa")
    assert tuple(rig.outer(rig.row_id(0) + ".body.texts.title").get("fill")) == tuple(BASE["on_surface"])


def test_typing_changes_the_list_in_the_frame_of_the_key_and_the_first_enabled_row_is_active_AC_CMD_4_AC_CMD_16(rig):
    assert rig.titles() == ["Save", "Save as", "Reload shell", "Check", "Go to: Files"]
    rig.view.window.simulate("input", text="s")
    rig.view.window.advance(16)
    assert rig.titles() == ["Save", "Save as", "Reload shell", "Go to: Files"]  # in the frame of the key
    rig.type("a")
    assert rig.titles() == ["Save", "Save as"] and rig.active_title() == "Save"
    assert [rig.view.node(rig.row_id(i) + ".body.texts.title").get("text") for i in range(2)] == ["Save", "Save as"]
    rig.key("backspace", 2)
    assert rig.field().get("text") == "" and "Recent" not in [r.get("label") for r in rig.rows()] and len(rig.titles()) == 5


def test_a_query_with_no_match_shows_the_note_and_an_emptied_one_the_commands_AC_CMD_4(rig):
    rig.type("zz")
    note = rig.node(S + ".empty")
    assert note.get("text") == "No commands match" and rig.titles() == [] and rig.model().active == -1
    assert rig.rect(S + ".list")[3] == 0
    rig.key("backspace", 2)
    assert S + ".empty" not in rig.view._built.nodes and len(rig.titles()) == 5
    rig.close()
    rig.vm.cmds.set([])
    rig.open()
    assert rig.node(S + ".empty").get("text") == "No commands available"


def test_down_up_home_end_and_the_page_keys_move_the_active_row_and_the_focus_stays_in_the_field_AC_CMD_8(tmp_path):
    r = Rig(tmp_path, items=commands(*[f"Command {i:02d}" for i in range(30)]))
    r.open()
    assert r.active_title() == "Command 00"
    r.key("arrow_down")
    assert r.active_title() == "Command 01" and r.focused() == [FIELD]
    r.key("arrow_up", 2)
    assert r.active_title() == "Command 29"  # wrapped past the first
    r.key("arrow_down")
    assert r.active_title() == "Command 00"
    r.key("page_down")
    assert r.active_title() == "Command 07" and r.focused() == [FIELD]
    r.key("page_up")
    assert r.active_title() == "Command 00"
    r.key("end")
    assert r.active_title() == "Command 29"
    r.key("home")
    assert r.active_title() == "Command 00"
    r.type("Command 1")
    r.key("arrow_down", 2)
    shown = r.active_title()
    r.key("end")
    r.key("home")
    assert r.active_title() == shown and r.focused() == [FIELD]  # with a query they are the caret's


def test_the_keys_with_ctrl_alt_or_meta_are_not_the_palettes(rig):
    rig.key("arrow_down", ctrl=True)
    rig.key("arrow_down", alt=True)
    rig.key("end", meta=True)
    assert rig.active_title() == "Save"


def test_enter_runs_the_active_command_closes_gives_the_focus_back_and_calls_on_run_once_AC_CMD_9(rig):
    seen = []
    rig.vm.probe = lambda: seen.append((rig.is_open, rig.focused()))
    rig.key("arrow_down")
    rig.key("enter")
    assert rig.vm.calls == [ITEMS[1]] and rig.vm.ran.get() == ITEMS[1]
    assert not rig.is_open and rig.vm.shown.get() is False
    assert seen == [(False, ["root.before.box.body.input"])]  # the layer is gone and the focus is back when the host hears of it
    assert rig.focused() == ["root.before.box.body.input"]


def test_enter_twice_in_one_frame_runs_it_once_AC_CMD_9(rig):
    rig.view.window.simulate("key_down", key="enter")
    rig.view.window.simulate("key_down", key="enter")
    rig.settle()
    assert rig.vm.calls == [ITEMS[0]]


def test_a_press_on_an_enabled_row_runs_it_AC_CMD_9(rig):
    rig.click(rig.row_id(rig.index_of("Go to: Files")) + ".body")
    assert rig.vm.calls == [ITEMS[3]] and not rig.is_open and rig.focused() == ["root.before.box.body.input"]


def test_with_no_rows_enter_does_nothing_and_the_palette_stays_AC_CMD_9(rig):
    rig.type("zz")
    rig.key("enter")
    assert rig.is_open and rig.vm.calls == []


def test_a_command_that_moves_the_focus_leaves_it_there_AC_CMD_9(rig):
    rig.vm.probe = lambda: rig.view.node("root.other.box.body.input").focus()
    rig.key("enter")
    rig.settle()
    assert rig.focused() == ["root.other.box.body.input"] and rig.vm.calls == [ITEMS[0]]


def test_the_palette_opens_again_empty_with_the_first_enabled_row_active_and_the_recent_command_first(rig):
    rig.type("sa")
    rig.key("arrow_down")
    rig.key("enter")
    rig.open()
    assert rig.field().get("text") == "" and rig.model().rows[0]["label"] == "Recent" and rig.titles()[0] == "Save as" and rig.active_title() == "Save as"


def test_escape_and_a_press_on_the_scrim_close_it_without_running_and_the_focus_goes_back_AC_CMD_10(rig):
    rig.key("escape")
    assert not rig.is_open and rig.vm.calls == [] and rig.vm.shown.get() is False and rig.focused() == ["root.before.box.body.input"]
    rig.open()
    rig.press_at(5, 5)
    assert not rig.is_open and rig.vm.calls == [] and rig.focused() == ["root.before.box.body.input"] and rig.vm.pressed.get() == 0


def test_the_chord_the_host_binds_closes_it_like_escape_and_opens_it_again_AC_CMD_3(rig):
    rig.close()  # the host sets `open` false on its chord: no command is run and the focus is back
    assert rig.vm.calls == [] and rig.focused() == ["root.before.box.body.input"]
    rig.open()
    assert rig.is_open and rig.focused() == [FIELD]


@pytest.mark.parametrize("key, mods", [("tab", {}), ("tab", {"shift": True}), ("f6", {}), ("enter", {"ctrl": True})])
def test_tab_shift_tab_f6_and_ctrl_enter_change_neither_focus_row_nor_layers_AC_CMD_10(rig, key, mods):
    rig.key("arrow_down")
    before = (rig.focused(), rig.model().active, dict(rig.view._shown_layers), rig.field().get("text"))
    rig.key(key, n=20, **mods)
    assert (rig.focused(), rig.model().active, dict(rig.view._shown_layers), rig.field().get("text")) == before and rig.vm.calls == []


def test_a_disabled_command_is_dimmed_shows_its_reason_is_reached_by_down_and_runs_nothing_AC_CMD_11(rig):
    rig.key("arrow_down")
    assert rig.active_title() == "Save as"
    rig.key("arrow_down")
    assert rig.active_title() == "Reload shell"
    row = rig.row_id(rig.model().active)
    assert rig.outer(row).get("opacity") == 0.38 and rig.node(row + ".body.texts.reason").get("text") == "The shell is not running"
    rig.key("enter")
    assert rig.is_open and rig.vm.calls == [] and len(rig.view._shown_layers) == 1
    rig.click(row + ".body")
    assert rig.is_open and rig.vm.calls == []
    option = rig.outer(row)
    assert option.get("disabled") is True and option.get("description") == "Shell, The shell is not running"
    assert rig.outer(rig.row_id(1)).get("disabled") is False


def test_a_disabled_command_with_no_reason_says_not_available_AC_CMD_11(tmp_path):
    r = Rig(tmp_path, items=[{"title": "Close", "enabled": False}, {"title": "Open"}])
    r.open()
    assert r.node(r.row_id(1) + ".body.texts.reason").get("text") == "Not available"
    assert r.active_title() == "Open"


def test_the_hovered_row_becomes_active(rig):
    rig.view.window.simulate("pointer_move", x=rig.center_of(rig.row_id(5))[0], y=rig.center_of(rig.row_id(5))[1])
    rig.settle()
    assert rig.active_title() == "Check" and rig.focused() == [FIELD]


def test_the_dialog_the_field_the_list_and_the_rows_tell_assistive_technology_what_they_are_AC_CMD_12(tmp_path):
    items = [{"title": f"Command {i}", "group": "G" + str(i % 3), "description": "d" + str(i)} for i in range(30)]
    r = Rig(tmp_path, items=items)
    r.open()
    surface, field, listbox = r.outer(S), r.field(), r.outer(S + ".list")
    assert (surface.get("role"), surface.get("label"), surface.get("modal")) == ("dialog", "Command palette", True)
    assert (field.get("role"), field.get("label"), field.get("expanded"), field.get("haspopup"), field.get("description")) == ("textbox", "Command", True, "listbox", "Type a command")
    assert field.get("controls") == [listbox] and (listbox.get("role"), listbox.get("label")) == ("listbox", "Commands")
    active = r.model().active
    assert field.get("active_descendant") == r.outer(r.row_id(active))
    for i, row in enumerate(r.rows()):
        node = r.outer(r.row_id(i))
        if row["kind"] == "header":
            assert node.get("a11y_hidden") is True
        else:
            assert (node.get("role"), node.get("label"), node.get("description"), node.get("a11y_hidden")) == ("option", row["title"], f"{row['name']}, {row['description'].split(', ', 1)[1]}", False)
    r.key("arrow_down", 3)
    assert field.get("active_descendant") == r.outer(r.row_id(r.model().active))
    r.key("escape")
    assert field.get("active_descendant") is None


def test_the_count_is_announced_once_300_ms_after_the_last_edit_and_the_arrow_keys_say_nothing_AC_CMD_13(rig):
    live = rig.node(S + ".live")
    assert live.get("text") == "" and live.get("live") == "polite"
    said = []

    def watch():
        if not said or said[-1] != live.get("text"):
            said.append(live.get("text"))

    for ch in "re":
        rig.view.window.simulate("input", text=ch)
        rig.wait(100)
        watch()
    assert said == [""] or said == []  # within the pause: nothing said
    rig.wait(ANNOUNCE_MS + 100)
    watch()
    assert live.get("text") == "2 results"  # Reload shell by its title, Save by its keyword "write"
    rig.key("arrow_down", 3)
    rig.wait(ANNOUNCE_MS + 100)
    assert live.get("text") == "2 results"
    rig.type("zz")
    rig.wait(ANNOUNCE_MS + 100)
    assert live.get("text") == "No commands match"
    rig.key("backspace", 4)
    rig.wait(ANNOUNCE_MS + 100)
    assert live.get("text") == "5 commands"


def test_ten_keys_in_a_second_make_one_announcement_AC_CMD_13(rig):
    live = rig.node(S + ".live")
    texts = []
    for ch in "reload she":
        rig.view.window.simulate("input", text=ch)
        rig.wait(100)
        if not texts or texts[-1] != live.get("text"):
            texts.append(live.get("text"))
    rig.wait(ANNOUNCE_MS + 100)
    texts.append(live.get("text"))
    assert [t for t in texts if t] == ["1 result"] and len(texts) <= 2


def lines(n):
    return commands(*[f"Command {i:02d}" for i in range(n)])


def inside(outer, inner):
    return inner[1] >= outer[1] - 0.5 and inner[1] + inner[3] <= outer[1] + outer[3] + 0.5


def test_a_long_list_scrolls_in_max_results_rows_and_the_active_row_is_always_fully_visible_AC_CMD_14(tmp_path):
    r = Rig(tmp_path, items=lines(30), density="compact", width=800, height=900)
    r.open()
    r.type("command")  # no headers: 30 rows
    assert len(r.titles()) == 30 and r.rect(S + ".list")[3] == 8 * 32
    assert r.outer(S + ".list").get("scroll_offset") == 0.0 and r.node(S + ".list").get("layout_height") > 8 * 32  # a scrollbar has something to scroll
    for _ in range(40):
        r.key("arrow_down")
        assert inside(r.rect(S + ".list"), r.rect(r.row_id(r.model().active))), r.model().active
    assert r.outer(S + ".list").get("scroll_offset") > 0
    surface = r.rect(S)
    assert surface[3] <= 0.6 * 900 and inside(surface, r.rect(S + ".list"))


def test_a_short_list_has_no_scrolling_and_max_results_sets_the_rows_shown_AC_CMD_14(tmp_path):
    r = Rig(tmp_path, items=lines(30), density="compact", width=800, height=900)
    r.open()
    r.type("command 0")
    assert len(r.titles()) == 12 and r.rect(S + ".list")[3] == 8 * 32  # every word is a substring: 12 rows, 8 shown
    r.type("1")
    assert r.titles() == ["Command 01"] and r.rect(S + ".list")[3] == 32 and r.node(S + ".list").get("layout_height") <= 32
    r3 = Rig(tmp_path / "three", items=lines(30), density="compact", width=800, height=900, max_results=3)
    r3.open()
    r3.type("command")
    assert r3.rect(S + ".list")[3] == 3 * 32


def test_the_container_stays_within_60_percent_of_a_small_window_and_the_rows_stay_inside_it_AC_CMD_14(tmp_path):
    r = Rig(tmp_path, items=lines(30), density="default", width=800, height=300)
    r.open()
    r.type("command")
    for _ in range(40):
        r.key("arrow_down")
        assert inside(r.rect(S + ".list"), r.rect(r.row_id(r.model().active)))
    surface = r.rect(S)
    assert surface[3] <= 0.6 * 300 + 0.5 and inside(surface, r.rect(S + ".list"))


@pytest.mark.parametrize("level, pad", [("default", 12), ("compact", 8), ("dense", 4)])
def test_the_shortcut_is_right_aligned_and_never_cut_and_a_long_title_ends_in_an_ellipsis_with_a_tooltip_AC_CMD_15(tmp_path, level, pad):
    long = "A very long command title that has to be cut by the width of the palette itself"
    r = Rig(tmp_path, items=[{"title": long, "shortcut": "Ctrl+Shift+Alt+L", "group": "File"}, {"title": "Save", "shortcut": "Ctrl+S", "group": "File"}], density=level, width=800)
    r.open()
    for place, title in ((1, long), (2, "Save")):
        row = r.row_id(place)
        item, shortcut, title_node = r.rect(row), r.rect(row + ".body.shortcut"), r.outer(row + ".body.texts.title")
        assert abs((shortcut[0] + shortcut[2]) - (item[0] + item[2] - pad)) <= 0.5  # right-aligned in the padding
        assert shortcut[2] == r.view._built.nodes[row + ".body.shortcut"].get("layout_width")
    long_row = r.rect(r.row_id(1) + ".body.texts.title")
    assert long_row[0] + long_row[2] <= r.rect(r.row_id(1) + ".body.shortcut")[0] + 0.5 and r.outer(r.row_id(1) + ".body.texts.title").get("overflow") == "ellipsis"
    assert r.rows()[1]["tip"] == long and r.rows()[2]["tip"] == ""
    assert r.outer(r.row_id(1)).get("label") == long  # the full text stays the accessible name
    r.type("a")
    assert [row["group"] for row in r.rows()] == ["", "File"]  # the label goes before the title is cut; it shows where the title fits


def test_the_group_label_shows_only_with_a_query_and_sits_before_the_shortcut_AC_CMD_15(rig):
    assert S + ".list.item[row_1].body.group" not in rig.view._built.nodes
    rig.type("sa")
    row = rig.row_id(0)
    group, shortcut = rig.rect(row + ".body.group"), rig.rect(row + ".body.shortcut")
    assert rig.node(row + ".body.group").get("text") == "File" and group[0] + group[2] <= shortcut[0]


def test_with_no_icon_there_is_no_column_and_with_one_every_title_aligns_AC_CMD_15(tmp_path):
    r = Rig(tmp_path, items=[{"title": "Save"}, {"title": "Open"}])
    r.open()
    assert not [i for i in r.view._built.nodes if i.endswith(".icon_box")]
    r2 = Rig(tmp_path / "icons", items=[{"title": "Save", "icon": "check"}, {"title": "Open"}])
    r2.open()
    assert len([i for i in r2.view._built.nodes if i.endswith(".icon_box")]) == 2 and r2.view.node(r2.row_id(1) + ".body.icon_box.lead_icon")
    xs = {r2.rect(r2.row_id(i) + ".body.texts.title")[0] for i in (1, 2)}
    assert len(xs) == 1 and xs.pop() - r2.rect(r2.row_id(1))[0] == 8 + 20 + 8  # the padding, an icon column and the gap


def test_an_injected_preedit_changes_nothing_and_its_commit_updates_once_AC_CMD_16(rig):
    rig.view.window.simulate("ime_preedit", text="sa")
    rig.settle()
    assert len(rig.titles()) == 5 and rig.field().get("text") == ""
    rig.view.window.simulate("input", text="sa")  # the commit
    rig.settle()
    assert rig.titles() == ["Save", "Save as"]


@pytest.mark.parametrize("dark, contrast", [(False, 0.0), (True, 0.0), (False, 1.0), (True, 1.0)])
def test_the_text_roles_have_the_contrast_the_spec_asks_for_on_the_container_AC_CMD_17(dark, contrast):
    def luminance(c):
        def f(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])

    def ratio(a, b):
        hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    scheme = tokens.resolve_scheme((103, 80, 164, 255), dark, None, None, contrast)
    ground = scheme["surface_container_high"]
    assert ratio(scheme["on_surface"], ground) >= 4.5 and ratio(scheme["on_surface_variant"], ground) >= 4.5  # title, field; group label, shortcut, reason, placeholder
    assert ratio(scheme["primary"], ground) >= 3.0  # the focus ring


def test_the_view_gives_the_host_no_chord_and_binds_no_ctrl_enter():
    text = open(palette.__file__.replace("palette.py", "views/CommandPalette_View.tdl"), encoding="utf-8").read()
    assert text.count("event.ctrl") == 1  # the one place: a key with Ctrl, Alt or Meta is left to the field and the window
    assert "startswith('@')" not in text and "startswith(':')" not in text and "ctrl+enter" not in text.lower()


def test_a_host_with_no_on_run_still_runs_and_closes_it(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + BODY.replace(", On_Run: run", ""))
    app = App(root=tmp_path, width=800, height=600, density="compact", dark=False)
    app.bind(make_vm(ITEMS, 8))
    view = app.open_view("Main")
    app.show("main")
    for _ in range(6):
        view.window.advance(16)
    vm = app.bindings.viewmodel_for("main")
    vm.shown.set(True)
    for _ in range(8):
        view.window.advance(16)
    view.window.simulate("key_down", key="enter")
    for _ in range(8):
        view.window.advance(16)
    assert vm.ran.get() == ITEMS[0] and vm.shown.get() is False and not view._shown_layers


def test_a_palette_that_is_open_from_the_start_shows_its_commands(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(HEADER + BODY)
    cls = make_vm(ITEMS, 8)
    cls.__init__ = lambda self, base=cls.__init__: (base(self), self.shown.set(True))[0]
    app = App(root=tmp_path, width=800, height=600, density="compact", dark=False)
    app.bind(cls)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(12):
        view.window.advance(16)
    assert LAYER in view._shown_layers and view._built.controls[P + ".mind"].model.active == 1
