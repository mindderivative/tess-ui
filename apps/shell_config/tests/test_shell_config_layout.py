"""The window's density and fit: dense trees, the folder path inside its pane, single-line fields centred (the owner's feedback on the live demo)."""

import re
import shutil

import pytest
from test_shell_config_form_window import FormWindow, _rows
from test_shell_config_window import CONFIG

FORM_SCROLL = "root.dock.form_panel.props_half.form_pane.form_scroll"


@pytest.fixture
def w(tmp_path, schema):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    window = FormWindow(folder, tmp_path, schema)
    window.open()
    window.select("Bar  Top_Bar")
    window.open_all_groups()
    return window


def named(w, name):
    view = w.built.view
    return [(inst, view.node(inst.id)) for inst in view.handle.composition.walk() if inst.name == name]


def test_tree_rows_are_dense_four_pixels_in_and_twelve_per_level(w):
    """The Structure pane is `Density: dense` (ADR-0029): a root row is 4 px in and a level 12 px (compact: 8 and 16; the toolkit default 16 and 24)."""
    view = w.built.view
    pads = sorted({view._built.outer[inst.id].get("padding_left") for inst, _ in named(w, "row") if "structure_tree" in inst.id})
    assert pads[0] == 4, f"a root row is 4 px in at the dense density: {pads}"
    assert {b - a for a, b in zip(pads, pads[1:])} == {12}, f"12 px per level at the dense density: {pads}"


def test_the_folder_path_stays_inside_the_files_pane_and_says_the_whole_path_in_a_tooltip(w):
    (inst, text), = named(w, "folder_text")
    pane = w.built.view.node("root.dock.files_panel.files_pane")
    assert text.get("layout_x") + text.get("layout_width") <= pane.get("layout_x") + pane.get("layout_width") - 8 + 0.5
    assert inst.tooltip and str(w.vm.folder.get()) in str(inst.tooltip["text"].get())


def test_text_in_a_single_line_field_is_centred_vertically(w):
    """tre 0.6.11 centres a single-line text input by itself (`vertical_align` 'center' is its default); the window no longer pads 7 above and below to fake it."""
    view = w.built.view
    inputs = [view.node(inst.id) for inst, _ in named(w, "field") if inst.widget == "TextInput"]
    assert inputs
    for node in inputs:
        assert node.get("vertical_align") in (None, "center")  # unset: the engine default is centred, and nothing here opts out with "start"


def test_the_doc_of_the_focused_property_is_in_the_details_pane_and_no_row_moves_round_6(tmp_path, schema):
    """The owner's request: the description of the focused input shows in a Details pane under the list, not under its label, so focusing an input shifts and redraws nothing (it used to push
    every row below it down: round 2's overlap, round 6's shifting). The pane is below the list; the list scrolls by itself."""
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    w = FormWindow(folder, tmp_path, schema, width=900, height=800)
    w.open()
    w.select("Monitor  Primary")
    w.open_all_groups()
    view = w.built.view
    rows = [item for item in w.vm.form_items.get() if item["type"] == "row" and item.get("doc") and any(c.get("ui") == "field" for c in item["cells"])]
    longest = max(rows, key=lambda item: len(item["doc"]))
    assert [n.get("text") for _, n in named(w, "details_text")] == ["Focus a property to see what it is."]
    before = [n.get("layout_y") for _, n in named(w, "form_item")]
    key = longest["id"]
    field = next(i for i in view.handle.composition.walk() if f"form_item[{key}#" in i.id and i.id.endswith(".field_box.field") and f"cell[{key}|" in i.id)
    view.node(field.id).focus()
    w.settle(8)
    (_, title), (_, text) = named(w, "details_title")[0], named(w, "details_text")[0]
    assert title.get("text") == longest["label"] and longest["doc"] in text.get("text")
    assert [n.get("layout_y") for _, n in named(w, "form_item")] == before, "focusing a property moves no row"
    assert not named(w, "doc_line"), "no description is drawn under a row any more"
    (_, pane), (_, scroll) = named(w, "details_pane")[0], named(w, "form_scroll")[0]
    assert pane.get("layout_y") >= scroll.get("layout_y") + scroll.get("layout_height") - 0.5, "the Details pane is below the list"
    assert 90 <= pane.get("layout_height") <= 200, "about 150 tall by default (less its tab)"


