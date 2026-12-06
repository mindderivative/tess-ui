"""Opening a group of the Properties ("Common to every module", 37 rows) was slow (owner: 1 to 2 s, CPU up): every control of the rows and every measured size wrote its
bound names in a batch of its own, and the view was reconciled after each one (41 times for one toggle, each a walk of the whole form). Now the writes of one turn are one batch."""

import re
import shutil
import time

import pytest
from test_shell_config_form_window import FormWindow
from test_shell_config_window import CONFIG

GROUP = "Common to every module"


@pytest.fixture
def w(tmp_path, schema):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    window = FormWindow(folder, tmp_path, schema)
    window.open()
    window.select("Clock  Clock")
    return window


def _open(w):
    return any(i["id"] == f"g:{GROUP}" and i["open"] for i in w.vm.form_items.get())


def test_a_closed_group_builds_none_of_its_rows_and_opening_it_syncs_the_view_a_few_times_not_once_per_row(w, monkeypatch):
    rows_closed = len(w.vm.form_items.get())
    assert not _open(w)
    syncs = []
    view_class = type(w.built.view)
    original = view_class.reconcile
    monkeypatch.setattr(view_class, "reconcile", lambda self, *a, **k: (syncs.append(1), original(self, *a, **k))[1])
    started = time.perf_counter()
    w.vm.form_group(GROUP)
    w.settle(6)
    elapsed = time.perf_counter() - started
    assert _open(w) and len(w.vm.form_items.get()) > rows_closed + 20, "the 37 rows are there when it is open"
    assert len(syncs) <= 14, f"one toggle reconciled the view {len(syncs)} times (it was 41 for one build of all rows: now a few for each step of the reveal)"
    assert elapsed < 10.0, f"a coarse bound (a loaded machine is slower than this one): opening the group took {elapsed:.2f} s"
    syncs.clear()
    w.vm.form_group(GROUP)
    w.settle(6)
    assert not _open(w) and len(syncs) <= 4, f"closing reconciled the view {len(syncs)} times"


def test_a_long_group_is_built_in_steps_not_in_one_turn(w):
    """Opening a group of more than 20 rows built them in one turn (about 0.4 s of one frame): the first rows are built at once and the rest in steps of ten, a frame apart. The form
    ends with every row, and a group closed while it is being revealed is closed."""
    before = len(w.vm.form_items.get())
    w.vm.form_group(GROUP)
    first = len(w.vm.form_items.get()) - before
    assert 0 < first <= 10, f"{first} rows at once"
    w.window.advance(16)
    second = len(w.vm.form_items.get()) - before
    w.settle(8)
    full = len(w.vm.form_items.get()) - before
    assert first < second < full and full > 20, "a step added rows, not all of them"
    w.vm.form_group(GROUP)
    w.settle(2)
    w.vm.form_group(GROUP)
    w.settle(8)
    assert len(w.vm.form_items.get()) - before == full
    w.vm.form_group(GROUP)
    w.vm.form_group(GROUP)
    w.vm.form_group(GROUP)  # closed again while the third opening is being revealed
    w.settle(8)
    assert not _open(w) and len(w.vm.form_items.get()) == before


def _where(w):
    """The focused nodes, without the build number of a row (a row built again has a new one)."""
    return [re.sub(r"#\d+", "#", f) for f in w.focused()]


def _where_of(node_id):
    return re.sub(r"#\d+", "#", node_id)


def _header(w):
    return next(i for i in w.built.view.handle.composition.walk() if i.name == "group_header" and f"g:{GROUP}" in i.id)


def test_rows_that_appear_in_steps_do_not_take_the_focus_and_tab_goes_on_into_them(w):
    header = _header(w)
    w.built.view.node(header.id).focus()
    w.settle(2)
    assert _where(w) == [_where_of(header.id)]
    w.vm.form_group(GROUP)
    w.window.advance(16)
    assert _where(w) == [_where_of(header.id)], "the first rows are built: the focus stays where the person put it"
    w.settle(8)
    assert _where(w) == [_where_of(header.id)], "so do the rows that come later"
    w.key("tab")
    assert w.focused() and _where(w) != [_where_of(header.id)] and "form_item[" in w.focused()[0], "Tab goes from the header into the first row"


def test_closing_a_group_while_its_rows_are_still_coming_leaves_the_focus_on_its_header(w):
    header = _header(w)
    w.built.view.node(header.id).focus()
    w.vm.form_group(GROUP)
    w.window.advance(16)
    w.vm.form_group(GROUP)
    w.settle(8)
    assert _where(w) == [_where_of(header.id)] and not _open(w)
