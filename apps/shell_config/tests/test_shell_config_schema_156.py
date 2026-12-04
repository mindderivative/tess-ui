"""Schema 1.56 (tess-shell main): the `Run` action (a list argument `Command`), the modules CPU, Memory, Disk and Monitor. The first tests add what the export adds to the recorded export and check the form: an
action's arguments are rows of the event block, a module parameter with the name of a common key (`Label`) is one row, and `Monitor` is the module inside a block that takes calls and the shell's block
elsewhere. The last test reads the REAL export of the installed `tesserae-shell`."""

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

RUN = {"name": "Run", "doc": "Starts a program written in the file.", "args": [
    {"name": "Command", "kind": "list", "item_kind": "string", "min_length": 1, "one_or_list": False, "required": True, "doc": "The program and its arguments, one word each."},
    {"name": "Working_Directory", "kind": "string", "required": False, "doc": "The folder the program starts in."}], "built": True}


def param(kind="string", doc="A parameter."):
    return {"type": kind, "kind": kind, "default": "", "doc": doc, "required": False, "min": None, "max": None, "step": None, "unit": None}


def with_156(data):
    """The recorded export with the `Run` action, a module with a `Label` parameter (the schema also lists `Label` among its common keys) and a module called `Monitor` (the shell's block has the name too)."""
    data = copy.deepcopy(data)
    data["actions"].append(copy.deepcopy(RUN))
    root = data["modules"][next(iter(data["modules"]))]["root_block"]
    data["modules"]["Gauge"] = {"doc": "A gauge.", "params": {"Label": param(), "Warn_At": param("number")}, "root_block": root, "events": [], "common_keys": ["Label", "Visible"]}
    data["modules"]["Monitor"] = {"doc": "A value from a URL or a file.", "params": {"Source": param(), "Interval": param("number")}, "root_block": root, "events": [], "common_keys": ["Visible"]}
    data["schema_version"] = "1.56"
    return json.dumps(data)


def opened(tmp_path, schema_text, nested):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (folder / "Shells" / "Box_Shell.tdl").write_text(BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', nested))
    w = FormWindow(folder, tmp_path, Schema.from_json(schema_text))
    w.session.refresh()
    w.open("Shells/Box_Shell.tdl")
    return w


def rows_of(w, label):
    w.select(label)
    w.open_all_groups()
    group, found = None, {}
    for item in w.vm.form_items.get():
        if item["type"] == "group":
            group = item["label"]
        elif item["type"] == "row":
            found[item["id"]] = (group, item["cells"][0]["ui"], item["cells"][0].get("text") or item["cells"][0].get("field"))
    return found


PANEL = 'Panel { Name: P, Layer: TOP, Anchor: [TOP, LEFT], Width: 200, Height: 100, Children { %s } }'


def test_an_action_has_its_arguments_as_rows_and_a_list_argument_is_a_list_editor_round_7(tmp_path, schema_data):
    w = opened(tmp_path, with_156(schema_data), PANEL % 'Box { Name: B, On_Click { Action: Run, Command: ["notify-send", "hi"], Working_Directory: "/tmp" } }')
    rows = rows_of(w, "On_Click")
    assert rows["k:Action"][:2] == ("Event", "choice") and rows["k:Action"][2] == "Run"
    assert rows["k:Command"][:2] == ("Action", "list"), "Run's Command is a list of words: the list editor, not TDL text"
    assert rows["k:Working_Directory"][:2] == ("Action", "field")
    assert not any(group == "Not in the schema" for group, _, _ in rows.values()), "nothing the file has is unknown to the form"


def test_a_module_parameter_named_like_a_common_key_is_one_row_not_a_crash_round_7(tmp_path, schema_data):
    """CPU, Memory and Disk have a `Label` parameter and `Label` among the common keys: two rows with one id made the form refuse to build ('two elements have the key k:Label')."""
    w = opened(tmp_path, with_156(schema_data), PANEL % 'Gauge { Label: "RAM", Warn_At: 70 }')
    rows = rows_of(w, "Gauge")
    assert rows["k:Label"][0] == "Parameters" and rows["k:Label"][2] == '"RAM"'
    assert rows["k:Warn_At"][0] == "Parameters" and rows["k:Visible"][0] == "Common to every module"


def test_monitor_is_the_module_inside_a_block_that_takes_calls_and_the_shells_block_elsewhere_round_7(tmp_path, schema_data):
    w = opened(tmp_path, with_156(schema_data), PANEL % 'Monitor { Source: "https://example.org/j.json", Interval: 5 }')
    call = rows_of(w, "Monitor")
    assert call["k:Source"][0] == "Parameters" and call["k:Interval"][0] == "Parameters", "inside a Panel: the module"
    shell_block = rows_of(w, "Monitor  M")
    assert "k:Source" not in shell_block and not any(group == "Parameters" for group, _, _ in shell_block.values()), "under the Shell: the monitor block"
    schema = Schema.from_json(with_156(schema_data))
    assert any(child.type == "Gauge" and child.module for child in blocks.children_of(schema, "Panel"))


def real_export():
    """The export of the installed `tesserae-shell` (0.3.5 is the application's floor: schema 1.60, which has all of this). Skipped only where the shell is not installed at all."""
    pytest.importorskip("tess_shell", reason="tesserae-shell is not installed in this job (the shell-config job has it: the application depends on it)")
    out = subprocess.run([sys.executable, "-m", "tess_shell", "schema", "--json"], capture_output=True, text=True, timeout=60, check=True).stdout
    assert tuple(int(p) for p in str(json.loads(out)["schema_version"]).split(".")[:2]) >= (1, 56), "the application's floor is tesserae-shell 0.3.5 (schema 1.60)"
    return out


def test_the_real_1_56_export_has_the_run_action_and_the_new_modules_and_the_form_builds_them_round_7(tmp_path):
    text = real_export()
    schema = Schema.from_json(text)
    assert {"CPU", "Memory", "Disk", "Monitor"} <= set(schema.modules)
    run = next(a for a in schema.actions if a.name == "Run")
    assert [(a.name, a.kind) for a in run.args] == [("Command", "list"), ("Working_Directory", "string")] and run.args[0].extra["item_kind"] == "string"
    w = opened(tmp_path, text, PANEL % 'Box { Name: B, On_Click { Action: Run, Command: ["a"] } } CPU { Warn_At: 70 } Memory { Label: "RAM" } Disk { Mount: "/" } Monitor { Source: "x" }')
    assert rows_of(w, "On_Click")["k:Command"][1] == "list"
    for label in ("CPU", "Memory", "Disk", "Monitor"):
        rows = rows_of(w, label)
        assert rows and not any(group == "Not in the schema" for group, _, _ in rows.values()), label