def test_the_fields_of_the_properties_fill_the_dock_and_line_up_in_one_column(w):  # (a Monitor: its rows are short, so the widest row does not size the content)
    """A value field is as wide as the dock leaves it, as far as the dock goes, with a minimum of 150 (round 4: no maximum), the same for every row; before #405 the content of a two-way scroller was only as wide as its widest row, so short rows had tiny fields."""
    w.select("Monitor  Primary")
    w.open_all_groups()
    view = w.built.view
    scroll = view._built.outer["root.dock.form_panel.props_half.form_pane.form_scroll"]
    boxes = [(n.get("layout_x"), n.get("layout_width")) for inst, n in named(w, "field_box")]
    assert boxes and len({round(x) for x, _ in boxes}) == 1, f"one column: {boxes}"
    assert min(width for _, width in boxes) >= scroll.get("layout_width") - 160 - 32 - 8 * 4 - 8, "wide enough to use the dock"


def test_a_long_file_name_ends_in_an_ellipsis_inside_the_files_dock_and_nothing_scrolls_sideways(tmp_path, schema):
    """The Tree spec (Layout and overflow): labels truncate with an ellipsis and the tree makes no horizontal overflow from labels. The name was cut at the pane edge and a bar scrolled it."""
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (folder / "Modules" / "A_Very_Long_Module_Name_That_Cannot_Fit_The_Dock").mkdir()
    (folder / "Modules" / "A_Very_Long_Module_Name_That_Cannot_Fit_The_Dock" / "A_Very_Long_Module_Name_That_Cannot_Fit_The_Dock_Module.tdl").write_text(
        (folder / "Modules" / "Hello" / "Hello_Module.tdl").read_text())
    w = FormWindow(folder, tmp_path, schema)
    w.settle(6)
    tree = w.built.view.node("root.dock.files_panel.files_pane.files_scroll.files_tree")
    right = tree.get("layout_x") + tree.get("layout_width")
    labels = [n for inst, n in named(w, "label") if "files_tree.row[f:Modules/A_Very_Long" in inst.id]
    assert labels, "the long file is listed"
    assert all(n.get("layout_x") + n.get("layout_width") <= right + 0.5 for n in labels), "the label ends inside the row"
    assert all(n.get("wrap") == "none" and n.get("overflow") == "ellipsis" for n in labels)
    assert w.built.view._built.outer["root.dock.files_panel.files_pane.files_scroll"].get("orientation") == "vertical"


def test_the_expression_button_is_as_wide_as_it_is_high_so_its_round_shape_is_a_circle(w):
    """Round 2 (fb05): the `{ }` button beside a value was a pill (its label sized it); its neighbour, the reset arrow, is a square 32."""
    w.select("Text")
    w.open_all_groups()
    buttons = [(i, n) for i, n in named(w, "expression_button")]
    assert buttons, "the keys of a Text block take an expression: they have the button"
    for _, n in buttons:
        assert n.get("layout_width") == n.get("layout_height") == 32.0
    arrows = [n for _, n in named(w, "reset_button")]
    assert arrows[0].get("layout_width") == buttons[0][1].get("layout_width")


def test_a_marker_under_a_label_wraps_inside_the_label_column_and_never_runs_under_the_field(w):
    """The owner's fb06: the second line under a label ("written in a module's file, not here") was one long line, laid over the field and clipped by it. It wraps in the label column."""
    w.select("Text")
    w.open_all_groups()
    markers = [(inst, node) for inst, node in named(w, "marker_text")]
    assert markers, "a Text block has a row with a marker"
    for inst, marker in markers:
        label_box = w.built.view.node(inst.id.rsplit(".", 1)[0])
        cells = w.built.view.node(label_box and inst.id.rsplit(".", 2)[0] + ".cells")
        assert marker.get("layout_x") + marker.get("layout_width") <= cells.get("layout_x") + 0.5, "the marker ends before the cells begin"
        assert marker.get("layout_width") <= label_box.get("layout_width") + 0.5


