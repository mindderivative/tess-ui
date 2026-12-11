"""The file dialog's places sidebar (ux spec File Dialog, Places): the list `filesystem.places` builds from a home folder, the column in the dialog (a `list` named Places, a row for each
place, the place of the folder shown picked, a press or Enter goes there, 160 wide and 120 at the dense level, left out below 600 and with `Places: false`). Every home here is a folder
under `tmp_path`, and the mounted volumes are swapped out, so nothing reads the real home or the real mounts."""

import os
import sys

import pytest

from tess_ui import App, filesystem
from tess_ui.file_browser import FileBrowser
from tess_ui.filesystem import LocalFileSystem

from test_file_dialog import PANEL, VM, ctl, enter, node, opened, press, settle, tree, typed


class Homed(LocalFileSystem):
    """The disk, with another home."""

    def __init__(self, home):
        self._home = str(home)

    def home(self):
        return self._home


def place_node(view, path):
    return view._built.nodes[f"{PANEL}.body.places_box.places_scroll.place[{path}]"]


def three(base):
    """The places a test hands the dialog: home, a folder in it and one with another icon."""
    return [{"name": "Home", "path": str(base), "icon": "home"}, {"name": "Alpha", "path": str(base / "Alpha"), "icon": "folder"},
            {"name": "Beta", "path": str(base / "beta"), "icon": "star"}]


# -- the list of places ----------------------------------------------------------------------------------------------------------------

def test_places_are_home_and_the_user_folders_that_exist(tmp_path, monkeypatch):
    for name in ("Desktop", "Documents"):
        (tmp_path / name).mkdir()
    (tmp_path / "Downloads").write_text("a file is not a place")
    monkeypatch.setattr(filesystem, "volumes", lambda mounts="": [])
    found = filesystem.places(Homed(tmp_path))
    assert [place["name"] for place in found] == ["Home", "Desktop", "Documents"]
    assert [place["path"] for place in found] == [str(tmp_path), str(tmp_path / "Desktop"), str(tmp_path / "Documents")]
    assert [place["icon"] for place in found] == ["home", "dock_window", "file_document"]


def test_places_follow_the_folders_the_user_dirs_file_names(tmp_path, monkeypatch):
    (tmp_path / ".config").mkdir()
    (tmp_path / ".config" / "user-dirs.dirs").write_text(
        '# written by xdg-user-dirs\nXDG_DOWNLOAD_DIR="$HOME/Telechargements"\nXDG_DOCUMENTS_DIR="$HOME/Docs"\nXDG_DESKTOP_DIR="$HOME/"\nXDG_MUSIC_DIR="relative"\n')
    assert filesystem.xdg_user_dirs(str(tmp_path)) == {"DOWNLOAD": str(tmp_path / "Telechargements"), "DOCUMENTS": str(tmp_path / "Docs")}  # home itself and a relative path are not folders
    (tmp_path / "Telechargements").mkdir()
    (tmp_path / "Docs").mkdir()
    monkeypatch.setattr(filesystem, "volumes", lambda mounts="": [])
    found = filesystem.places(Homed(tmp_path))
    assert [(place["name"], place["path"]) for place in found] == [("Home", str(tmp_path)), ("Documents", str(tmp_path / "Docs")), ("Downloads", str(tmp_path / "Telechargements"))]


def test_no_user_dirs_file_is_no_folders_named_and_the_default_names_are_tried(tmp_path):
    assert filesystem.xdg_user_dirs(str(tmp_path)) == {}


