"""The application follows the shell's schema export (schema 1.52 and 1.53): a new module is in the catalogue, a new common key is a row of its group. Nothing in the application names them:
the first test adds both to the recorded export and checks the form and the Add list follow; the second reads the REAL export of the installed `tesserae-shell` and runs wherever the shell is installed (0.3.3 is the application's floor)."""

import copy
import json
import shutil
import subprocess
import sys

import pytest
from test_shell_config_form_window import BOX_SHELL, FormWindow
from test_shell_config_window import CONFIG

from tess_shell_config import blocks
from tess_shell_config.schema import Schema

NEW_MODULE = {"doc": "The screen brightness on-screen display.", "params": {"duration": {"type": "number", "kind": "number", "default": "1500", "doc": "Milliseconds the Panel stays.", "required": False,
              "min": None, "max": None, "step": None, "unit": None}}, "root_block": "FlexBox", "events": [], "common_keys": []}


def with_153(data):
    """The recorded export with what 1.52 and 1.53 add: the module `Brightness_OSD` and the common block key `Tooltip_When_Cut` (State group, a bool)."""
    data = copy.deepcopy(data)
    data["modules"]["Brightness_OSD"] = copy.deepcopy(NEW_MODULE)
    for block in data["blocks"].values():
        original = block["keys"].get("Tooltip_When_Disabled") or next(iter(block["keys"].values()))
        key = copy.deepcopy(original)
        key.update(kind="bool", group="State", doc="Whether the Tooltip also shows when the block's content is cut.", default="false", slot=True)
        key.pop("enum", None)
        key["choices"] = None
        block["keys"]["Tooltip_When_Cut"] = key
    data["schema_version"] = "1.53"
    return json.dumps(data)


def test_a_module_and_a_common_key_the_export_adds_show_up_without_a_line_of_code_for_them_round_7(tmp_path, schema_data):
    schema = Schema.from_json(with_153(schema_data))
    assert any(child.type == "Brightness_OSD" and child.module for child in blocks.children_of(schema, "Panel")), "a surface that takes module calls offers the new module"
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (folder / "Shells" / "Box_Shell.tdl").write_text(BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', 'Text { Name: T, Text: "x" }'))
    w = FormWindow(folder, tmp_path, schema)
    w.session.refresh()
    w.open("Shells/Box_Shell.tdl")
    w.select("Text  T")
    w.open_all_groups()
    items = w.vm.form_items.get()
    group, found = None, None
    for item in items:
        if item["type"] == "group":
            group = item["label"]
        elif item.get("id") == "k:Tooltip_When_Cut":
            found = (group, item["cells"][0]["ui"])
    assert found == ("State", "switch"), "a bool key of the State group is a switch there"


def real_export():
    """The export of the installed `tesserae-shell` (0.3.3 is the application's floor: schema 1.53). Skipped only where the shell is not installed at all (the jobs that do not install the application)."""
    pytest.importorskip("tess_shell", reason="tesserae-shell is not installed in this job (the shell-config job has it: the application depends on it)")
    out = subprocess.run([sys.executable, "-m", "tess_shell", "schema", "--json"], capture_output=True, text=True, timeout=60, check=True).stdout
    assert tuple(int(p) for p in str(json.loads(out)["schema_version"]).split(".")[:2]) >= (1, 53), "the application's floor is tesserae-shell 0.3.3 (schema 1.53)"
    return out


def test_the_real_export_with_1_53_is_read_and_its_new_module_and_key_are_offered_round_7():
    schema = Schema.from_json(real_export())
    assert "Brightness_OSD" in schema.modules
    assert "Tooltip_When_Cut" in schema.block("Text").keys and schema.block("Text").keys["Tooltip_When_Cut"].group == "State"
    assert any(child.type == "Brightness_OSD" for child in blocks.children_of(schema, "Panel"))
    assert all("Class" in module.common_keys for module in schema.modules.values()), "a module call takes Class (the form shows it from the export)"


def test_the_tooltip_slot_key_is_a_row_at_any_depth_not_a_key_the_schema_lacks_round_7(tmp_path, schema):
    """tess-shell's contract: `Tooltip` is a slot key of every block that takes one (`allowed_children` lists what a `Children {}` holds and never `Tooltip`), at any depth: an `If` or a
    `For` is not a node of the export. A block inside an `If` in a surface's `Children` shows it as a normal row, written as the file has it, with no 'not in the schema' note."""
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    nested = 'Panel { Name: P, Layer: TOP, Anchor: [TOP, LEFT], Width: 200, Height: 100, Children { If <| true |> { Box { Name: In_If, Tooltip: tip } } } }'
    (folder / "Shells" / "Box_Shell.tdl").write_text(BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', nested))
    w = FormWindow(folder, tmp_path, schema)
    w.session.refresh()
    w.open("Shells/Box_Shell.tdl")
    w.select("Box  In_If")
    w.open_all_groups()
    group, found = None, None
    for item in w.vm.form_items.get():
        if item["type"] == "group":
            group = item["label"]
        elif item.get("id") == "k:Tooltip":
            found = (group, item["cells"][0]["text"], item["markers"])
    assert found is not None and found[0] != "Not in the schema" and found[1] == "tip" and not found[2], found
