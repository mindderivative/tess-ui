"""The modules and blocks of schemas 1.56 to 1.60, built by the form from the REAL export of the installed `tesserae-shell` (the application's floor, 0.3.5, has them all): each is in the Add list of a
surface, its parameters are rows of the Parameters group (none 'not in the schema'), the Clock's `Week_Start` and the modules' enum parameters are dropdowns, the `Run` action's `Command` is a list editor."""

import json
import shutil
import subprocess
import sys

import pytest
from test_shell_config_form_window import BOX_SHELL, FormWindow
from test_shell_config_window import CONFIG

from tess_shell_config import blocks
from tess_shell_config.schema import Schema


@pytest.fixture(scope="module")
def export():
    pytest.importorskip("tess_shell", reason="tesserae-shell is not installed in this job")
    return subprocess.run([sys.executable, "-m", "tess_shell", "schema", "--json"], capture_output=True, text=True, timeout=60, check=True).stdout


CALLS = ('Box { Name: B, On_Click { Action: Run, Command: ["a"] } } CPU { Display: BAR } Memory { Label: "RAM" } Disk { Mount: "/" } Monitor { Source: "x", Format: AGE } Notes { Title: "n" } '
         'Run_Button { Label: "Go", Confirm: true } Clock { Calendar: true, Week_Start: MONDAY } Terminal { Name: T, Shell: "/bin/bash", Cols: 100 }')


def groups(w, label):
    w.select(label)
    w.open_all_groups()
    group, found = None, {}
    for item in w.vm.form_items.get():
        if item["type"] == "group":
            group = item["label"]
        elif item["type"] == "row":
            found[item["id"]] = (group, item["cells"][0]["ui"])
    return found


def test_the_modules_and_blocks_of_1_56_to_1_60_are_offered_and_built_from_the_real_export(tmp_path, export):
    schema = Schema.from_json(export)
    offered = {child.type for child in blocks.children_of(schema, "Panel")}
    assert {"CPU", "Memory", "Disk", "Monitor", "Notes", "Run_Button", "Clock", "Terminal"} <= offered
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    nested = f'Panel {{ Name: P, Layer: TOP, Anchor: [TOP, LEFT], Width: 200, Height: 100, Children {{ {CALLS} }} }}'
    (folder / "Shells" / "Box_Shell.tdl").write_text(BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', nested))
    w = FormWindow(folder, tmp_path, schema)
    w.session.refresh()
    w.open("Shells/Box_Shell.tdl")
    for label in ("On_Click", "CPU", "Memory", "Disk", "Monitor", "Notes", "Run_Button", "Clock", "Terminal  T"):
        rows = groups(w, label)
        assert rows and not any(group == "Not in the schema" for group, _ in rows.values()), label
    assert groups(w, "On_Click")["k:Command"][1] == "list"
    assert groups(w, "Clock")["k:Week_Start"][1] == "choice" and groups(w, "CPU")["k:Display"][1] == "choice" and groups(w, "Monitor")["k:Format"][1] == "choice"
    assert groups(w, "Terminal  T")["k:Shell"] == ("Content", "field") and groups(w, "Terminal  T")["k:Font_Family"][1] == "font"