@pytest.mark.skipif(os.name == "nt" or sys.platform == "darwin", reason="mounted volumes are read from the kernel's mount list on Linux")
def test_volumes_are_the_mount_points_under_the_usual_parents(tmp_path):
    mounts = tmp_path / "mounts"
    mounts.write_text(
        "proc /proc proc rw 0 0\n/dev/sda1 / ext4 rw 0 0\n/dev/sdb1 /run/media/phil/USB\\040STICK vfat rw 0 0\n/dev/sdc1 /media/phil/Backup ext4 rw 0 0\n"
        "/dev/sdd1 /mnt ext4 rw 0 0\n/dev/sde1 /mnt/data ext4 rw 0 0\ntmpfs /home tmpfs rw 0 0\n")
    found = filesystem.volumes(str(mounts))
    assert [(volume["name"], volume["path"]) for volume in found] == [("USB STICK", "/run/media/phil/USB STICK"), ("Backup", "/media/phil/Backup"), ("data", "/mnt/data")]
    assert filesystem.volumes(str(tmp_path / "no such file")) == []


def test_a_volume_that_is_a_place_already_is_listed_once(tmp_path, monkeypatch):
    monkeypatch.setattr(filesystem, "volumes", lambda mounts="": [{"name": "Disk", "path": str(tmp_path), "icon": "folder_outline"}, {"name": "Other", "path": "/elsewhere", "icon": "folder_outline"}])
    assert [place["name"] for place in filesystem.places(Homed(tmp_path))] == ["Home", "Other"]


def test_a_browser_offers_the_places_it_may_enter_once_each_with_names_and_icons_filled_in(tmp_path):
    base = tree(tmp_path)
    browser = FileBrowser(Homed(base), root=str(base), start=str(base))
    offered = browser.offer([{"name": "A", "path": str(base / "Alpha")}, {"name": "Again", "path": str(base / "Alpha")}, {"path": str(tmp_path)}, {"name": "No path"}, "junk",
                             {"path": str(base / "beta"), "icon": "star"}, {"name": "Home", "path": "~/Alpha/deeper"}])
    assert offered == [{"name": "A", "path": str(base / "Alpha"), "icon": "folder"}, {"name": "beta", "path": str(base / "beta"), "icon": "star"},
                       {"name": "Home", "path": str(base / "Alpha" / "deeper"), "icon": "folder"}]  # one outside the root, one with no path, one twice: left out


# -- the column in the dialog ----------------------------------------------------------------------------------------------------------

