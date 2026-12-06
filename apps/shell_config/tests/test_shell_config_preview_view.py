"""The View tab's drawing against recorded preview models (fixtures/preview_*.json, made by tess_shell.preview on a small config): the geometry the picture draws, the colours it takes
from the model's tokens, the dimmed last good picture when the model has errors, and golden screenshots (a pixel difference under a small tolerance: the renderer's antialiasing differs between GPUs).
Regenerate the goldens with `TESS_UPDATE_GOLDEN=1 pytest apps/shell_config/tests/test_shell_config_preview_view.py`."""

import json
import os
from pathlib import Path

import pytest
import tess_re

from tess_shell_config.preview_view import DIM, PreviewPane, chips, rgba, sides

FIXTURES = Path(__file__).resolve().parent / "fixtures"
W, H = 640, 400


def model(name):
    return json.loads((FIXTURES / f"preview_{name}.json").read_text())


def drawn(data, *, bad=None, width=W, height=H):
    window = tess_re.Window(width=width, height=height)
    window.root.set(padding_top=0, padding_right=0, padding_bottom=0, padding_left=0, fill=(30, 30, 36, 255))
    stage = window.create("box", width=float(width), height=float(height), flex_shrink=0.0)
    window.root.add_child(stage)
    for _ in range(3):
        window.advance(16)
    pane = PreviewPane(window, stage)
    pane.show(data)
    if bad is not None:
        pane.show(bad)
    for _ in range(4):
        window.advance(16)
    return window, pane


def texts(node):
    found = []
    for child in node.children():
        if child.get("kind") == "text":
            found.append(child.get("text"))
        found += texts(child)
    return found


def test_colours_sides_and_chips_read_the_models_shapes():
    assert rgba("#12171D") == (0x12, 0x17, 0x1D, 255) and rgba("#abc") == (0xAA, 0xBB, 0xCC, 255) and rgba("#11223380", 0.5) == (0x11, 0x22, 0x33, 64)
    assert sides(4) == (4.0,) * 4 and sides([1, 2, 3, 4]) == (1.0, 2.0, 3.0, 4.0) and sides({"left": 4, "top": 1, "right": 2, "bottom": 3}) == (1.0, 2.0, 3.0, 4.0)
    bar = next(s for s in model("panels")["surfaces"] if s["name"] == "Top_Bar")
    assert chips(bar["blocks"]) == ["Notes"]


def test_the_picture_draws_the_surfaces_at_their_real_proportions_in_the_pane():
    window, pane = drawn(model("panels"))
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    scale = screen.get("layout_width") / 1920
    assert screen.get("layout_height") == pytest.approx(1080 * scale, abs=1.0)
    bar = next(n for n in pane.stage.children() if n.get("kind") == "box" and n.get("layout_width") == pytest.approx(1920 * scale, abs=1.0) and n is not screen
               and n.get("layout_height") == pytest.approx(36 * scale, abs=1.0))
    assert bar.get("layout_y") == pytest.approx(screen.get("layout_y"), abs=1.0)
    notes = next(n for n in pane.stage.children() if n.get("kind") == "box" and n.get("layout_width") == pytest.approx(280 * scale, abs=1.0))
    assert notes.get("layout_x") == pytest.approx(screen.get("layout_x") + 12 * scale, abs=1.0) and notes.get("layout_y") == pytest.approx(screen.get("layout_y") + 44 * scale, abs=1.0)
    names = texts(pane.stage)
    assert "Top_Bar" in names and "Notes" in names and any("DP-1" in t for t in names)


def test_the_colours_are_the_models_not_the_windows():
    data = model("panels")
    data["tokens"]["color.surface"] = "#ff0000"
    data["surfaces"][0]["style"] = {"Background": {"token": "color.surface", "value": "#ff0000"}}
    window, pane = drawn(data)
    bar = next(n for n in pane.stage.children() if n.get("kind") == "box" and n.get("layout_height") < 20 and n.get("layout_width") > 300)
    assert bar.get("fill")[:3] == (255, 0, 0)


def test_a_model_with_a_syntax_error_keeps_the_last_good_picture_dimmed_under_a_message():
    window, pane = drawn(model("panels"), bad={"findings": [{"severity": "error", "message": "x"}], "surfaces": []})
    assert pane.unavailable and "Preview unavailable: see Problems" in texts(pane.stage)
    assert "Top_Bar" in texts(pane.stage), "the last good picture is still there"
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    assert screen.get("fill")[3] == round(255 * DIM)
    pane.show(model("panels"))
    assert not pane.unavailable and "Preview unavailable: see Problems" not in texts(pane.stage)


def test_the_unavailable_message_is_readable_over_the_dimmed_picture_not_lost_in_it():
    good = drawn(model("panels"))[0].snapshot()
    bad = drawn(model("panels"), bad={"findings": [{"severity": "error"}], "surfaces": []})[0].snapshot()
    ink, plate = (230, 230, 235), (32, 32, 40)
    pixels, width, _ = bad
    corner = [tuple(pixels[(y * width + x) * 4 : (y * width + x) * 4 + 3]) for y in range(H - 32, H - 8) for x in range(8, 200)]
    assert any(max(abs(a - b) for a, b in zip(px, ink)) < 30 for px in corner), "light text pixels over the plate"
    assert sum(1 for px in corner if max(abs(a - b) for a, b in zip(px, plate)) < 12) > 500, "the plate under the message"
    assert bad[0] != good[0]


def test_the_desktop_work_area_is_drawn_and_named():
    window, pane = drawn(model("panels"))
    assert "Desktop" in texts(pane.stage)
    area = next(n for n in pane.stage.children() if n.get("kind") == "box" and n.get("layout_y") > 10 and n.get("fill")[3] < 60 and n.get("layout_height") > 200)
    assert area.get("stroke_width") == 1.0


def test_a_pane_that_is_too_small_says_so():
    window, pane = drawn(model("panels"), width=120, height=80)
    assert texts(pane.stage) == ["Make the pane larger to see the preview"]


def test_the_text_alternative_names_the_surfaces_and_says_when_the_picture_is_old():
    window, pane = drawn(model("panels"))
    alternative = pane.alternative()
    assert alternative.startswith("Shell preview:") and "bar Top_Bar, 1920 by 36 at 0, 0" in alternative and "panel Notes" in alternative
    pane.show({"findings": [{"severity": "error"}], "surfaces": []})
    assert "last good picture" in pane.alternative()