def test_the_window_stylesheet_boxes_its_own_inputs_not_the_input_inside_a_text_field(tmp_path):
    """The owner's fb01: the token search (a TextField) showed a dark pill of its own inside its outlined frame, over the frame: the window stylesheet's rule for every TextInput also matched the input a
    TextField holds. The dark box is for the inputs the window writes itself (class `boxed`)."""
    from tess_ui import App

    from tess_shell_config.app import ROOT

    (tmp_path / "Views").mkdir()
    shutil.copy(ROOT / "Views" / "Main_Stylesheet.tdl", tmp_path / "Views" / "Main_Stylesheet.tdl")
    (tmp_path / "Views" / "Main_View.tdl").write_text("""---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Flex_Direction: vertical, Width: 400, Height: 200, Gap: 8 }
  Children {
    TextField { Name: field, Variant: outlined, Label: "Search tokens", Leading: search, Style { Width: 360 } }
    TextInput { Name: bare, Classes: [boxed], Text: "x", Typography_Role: body_medium, Style { Width: 200 } }
  }
}
""")
    app = App(root=tmp_path, width=400, height=200, dark=True, theme_seed=(0x67, 0x50, 0xA4, 0xFF), stylesheet=tmp_path / "Views" / "Main_Stylesheet.tdl")
    view = app.open_view("Main")
    app.show("main")
    for _ in range(8):
        view.window.advance(16)
    window = view.window
    try:
        pixels, width, _ = window.snapshot()
    except RuntimeError as error:
        pytest.skip(f"no GPU to render with: {error}")
    field = view.node("root.field")
    inner = next(n for i in view.handle.composition.walk() if i.id.startswith("root.field.") for n in [view._built.nodes.get(i.id)] if n is not None and n.get("kind") == "text_input")

    def pixel(x, y):
        at = (int(y) * width + int(x)) * 4
        return tuple(pixels[at : at + 3])

    frame_inside = pixel(field.get("layout_x") + 5, field.get("layout_y") + field.get("layout_height") / 2 - 6)  # inside the frame, left of the icon
    over_input = pixel(inner.get("layout_x") + inner.get("layout_width") - 20, inner.get("layout_y") + inner.get("layout_height") / 2 + 6)  # where the dark pill was
    assert max(abs(a - b) for a, b in zip(frame_inside, over_input)) < 12, f"the input paints no box of its own: {frame_inside} vs {over_input}"
    bare = view.node("root.bare")
    box = pixel(bare.get("layout_x") + bare.get("layout_width") - 6, bare.get("layout_y") + bare.get("layout_height") / 2)
    assert max(abs(a - b) for a, b in zip(frame_inside, box)) > 12, "the window's own input keeps its box"


def test_the_unit_picker_of_a_length_is_as_high_as_the_field_and_at_least_56_wide_AC_CHO_14(w):
    """The unit beside a number is a hugging choice picker: a control's height (32 at compact), content-wide, never under 56."""
    found = [node for inst, node in named(w, "unit_button")]
    assert found
    for node in found:
        assert node.get("layout_height") == 32.0 and node.get("layout_width") >= 56.0


def test_the_files_and_structure_panes_are_dense_and_the_rest_of_the_window_is_compact_AC_CFG_12(w):
    """ADR-0029: `Density: dense` on the two panes gives their trees 24 dp rows with 13 dp text and their buttons 28 dp; the window is compact (32 dp controls)."""
    outer = w.built.view._built.outer
    files = [i for i in outer if ".files_tree.row[" in i and i.endswith("]")]
    assert files and {outer[i].get("layout_height") for i in files} == {24.0}
    assert outer[next(i for i in outer if i.endswith("file_new_button"))].get("layout_height") == 28.0
    w.vm.open_file("Shells/Main_Shell.tdl")
    w.settle(6)
    structure = [i for i in outer if ".structure_tree.row[" in i and i.endswith("]")]
    assert structure and {outer[i].get("layout_height") for i in structure} == {24.0}
    assert outer[next(i for i in outer if i.endswith("add_button"))].get("layout_height") == 28.0
    assert w.built.view.node("root.menu_row.menubar.strip.title[0]").get("layout_height") == 32.0  # the rest is compact


