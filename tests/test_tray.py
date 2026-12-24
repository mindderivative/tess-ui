"""The tray icon (`tess_ui.tray`, `App.tray`): the StatusNotifierItem's properties, registration, its signals, the dbusmenu layout and events, a missing tray host
and a missing `jeepney`.

Everything but the last tests runs against a fake bus, so no real D-Bus is touched; the last ones encode the replies with `jeepney` (only when it is installed)."""

import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from loguru import logger

from tess_ui import App
from tess_ui.actions import Action, ActionTable
from tess_ui.notify import DBusError, ServiceUnavailable
from tess_ui.tray import (ITEM_INTERFACE, ITEM_PATH, MENU_INTERFACE, MENU_PATH, PROPERTIES, WATCHER, ActionItem, Item, Separator, Submenu, Tray)

ROOT = Path(__file__).resolve().parent.parent


class FakeBus:
    """A bus with or without a tray host: records every call, the exported objects, the signals and the names; the handlers are called as the connection would."""

    def __init__(self, watcher=True, name_free=True):
        self.watcher = watcher
        self.name_free = name_free
        self.calls = []
        self.objects = {}
        self.signals = []
        self.owned = []
        self.released = []
        self.unexported = []
        self.closed = False
        self.emitted = threading.Event()
        self.owner = ":1.7" if watcher else ""
        self.watched = {}

    def call(self, destination, path, interface, member, signature, args):
        self.calls.append((destination, path, interface, member, signature, args))
        if member == "NameHasOwner":
            return (self.watcher,)
        if member == "GetNameOwner":
            return (self.owner,)
        return ()

    def watch_name(self, name, callback):
        self.watched[name] = callback
        return lambda: self.watched.pop(name, None)

    def change_watcher(self, owner):
        """The watcher's name goes to `owner` (`""`: nobody), and whoever watches it is told."""
        self.owner, self.watcher = owner, bool(owner)
        if WATCHER in self.watched:
            self.watched[WATCHER](owner)

    def registrations(self):
        return [call for call in self.calls if call[3] == "RegisterStatusNotifierItem"]

    def subscribe(self, signal_name, callback):
        raise AssertionError("a tray does not subscribe to anything")

    def export(self, path, interface, introspection, handler):
        self.objects[path] = (interface, introspection, handler)

    def unexport(self, path):
        self.unexported.append(path)
        self.objects.pop(path, None)

    def own_name(self, name):
        self.owned.append(name)
        return self.name_free

    def release_name(self, name):
        self.released.append(name)

    def emit(self, path, interface, member, signature, args):
        self.signals.append((path, interface, member, signature, args))
        self.emitted.set()

    def close(self):
        self.closed = True

    # -- what a tray host does

    def item(self, member, *args, interface=ITEM_INTERFACE):
        return self.objects[ITEM_PATH][2](interface, member, args)

    def menu(self, member, *args, interface=MENU_INTERFACE):
        return self.objects[MENU_PATH][2](interface, member, args)

    def prop(self, name):
        signature, body = self.item("Get", ITEM_INTERFACE, name, interface=PROPERTIES)
        assert signature == "v"
        return body[0]

    def named(self, member):
        return [signal for signal in self.signals if signal[2] == member]

    def layout(self, parent=0, depth=-1, names=()):
        signature, (revision, node) = self.menu("GetLayout", parent, depth, list(names))
        assert signature == "u(ia{sv}av)"
        return revision, node


class Loop:
    """The event-loop thread's queue: what is posted waits until the test pumps it."""

    def __init__(self):
        self.jobs = queue.SimpleQueue()

    def post(self, fn):
        self.jobs.put(fn)

    def pump(self):
        while not self.jobs.empty():
            self.jobs.get()()


@pytest.fixture
def debug():
    seen = []
    handle = logger.add(lambda message: seen.append(str(message)), level="DEBUG", format="{message}")
    yield seen
    logger.remove(handle)


@pytest.fixture
def loop():
    return Loop()


def make(loop=None, bus=None, **kwargs):
    bus = FakeBus() if bus is None else bus
    kwargs.setdefault("post", None if loop is None else loop.post)
    return bus, Tray(bus, "My App", **kwargs)


def children(node):
    """The children of a layout node as `(id, props, children)`, the variants unwrapped."""
    result = []
    for signature, child in node[2]:
        assert signature == "(ia{sv}av)"
        result.append(child)
    return result


def labels(node):
    return [child[1].get("label", ("s", "-"))[1] for child in children(node)]


# --- the item's properties -------------------------------------------------------------------------------------------------------------------------


def test_properties_have_the_specified_values_and_types():
    bus, tray = make(icon="mail-unread", title="Mail", tooltip="3 unread")
    signature, (everything,) = bus.item("GetAll", ITEM_INTERFACE, interface=PROPERTIES)
    assert signature == "a{sv}"
    assert everything["Category"] == ("s", "ApplicationStatus")
    assert everything["Id"] == ("s", "My App") and everything["Title"] == ("s", "Mail")
    assert everything["Status"] == ("s", "Active")
    assert everything["IconName"] == ("s", "mail-unread") and everything["IconPixmap"] == ("a(iiay)", [])
    assert everything["WindowId"] == ("i", 0)
    assert everything["ToolTip"] == ("(sa(iiay)ss)", ("", [], "", "3 unread"))
    assert everything["ItemIsMenu"] == ("b", False) and everything["Menu"] == ("o", "/NO_DBUSMENU")
    assert bus.prop("Title") == ("s", "Mail")