@pytest.mark.parametrize("name", ["panels", "frame"])
def test_the_picture_matches_its_golden_screenshot(name):
    window, _ = drawn(model(name))
    try:
        pixels, width, height = window.snapshot()
    except RuntimeError as error:
        pytest.skip(f"no GPU to render with: {error}")
    golden = FIXTURES / "golden" / f"preview_{name}.png"
    if os.environ.get("TESS_UPDATE_GOLDEN") or not golden.exists():
        tess_re.write_png(str(golden), pixels, width, height)
    pil = pytest.importorskip("PIL.Image", reason="reading the golden back needs Pillow")
    image = pil.open(golden).convert("RGBA")
    data, (gw, gh) = image.tobytes(), image.size
    assert (gw, gh) == (width, height)
    total = sum(abs(a - b) for a, b in zip(pixels, data, strict=True))
    assert total / len(pixels) < 2.0, f"the picture differs from {golden.name}: mean channel difference {total / len(pixels):.2f}"


# -- the live preview: what the editor holds, a worker thread, 300 ms -------------------------------------------------------------------

def test_overrides_are_the_text_of_the_files_with_unsaved_changes_only():
    from tess_shell_config.preview_source import overrides_of

    class Held:
        def __init__(self, text, dirty):
            self.text, self.dirty = text, dirty

    got = overrides_of(Path("/cfg"), {"Shells/Main_Shell.tdl": Held("new", True), "settings.tdl": Held("same", False)})
    assert got == {Path("/cfg/Shells/Main_Shell.tdl"): "new"}


@pytest.fixture
def live(tmp_path, schema):
    import shutil

    from test_shell_config_form_window import FormWindow
    from test_shell_config_window import CONFIG

    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    w = FormWindow(folder, tmp_path, schema)
    heard = []
    services = w.vm.services
    services.preview_sink = lambda model, reason: heard.append((model, reason))
    services.timer = lambda ms, fn: w.window.after(ms, fn)
    services.offload = __import__("tess_shell_config.shell", fromlist=["InlineOffload"]).InlineOffload()
    return w, heard


def test_an_edit_draws_the_view_once_after_300_ms_of_rest_from_the_editors_text(live, monkeypatch):
    w, heard = live
    seen = []
    monkeypatch.setattr("tess_shell_config.services.build_preview", lambda folder, overrides, shells=None, measure=False: seen.append(dict(overrides)) or {"surfaces": [], "findings": [], "outputs": [], "tokens": {}, "desktop": []})
    w.open()
    assert len(seen) == 1 and seen[0] == {}, "opening a file draws at once, from the disk"
    w.vm.services.edited(typing=True)
    w.vm.services.edited(typing=True)
    w.vm.services.edited(typing=True)
    w.settle(10)  # 160 ms: still resting
    assert len(seen) == 1
    w.settle(12)  # past 300 ms
    assert len(seen) == 2, "three edits in a burst are one drawing"


def test_unsaved_text_stands_in_for_the_file_in_the_overrides(live, monkeypatch):
    w, heard = live
    seen = []
    monkeypatch.setattr("tess_shell_config.services.build_preview", lambda folder, overrides, shells=None, measure=False: seen.append(dict(overrides)) or {"surfaces": [], "findings": [], "outputs": [], "tokens": {}, "desktop": []})
    w.open()
    w.session.model.set_text(w.session.model.text + "\n# typed\n")
    assert w.session.model.dirty
    w.vm.services.request_preview(soon=True)
    assert list(seen[-1].values()) == [w.session.model.text] and list(seen[-1])[0].name == "Main_Shell.tdl"


def test_a_shell_without_the_preview_model_says_so_instead_of_failing(live, monkeypatch):
    from tess_shell_config.preview_source import PreviewMissing

    w, heard = live

    def missing(folder, overrides, shells=None, measure=False):
        raise PreviewMissing("The View needs a newer tesserae-shell (one with the preview model).")

    monkeypatch.setattr("tess_shell_config.services.build_preview", missing)
    w.vm.services.request_preview(soon=True)
    assert heard[-1] == (None, "The View needs a newer tesserae-shell (one with the preview model).")


def test_the_real_preview_of_the_recorded_config_is_a_model_the_view_draws(tmp_path):
    pytest.importorskip("tess_shell.preview", reason="tesserae-shell is not installed in this job (the application depends on it: the shell-config job runs these)")
    from tess_shell_config.preview_source import build_preview

    folder = tmp_path / "cfg"
    (folder / "Shells").mkdir(parents=True)
    (folder / "Shells" / "Main_Shell.tdl").write_text('---\nTDL: 0.2\nName: Main_Shell\n---\nShell { Monitor { Name: Main\n Index: default\n Children { Bar { Name: Top_Bar\n Edge: TOP\n Width: EXPAND\n Height: 32 } } } }\n')
    (folder / "settings.tdl").write_text('---\nTDL: 0.2\nName: Settings\n---\nSettings { Main_Shell: "Main_Shell.tdl" }\n')
    data = build_preview(folder, {})
    assert [s["name"] for s in data["surfaces"]] == ["Top_Bar"]
    over = build_preview(folder, {folder / "Shells" / "Main_Shell.tdl": "{"})
    assert not over["surfaces"] and any(f["severity"] == "error" for f in over["findings"]), "unsaved text that does not parse is an error with no surface"


def test_a_module_slot_says_the_words_the_file_gives_it_else_its_name():
    from tess_shell_config.preview_view import module_label

    assert module_label({"type": "module", "module": "Button", "label": "x", "params": {"Label": "", "Text": "Notes"}}) == "Notes"
    assert module_label({"type": "module", "module": "Clock", "label": "Clock", "params": {}}) == "Clock"
    assert module_label({"type": "module", "module": "Slider", "name": "Volume", "label": "Slider", "params": {"Value": 3}}) == "Volume"
    assert module_label({"type": "module", "module": "Text", "label": "Text", "params": {"Text": {"slot": "battery.level"}}}) == "Text"


def test_a_pane_does_not_repeat_its_tab_title_as_a_heading(tmp_path, schema):
    import shutil

    from test_shell_config_form_window import FormWindow
    from test_shell_config_window import CONFIG

    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    w = FormWindow(folder, tmp_path, schema)
    names = {inst.name for inst in w.built.view.handle.composition.walk()}
    assert not names & {"files_heading", "structure_heading", "form_heading", "text_heading"}