def test_the_places_column_is_a_list_named_places_with_a_row_for_each_place(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    box = node(view, "body.places_box")
    assert box.get("role") == "list" and box.get("label") == "Places"
    assert ctl(view).places.get() == three(base)
    for place in three(base):
        row = place_node(view, place["path"])
        assert row.get("role") == "listitem" and row.get("label") == place["name"]
    ids = [k for k in view._built.nodes if k.startswith(f"{PANEL}.body.places_box.places_scroll.place[") and k.endswith("]")]
    ids.sort(key=lambda k: view._built.nodes[k].get("layout_y"))
    assert [os.path.basename(k[len(f"{PANEL}.body.places_box.places_scroll.place["):-1]) for k in ids] == [os.path.basename(str(base)), "Alpha", "beta"]  # in the order given, top to bottom


def test_the_default_places_come_from_the_file_systems_home(tmp_path, monkeypatch):
    base = tree(tmp_path)
    (base / "Documents").mkdir()
    monkeypatch.setattr(filesystem, "volumes", lambda mounts="": [])
    monkeypatch.setattr(filesystem, "_default", Homed(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    assert [(place["name"], place["path"]) for place in ctl(view).places.get()] == [("Home", str(base)), ("Documents", str(base / "Documents"))]
    assert place_node(view, str(base / "Documents")).get("label") == "Documents"


def test_places_source_replaces_the_system_places(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: pytest.fail("the app gave its own places"))
    view, vm = opened(tmp_path, f'Start: "{base}", Places_Source {{ Item {{ Name: Work, Path: "{base}/Alpha" }} }}')
    assert ctl(view).places.get() == [{"name": "Work", "path": str(base / "Alpha"), "icon": "folder"}]
    assert place_node(view, str(base / "Alpha")).get("label") == "Work"


def test_a_press_on_a_place_goes_to_its_folder_and_the_path_field_follows(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    press(view, place_node(view, str(base / "Alpha")))
    assert ctl(view).folder.get() == str(base / "Alpha")
    assert view._built.nodes[f"{PANEL}.toolbar.path_field.box.body.input"].get("text") == str(base / "Alpha")
    assert ctl(view).can_back.get()  # it is a step in the history, as Home is
    press(view, place_node(view, str(base)))
    assert ctl(view).folder.get() == str(base)


def test_the_place_of_the_folder_shown_is_picked(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    assert place_node(view, str(base)).get("selected") is True and place_node(view, str(base / "Alpha")).get("selected") is False
    press(view, place_node(view, str(base / "Alpha")))
    assert place_node(view, str(base)).get("selected") is False and place_node(view, str(base / "Alpha")).get("selected") is True
    deeper = base / "Alpha" / "deeper"
    typed(view, "toolbar.path_field", str(deeper))
    enter(view, "toolbar.path_field")
    assert ctl(view).folder.get() == str(deeper)
    assert place_node(view, str(base / "Alpha")).get("selected") is False  # a folder inside a place is not the place


def test_the_arrow_keys_and_enter_in_the_places_list_go_to_a_place(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    node(view, "body.places_box").focus()
    for name in ("arrow_down", "arrow_down", "enter"):
        view.window.simulate("key_down", key=name)
        settle(view)
    assert ctl(view).folder.get() == str(base / "Alpha")  # Home, then Alpha


def test_a_rooted_dialog_offers_only_the_places_inside_its_root(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base) + [{"name": "Outside", "path": str(tmp_path), "icon": "folder"}])
    view, vm = opened(tmp_path, f'Start: "{base}", Root: "{base}"')
    assert [place["name"] for place in ctl(view).places.get()] == ["Home", "Alpha", "Beta"]
    assert f"{PANEL}.body.places_box.places_scroll.place[{tmp_path}]" not in view._built.nodes


def test_places_false_leaves_the_column_out_and_reads_no_places(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: pytest.fail("no column, no places read"))
    view, vm = opened(tmp_path, f'Start: "{base}", Places: false')
    assert f"{PANEL}.body.places_box" not in view._built.nodes and ctl(view).places.get() == []
    assert f"{PANEL}.body.browse.list_group.list_box" in view._built.nodes  # the list is still there, at the start edge


def test_the_column_is_160_wide_and_left_out_below_600(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    view, vm = opened(tmp_path, f'Start: "{base}"')
    box = view._built.outer[f"{PANEL}.body.places_box"]
    assert box.get("layout_width") == 160.0
    assert box.get("layout_x") < view._built.outer[f"{PANEL}.body.browse"].get("layout_x")  # at the start edge, before the list
    other = tmp_path / "narrow"
    other.mkdir()
    narrow, _ = opened(other, f'Start: "{base}", Width: 580')
    assert f"{PANEL}.body.places_box" not in narrow._built.nodes and ctl(narrow).places.get() == []  # nothing read for a column that is not there


def test_the_column_is_120_wide_at_the_dense_level_and_its_rows_are_24_high(tmp_path, monkeypatch):
    base = tree(tmp_path)
    monkeypatch.setattr(filesystem, "places", lambda fs=None: three(base))
    (tmp_path / "Views").mkdir(parents=True, exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Flex_Direction: vertical, Width: 900, Height: 800 }}
  Children {{
    FileDialog {{ Name: fd, Open: <| shown |>, Value: <| got |>, On_Accept: accepted, On_Cancel: cancelled, Start: "{str(base).replace(os.sep, "/")}" }}
  }}
}}
""")
    app = App(root=tmp_path, width=900, height=800, density="dense")
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    settle(view)
    app.bindings.viewmodel_for("main").shown.set(True)
    settle(view)
    assert view._built.outer[f"{PANEL}.body.places_box"].get("layout_width") == 120.0
    assert place_node(view, str(base)).get("layout_height") == 24.0
