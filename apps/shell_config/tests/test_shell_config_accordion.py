"""Opening a group of the Properties ("Common to every module", 37 rows) was slow (owner: 1 to 2 s, CPU up): every control of the rows and every measured size wrote its
bound names in a batch of its own, and the view was reconciled after each one (41 times for one toggle, each a walk of the whole form). Now the writes of one turn are one batch."""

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
    assert len(syncs) <= 8, f"one toggle reconciled the view {len(syncs)} times (it was 41: a batch per control and per measured size)"
    assert elapsed < 10.0, f"a coarse bound (a loaded machine is slower than this one): opening the group took {elapsed:.2f} s"
    syncs.clear()
    w.vm.form_group(GROUP)
    w.settle(6)
    assert not _open(w) and len(syncs) <= 4, f"closing reconciled the view {len(syncs)} times"