def fake_model(files, drawn):
    """What the shell's preview model says: its `shells` list (every shell file of the folder, which it drew), and a surface per drawn file."""
    return {"surfaces": [{"kind": "bar", "name": "Top_Bar", "label": "Bar (Top_Bar)", "status": "ok", "rect": {"x": 0, "y": 0, "width": 1920, "height": 32}, "shell": {"file": f}} for f in drawn], "findings": [],
            "outputs": [], "tokens": {}, "shells": [{"file": f, "name": f.split("/")[-1][:-4], "main": f.endswith("Main_Shell.tdl"), "selected": f in drawn, "monitors": 1} for f in files]}


FILES = ["Shells/Bom_Shell.tdl", "Shells/Main_Shell.tdl", "Shells/Windows_Shell.tdl"]


@pytest.fixture
def shells_asked(live, monkeypatch):
    """The window with a fake preview that records the `shells=` of each request and answers like the shell does: it draws what it was asked, else the main shell."""
    w, heard = live
    asked = []

    def fake(folder, overrides, shells=None, measure=False):
        asked.append(shells)
        return fake_model(FILES, shells or ["Shells/Main_Shell.tdl"])

    monkeypatch.setattr("tess_shell_config.services.build_preview", fake)
    return w, asked


def test_the_view_draws_the_open_shell_file_by_default_and_the_main_shell_when_none_is_open_round_4(shells_asked):
    w, asked = shells_asked
    w.vm.services.request_preview(soon=True)
    assert asked[-1] is None, "no file open: the model's own main shell"
    w.vm.open_file("Shells/Bom_Shell.tdl")
    assert asked[-1] == ["Shells/Bom_Shell.tdl"] and w.vm.view_shells_label.get() == "Shells: Bom_Shell.tdl"
    w.vm.open_file("Shells/Main_Shell.tdl")
    assert asked[-1] == ["Shells/Main_Shell.tdl"]


def test_the_menu_lists_the_shell_files_ticks_the_drawn_ones_and_the_button_says_how_many_round_4(shells_asked):
    w, asked = shells_asked
    w.vm.open_file("Shells/Bom_Shell.tdl")
    assert w.vm.has_view_shells.get() is True
    rows = w.vm.view_shells_items.get()
    assert [r.get("label") for r in rows if not r.get("divider")] == ["Only the open file", "All shell files", "Bom_Shell.tdl", "Main_Shell.tdl", "Windows_Shell.tdl"]
    assert [(r["label"], r["checked"]) for r in rows if "checked" in r] == [("Bom_Shell.tdl", True), ("Main_Shell.tdl", False), ("Windows_Shell.tdl", False)]
    w.vm.view_shell_pick("Shells/Windows_Shell.tdl")
    assert asked[-1] == ["Shells/Bom_Shell.tdl", "Shells/Windows_Shell.tdl"] and w.vm.view_shells_label.get() == "Shells: 2 of 3"
    w.vm.view_shell_pick("Shells/Bom_Shell.tdl")  # unticked
    assert asked[-1] == ["Shells/Windows_Shell.tdl"]
    w.vm.view_shell_pick("@all")
    assert asked[-1] == FILES and w.vm.view_shells_label.get() == "Shells: 3 of 3"
    w.vm.view_shell_pick("@open")
    assert asked[-1] == ["Shells/Bom_Shell.tdl"]


def test_the_last_ticked_file_cannot_be_unticked_and_a_choice_goes_when_another_file_is_opened_round_4(shells_asked):
    w, asked = shells_asked
    w.vm.open_file("Shells/Bom_Shell.tdl")
    w.vm.view_shell_pick("Shells/Bom_Shell.tdl")
    assert asked[-1] == ["Shells/Bom_Shell.tdl"], "no file would be drawn: the default again"
    w.vm.view_shell_pick("@all")
    w.vm.open_file("Shells/Windows_Shell.tdl")  # selecting another file in Files shows that file's shell
    assert asked[-1] == ["Shells/Windows_Shell.tdl"]


def test_a_shell_whose_model_has_no_shells_list_has_no_dropdown_round_4(live, monkeypatch):
    w, heard = live
    monkeypatch.setattr("tess_shell_config.services.build_preview", lambda folder, overrides, shells=None, measure=False: {"surfaces": [], "findings": [], "outputs": [], "tokens": {}})
    w.vm.open_file("Shells/Bom_Shell.tdl")
    assert w.vm.has_view_shells.get() is False


def toolbar_node(w, tail):
    """The node whose id ends with `tail` inside the toolbar, or None."""
    found = [i for i in w.built.view._built.nodes if i.startswith("root.toolbar.") and i.endswith(tail)]
    return w.built.view.node(found[0]) if found else None


def test_the_dropdown_is_a_button_on_the_toolbar_that_opens_a_menu_of_the_files_round_4(shells_asked):
    w, asked = shells_asked
    w.vm.open_file("Shells/Bom_Shell.tdl")
    w.built.shortcuts.reveal("view_pane")  # the View is a tab of the centre zone
    w.settle(8)
    button = toolbar_node(w, ".shells_button")
    assert button is not None and button.get("label") == "Shells: Bom_Shell.tdl"
    w.window.simulate("click", node=button)
    w.settle(6)
    assert w.vm.view_shells_open.get() is True and w.built.view._shown_layers
    row = next(i for i in w.built.view._built.nodes if i.endswith(".row[5].item") and "shells_menu" in i)  # Windows_Shell.tdl
    w.window.simulate("click", node=w.built.view.node(row))
    w.settle(6)
    assert asked[-1] == ["Shells/Bom_Shell.tdl", "Shells/Windows_Shell.tdl"] and w.vm.view_shells_open.get() is False