def test_the_title_defaults_to_the_apps_and_the_id_is_never_empty():
    _, tray = make()
    assert tray._item_properties()["Title"] == ("s", "My App")
    nameless = Tray(FakeBus(), "")
    assert nameless._item_properties()["Id"][1]


def test_pixmap_is_argb32_with_its_size():
    data = bytes([255, 255, 0, 0] * 4)  # four opaque red pixels
    bus, _ = make(icon_pixmap=(2, 2, data))
    assert bus.prop("IconPixmap") == ("a(iiay)", [(2, 2, data)])


def test_a_pixmap_of_the_wrong_size_is_refused():
    with pytest.raises(ValueError, match="icon_pixmap"):
        make(icon_pixmap=(2, 2, b"\0" * 15))


def test_category_and_status_are_checked():
    with pytest.raises(ValueError, match="category"):
        make(category="Games")
    with pytest.raises(ValueError, match="status"):
        make(status="hidden")
    bus, _ = make(category="Communications", status="needs_attention")
    assert bus.prop("Category")[1] == "Communications" and bus.prop("Status")[1] == "NeedsAttention"


def test_properties_are_read_only_and_unknown_ones_are_errors():
    bus, _ = make()
    with pytest.raises(DBusError, match="ReadOnly"):
        bus.item("Set", ITEM_INTERFACE, "Title", ("s", "x"), interface=PROPERTIES)
    with pytest.raises(DBusError, match="UnknownProperty"):
        bus.prop("Nope")
    with pytest.raises(DBusError, match="UnknownInterface"):
        bus.item("GetAll", "org.example.Other", interface=PROPERTIES)
    with pytest.raises(DBusError, match="UnknownMethod"):
        bus.item("Explode")


def test_the_introspection_names_the_interfaces():
    bus, _ = make(menu=[Item("a")])
    item_xml, menu_xml = bus.objects[ITEM_PATH][1], bus.objects[MENU_PATH][1]
    assert 'interface name="org.kde.StatusNotifierItem"' in item_xml and 'signal name="NewStatus"' in item_xml and 'method name="Scroll"' in item_xml
    assert 'interface name="com.canonical.dbusmenu"' in menu_xml and 'method name="GetLayout"' in menu_xml and 'signal name="LayoutUpdated"' in menu_xml


# --- registration ----------------------------------------------------------------------------------------------------------------------------------