def test_the_label_column_holds_every_label_and_a_list_has_a_round_plus_round_3(w):
    outer = w.built.view._built.outer
    labels = [(inst, node) for inst, node in named(w, "label") if "form_item[k:" in inst.id]
    assert labels and all(node.get("layout_height") <= 20.0 for _, node in labels), "no label wraps to a second line"
    adds = named(w, "add_item")
    assert adds and all(node.get("layout_width") == node.get("layout_height") == 32.0 for _, node in adds)
    assert not [i for i in outer if i.endswith(".list_editor.actions.add")], "no Add button under a list any more"


def test_an_input_is_at_least_150_wide_fills_what_the_dock_leaves_and_never_paints_past_its_box_round_4(tmp_path, schema):
    """Round 4 (fb01, the owner's rule): inputs have a minimum of 150 and expand to their parent (the dock is resizable), never a fixed or a maximum width; a text longer than the box scrolls inside it
    and paints nothing over the `{ }` button beside it."""
    import test_shell_config_form_window as form_window

    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    w = form_window._extra_shell(folder, tmp_path, schema)
    w.select("Box  B")
    w.open_all_groups()
    outer = w.built.view._built.outer
    fields = [i for i in outer if i.endswith(".field_box.field") and ("k:Name#" in i or "k:Tooltip#" in i or "k:Class#" in i)]
    cell = [i for i in outer if "form_item[k:Tooltip#" in i and i.endswith(".field_box")][0]
    tooltip = next(i for i in fields if "k:Tooltip#" in i)
    assert fields and all(outer[i].get("layout_width") >= 150.0 for i in fields)
    assert outer[tooltip].get("layout_width") == outer[cell].get("layout_width"), "no fixed or maximum width: the field fills its box"
    w.built.view.node(tooltip).focus()
    w.settle(2)
    w.type("W" * 90)
    w.settle(6)
    data, width, _ = w.window.snapshot()
    scale = width / 1280.0
    node = outer[tooltip]
    button = next(outer[i] for i in outer if "form_item[k:Tooltip#" in i and i.endswith(".expression_button"))
    y = int((node.get("layout_y") + node.get("layout_height") / 2) * scale)
    gap = range(int((node.get("layout_x") + node.get("layout_width")) * scale) + 1, int(button.get("layout_x") * scale) - 1)
    row = [tuple(data[(y * width + x) * 4:(y * width + x) * 4 + 3]) for x in gap]
    assert row and len(set(row)) <= 2, f"something is painted between the field and the button: {sorted(set(row))[:4]}"