def test_the_control_and_its_separator_are_on_the_toolbar_only_while_the_view_tab_shows_round_6(shells_asked):
    w, _ = shells_asked
    w.vm.open_file("Shells/Bom_Shell.tdl")
    dock = w.built.view.dock_host("root.dock").dock
    editor = w.built.view.node("root.dock.text_panel")
    w.window.advance(16)
    dock.show(editor)
    w.settle(8)
    assert w.vm.view_tab_shown.get() is False and toolbar_node(w, ".shells_button") is None and toolbar_node(w, ".shells_divider") is None, "the Editor tab shows: hidden, not greyed"
    w.built.shortcuts.reveal("view_pane")
    w.settle(8)
    assert w.vm.view_tab_shown.get() is True
    button, divider, apply = toolbar_node(w, ".shells_button"), toolbar_node(w, ".shells_divider"), [n for n in w.built.view._built.nodes if n.startswith("root.toolbar.") and n.endswith(".item")][-1]
    assert button is not None and divider is not None
    last_icon = w.built.view.node(apply)
    assert divider.get("layout_x") > last_icon.get("layout_x") and button.get("layout_x") > divider.get("layout_x"), "to the right of the last icon (Apply as I edit), the separator between"
    dock.show(editor)
    w.settle(8)
    assert toolbar_node(w, ".shells_button") is None and toolbar_node(w, ".shells_divider") is None


def test_a_surface_is_labelled_the_way_the_model_names_it_round_4():
    from tess_shell_config.preview_view import PreviewPane  # noqa: F401  (the label read is exercised by the picture's own tests: `drawn` reads `label` before `name`)

    data = fake_model(FILES, ["Shells/Bom_Shell.tdl"])
    assert data["surfaces"][0]["label"] == "Bar (Top_Bar)"


def test_the_real_preview_draws_the_shell_files_it_is_asked_for_and_lists_the_folders_round_4(tmp_path):
    """With the real shell: `shells=` picks the files drawn, the model lists every shell file (`selected` for the drawn ones) and a surface carries its label."""
    pytest.importorskip("tess_shell.preview", reason="tesserae-shell is not installed in this job (the application depends on it: the shell-config job runs these)")
    from tess_shell_config.preview_source import build_preview

    folder = tmp_path / "cfg"
    (folder / "Shells").mkdir(parents=True)
    bar = '---\nTDL: 0.2\nName: {n}\n---\nShell {{ Monitor {{ Name: Main\n Index: default\n Children {{ Bar {{ Name: {b}\n Edge: TOP\n Width: EXPAND\n Height: 32 }} }} }} }}\n'
    (folder / "Shells" / "Main_Shell.tdl").write_text(bar.format(n="Main_Shell", b="Top_Bar"))
    (folder / "Shells" / "Other_Shell.tdl").write_text(bar.format(n="Other_Shell", b="Other_Bar").replace("Edge: TOP", "Edge: BOTTOM"))
    (folder / "settings.tdl").write_text('---\nTDL: 0.2\nName: Settings\n---\nSettings { Main_Shell: "Main_Shell.tdl" }\n')
    both = build_preview(folder, {}, ["Shells/Main_Shell.tdl", "Shells/Other_Shell.tdl"])
    only = build_preview(folder, {}, ["Shells/Other_Shell.tdl"])
    assert [s["file"] for s in both["shells"] if s["selected"]] == ["Shells/Main_Shell.tdl", "Shells/Other_Shell.tdl"]
    assert [s["label"] for s in only["surfaces"]] == ["Bar (Other_Bar)"] and [s["file"] for s in only["shells"] if s["selected"]] == ["Shells/Other_Shell.tdl"]
    assert len(both["surfaces"]) == 2


def measured_bar(**over):
    """A bar the way the shell's measured model has it (tess-shell preview v2): `layout` from the surface body's top left, one origin for every block."""
    surface = {"kind": "bar", "name": "Top_Bar", "label": "Bar (Top_Bar)", "status": "ok", "visible": True, "output": "Preview", "rect": {"x": 0, "y": 0, "width": 1920, "height": 36},
               "measured": True, "content_sized": [False, False], "blocks": [
                   {"type": "block", "kind": "FlexBox", "layout": {"x": 0, "y": 0, "width": 1920, "height": 36}, "colors": {}, "text": None, "placeholder": False, "children": [
                       {"type": "block", "kind": "Text", "layout": {"x": 12, "y": 10, "width": 400, "height": 16}, "text": "Battery low", "colors": {"foreground": "#E6BB6A"}, "placeholder": False, "children": []},
                       {"type": "module", "module": "Clock", "name": "Clock", "layout": {"x": 1700, "y": 10, "width": 200, "height": 16}, "resolved": {"texts": ["12:34"], "icons": [], "placeholder": True}, "children": []}]}]}
    surface.update(over)
    return {"preview_version": 1, "outputs": [{"name": "Preview", "width": 1920, "height": 1080}], "tokens": {}, "surfaces": [surface], "desktop": [], "findings": []}


def box_at(pane, text):
    """The text node that says `text` and its x within the screen box."""
    stack = list(pane.stage.children())
    while stack:
        node = stack.pop()
        if node.get("kind") == "text" and node.get("text") == text:
            return node
        stack += node.children()
    raise AssertionError(f"no text {text!r} drawn: {texts(pane.stage)}")


def test_a_measured_surface_draws_each_item_at_its_real_place_and_width_round_5():
    _, pane = drawn(measured_bar(), width=960, height=540)
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    scale = screen.get("layout_width") / 1920
    battery, clock = box_at(pane, "Battery low"), box_at(pane, "12:34")
    assert battery.get("layout_width") == pytest.approx(400 * scale - 2.0, abs=3.0)  # the words are in a box 2 px narrower
    assert clock.get("layout_width") == pytest.approx(200 * scale - 2.0, abs=3.0)
    assert (clock.get("layout_x") - battery.get("layout_x")) == pytest.approx((1700 - 12) * scale, abs=2.0), "the two items are as far apart as the shell laid them out"
    assert tuple(battery.get("fill"))[:3] == (0xE6, 0xBB, 0x6A), "a Text is in the colour the shell resolved"
    assert tuple(clock.get("fill")) != tuple(battery.get("fill")) and clock.get("fill")[3] == 255
    assert "Clock" not in texts(pane.stage), "a module with resolved words says them, not its name"


def test_a_surface_that_was_not_measured_keeps_the_chips_round_5():
    for over in ({"measured": False}, {"measured": None}):
        bar = measured_bar(**over)
        _, pane = drawn(bar, width=960, height=540)
        assert "Battery low" not in texts(pane.stage) and "Clock" in texts(pane.stage), over