def test_the_item_takes_its_name_is_served_and_registered_with_the_watcher():
    bus, tray = make()
    assert re.fullmatch(rf"org\.kde\.StatusNotifierItem-{os.getpid()}-\d+", tray.service)
    assert bus.owned == [tray.service]
    assert set(bus.objects) == {ITEM_PATH, MENU_PATH}
    asked = [call for call in bus.calls if call[3] == "NameHasOwner"]
    assert asked[0][5] == (WATCHER,)
    register = [call for call in bus.calls if call[3] == "RegisterStatusNotifierItem"]
    assert register == [(WATCHER, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem", "s", (tray.service,))]
    assert bus.calls.index(asked[0]) < bus.calls.index(register[0])
    assert tray.visible.get() is True


def test_every_tray_has_a_name_of_its_own():
    _, one = make()
    _, two = make()
    assert one.service != two.service


def test_a_taken_name_is_a_tray_that_does_nothing(debug):
    bus, tray = make(bus=FakeBus(name_free=False))
    assert tray.visible.get() is False and not [c for c in bus.calls if c[3] == "RegisterStatusNotifierItem"]
    assert bus.released == [] and bus.objects == {} and any("taken" in line for line in debug)
    tray.close()
    assert bus.closed


# --- the signals -----------------------------------------------------------------------------------------------------------------------------------


def test_the_setters_change_the_property_and_emit_the_signal():
    bus, tray = make(icon="a", title="T")
    tray.set_icon("b")
    tray.set_title("Mail 2")
    tray.set_tooltip("4 unread", title="Mail")
    tray.set_status("passive")
    assert bus.prop("IconName")[1] == "b" and bus.prop("Title")[1] == "Mail 2" and bus.prop("Status")[1] == "Passive"
    assert bus.prop("ToolTip") == ("(sa(iiay)ss)", ("", [], "Mail", "4 unread"))
    assert [signal[2] for signal in bus.signals] == ["NewIcon", "NewTitle", "NewToolTip", "NewStatus"]
    assert all(signal[:2] == (ITEM_PATH, ITEM_INTERFACE) for signal in bus.signals)
    assert bus.named("NewStatus")[0][3:] == ("s", ("Passive",)) and bus.named("NewIcon")[0][3:] == ("", ())


def test_set_icon_with_a_pixmap_and_an_unknown_status():
    bus, tray = make()
    tray.set_icon("", pixmap=(1, 1, b"\xff\x00\xff\x00"))
    assert bus.prop("IconPixmap")[1] == [(1, 1, b"\xff\x00\xff\x00")] and bus.prop("IconName")[1] == ""
    with pytest.raises(ValueError, match="status"):
        tray.set_status("sleeping")
    assert [signal[2] for signal in bus.signals] == ["NewIcon"]  # the refused call sent nothing


# --- the menu --------------------------------------------------------------------------------------------------------------------------------------


def test_menu_layout_encodes_items_submenus_and_separators():
    items = [Item("Open", icon="document-open", shortcut="ctrl+o"), "-", Item("_Raw", checked=True), Item("Off", checked=False, enabled=False),
             Submenu("More", [Item("Deep"), Separator()]), Item("Plain")]
    bus, _ = make(menu=items)
    revision, root = bus.layout()
    assert revision == 1 and root[0] == 0 and root[1] == {"children-display": ("s", "submenu")}
    first, rule, raw, off, more, plain = children(root)
    assert first[1] == {"label": ("s", "Open"), "enabled": ("b", True), "visible": ("b", True), "type": ("s", "standard"), "icon-name": ("s", "document-open"),
                        "shortcut": ("aas", [["Control", "O"]])}
    assert rule[1] == {"type": ("s", "separator"), "visible": ("b", True)}
    assert raw[1]["label"] == ("s", "__Raw")  # an underscore is shown, not an accelerator
    assert raw[1]["toggle-type"] == ("s", "checkmark") and raw[1]["toggle-state"] == ("i", 1)
    assert off[1]["toggle-state"] == ("i", 0) and off[1]["enabled"] == ("b", False)
    assert "toggle-type" not in plain[1] and "icon-name" not in plain[1] and "shortcut" not in plain[1]
    assert more[1]["children-display"] == ("s", "submenu") and labels(more) == ["Deep", "-"]
    ids = [child[0] for child in children(root)] + [child[0] for child in children(more)]
    assert len(set(ids)) == len(ids) and 0 not in ids


def test_ids_stay_the_same_until_the_menu_is_replaced():
    bus, tray = make(menu=[Item("a"), Submenu("b", [Item("c")])])
    assert bus.layout() == bus.layout()
    before = {child[0] for child in children(bus.layout()[1])}
    tray.set_menu([Item("a"), Submenu("b", [Item("c")])])
    after = {child[0] for child in children(bus.layout()[1])}
    assert not before & after  # a click on an entry of the old menu can never reach one of the new


def test_layout_depth_and_property_names():
    bus, _ = make(menu=[Submenu("S", [Item("x")]), Item("y")])
    _, flat = bus.layout(depth=0)
    assert flat[2] == []
    _, one = bus.layout(depth=1)
    s = children(one)[0]
    assert s[2] == [] and labels(one) == ["S", "y"]
    _, filtered = bus.layout(names=["label"])
    assert set(children(filtered)[0][1]) == {"label"}
    sub = children(filtered)[0][0]
    _, below = bus.layout(parent=sub)
    # the subtree of one entry, as the host asks for it
    assert below[0] == sub and labels(below) == ["x"]
    with pytest.raises(DBusError, match="InvalidArgs"):
        bus.layout(parent=999)


def test_group_properties_get_property_and_about_to_show():
    bus, _ = make(menu=[Item("a"), Item("b", enabled=False)])
    ids = [child[0] for child in children(bus.layout()[1])]
    signature, (rows,) = bus.menu("GetGroupProperties", ids, ["label"])
    assert signature == "a(ia{sv})" and rows == [(ids[0], {"label": ("s", "a")}), (ids[1], {"label": ("s", "b")})]
    _, (everyone,) = bus.menu("GetGroupProperties", [], [])
    assert len(everyone) == 3  # the root and two entries
    assert bus.menu("GetProperty", ids[1], "enabled") == ("v", (("b", False),))
    with pytest.raises(DBusError, match="InvalidArgs"):
        bus.menu("GetProperty", ids[1], "nope")
    assert bus.menu("AboutToShow", 0) == ("b", (False,))
    assert bus.menu("AboutToShowGroup", [0]) == ("aiai", ([], []))


def test_the_menu_properties_say_version_3():
    bus, _ = make()
    _, (props,) = bus.menu("GetAll", MENU_INTERFACE, interface=PROPERTIES)
    assert props["Version"] == ("u", 3) and props["Status"] == ("s", "normal")


def test_the_menu_path_and_item_is_menu_follow_the_menu_and_on_activate():
    bus, _ = make(menu=[Item("a")])
    assert bus.prop("Menu") == ("o", "/MenuBar") and bus.prop("ItemIsMenu") == ("b", True)  # no on_activate: the primary click opens the menu
    bus, _ = make(menu=[Item("a")], on_activate=lambda x, y: None)
    assert bus.prop("ItemIsMenu") == ("b", False)


def test_a_wrong_entry_and_an_unknown_action_are_refused_where_the_menu_is_made():
    with pytest.raises(TypeError, match="Item, Separator"):
        make(menu=[42])
    with pytest.raises(TypeError):
        make(menu=["Open"])
    with pytest.raises(ValueError, match="ActionItem"):
        make(menu=[ActionItem("quit")])  # no action table
    with pytest.raises(KeyError, match="quit"):
        make(menu=[ActionItem("quit")], actions=ActionTable())
    with pytest.raises(ValueError, match="key chord"):
        make(menu=[Item("a", shortcut="Ctrl+")])


def test_set_menu_bumps_the_revision_and_announces_it():
    bus, tray = make(menu=[Item("a")])
    tray.set_menu([Item("b"), Item("c")])
    revision, root = bus.layout()
    assert revision == 2 and labels(root) == ["b", "c"]
    assert bus.named("LayoutUpdated") == [(MENU_PATH, MENU_INTERFACE, "LayoutUpdated", "ui", (2, 0))]
    tray.set_menu([Item("d")])
    assert bus.layout()[0] == 3 and bus.named("LayoutUpdated")[-1][4] == (3, 0)
    assert not bus.named("PropertiesChanged")  # the menu stayed a menu


def test_a_menu_that_appears_or_goes_away_changes_menu_and_item_is_menu():
    bus, tray = make()
    tray.set_menu([Item("a")])
    changed = bus.named("PropertiesChanged")[-1]
    assert changed[:3] == (ITEM_PATH, PROPERTIES, "PropertiesChanged") and changed[3] == "sa{sv}as"
    assert changed[4] == (ITEM_INTERFACE, {"Menu": ("o", "/MenuBar"), "ItemIsMenu": ("b", True)}, [])
    tray.set_menu([])
    assert bus.named("PropertiesChanged")[-1][4][1] == {"Menu": ("o", "/NO_DBUSMENU"), "ItemIsMenu": ("b", False)}


# --- actions in the menu ---------------------------------------------------------------------------------------------------------------------------


@pytest.fixture
def table():
    actions = ActionTable()
    actions.add(name="quit", label="Quit", shortcut="Ctrl+Q", icon="application-exit", handler=lambda: calls.append("quit"))
    actions.add(name="mute", label="Mute", checked=False, handler=lambda on: calls.append(("mute", on)))
    calls.clear()
    return actions


calls = []


def test_an_action_item_reads_label_enabled_checked_icon_and_shortcut(table):
    bus, _ = make(menu=[ActionItem("quit"), ActionItem("mute")], actions=table)
    quit_, mute = children(bus.layout()[1])
    assert quit_[1]["label"] == ("s", "Quit") and quit_[1]["icon-name"] == ("s", "application-exit") and quit_[1]["shortcut"] == ("aas", [["Control", "Q"]])
    assert mute[1]["toggle-type"] == ("s", "checkmark") and mute[1]["toggle-state"] == ("i", 0)


def test_the_menu_follows_the_actions_signals(table):
    bus, _ = make(menu=[ActionItem("quit"), ActionItem("mute")], actions=table)
    ids = [child[0] for child in children(bus.layout()[1])]
    table.get("quit").label.set("Quit now")
    revision, root = bus.layout()
    assert revision == 2 and labels(root) == ["Quit now", "Mute"]
    assert bus.named("LayoutUpdated")[-1][4] == (2, 0)
    table.enable("quit", False)
    assert children(bus.layout()[1])[0][1]["enabled"] == ("b", False)
    table.set_checked("mute", True)
    revision, root = bus.layout()
    assert children(root)[1][1]["toggle-state"] == ("i", 1) and revision == 4
    assert [child[0] for child in children(root)] == ids  # the entries keep their ids


def test_a_replaced_menu_stops_following_the_old_actions(table):
    bus, tray = make(menu=[ActionItem("quit")], actions=table)
    tray.set_menu([Item("plain")])
    count = len(bus.named("LayoutUpdated"))
    table.get("quit").label.set("Something else")
    assert len(bus.named("LayoutUpdated")) == count


def test_choosing_an_action_item_invokes_the_action(table, loop):
    bus, _ = make(loop, menu=[ActionItem("quit"), ActionItem("mute")], actions=table)
    quit_id, mute_id = [child[0] for child in children(bus.layout()[1])]
    bus.menu("Event", quit_id, "clicked", ("i", 0), 1)
    bus.menu("Event", mute_id, "clicked", ("i", 0), 2)
    assert calls == []  # not before the event loop runs it
    loop.pump()
    assert calls == ["quit", ("mute", True)] and table.get("mute").checked.get() is True


def test_a_disabled_action_is_not_invoked(table, loop):
    bus, _ = make(loop, menu=[ActionItem("quit")], actions=table)
    table.enable("quit", False)
    bus.menu("Event", children(bus.layout()[1])[0][0], "clicked", ("i", 0), 1)
    loop.pump()
    assert calls == []


# --- events ----------------------------------------------------------------------------------------------------------------------------------------


def test_a_click_runs_the_handler_once_on_the_event_loop_thread(loop):
    seen = []
    bus, _ = make(loop, menu=[Item("Go", on_click=lambda: seen.append(threading.get_ident()))])
    ident = children(bus.layout()[1])[0][0]
    worker = threading.Thread(target=lambda: bus.menu("Event", ident, "clicked", ("i", 0), 5))  # the connection's thread
    worker.start()
    worker.join()
    assert seen == []
    loop.pump()
    loop.pump()
    assert seen == [threading.get_ident()]


def test_only_a_click_on_an_enabled_item_runs_a_handler(loop):
    seen = []
    bus, _ = make(loop, menu=[Item("A", on_click=lambda: seen.append("a")), Item("B", on_click=lambda: seen.append("b"), enabled=False), Item("C"), "-"])
    a, b, c, rule = [child[0] for child in children(bus.layout()[1])]
    for ident in (a, b, c, rule):
        for kind in ("hovered", "opened", "closed"):
            bus.menu("Event", ident, kind, ("i", 0), 1)
        bus.menu("Event", ident, "clicked", ("i", 0), 1)
    loop.pump()
    assert seen == ["a"]


def test_an_event_for_an_unknown_entry_is_an_error_and_a_group_names_the_unknown(loop):
    seen = []
    bus, _ = make(loop, menu=[Item("A", on_click=lambda: seen.append("a"))])
    a = children(bus.layout()[1])[0][0]
    with pytest.raises(DBusError, match="InvalidArgs"):
        bus.menu("Event", 777, "clicked", ("i", 0), 1)
    assert bus.menu("EventGroup", [(a, "clicked", ("i", 0), 1), (777, "clicked", ("i", 0), 1)]) == ("ai", ([777],))
    loop.pump()
    assert seen == ["a"]


def test_an_old_entrys_id_does_nothing_after_the_menu_was_replaced(loop):
    seen = []
    bus, tray = make(loop, menu=[Item("A", on_click=lambda: seen.append("old"))])
    old = children(bus.layout()[1])[0][0]
    tray.set_menu([Item("B", on_click=lambda: seen.append("new"))])
    with pytest.raises(DBusError):
        bus.menu("Event", old, "clicked", ("i", 0), 1)
    loop.pump()
    assert seen == []


# --- the host's clicks and scrolls -----------------------------------------------------------------------------------------------------------------


def test_activate_secondary_and_scroll_call_the_callbacks_on_the_event_loop(loop):
    seen = []
    bus, _ = make(loop, on_activate=lambda x, y: seen.append(("activate", x, y)), on_secondary=lambda x, y: seen.append(("secondary", x, y)),
                  on_scroll=lambda delta, orientation: seen.append(("scroll", delta, orientation)))
    assert bus.item("Activate", 10, 20) == ("", ()) and bus.item("SecondaryActivate", 3, 4) == ("", ()) and bus.item("Scroll", -120, "Vertical") == ("", ())
    assert seen == []
    loop.pump()
    assert seen == [("activate", 10, 20), ("secondary", 3, 4), ("scroll", -120, "vertical")]


def test_a_click_without_a_callback_and_the_context_menu_are_answered_and_ignored(loop):
    bus, _ = make(loop)
    for member in ("Activate", "SecondaryActivate", "ContextMenu"):
        assert bus.item(member, 1, 2) == ("", ())
    assert bus.item("Scroll", 1, "horizontal") == ("", ())
    loop.pump()


# --- no tray host ----------------------------------------------------------------------------------------------------------------------------------


def test_without_a_watcher_the_tray_does_nothing_and_one_debug_line_is_logged(debug):
    bus, tray = make(bus=FakeBus(watcher=False), menu=[Item("a")])
    tray.set_icon("b")
    tray.set_title("x")
    tray.set_tooltip("y")
    tray.set_status("passive")
    tray.set_menu([Item("c")])
    assert tray.visible.get() is False
    assert bus.signals == [] and bus.owned == [] and bus.objects == {}
    assert not [c for c in bus.calls if c[3] == "RegisterStatusNotifierItem"]
    assert len([line for line in debug if "tray" in line]) == 1 and any(WATCHER in line for line in debug)
    tray.close()


def test_a_bus_that_is_not_there_is_the_same(debug):
    class Down(FakeBus):
        def call(self, *args):
            raise ServiceUnavailable("no session bus")

        def watch_name(self, name, callback):
            raise ServiceUnavailable("no session bus")

    bus, tray = make(bus=Down())
    tray.set_icon("x")
    assert tray.visible.get() is False and bus.closed and any("no session bus" in line for line in debug)
    tray.close()


def test_a_refused_registration_is_logged_and_never_raised():
    class Refuses(FakeBus):
        def call(self, destination, path, interface, member, signature, args):
            if member == "RegisterStatusNotifierItem":
                raise RuntimeError("InvalidArgs")
            return super().call(destination, path, interface, member, signature, args)

    warnings = []
    handle = logger.add(lambda message: warnings.append(str(message)), level="WARNING", format="{message}")
    try:
        _, tray = make(bus=Refuses())
    finally:
        logger.remove(handle)
    assert tray.visible.get() is False and any("InvalidArgs" in line for line in warnings)


# --- a tray host that comes and goes ---------------------------------------------------------------------------------------------------------------


def test_a_watcher_that_appears_later_gets_the_icon_as_it_is_by_then():
    bus, tray = make(bus=FakeBus(watcher=False), icon="a", menu=[Item("a")])
    assert not bus.closed and tray.visible.get() is False
    tray.set_icon("b")
    bus.change_watcher(":1.9")
    assert bus.registrations()[0][5] == (tray.service,) and len(bus.registrations()) == 1
    assert bus.owned == [tray.service] and set(bus.objects) == {ITEM_PATH, MENU_PATH}
    assert tray.visible.get() is True and bus.prop("IconName")[1] == "b" and labels(bus.layout()[1]) == ["a"]


def test_a_watcher_that_goes_and_comes_back_is_registered_with_again():
    bus, tray = make()
    bus.change_watcher("")
    assert tray.visible.get() is False and bus.released == [tray.service] and bus.objects == {} and not bus.closed
    tray.set_icon("b")
    assert bus.signals == []  # nobody to tell
    bus.change_watcher(":1.9")
    assert tray.visible.get() is True and len(bus.registrations()) == 2 and set(bus.objects) == {ITEM_PATH, MENU_PATH}
    tray.set_title("T")
    assert [signal[2] for signal in bus.signals] == ["NewTitle"]


def test_a_watcher_replaced_in_one_step_is_registered_with_again():
    bus, tray = make()
    bus.change_watcher(":1.9")
    assert len(bus.registrations()) == 2 and bus.released == [tray.service] and tray.visible.get() is True


def test_the_news_of_the_watcher_already_registered_with_does_nothing():
    bus, tray = make()
    bus.change_watcher(bus.owner)  # it appeared between the subscription and the question
    assert len(bus.registrations()) == 1 and bus.released == []
    bus.change_watcher("")
    bus.change_watcher("")
    assert bus.released == [tray.service]


def test_a_refused_registration_leaves_nothing_behind_and_the_next_watcher_is_tried():
    class RefusesOnce(FakeBus):
        def call(self, destination, path, interface, member, signature, args):
            reply = super().call(destination, path, interface, member, signature, args)
            if member == "RegisterStatusNotifierItem" and len(self.registrations()) == 1:
                raise RuntimeError("InvalidArgs")
            return reply

    bus, tray = make(bus=RefusesOnce())
    assert tray.visible.get() is False and bus.released == [tray.service] and bus.objects == {} and not bus.closed
    bus.change_watcher(":1.9")
    assert tray.visible.get() is True and len(bus.registrations()) == 2


def test_a_closed_tray_stops_following_the_watcher():
    bus, tray = make(bus=FakeBus(watcher=False))
    told = bus.watched[WATCHER]
    tray.close()
    assert bus.watched == {} and bus.closed and bus.released == []
    bus.owner, bus.watcher = ":1.9", True
    told(":1.9")  # already on its way when the tray was closed
    assert bus.registrations() == [] and tray.visible.get() is False


def test_a_connection_that_cannot_watch_registers_once_as_before():
    class Plain(FakeBus):
        watch_name = None

    bus, tray = make(bus=Plain(watcher=False))
    assert bus.closed and bus.registrations() == [] and tray.visible.get() is False


def test_background_follows_the_watcher_on_the_worker_thread():
    bus = FakeBus(watcher=False)
    loop = Loop()
    tray = Tray(bus, "My App", post=loop.post, background=True)
    end = time.monotonic() + 5
    while WATCHER not in bus.watched and time.monotonic() < end:
        time.sleep(0.005)
    bus.change_watcher(":1.9")
    while not bus.registrations() and time.monotonic() < end:
        time.sleep(0.005)
    while tray.visible.get() is False and time.monotonic() < end:
        loop.pump()
        time.sleep(0.005)
    assert tray.visible.get() is True
    tray.close()
    while not bus.closed and time.monotonic() < end:
        time.sleep(0.005)
    assert bus.released == [tray.service] and bus.watched == {}


# --- close -----------------------------------------------------------------------------------------------------------------------------------------


def test_close_gives_the_name_back_stops_serving_and_goes_quiet():
    bus, tray = make(menu=[Item("a")])
    tray.close()
    assert bus.released == [tray.service] and set(bus.unexported) == {ITEM_PATH, MENU_PATH} and bus.objects == {} and bus.closed
    assert tray.visible.get() is False
    count = len(bus.signals)
    tray.set_icon("x")
    tray.set_menu([Item("z")])
    tray.close()
    assert len(bus.signals) == count and bus.released == [tray.service]  # a closed tray sends nothing, and closing twice is fine


def test_close_stops_following_the_actions(table):
    bus, tray = make(menu=[ActionItem("quit")], actions=table)
    tray.close()
    count = len(bus.signals)
    table.get("quit").label.set("later")
    assert len(bus.signals) == count


# --- the worker thread and the event-loop thread ---------------------------------------------------------------------------------------------------


def test_background_calls_are_made_in_order_on_one_thread_and_visible_goes_through_post():
    bus = FakeBus()
    loop = Loop()
    threads = set()
    original = bus.call

    def call(*args):
        threads.add(threading.get_ident())
        return original(*args)

    bus.call = call
    tray = Tray(bus, "My App", icon="a", post=loop.post, background=True)
    tray.set_icon("b")
    tray.set_status("passive")
    tray.close()
    end = time.monotonic() + 5
    while not bus.closed and time.monotonic() < end:
        time.sleep(0.005)
    assert [signal[2] for signal in bus.signals] == ["NewIcon", "NewStatus"]
    assert bus.calls[-1][3] == "RegisterStatusNotifierItem" and bus.released == [tray.service] and bus.closed
    assert threading.get_ident() not in threads and len(threads) == 1
    assert tray.visible.get() is False
    loop.pump()  # the registration said "visible" (after the tray was closed, so it says what is true now: not visible)
    assert tray.visible.get() is False


# --- App -------------------------------------------------------------------------------------------------------------------------------------------


def test_app_tray_uses_the_apps_title_and_actions(monkeypatch):
    bus = FakeBus()
    monkeypatch.setattr("tess_ui.tray.JeepneyConnection", lambda: bus)
    app = App(title="Mail")
    app.actions.add(name="quit", label="Quit", handler=lambda: None)
    tray = app.tray("mail", tooltip="hi", menu=[ActionItem("quit")], status="passive")
    end = time.monotonic() + 5
    while not [c for c in bus.calls if c[3] == "RegisterStatusNotifierItem"] and time.monotonic() < end:
        time.sleep(0.005)
    assert bus.prop("Id") == ("s", "Mail") and bus.prop("Title") == ("s", "Mail") and bus.prop("Status")[1] == "Passive"
    assert labels(bus.layout()[1]) == ["Quit"]
    assert app._trays == [tray]
    tray.close()


# --- no jeepney ------------------------------------------------------------------------------------------------------------------------------------


def test_tess_ui_and_the_tray_module_import_without_jeepney():
    env = {key: value for key, value in os.environ.items() if key not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    code = ("import sys; sys.modules['jeepney'] = None; import tess_ui, tess_ui.tray\n"
            "from tess_ui.tray import Item, Tray\n"
            "from tess_ui.notify import ExportingConnection\n"
            "class Bus:\n"
            "    def call(self, *a): return (False,)\n"
            "    def export(self, *a): pass\n"
            "    def unexport(self, *a): pass\n"
            "    def own_name(self, n): return True\n"
            "    def release_name(self, n): pass\n"
            "    def emit(self, *a): pass\n"
            "Tray(Bus(), 'x', menu=[Item('a')]).close()\n")
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr


def test_app_tray_without_jeepney_names_the_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "jeepney", None)
    app = App(title="t")
    with pytest.raises(ImportError, match=r"pip install 'tesserae-ui\[desktop\]'"):
        app.tray("mail")
    assert app._trays == []


# --- jeepney's own encoding (needs the extra) ------------------------------------------------------------------------------------------------------


def served(path, interface, member, signature, body, tray, serial=7):
    """Sends a method call through the real connection's answering code (no socket) and returns the decoded reply."""
    jeepney = pytest.importorskip("jeepney")
    from tess_ui.notify import JeepneyConnection

    connection = JeepneyConnection()
    sent = []
    connection._send = lambda message, wait=False: sent.append(message)
    connection._objects[ITEM_PATH] = (ITEM_INTERFACE, tray_xml(tray, ITEM_PATH), tray._item_call)
    connection._objects[MENU_PATH] = (MENU_INTERFACE, tray_xml(tray, MENU_PATH), tray._menu_call)
    call = jeepney.new_method_call(jeepney.DBusAddress(path, bus_name="org.example.Me", interface=interface), member, signature, body)
    parser = jeepney.Parser()
    parser.add_data(call.serialise(serial=serial))
    connection._answer(parser.get_next_message())
    assert len(sent) == 1
    reply_parser = jeepney.Parser()
    reply_parser.add_data(sent[0].serialise(serial=8))  # every reply encodes
    return reply_parser.get_next_message()


def tray_xml(tray, path):
    from tess_ui.tray import ITEM_XML, MENU_XML

    return ITEM_XML if path == ITEM_PATH else MENU_XML


def test_the_real_connection_encodes_the_layout_with_its_variants():
    pytest.importorskip("jeepney")
    _, tray = make(menu=[Item("Open", checked=True, shortcut="Ctrl+O"), "-", Submenu("More", [Item("Deep")])])
    reply = served(MENU_PATH, MENU_INTERFACE, "GetLayout", "iias", (0, -1, []), tray)
    assert reply.header.message_type.name == "method_return"
    revision, (root_id, root_props, kids) = reply.body
    assert revision == 1 and root_id == 0 and root_props == {"children-display": ("s", "submenu")}
    assert [sig for sig, _ in kids] == ["(ia{sv}av)"] * 3
    open_item = kids[0][1]
    assert open_item[1]["toggle-state"] == ("i", 1) and open_item[1]["shortcut"] == ("aas", [["Control", "O"]])
    assert kids[2][1][2][0][1][1]["label"] == ("s", "Deep")


def test_the_real_connection_encodes_every_property_and_answers_errors_and_introspection():
    pytest.importorskip("jeepney")
    _, tray = make(icon="mail", tooltip="3", icon_pixmap=(1, 1, b"\xff\x01\x02\x03"), menu=[Item("a")])
    reply = served(ITEM_PATH, PROPERTIES, "GetAll", "s", (ITEM_INTERFACE,), tray)
    (props,) = reply.body
    assert props["IconPixmap"] == ("a(iiay)", [(1, 1, b"\xff\x01\x02\x03")]) and props["ToolTip"] == ("(sa(iiay)ss)", ("", [], "", "3"))
    assert props["Menu"] == ("o", "/MenuBar") and props["WindowId"] == ("i", 0) and props["Category"] == ("s", "ApplicationStatus")
    error = served(ITEM_PATH, ITEM_INTERFACE, "Nope", "", (), tray)
    assert error.header.message_type.name == "error"
    introspect = served(ITEM_PATH, "org.freedesktop.DBus.Introspectable", "Introspect", "", (), tray)
    assert "org.kde.StatusNotifierItem" in introspect.body[0]
    unknown = served("/Elsewhere", ITEM_INTERFACE, "Activate", "ii", (1, 2), tray)
    assert unknown.header.message_type.name == "error"
    event = served(MENU_PATH, MENU_INTERFACE, "Event", "isvu", (0, "opened", ("i", 0), 1), tray)
    assert event.header.message_type.name == "method_return" and event.body == ()


def test_the_real_connection_encodes_the_signals_a_tray_sends():
    jeepney = pytest.importorskip("jeepney")
    for member, signature, body in (("NewIcon", "", ()), ("NewStatus", "s", ("Passive",)), ("LayoutUpdated", "ui", (2, 0)),
                                    ("PropertiesChanged", "sa{sv}as", (ITEM_INTERFACE, {"Menu": ("o", "/MenuBar"), "ItemIsMenu": ("b", True)}, []))):
        message = jeepney.new_signal(jeepney.DBusAddress(ITEM_PATH, interface=ITEM_INTERFACE), member, signature or None, body)
        message.serialise(serial=1)


class Wire:
    """Stands in for jeepney's blocking connection to the bus: answers the bus daemon's `RequestName` and lets a test put calls to the served objects on it."""

    def __init__(self, jeepney, granted=1):
        self.j = jeepney
        self.granted = granted
        self.outgoing_serial = iter(range(1, 1000))
        self.sent = []
        self.incoming = queue.SimpleQueue()
        self.closed = False

    def send(self, message, serial=None):
        j = self.j
        self.sent.append((message, serial))
        fields = message.header.fields
        if message.header.message_type == j.MessageType.method_call and fields.get(j.HeaderFields.destination) == "org.freedesktop.DBus":
            message.header.serial = serial
            if fields[j.HeaderFields.member] == "RequestName":
                self.incoming.put(j.new_method_return(message, "u", (self.granted,)))
            else:
                self.incoming.put(j.new_method_return(message))

    def receive(self, timeout=None):
        try:
            return self.incoming.get(timeout=0.05)
        except queue.Empty:
            raise TimeoutError from None

    def close(self):
        self.closed = True

    def call(self, path, interface, member, signature, body, serial):
        j = self.j
        message = j.new_method_call(j.DBusAddress(path, bus_name="org.example.Me", interface=interface), member, signature, body)
        message.header.serial = serial
        self.incoming.put(message)

    def wait_for(self, count):
        end = time.monotonic() + 5
        while len(self.sent) < count and time.monotonic() < end:
            time.sleep(0.005)
        assert len(self.sent) >= count


def real_connection(granted=1):
    jeepney = pytest.importorskip("jeepney")
    from tess_ui.notify import JeepneyConnection

    wire = Wire(jeepney, granted)
    connection = JeepneyConnection()
    connection._open = lambda bus: wire
    return connection, wire


@pytest.mark.parametrize("granted, owned", [(1, True), (4, True), (3, False), (2, False)])
def test_the_real_connection_owns_a_name_when_the_bus_grants_it(granted, owned):
    connection, wire = real_connection(granted)
    assert connection.own_name("org.kde.StatusNotifierItem-1-1") is owned
    request = wire.sent[0][0]
    assert request.header.fields[connection._j.HeaderFields.member] == "RequestName" and request.body == ("org.kde.StatusNotifierItem-1-1", 4)
    connection.close()
    assert wire.closed


def test_the_real_connection_serves_an_exported_object_and_sends_signals():
    connection, wire = real_connection()
    seen = []
    connection.export("/StatusNotifierItem", "org.example.Item", "<node/>", lambda interface, member, args: (seen.append((interface, member, args)), ("s", ("hello",)))[1])
    wire.call("/StatusNotifierItem", "org.example.Item", "Ask", "i", (5,), serial=41)
    wire.wait_for(1)
    reply, _ = wire.sent[0]
    j = connection._j
    assert reply.header.message_type == j.MessageType.method_return and reply.header.fields[j.HeaderFields.reply_serial] == 41 and reply.body == ("hello",)
    assert seen == [("org.example.Item", "Ask", (5,))]
    connection.emit("/StatusNotifierItem", "org.example.Item", "Changed", "s", ("x",))
    signal, _ = wire.sent[1]
    assert signal.header.message_type == j.MessageType.signal and signal.header.fields[j.HeaderFields.member] == "Changed" and signal.body == ("x",)
    connection.unexport("/StatusNotifierItem")
    wire.call("/StatusNotifierItem", "org.example.Item", "Ask", "i", (5,), serial=42)
    wire.wait_for(3)
    assert wire.sent[2][0].header.message_type == j.MessageType.error and len(seen) == 1
    connection.close()


def test_the_real_connection_watches_a_name():
    connection, wire = real_connection()
    j = connection._j
    seen = []
    stop = connection.watch_name(WATCHER, seen.append)
    rule = wire.sent[0][0]
    assert rule.header.fields[j.HeaderFields.member] == "AddMatch"
    assert "member='NameOwnerChanged'" in rule.body[0] and f"arg0='{WATCHER}'" in rule.body[0]
    daemon = j.DBusAddress("/org/freedesktop/DBus", interface="org.freedesktop.DBus")
    for name, owner in (("org.example.Other", ":1.2"), (WATCHER, ":1.3"), (WATCHER, "")):
        wire.incoming.put(j.new_signal(daemon, "NameOwnerChanged", "sss", (name, "", owner)))
    end = time.monotonic() + 5
    while len(seen) < 2 and time.monotonic() < end:
        time.sleep(0.005)
    assert seen == [":1.3", ""]
    stop()
    assert connection._watchers == {}
    connection.close()


def test_a_call_that_wants_no_reply_gets_none_and_a_failing_handler_answers_with_an_error():
    connection, wire = real_connection()
    j = connection._j

    def handler(interface, member, args):
        raise RuntimeError("boom")

    connection.export("/p", "org.example.Item", "<node/>", handler)
    wire.call("/p", "org.example.Item", "Ask", "", (), serial=1)
    wire.wait_for(1)
    assert wire.sent[0][0].header.message_type == j.MessageType.error and "boom" in wire.sent[0][0].body[0]
    quiet = j.new_method_call(j.DBusAddress("/p", bus_name="org.example.Me", interface="org.example.Item"), "Ask")
    quiet.header.flags = j.MessageFlag.no_reply_expected
    quiet.header.serial = 2
    wire.incoming.put(quiet)
    wire.call("/p", "org.example.Item", "Ask", "", (), serial=3)
    wire.wait_for(2)
    assert len(wire.sent) == 2 and wire.sent[1][0].header.fields[j.HeaderFields.reply_serial] == 3  # nothing was sent for the call in between
    connection.close()
