"""Schema 1.70 (tess-shell): the modules Stopwatch, Timer, Power_Menu, Notification_Mirror, Screenshot, Weather, Bluetooth and Quick_Settings (and the `*_List` layouts of their popups), a module's `values`
and `declared_events`. Built from the RECORDED export `fixtures/shell-schema-1.70.json`, so no installed shell is needed and nothing here skips."""

import json
import shutil
from pathlib import Path

from test_shell_config_form_window import BOX_SHELL, FormWindow
from test_shell_config_window import CONFIG

from tess_shell_config import blocks
from tess_shell_config.schema import Schema

EXPORT = (Path(__file__).parent / "fixtures" / "shell-schema-1.70.json").read_text(encoding="utf-8")
PANEL = 'Panel { Name: P, Layer: TOP, Anchor: [TOP, LEFT], Width: 200, Height: 100, Children { %s } }'
CALLS = ('Timer { Duration: 90, Notify: true, On_Finished { Action: Run, Command: ["a"] } } Power_Menu { Actions: "lock,suspend", Confirm: "poweroff" } '
         'Weather { Latitude: 52.5, Longitude: 13.4 } Quick_Settings { Tiles: "wifi,bluetooth", Sliders: "volume" }')


def opened(tmp_path, nested):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    (folder / "Shells" / "Box_Shell.tdl").write_text(BOX_SHELL.replace('Box { Name: B, Margin: [1, 2, 3, 4], Opacity: 0.5 }', nested))
    w = FormWindow(folder, tmp_path, Schema.from_json(EXPORT))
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


def test_the_export_reads_values_and_declared_events():
    schema = Schema.from_json(EXPORT)
    assert schema.version_text == "1.70" and len(schema.modules) == 55
    timer = schema.modules["Timer"]
    assert timer.declared_events == {"Finished": "The Timer reached zero (event.data.label is its Label)"}
    assert timer.values["running"]["type"] == "boolean" and "text" in timer.values
    assert all(m.values for name, m in schema.modules.items() if name in ("Stopwatch", "Timer", "Weather"))


def test_the_list_layouts_of_popups_are_not_in_the_add_list():
    """A `*_List` module is hidden when its name ends in `_List` AND a popup of the export has it as `content`; every other module stays."""
    schema = Schema.from_json(EXPORT)
    assert schema.popup_layouts == {"Bluetooth_List", "Notification_Mirror_List", "Power_Menu_List", "Quick_Settings_List", "Weather_List"}
    offered = {c.type for c in blocks.children_of(schema, "Panel")}
    assert not offered & schema.popup_layouts
    assert {"Stopwatch", "Timer", "Power_Menu", "Notification_Mirror", "Screenshot", "Weather", "Bluetooth", "Quick_Settings"} <= offered
    data = json.loads(EXPORT)
    data["popups"]["popups"] = {}
    assert "Weather_List" in {c.type for c in blocks.children_of(Schema.from_data(data), "Panel")}, "with no popup that shows it, the name alone hides nothing"


def test_a_module_call_offers_the_events_it_raises_itself():
    schema = Schema.from_json(EXPORT)
    offered = {c.type: c.doc for c in blocks.children_of(schema, "Timer", "Panel")}
    assert offered == {"On_Finished": "The Timer reached zero (event.data.label is its Label)"}, "the usual events are in no Add list of the application"
    assert blocks.accepts(schema, "Timer", "On_Finished") and not blocks.children_of(schema, "Clock", "Panel")


def test_the_form_builds_timer_power_menu_weather_and_quick_settings_from_the_recorded_export(tmp_path):
    w = opened(tmp_path, PANEL % CALLS)
    timer = rows_of(w, "Timer")
    assert timer["k:Duration"][:2] == ("Parameters", "field") or timer["k:Duration"][0] == "Parameters"
    assert timer["k:Notify"][:2] == ("Parameters", "switch") and timer["k:Auto_Start"][0] == "Parameters"
    assert not any(g == "Not in the schema" for g, _, _ in timer.values())
    power = rows_of(w, "Power_Menu")
    assert power["k:Actions"][0] == "Parameters" and power["k:Actions"][2] == '"lock,suspend"' and power["k:Confirm"][0] == "Parameters"
    weather = rows_of(w, "Weather")
    assert weather["k:Latitude"][0] == "Parameters" and weather["k:Longitude"][0] == "Parameters" and weather["k:Latitude"][2] == "52.5"
    quick = rows_of(w, "Quick_Settings")
    assert quick["k:Tiles"][0] == "Parameters" and quick["k:Sliders"][0] == "Parameters"
    for rows in (timer, power, weather, quick):
        assert not any(g == "Not in the schema" for g, _, _ in rows.values())


def test_the_timer_event_it_raises_is_an_event_block_with_an_action(tmp_path):
    w = opened(tmp_path, PANEL % CALLS)
    rows = rows_of(w, "On_Finished")
    assert rows["k:Action"][:2] == ("Event", "choice") and rows["k:Action"][2] == "Run" and rows["k:Command"][0] == "Action"
    assert not any(g == "Not in the schema" for g, _, _ in rows.values())


def test_the_values_of_a_module_are_a_closed_read_only_group_built_only_when_opened(tmp_path):
    w = opened(tmp_path, PANEL % CALLS)
    w.select("Timer")
    before = w.vm.form_items.get()
    values = next(i for i in before if i["id"] == "g:Values")
    assert not values["open"] and values["count"] == len(Schema.from_json(EXPORT).modules["Timer"].values)
    assert not any(i["id"].startswith("v:") for i in before), "no row is built before the group is opened"
    w.open_group("Values")
    rows = {i["id"]: i for i in w.vm.form_items.get() if i["type"] == "row" and i["id"].startswith("v:")}
    assert rows["v:running"]["cells"][0]["field"] == "boolean" and rows["v:running"]["cells"][0]["readonly"]
    assert rows["v:progress"]["doc"] == "The elapsed share of the duration, 0 to 1."


def test_every_module_of_the_export_builds_a_form(tmp_path):
    schema = Schema.from_json(EXPORT)
    names = [n for n in schema.modules if n not in schema.popup_layouts]
    w = opened(tmp_path, PANEL % " ".join(f"{n} {{ }}" for n in names))
    for name in schema.modules:
        if name in schema.popup_layouts:
            continue
        rows = rows_of(w, name)
        assert not any(g == "Not in the schema" for g, _, _ in rows.values()), name
        ids = [i["id"] for i in w.vm.form_items.get() if i["type"] == "row"]
        assert len(ids) == len(set(ids)), name