def test_the_measure_flag_reaches_the_shell_and_an_older_shell_without_it_is_asked_for_less_round_5(monkeypatch, tmp_path):
    import sys
    import types

    from tess_shell_config.preview_source import build_preview

    calls = []

    class Output:
        def __init__(self, *args):
            pass

    class Model:
        def to_dict(self):
            return {"surfaces": []}

    def old_preview(config, overrides=None, outputs=(), appearance=None, shell=None, shells=None):  # a shell from before `measure=`
        calls.append(("old", shells))
        return Model()

    fake = types.ModuleType("tess_shell.preview")
    fake.VirtualOutput, fake.preview = Output, old_preview
    monkeypatch.setitem(sys.modules, "tess_shell.preview", fake)
    monkeypatch.setitem(sys.modules, "tess_shell", types.ModuleType("tess_shell"))
    assert build_preview(tmp_path, {}, ["a.tdl"], True) == {"surfaces": []} and calls == [("old", ["a.tdl"])], "measure is dropped first, the shell choice stays"

    def newest(config, overrides=None, outputs=(), appearance=None, shell=None, shells=None, measure=False):
        calls.append(("new", shells, measure))
        return Model()

    fake.preview = newest
    build_preview(tmp_path, {}, None, True)
    build_preview(tmp_path, {}, None)
    assert calls[1:] == [("new", None, True), ("new", None, False)]


def test_the_view_asks_for_measured_sizes_of_what_it_draws_round_5(shells_asked):
    w, asked = shells_asked
    seen = []
    import tess_shell_config.services as services

    original = services.build_preview
    services.build_preview = lambda folder, overrides, shells=None, measure=False: (seen.append(measure), original(folder, overrides, shells, measure))[1]
    try:
        w.vm.services.request_preview(soon=True)
    finally:
        services.build_preview = original
    assert seen and all(seen)


def test_the_real_shell_measures_the_items_it_is_asked_to_round_5(tmp_path):
    """With the real shell (0.3.0 has `measure=`): the bar is laid out, an item has a width, and the View draws it at that width."""
    pytest.importorskip("tess_shell.preview", reason="tesserae-shell is not installed in this job (the application depends on it: the shell-config job runs these)")
    from tess_shell_config.preview_source import build_preview

    folder = tmp_path / "cfg"
    (folder / "Shells").mkdir(parents=True)
    (folder / "Shells" / "Main_Shell.tdl").write_text('---\nTDL: 0.2\nName: Main_Shell\n---\nShell { Monitor { Name: Main\n Index: default\n Children { Bar { Name: Top_Bar\n Edge: TOP\n Width: EXPAND\n Height: 32\n Children { Text { Text: "Hello" } } } } } }\n')
    (folder / "settings.tdl").write_text('---\nTDL: 0.2\nName: Settings\n---\nSettings { Main_Shell: "Main_Shell.tdl" }\n')
    data = build_preview(folder, {}, None, True)
    bar = next(s for s in data["surfaces"] if s["name"] == "Top_Bar")
    assert bar["measured"] is True
    hello = next(b for b in _walk(bar["blocks"]) if b.get("text") == "Hello")
    assert hello["layout"]["width"] > 0
    _, pane = drawn(data, width=960, height=540)
    assert "Hello" in texts(pane.stage)


def _walk(blocks):
    for block in blocks:
        yield block
        yield from _walk(block.get("children") or [])


# -- the selected block, its density and the Popup it opens (round 5) ------------------------------------------------------------------------------

MENU_SHELL = """---
TDL: 0.2
Name: Menu
---

Shell {
    Monitor {
        Name: Main
        Index: default
        Children {
            Bar {
                Name: Top_Bar
                Edge: TOP
                Width: EXPAND
                Height: 36
                Children {
                    FlexBox {
                        Children {
                            Text { Text: "Hi" }
                            Button { Text: "File", On_Click { Action: Toggle, Target: File_Menu } }
                            If <| true |> { Button { Text: "In an if" } }
                        }
                    }
                }
            }
            Popup { Name: File_Menu }
        }
    }
}
"""


def menu_model(*, measured_popup=True, attach="bottom", align="start", gap=4):
    popup = {"name": "File_Menu", "output": "Preview", "attach": attach, "alignment": align, "gap": gap, "measured": measured_popup, "density": "compact",
             "open": {"attach": attach, "alignment": align, "gap": gap, "adjust": ["flip_y", "slide_x"], "grab": True}, "style": {"Background": "#334455"},
             "blocks": [{"type": "module", "module": "Menu", "layout": {"x": 0, "y": 0, "width": 100, "height": 60}, "resolved": {"texts": ["New"], "icons": []}, "children": []}]}
    if measured_popup:
        popup["size"] = {"width": 100, "height": 60}
    bar = measured_bar(blocks=[{"type": "block", "kind": "FlexBox", "density": "compact", "layout": {"x": 0, "y": 0, "width": 1920, "height": 36}, "colors": {}, "text": None, "children": [
        {"type": "block", "kind": "Text", "density": "compact", "layout": {"x": 12, "y": 10, "width": 20, "height": 16}, "text": "Hi", "colors": {}, "children": []},
        {"type": "module", "module": "Button", "density": "compact", "layout": {"x": 100, "y": 2, "width": 72, "height": 32}, "resolved": {"texts": ["File"], "icons": []}, "children": []}]}])
    bar["popups"] = [popup]
    return bar


def test_the_selected_block_is_found_with_its_popup_and_a_block_the_picture_cannot_find_is_not():
    from tess_shell_config.tdl import parse_text
    from tess_shell_config.viewfocus import focus_of, locate

    document = parse_text(MENU_SHELL).document
    button = next(p for p in _paths(document) if focus_of(document, p) and focus_of(document, p).type == "Button" and focus_of(document, p).popups)
    focus = focus_of(document, button)
    assert (focus.kind, focus.surface, focus.steps, focus.popups) == ("bar", "Top_Bar", (0, 1), ("File_Menu",))
    surface, block = locate(menu_model(), focus)
    assert block["layout"]["x"] == 100 and surface["name"] == "Top_Bar"
    assert focus_of(document, (0,)) is None, "the shell has no surface above it"
    buttons = [p for p in _paths(document) if getattr(_node(document, p), "type", "") == "Button"]
    assert len(buttons) == 2
    in_if = next(p for p in buttons if focus_of(document, p) is None)
    assert focus_of(document, in_if) is None, "what an If makes is not known: no focus, not a wrong one"
    wrong = focus_of(document, next(p for p in _paths(document) if focus_of(document, p) and focus_of(document, p).type == "Text"))
    model = menu_model()
    model["surfaces"][0]["blocks"][0]["children"][0]["kind"] = "Rectangle"
    assert locate(model, wrong) is None, "the model's block is not the kind the file says: nothing is pointed at"