def test_a_shortcut_input_is_one_of_the_inputs_not_a_taller_box_with_a_label_of_its_own_round_6(tmp_path, schema):
    """The owner's screenshot (Behaviour > Shortcut): the key chord field was taller than its neighbours, drew its own 'Shortcut' over its border (the row's label column already says it),
    and collapsed to a bar beside a 56 px button. It is now an input like the others: the same height, at least 150 wide, with no label of its own."""
    import test_shell_config_form_window as FW

    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (folder / "Shells" / "Box_Shell.tdl").write_text(FW.BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', 'Bar { Name: B, Edge: TOP, Height: 32 }'))
    w = FW.FormWindow(folder, tmp_path, schema)
    w.session.refresh()
    w.open("Shells/Box_Shell.tdl")
    w.select("Bar  B")
    w.open_all_groups()
    chord = named(w, "chord_field")
    assert chord, "a Bar has a key chord key"
    field = next(n for i, n in named(w, "field") if "chord_field" in i.id and i.id.endswith("chord_field.field"))
    record = next(n for i, n in named(w, "record") if "chord_field" in i.id and i.id.endswith("chord_field.record"))
    neighbour = named(w, "field_box")[0][1]
    assert field.get("layout_height") == 32.0 and record.get("layout_height") == 32.0 and neighbour.get("layout_height") <= 32.0
    assert field.get("layout_width") >= 150.0
    assert not [i for i, _ in named(w, "external_label") if "chord_field" in i.id], "no label of its own over the border"
    box = next(n for i, n in named(w, "box") if "chord_field" in i.id)
    assert box.get("corner_radius") == 8.0 and not box.get("stroke_width"), "the dark box of the other inputs (round 7), not an outlined rectangle"


def lengthened(catalog_dir):
    """A catalog whose every message of the application is in brackets and about half as long again, as a long translation is."""
    from tess_ui.i18n_tools import load_po, write_mo

    from tess_shell_config.app import DOMAIN, LOCALE_DIR

    def longer(text):
        return f"[{text}{' ~extra' * (1 + len(text) // 16)}]"

    entries = {}
    for entry in load_po(LOCALE_DIR / f"{DOMAIN}.pot").entries:
        if entry.obsolete:
            continue
        key = entry.msgid if entry.plural is None else f"{entry.msgid}\0{entry.plural}"
        if entry.context is not None:
            key = f"{entry.context}\x04{key}"
        entries[key] = longer(entry.msgid) if entry.plural is None else f"{longer(entry.msgid)}\0{longer(entry.plural)}"
    write_mo(catalog_dir / "xx" / "LC_MESSAGES" / f"{DOMAIN}.mo", entries, "nplurals=2; plural=(n != 1);")
    return catalog_dir


def outside_the_form(w):
    """The nodes of the Properties list that stick out of their own cell (or of the list itself) to either side, so are cut."""
    outer = w.built.view._built.outer
    scroll = outer[FORM_SCROLL]
    found = []
    for ident, node in outer.items():
        if not ident.startswith(FORM_SCROLL + ".") or not node.get("layout_width"):
            continue
        cell = re.match(r".*?\.cell\[[^\]]*\]", ident)
        for box in [scroll, outer[cell.group(0)]] if cell else [scroll]:
            left, right = box.get("layout_x"), box.get("layout_x") + box.get("layout_width")
            if node.get("layout_x") < left - 0.5 or node.get("layout_x") + node.get("layout_width") > right + 0.5:
                found.append(ident[len(FORM_SCROLL):])
    return found


@pytest.mark.parametrize("long_text", [False, True], ids=["english", "long text"])
@pytest.mark.parametrize("rel, block", [("Shells/Main_Shell.tdl", "Bar  Top_Bar"), ("Shells/Main_Shell.tdl", "Monitor  Primary"), ("Shells/Main_Shell.tdl", "Text"),
                                        ("Shells/Main_Shell.tdl", "Calendar_Popup")])
def test_the_properties_list_fits_its_panel_so_nothing_is_cut_at_either_side(tmp_path, schema, rel, block, long_text):
    """The list scrolls up and down only: a list that scrolled sideways too was as wide as its widest row on one line (524 in a panel of 364, in English), which cut the unit choices and the reset
    arrows, never wrapped a refusal, and in a right-to-left language cut the other side. A row's trailing controls go to the next line when they do not fit."""
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    options = {"locale_dir": lengthened(tmp_path / "catalog"), "locale": "xx"} if long_text else {}
    w = FormWindow(folder, tmp_path, schema, **options)
    w.open(rel)
    w.built.app.set_locale("xx" if long_text else "en")
    w.select(next(row["label"] for row in _rows(w.vm.structure_nodes.get()) if block in row["label"]))
    w.open_all_groups()
    if block == "Bar  Top_Bar":
        w.vm.form_commit("k:Height|", {"text": "tall", "unit": "px"})
    w.settle(8)
    assert w.built.view._built.outer[FORM_SCROLL].get("orientation") == "vertical"
    assert outside_the_form(w) == []
    if block == "Bar  Top_Bar":
        (_, error), = named(w, "row_error")
        if long_text:
            assert error.get("layout_height") > 16.0, "the long refusal wraps to the panel"