def _node(document, path):
    from tess_shell_config.tdl import child_entries

    node = document.root
    for i in path:
        node = child_entries(node)[i]
    return node


def _paths(document):
    from tess_shell_config.tdl import child_entries

    def walk(node, path):
        yield path
        for i, entry in enumerate(child_entries(node)):
            if hasattr(entry, "entries") or hasattr(entry, "body"):
                yield from walk(entry, (*path, i))

    return walk(document.root, ())


def card_of(pane):
    """The box of the popup's card: the one drawn with the model's popup background."""
    return next(n for n in pane.stage.children() if n.get("kind") == "box" and tuple(n.get("fill") or ())[:3] == (0x33, 0x44, 0x55))


def focus_for(popups=("File_Menu",), steps=(0, 1), kind="Button"):
    from tess_shell_config.viewfocus import Spotlight

    return Spotlight("bar", "Top_Bar", steps, kind, "", tuple(popups))


def test_the_popup_is_drawn_beside_the_block_that_opens_it_at_its_measured_size_round_5():
    _, pane = drawn(menu_model(), width=960, height=540)
    pane.set_focus(focus_for())
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    scale = screen.get("layout_width") / 1920
    card = card_of(pane)
    assert card.get("layout_width") == pytest.approx(100 * scale, abs=1.0) and card.get("layout_height") == pytest.approx(60 * scale, abs=1.0)
    assert card.get("layout_x") - screen.get("layout_x") == pytest.approx(100 * scale, abs=1.5), "start-aligned with the button"
    assert card.get("layout_y") - screen.get("layout_y") == pytest.approx((2 + 32 + 4) * scale, abs=1.5), "below the button by the gap"
    assert "New" in texts(pane.stage)


@pytest.mark.parametrize("attach, align, x, y", [("top", "end", 100 + 72 - 100, 2 - 60 - 4), ("right", "center", 100 + 72 + 4, 2 + (32 - 60) / 2), ("left", "start", 100 - 100 - 4, 2)])
def test_the_card_follows_attach_alignment_and_gap_round_5(attach, align, x, y):
    _, pane = drawn(menu_model(attach=attach, align=align), width=960, height=540)
    pane.set_focus(focus_for())
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    scale = screen.get("layout_width") / 1920
    card = card_of(pane)
    assert (card.get("layout_x") - screen.get("layout_x"), card.get("layout_y") - screen.get("layout_y")) == pytest.approx((x * scale, y * scale), abs=1.5)


def test_the_note_says_the_density_the_size_and_the_popup_and_a_popup_not_measured_has_no_card_round_5():
    _, pane = drawn(menu_model(), width=960, height=540)
    pane.set_focus(focus_for())
    note = pane.note()
    assert note.startswith("Button: compact, 72 x 32 at 100, 2") and "Opens File_Menu (bottom, start, gap 4" in note and "not drawn" in note
    assert note in texts(pane.stage)
    _, pane = drawn(menu_model(measured_popup=False), width=960, height=540)
    pane.set_focus(focus_for())
    with pytest.raises(StopIteration):
        card_of(pane)
    assert "Opens File_Menu" in pane.note()
    pane.set_focus(None)
    assert pane.note() == ""


def test_selecting_a_block_in_structure_points_the_picture_at_it_round_5(live):
    w, heard = live
    (w.vm.session.folder / "Shells" / "Menu_Shell.tdl").write_text(MENU_SHELL)
    w.vm.session.refresh()
    seen = []
    w.vm.focus_sink = seen.append
    w.open("Shells/Menu_Shell.tdl")
    w.select("Button")
    assert seen and seen[-1] is not None and (seen[-1].surface, seen[-1].popups) == ("Top_Bar", ("File_Menu",))
    w.select("Popup  File_Menu")
    assert seen[-1] is None, "a Popup is not a block of a surface: no focus"


MONITOR_BY_CONNECTOR = """---
TDL: 0.2
Name: Main_Shell
---
Shell {
    Monitor {
        Name: Main
        Connector: HDMI-A-1
        Children { Bar { Name: Top_Bar, Edge: TOP, Width: EXPAND, Height: 32 } }
    }
}
"""


def test_a_monitor_that_names_its_screen_gets_a_picture_round_8(tmp_path):
    """Starter kit H2: the View showed the desktop and no surface at all for a shell whose `Monitor` has `Connector: HDMI-A-1`. The preview's one virtual output was called "Preview", the shell
    skipped the monitor ('matches no output') and the model had no surface and no finding. The output now takes the name the files give; a monitor chosen by `Index: default` still uses "Preview"."""
    pytest.importorskip("tess_shell.preview", reason="tesserae-shell is not installed in this job")
    from tess_shell_config.preview_source import build_preview

    folder = tmp_path / "cfg"
    (folder / "Shells").mkdir(parents=True)
    (folder / "Shells" / "Main_Shell.tdl").write_text(MONITOR_BY_CONNECTOR)
    (folder / "settings.tdl").write_text('---\nTDL: 0.2\nName: Settings\n---\nSettings { Main_Shell: "Main_Shell.tdl" }\n')
    data = build_preview(folder, {})
    assert [s["name"] for s in data["surfaces"]] == ["Top_Bar"] and data["surfaces"][0]["output"] == "HDMI-A-1"
    assert data["outputs"][0]["name"] == "HDMI-A-1", "the picture draws the first output: the screen the monitor names"
    (folder / "Shells" / "Main_Shell.tdl").write_text(MONITOR_BY_CONNECTOR.replace("Connector: HDMI-A-1", "Index: default"))
    again = build_preview(folder, {})
    assert [s["name"] for s in again["surfaces"]] == ["Top_Bar"] and again["outputs"][0]["name"] == "Preview"


def test_the_outputs_the_monitors_need_are_in_their_order_and_only_asked_for_when_one_was_skipped_round_8():
    from tess_shell_config.preview_source import _outputs_for

    made = lambda name, w, h, s, **extra: (name, extra)
    ok = {"status": "ok", "connector": None, "description": None}
    assert _outputs_for([ok, ok], 1920, 1080, 1.0, made) is None, "every monitor found its output: no second call"
    skipped = [{"status": "skipped: matches no output", "connector": "DP-1", "description": None}, {"status": "skipped: matches no output", "connector": None, "description": "Dell U2720Q"},
               {"status": "ok", "connector": None, "description": None}, {"status": "skipped: matches no output", "connector": "DP-1", "description": None}]
    assert _outputs_for(skipped, 1920, 1080, 1.0, made) == [("DP-1", {}), ("Output 2", {"description": "Dell U2720Q"}), ("Preview", {})]


def starter_bar():
    """A measured bar the way the shell's own measure leaves a bar of modules (starter kit R3): the file's FlexBox has its layout, the module calls have none (their process is not running here)."""
    def module(name, **extra):
        return {"type": "module", "module": name, "name": None, "label": None, "density": "compact", "layout": None, "resolved": None, "children": [], **extra}

    box = {"type": "block", "kind": "FlexBox", "layout": {"x": 0, "y": 0, "width": 1920, "height": 36}, "colors": {}, "text": None, "props": {"Flex": "horizontal"}, "children": [
        module("Button", label="Applications"), module("Workspaces"), {"type": "block", "kind": "Spacer", "layout": None, "children": []}, module("CPU"), module("Clock")]}
    return measured_bar(blocks=[box])


def test_the_modules_of_a_measured_bar_the_shell_could_not_size_are_drawn_as_chips_round_8():
    """Starter kit R3: 'the Top_Bar modules do not show up at all, just the Bar'. The surface was measured, so the chip path was off, and a module call with no `layout` was skipped: nothing was
    drawn or could be outlined. Each such block now has an estimated place (a chip in the file's order, after a Spacer at the far end)."""
    _, pane = drawn(starter_bar(), width=960, height=540)
    words = texts(pane.stage)
    assert {"Applications", "Workspaces", "CPU", "Clock"} <= set(words), words
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    x = {w: box_at(pane, w).get("layout_x") - screen.get("layout_x") for w in ("Applications", "Workspaces", "CPU", "Clock")}
    assert x["Applications"] < x["Workspaces"] < screen.get("layout_width") / 4, "before the Spacer: from the near end, in the file's order"
    assert screen.get("layout_width") * 0.75 < x["CPU"] < x["Clock"], "after the Spacer: at the far end"


def test_a_module_the_shell_could_not_size_is_outlined_when_it_is_selected_round_8():
    from tess_shell_config.viewfocus import Spotlight

    _, pane = drawn(starter_bar(), width=960, height=540)
    before = len(list(pane.stage.children()))
    pane.set_focus(Spotlight("bar", "Top_Bar", (0, 4), "Clock", "", ()))
    assert len(list(pane.stage.children())) > before, "an outline was added around the chip"
    assert pane.note().startswith("Clock: compact, ") and "not measured" not in pane.note()
    outlined = [n for n in pane.stage.children() if n.get("kind") == "box" and n.get("stroke_width") == 2.0]
    clock = box_at(pane, "Clock")
    assert outlined and abs(outlined[-1].get("layout_x") - clock.get("layout_x")) < 6.0


def test_the_model_given_to_the_picture_is_not_changed_by_the_estimates_round_8():
    from tess_shell_config.preview_view import with_estimates

    bar = starter_bar()
    placed = with_estimates(bar)
    assert placed["surfaces"][0]["blocks"][0]["children"][1]["layout"]["width"] > 0 and bar["surfaces"][0]["blocks"][0]["children"][1]["layout"] is None
    unmeasured = measured_bar(measured=False)
    assert with_estimates(unmeasured) is unmeasured, "a surface that was not measured keeps its chips: nothing to estimate"


def test_a_module_with_no_size_is_a_chip_with_its_name_and_is_outlined_when_selected_round_8():
    """The shell gives a module that draws nothing where nothing runs (Workspaces, Tasks without a desktop) a zero-size layout. Owner retest: an empty gap where they should be. They are chips with
    their names (not on top of each other: both have the same place), and the outline of a selected one follows."""
    from tess_shell_config.viewfocus import Spotlight

    bar = starter_bar()
    children = bar["surfaces"][0]["blocks"][0]["children"]
    for child in children:
        if child.get("module") == "Workspaces":
            child["layout"] = {"x": 200, "y": 18, "width": 0, "height": 0}
    children.insert(2, {"type": "module", "module": "Tasks", "name": None, "label": None, "density": "compact", "layout": {"x": 210, "y": 18, "width": 0, "height": 0}, "resolved": None, "children": []})
    _, pane = drawn(bar, width=960, height=540)
    first, second = box_at(pane, "Workspaces"), box_at(pane, "Tasks")
    assert first.get("layout_x") + first.get("layout_width") <= second.get("layout_x") + 1.0, "the second chip starts after the first"
    first_width = first.get("layout_width")
    pane.set_focus(Spotlight("bar", "Top_Bar", (0, 1), "Workspaces", "", ()))
    outlined = [n for n in pane.stage.children() if n.get("kind") == "box" and n.get("stroke_width") == 2.0]
    assert outlined and outlined[-1].get("layout_width") >= first_width - 2.0


def resolved_bar():
    """A measured bar with real layouts the way tess-shell's preview now sends them, modules with `params.Label`, resolved icons (inline svg) and sample texts."""
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M4 4h16v16H4z"/></svg>'

    def module(name, x, w, texts=(), icons=(), **params):
        return {"type": "module", "module": name, "name": None, "label": name, "density": "compact", "layout": {"x": x, "y": 2, "width": w, "height": 32},
                "resolved": {"texts": list(texts), "icons": list(icons), "placeholder": False}, "params": params, "children": []}

    box = {"type": "block", "kind": "FlexBox", "layout": {"x": 0, "y": 0, "width": 1920, "height": 36}, "colors": {}, "text": None, "props": {}, "children": [
        module("CPU", 100, 120, ["–"], [svg, svg], Label="CPU"), module("Audio", 300, 52, [], [svg]), module("Battery", 400, 187, ["100%", "100%", "100%"]),
        module("Notes", 700, 32, [], [], Icon="mdi:note-text-outline"), module("Clock", 800, 80, ["12:34"])]}
    return measured_bar(blocks=[box])


def test_a_module_says_its_label_not_the_dash_and_shows_its_icon_round_8():
    """Owner retest: CPU, Memory and Disk drew a dash ('Why not use the Label?'); Audio, Network and Notes drew a tiny 'A..' ('why not a placeholder icon?'). The label the file gives the module is
    its words, the same sample word once (Battery had '100%' three times), and the icon the shell resolved (or the file's `Icon`, or a generic glyph) is drawn."""
    _, pane = drawn(resolved_bar(), width=1400, height=540)
    words = texts(pane.stage)
    assert "CPU" in words and "–" not in words, words
    assert "100%" in words and "100% 100% 100%" not in words and "12:34" in words
    paths = []
    stack = list(pane.stage.children())
    while stack:
        node = stack.pop()
        if node.get("kind") == "path":
            paths.append(node)
        stack += node.children()
    assert len(paths) >= 3, "an icon for the CPU, the Audio and the Notes (its `mdi:` name has no glyph here: a generic one)"
    assert "Audio" not in words, "an icon-sized module is named by its icon, not by a letter and dots"


def test_the_surface_name_of_a_bar_at_the_bottom_is_above_it_not_over_the_captions_round_8():
    """Owner retest, 'text drawing error' at the bottom of the View: the Bottom_Bar's name was drawn under the bar, i.e. on the output's caption and the selected block's note. A surface that
    touches the bottom of the screen has its name above it."""
    bar = measured_bar(name="Bottom_Bar", label="Bar (Bottom_Bar)", rect={"x": 0, "y": 1048, "width": 1920, "height": 32})
    bar["outputs"][0]["height"] = 1080
    _, pane = drawn(bar, width=960, height=540)
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    label = box_at(pane, "Bar (Bottom_Bar)")
    assert label.get("layout_y") < screen.get("layout_y") + screen.get("layout_height"), "inside the picture, above the bar's bottom edge"
    top = measured_bar()
    _, pane = drawn(top, width=960, height=540)
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    assert box_at(pane, "Bar (Top_Bar)").get("layout_y") > screen.get("layout_y"), "a bar at the top keeps its name under it"


def test_an_icon_the_shell_names_with_hyphens_is_found_round_8():
    """tess-shell's placeholder icons are MDI names (`mdi:volume-high`); the toolkit writes them `volume_high`. A name with no glyph is a generic one, never nothing."""
    from tess_shell_config.preview_view import svg_icon

    for name in ("mdi:volume-high", "mdi:wifi", "mdi:note-text-outline"):
        found = svg_icon(name)
        assert found and found[1] == (0.0, 0.0, 24.0, 24.0)
    assert svg_icon("mdi:volume-high") == svg_icon("volume_high") and svg_icon("mdi:no-such-glyph-anywhere")
    assert svg_icon("") is None


def _rect(node):
    return node.get("layout_x"), node.get("layout_y"), node.get("layout_width"), node.get("layout_height")


def _all(node):
    """Every node under `node` with its rectangle in the window (a node's `layout_x` and `layout_y` are the window's): (node, x, y, w, h)."""
    out = []
    for child in node.children():
        out.append((child, *_rect(child)))
        out += _all(child)
    return out


def _overlap(a, b):
    return a[0] < b[0] + b[2] - 0.5 and b[0] < a[0] + a[2] - 0.5 and a[1] < b[1] + b[3] - 0.5 and b[1] < a[1] + a[3] - 0.5


def _words(node):
    return str(node.get("text")) if node.get("kind") == "text" else ""


def test_the_starters_module_chips_never_overlap_and_the_icons_are_drawn_round_8():
    """Owner retest 2 of the starter: no icon showed, Workspaces and Tasks were drawn on top of each other. The real model of the starter (a shell with the placeholders): the modules of the
    Top_Bar are boxes of their own, none over another, and each module that names an icon draws a glyph."""
    data = json.loads((FIXTURES / "preview_starter.json").read_text())
    window, pane = drawn(data, width=1920, height=1000)
    nodes = _all(pane.stage)
    screen = max((n for n in pane.stage.children() if n.get("kind") == "box"), key=lambda n: n.get("layout_height"))
    sx, sy, sw, _ = _rect(screen)
    scale = sw / 1920
    glyphs = [(x + w / 2, y + h / 2) for n, x, y, w, h in nodes if n.get("kind") == "path"]
    top = next(s_ for s_ in data["surfaces"] if s_["name"] == "Top_Bar")
    modules = [b for b in _walk(top["blocks"]) if b.get("type") == "module"]
    iconic = [m for m in modules if m["resolved"].get("icons")]
    assert {m["module"] for m in iconic} >= {"Button", "Audio", "Network", "Battery", "Notes"}
    for m in iconic:
        lay = m["layout"]
        left, upper = sx + lay["x"] * scale, sy + lay["y"] * scale
        right, lower = left + max(lay["width"], 1) * scale, upper + max(lay["height"], 1) * scale
        assert any(left - 1 <= gx <= right + 1 and upper - 1 <= gy <= lower + 1 for gx, gy in glyphs), f"{m['module']} names an icon and no glyph is drawn in its place"
    assert not any(_words(n) in ("Network", "Audio", "Notes", "Applications") for n, *_ in nodes if _rect(n)[1] < sy + 40 * scale), "a module with an icon is not named by a chip"
    leaves = [(n, x, y, w, h) for n, x, y, w, h in nodes if n.get("kind") == "box" and w > 6 and 5 < h < 40 and y < sy + 40 * scale
              and any(c.get("kind") in ("text", "path") for c in n.children())]
    for i, a in enumerate(leaves):
        for b in leaves[i + 1:]:
            assert not _overlap(a[1:], b[1:]), f"two modules of the bar overlap: {a[1:]} and {b[1:]}"


def test_the_captions_below_the_picture_are_rows_of_their_own_round_8():
    """Owner retest 2: the bottom bar's name, the output line and the selected block's note were drawn over each other."""
    data = json.loads((FIXTURES / "preview_starter.json").read_text())
    window, pane = drawn(data, width=1920, height=1000)
    nodes = _all(pane.stage)
    line = next(_rect(n) for n, *_ in nodes if _words(n).startswith("Preview") or _words(n).startswith("HDMI"))
    rows = [(x, y, w, h) for n, x, y, w, h in nodes if _words(n).startswith(("Bar (", "Panel ("))]
    assert len(rows) >= 4
    for row in rows:
        assert not _overlap(row, line), f"a surface's name {row} is drawn over the output line {line}"
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            assert not _overlap(a, b), f"two surface names overlap: {a} and {b}"
