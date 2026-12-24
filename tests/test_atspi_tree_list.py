"""The Tree and the selectable lists as a screen reader reads them: the AT-SPI conformance of `Tree`, `list_(selectable=...)`, the
Autocomplete's active row and the Description of a tooltip that turns blank, read from the REAL accessibility tree over a private AT-SPI bus. The machine plays the screen reader.

A small tess-ui app (`tests/atspi_app.py`, one scenario per test group) runs as a child process on a private headless sway
(`tests/sway.py`). Its tree is published on a private AT-SPI bus (`tests/atspi_env.py`: two throwaway dbus-daemons, a stand-in
`org.a11y.Bus`, the real `at-spi2-registryd`); `busctl` makes the calls a screen reader makes (`GetChildren`, `GetRole`, `GetState`,
`GetAttributes`) and records the `StateChanged` and `Announcement` signals. Keys come from `wtype`, a virtual keyboard. Nothing here
reaches the person's session or the real accessibility bus. What this proves is the AT-SPI contract, NOT Orca's speech.

How the toolkit's nodes become AT-SPI (AccessKit's `accesskit_atspi_common` 0.20, which the engine uses; the numbers are `ATSPI_ROLE_*` and
`ATSPI_STATE_*`):

- role `tree` is TREE (65), `treeitem` TREE_ITEM (91), `listbox` LIST_BOX (98), `option` LIST_ITEM (32), `combobox` COMBO_BOX (11),
  `textbox` ENTRY (79);
- `selected` is SELECTABLE (22) with SELECTED (23) when true; `selection_mode: multiple` is MULTISELECTABLE (18);
- `pos_in_set` is the object attribute `posinset` (one-based); `set_size` is read by `setsize` from the nearest ANCESTOR that has one (a
  row's own is not read);
- the engine's `active_descendant` of a field moves FOCUSED (12) to the row while the keyboard stays in the field; the signal
  `ActiveDescendantChanged` is sent for a window only, never for a row.

The spec points the toolkit does not meet are `xfail(strict=True)` tests with the precise reason; each one passes the day the gap is closed
(and then fails, strictly, so the mark is taken off). The ones this file knows are: the tree's `level`, `setsize` and expanded state (AC-TRE-10, ADR-0028)
and the Autocomplete's result count (AC-ACP-9). It needs `sway`, `wtype`, `dbus-daemon`, `busctl`, `at-spi2-registryd` and `dbus-fast`, and skips cleanly
without them."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import atspi_env
import pytest
from sway import PrivateSway, SwayUnavailable

MISSING = [name for name in ("sway", "swaymsg", "wtype", "dbus-daemon", "busctl") if shutil.which(name) is None]
pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("linux"), reason="AT-SPI is Linux's accessibility bus"),
    pytest.mark.skipif(bool(MISSING), reason=f"needs {', '.join(MISSING)}"),
    pytest.mark.skipif(not atspi_env.available(), reason="no private AT-SPI environment (dbus-fast, dbus-daemon, busctl, at-spi2-registryd)"),
    pytest.mark.skipif(importlib.util.find_spec("tess_dl") is None, reason="the app's views are TDL files (tess_dl)"),
]

# AT-SPI roles (ATSPI_ROLE_*)
COMBO_BOX, LIST_ITEM, BUTTON, TREE, ENTRY, TREE_ITEM, LIST_BOX = 11, 32, 43, 65, 79, 91, 98
# AT-SPI states (ATSPI_STATE_*)
COLLAPSED, EXPANDABLE, EXPANDED, FOCUSED, MULTISELECTABLE, SELECTABLE, SELECTED = 5, 9, 10, 12, 18, 22, 23
ROOT = ("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root")
APP_DIR = Path(__file__).resolve().parent
LEAVES = {TREE_ITEM, LIST_ITEM}  # a row's own parts are of no interest: the walk does not go below one

TREE_ROWS = ["Documents", "Letter", "Reports", "Pictures", "Readme"]
TREE_OPEN = ["Documents", "Letter", "Reports", "Q1", "Q2", "Pictures", "Readme"]
FILES = ["Apple", "Banana", "Blueberry", "Cherry"]
COLORS = ["Red", "Green", "Blue"]
FRUIT = ["Apple", "Avocado", "Banana", "Cherry", "Date", "Elder", "Fig", "Grape"]


class Node(NamedTuple):
    depth: int
    role: int | None
    name: str | None
    dest: str
    path: str


@dataclass
class Row:
    """One row (or box) as a reader finds it: its name, depth, state numbers and object attributes."""

    name: str
    depth: int
    states: set[int]
    attrs: dict[str, str]
    dest: str
    path: str


@dataclass
class Reader:
    """The screen reader's view of the app on the private AT-SPI bus."""

    env: atspi_env.AtspiEnvironment
    names: dict[str, str] = field(default_factory=dict)  # object path -> name, kept to read the signals later
    alias: dict[str, str] = field(default_factory=dict)  # object path -> a name that wins (two nodes can share a label)

    def app(self) -> tuple[str, str] | None:
        apps = self.env.children(*ROOT)
        return apps[0] if apps else None

    def walk(self, dest: str, path: str, depth: int = 0, limit: int = 12) -> list[Node]:
        node = Node(depth, self.env.role(dest, path), self.env.name(dest, path), dest, path)
        if node.name:
            self.names[path] = node.name
        found = [node]
        if depth < limit and node.role not in LEAVES:
            for child_dest, child_path in self.env.children(dest, path):
                found += self.walk(child_dest, child_path, depth + 1, limit)
        return found

    def nodes(self) -> list[Node]:
        app = self.app()
        return self.walk(*app) if app else []

    def row(self, node: Node) -> Row:
        return Row(node.name or "", node.depth, self.env.states(node.dest, node.path), self.env.attributes(node.dest, node.path), node.dest, node.path)

    def rows(self, role: int, within: tuple[int, str] | None = None) -> list[Row]:
        """Every node of `role` in the app (in tree order), or only those inside the node of role and name `within`."""
        found = self.nodes()
        if within is not None:
            start = next((i for i, n in enumerate(found) if (n.role, n.name) == within), None)
            if start is None:
                return []
            inside: list[Node] = []
            for n in found[start + 1 :]:
                if n.depth <= found[start].depth:
                    break
                inside.append(n)
            found = inside
        return [self.row(n) for n in found if n.role == role]

    def box(self, role: int, name: str) -> Row | None:
        """The one node of `role` and `name`, or `None`."""
        for n in self.nodes():
            if (n.role, n.name) == (role, name):
                return self.row(n)
        return None

    def depth_of(self, role: int, name: str) -> int | None:
        return next((n.depth for n in self.nodes() if (n.role, n.name) == (role, name)), None)

    def events(self, lines: list[str]) -> list[tuple[str, str, int]]:
        """`(object name, state, 1 or 0)` of each `StateChanged` signal, in the order they came."""
        names = {**self.names, **self.alias}
        out = []
        for line in lines:
            try:
                message = json.loads(line)
                state, on = message["payload"]["data"][0], message["payload"]["data"][1]
            except (ValueError, KeyError, IndexError, TypeError):
                continue
            out.append((names.get(message["path"], message["path"][-8:]), state, on))
        return out


def named(rows: list[Row]) -> list[str]:
    return [r.name for r in rows]


def with_state(rows: list[Row], state: int) -> list[str]:
    return [r.name for r in rows if state in r.states]


def in_order(events: list[tuple[str, str, int]], groups: list[set[tuple[str, str, int]]]) -> bool:
    """Whether every group comes, in order, after the one before: the signals of one group may arrive in either order (the two sides of
    one move), the groups may not."""
    position = 0
    for group in groups:
        found = []
        for want in group:
            at = next((i for i in range(position, len(events)) if events[i] == want), None)
            if at is None:
                return False
            found.append(at)
        position = max(found) + 1
    return True


class Live:
    """A private sway, a private AT-SPI bus and the app of one scenario running on them."""

    def __init__(self, scenario: str, folder: Path) -> None:
        self.sway = PrivateSway()
        try:
            self.sway.start()
        except SwayUnavailable as exc:
            pytest.skip(str(exc))
        self.env = atspi_env.AtspiEnvironment()
        self.reader = Reader(self.env)
        self.lines: list[str] = []
        self.holder: subprocess.Popen[bytes] | None = None
        self.child: subprocess.Popen[str] | None = None
        try:
            self.states = self.env.monitor("StateChanged")
            self.said = self.env.monitor("Announcement")
            self.active = self.env.monitor("ActiveDescendantChanged")
            # a virtual keyboard that stays: the seat has a keyboard (and the window the focus with it) only while one exists, and it
            # loses it each time the short-lived `wtype` of `keys` exits
            self.holder = subprocess.Popen(["wtype", "-k", "F24", "-s", "300000"], env=dict(self.sway.env))
            time.sleep(1.0)  # the compositor has a keyboard before the window appears
            root = folder / scenario
            root.mkdir()
            self.child = subprocess.Popen(
                [sys.executable, str(APP_DIR / "atspi_app.py"), scenario, str(root)],
                env={**self.sway.env, **self.env.env()},
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(root),
            )
            threading.Thread(target=self._read, daemon=True).start()
        except BaseException:
            self.close()
            raise

    def _read(self) -> None:
        assert self.child is not None and self.child.stdout is not None
        for line in self.child.stdout:
            self.lines.append(line)

    def log(self) -> str:
        return "".join(self.lines)[-3000:]

    def until(self, predicate: Callable[[], object], what: str, timeout: float = 25) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            assert self.child is not None
            if self.child.poll() is not None:
                pytest.fail(f"the app exited with {self.child.returncode} while waiting for: {what}\n{self.log()}")
            if predicate():
                return
            time.sleep(0.1)
        pytest.fail(f"never saw: {what}\nthe app's output so far:\n{self.log()}")

    def waited(self, predicate: Callable[[], object], timeout: float) -> bool:
        """Like `until`, but says whether it happened."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(0.1)
        return False

    def start_reading(self) -> None:
        """What turning a screen reader on does: the app starts publishing its tree. Said again (off, on) if it was not listening yet."""
        self.until(lambda: any('"ready"' in line for line in self.lines), "the app's ready line")
        for _ in range(3):
            self.env.enable()
            if self.waited(self.reader.app, 8):
                return
            self.env.enable(False)
        pytest.fail(f"the app never published its accessibility tree\n{self.log()}")

    def keys(self, *args: str) -> None:
        """Type with a virtual keyboard on the private compositor (`-s 300`: a fresh virtual keyboard sends its keymap first, and a key sent
        at once is lost)."""
        env = dict(self.sway.env)
        assert env["WAYLAND_DISPLAY"] == self.sway.display and self.sway.display
        subprocess.run(["wtype", "-s", "300", *args], env=env, timeout=20, check=True)

    def close(self) -> None:
        for process in (self.child, self.holder):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        self.env.close()
        self.sway.stop()


def run(scenario: str, folder: Path, script: Callable[[Live, SimpleNamespace], None]) -> Iterator[SimpleNamespace]:
    live = Live(scenario, folder)
    rec = SimpleNamespace()
    try:
        script(live, rec)
        time.sleep(1.5)  # the debounce of an announcement (300 ms) and the last signals
        rec.events = live.reader.events(live.states.lines())
        rec.spoken = live.said.announcements()
        rec.active = []
        for line in live.active.lines():
            try:
                rec.active.append(json.loads(line)["path"])
            except (ValueError, KeyError, TypeError):
                continue
        yield rec
    finally:
        live.close()


# -- the Tree ------------------------------------------------------------------------------------------------------------------


def tree_script(live: Live, rec: SimpleNamespace) -> None:
    reader = live.reader
    live.start_reading()

    def rows():
        return reader.rows(TREE_ITEM, within=(TREE, "Files"))

    live.until(lambda: named(rows()) == TREE_ROWS, "the five rows of the tree Files")
    live.until(lambda: with_state(rows(), FOCUSED) == ["Letter"], "the chosen row holding the focus (so the window has the keyboard)")
    rec.tree = reader.box(TREE, "Files")
    rec.tree_depth = reader.depth_of(TREE, "Files")
    rec.start = rows()
    rec.start_said = [reader.env.description(r.dest, r.path) for r in rec.start]
    live.keys("-k", "Down")
    live.until(lambda: with_state(rows(), FOCUSED) == ["Reports"], "Down moves the focus to Reports")
    live.keys("-k", "Right")
    live.until(lambda: named(rows()) == TREE_OPEN, "Right opens Reports: its children follow it")
    rec.opened = rows()
    live.keys("-k", "Left")
    live.until(lambda: named(rows()) == TREE_ROWS, "Left closes Reports again")
    rec.closed = rows()
    live.keys("-k", "Down")
    live.until(lambda: with_state(rows(), FOCUSED) == ["Pictures"], "Down moves the focus to Pictures")
    live.keys("-k", "Return")
    live.until(lambda: with_state(rows(), SELECTED) == ["Pictures"] and "Holiday" in named(rows()), "Enter chooses Pictures and opens it")
    rec.chosen = rows()


@pytest.fixture(scope="module")
def tree_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SimpleNamespace]:
    yield from run("tree", tmp_path_factory.mktemp("atspi-tree"), tree_script)


def test_the_tree_is_a_tree_with_the_name_the_app_gave_it(tree_run: SimpleNamespace) -> None:
    assert tree_run.tree is not None and tree_run.tree.name == "Files"  # AC-TRE-01: the pane's label, not the word Tree


def test_the_rows_are_tree_items_that_are_all_direct_children_of_the_tree_in_tree_order(tree_run: SimpleNamespace) -> None:
    # `Reader.rows` found them by role TREE_ITEM below the tree; none is below another (the walk stops at a row), so a group wrapper or a nested
    # tree would show up as rows missing here or at another depth
    assert named(tree_run.start) == TREE_ROWS
    assert {r.depth for r in tree_run.start} == {tree_run.start[0].depth} and tree_run.start[0].depth > tree_run.tree_depth
    assert named(tree_run.opened) == TREE_OPEN  # the children of an open branch follow it, in tree order (ADR-0028)
    assert {r.depth for r in tree_run.opened} == {tree_run.start[0].depth}


def test_each_row_says_its_position_among_its_siblings(tree_run: SimpleNamespace) -> None:
    # AT-SPI's `posinset` is one-based and counts the row's own sibling set: Letter and Reports are 1 and 2 of Documents' children
    assert [r.attrs.get("posinset") for r in tree_run.start] == ["1", "1", "2", "2", "3"]
    assert [(r.name, r.attrs.get("posinset")) for r in tree_run.opened if r.name in ("Q1", "Q2")] == [("Q1", "1"), ("Q2", "2")]
    assert [(r.name, r.attrs.get("posinset")) for r in tree_run.chosen if r.name == "Holiday"] == [("Holiday", "1")]


def test_each_row_is_described_by_its_place_among_all_the_rows(tree_run: SimpleNamespace) -> None:
    # `Row_Position: true`: AT-SPI's `Description`, apart from the name and from the sibling `posinset`
    assert tree_run.start_said == [f"Row {k} of 5" for k in range(1, 6)]


def test_every_row_is_selectable_and_only_the_chosen_one_is_selected(tree_run: SimpleNamespace) -> None:
    assert with_state(tree_run.start, SELECTABLE) == TREE_ROWS  # AC-TRE-09: a selectable row says selected, true or false
    assert with_state(tree_run.start, SELECTED) == ["Letter"]
    assert with_state(tree_run.chosen, SELECTED) == ["Pictures"]


def test_the_keyboard_focus_is_the_focused_state_of_one_row_that_moves_with_the_arrows(tree_run: SimpleNamespace) -> None:
    assert with_state(tree_run.start, FOCUSED) == ["Letter"]
    assert with_state(tree_run.opened, FOCUSED) == ["Reports"]  # Right opened it and kept the focus (AC-TRE-04)
    assert with_state(tree_run.closed, FOCUSED) == ["Reports"]  # Left closed it and kept the focus (AC-TRE-14)
    assert with_state(tree_run.chosen, FOCUSED) == ["Pictures"]


def test_closing_a_branch_takes_its_children_out_of_the_tree(tree_run: SimpleNamespace) -> None:
    assert named(tree_run.closed) == TREE_ROWS  # AC-TRE-10: the children of a closed branch are not in the tree
    assert "Holiday" in named(tree_run.chosen) and named(tree_run.chosen) == ["Documents", "Letter", "Reports", "Pictures", "Holiday", "Readme"]


def test_the_state_changes_are_signalled_in_the_order_they_happened(tree_run: SimpleNamespace) -> None:
    assert in_order(
        tree_run.events,
        [
            {("Letter", "focused", 0), ("Reports", "focused", 1)},  # Down
            {("Reports", "focused", 0), ("Pictures", "focused", 1)},  # Down again
            {("Letter", "selected", 0), ("Pictures", "selected", 1)},  # Enter chooses Pictures
        ],
    ), tree_run.events


def test_opening_and_closing_and_choosing_make_no_announcement(tree_run: SimpleNamespace) -> None:
    assert tree_run.spoken == [], tree_run.spoken  # Tree spec: they are property changes of the node; no extra announcement is made


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="AC-TRE-10 / ADR-0028: aria-level. AccessKit's atspi adapter (accesskit_atspi_common 0.20) sends no hierarchical level: the row's `level` "
    "is in the engine's tree but there is no AT-SPI `level` attribute, so a screen reader cannot say a row's depth",
)
def test_gap_each_row_says_its_level(tree_run: SimpleNamespace) -> None:
    assert [r.attrs.get("level") for r in tree_run.start] == ["1", "2", "2", "1", "1"], [r.attrs for r in tree_run.start]


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="AC-TRE-10 / ADR-0028: aria-setsize per sibling set. The toolkit sets `set_size` on each row (3, 2, 2, 3, 3), but AccessKit's atspi adapter reads "
    "`setsize` from the nearest ANCESTOR that has one (the tree has none), never from the row: the attribute is missing",
)
def test_gap_each_row_says_the_size_of_its_sibling_set(tree_run: SimpleNamespace) -> None:
    assert [r.attrs.get("setsize") for r in tree_run.start] == ["3", "2", "2", "3", "3"], [r.attrs for r in tree_run.start]


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="AC-TRE-10: aria-expanded on branches only. The engine's `expanded` has no AT-SPI state in accesskit_atspi_common 0.20 (no EXPANDABLE, "
    "EXPANDED or COLLAPSED), so a branch does not say whether it is open",
)
def test_gap_a_branch_says_whether_it_is_open_and_a_leaf_says_nothing(tree_run: SimpleNamespace) -> None:
    by_name = {r.name: r.states for r in tree_run.start}
    assert EXPANDABLE in by_name["Documents"] and EXPANDED in by_name["Documents"], by_name["Documents"]
    assert EXPANDABLE in by_name["Reports"] and EXPANDED not in by_name["Reports"], by_name["Reports"]
    assert not by_name["Letter"] & {EXPANDABLE, EXPANDED, COLLAPSED}, by_name["Letter"]


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Tree spec, Accessibility: expanding and collapsing are exposed as property changes of the node. There is no AT-SPI expanded state, so "
    "no `StateChanged` for `expanded` is sent when Reports opens or closes",
)
def test_gap_opening_and_closing_a_branch_sends_state_changed_expanded(tree_run: SimpleNamespace) -> None:
    assert in_order(tree_run.events, [{("Reports", "expanded", 1)}, {("Reports", "expanded", 0)}]), tree_run.events


# -- the selectable lists ------------------------------------------------------------------------------------------------------


def lists_script(live: Live, rec: SimpleNamespace) -> None:
    reader = live.reader
    live.start_reading()

    def files():
        return reader.rows(LIST_ITEM, within=(LIST_BOX, "Files"))
    def colors():
        return reader.rows(LIST_ITEM, within=(LIST_BOX, "Colors"))

    live.until(lambda: named(files()) == FILES and named(colors()) == COLORS, "the rows of the lists Files and Colors")
    live.until(lambda: with_state(files(), FOCUSED) == ["Apple"], "the first row holding the focus (so the window has the keyboard)")
    rec.files_box = reader.box(LIST_BOX, "Files")
    rec.colors_box = reader.box(LIST_BOX, "Colors")
    rec.start = files()
    rec.colors = colors()
    live.keys("-k", "Down")
    live.until(lambda: with_state(files(), FOCUSED) == ["Banana"], "Down moves the focus to Banana")
    rec.moved = files()
    live.keys("-k", "space")
    live.until(lambda: with_state(files(), SELECTED) == ["Apple", "Banana", "Blueberry"], "Space chooses Banana")
    rec.chosen = files()
    live.keys("-k", "Down")
    live.until(lambda: with_state(files(), FOCUSED) == ["Blueberry"], "Down moves the focus to Blueberry")
    live.keys("-k", "space")
    live.until(lambda: with_state(files(), SELECTED) == ["Apple", "Banana"], "Space lets Blueberry go")
    rec.released = files()


@pytest.fixture(scope="module")
def lists_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SimpleNamespace]:
    yield from run("lists", tmp_path_factory.mktemp("atspi-lists"), lists_script)


def test_a_selectable_list_is_a_named_list_box_of_options_and_only_a_multiple_one_is_multiselectable(lists_run: SimpleNamespace) -> None:
    assert lists_run.files_box is not None and lists_run.colors_box is not None  # AC-LST-01: role listbox and an accessible name
    assert MULTISELECTABLE in lists_run.files_box.states  # AC-SLT-8
    assert MULTISELECTABLE not in lists_run.colors_box.states
    assert named(lists_run.start) == FILES and named(lists_run.colors) == COLORS  # the rows are options (LIST_ITEM), named


def test_each_option_says_whether_it_is_selected(lists_run: SimpleNamespace) -> None:
    assert with_state(lists_run.start, SELECTABLE) == FILES
    assert with_state(lists_run.start, SELECTED) == ["Apple", "Blueberry"]  # AC-LST-01
    assert with_state(lists_run.colors, SELECTED) == ["Green"]  # a single list: exactly one


def test_the_arrows_move_the_focus_and_choose_nothing(lists_run: SimpleNamespace) -> None:
    assert with_state(lists_run.start, FOCUSED) == ["Apple"]
    assert with_state(lists_run.moved, FOCUSED) == ["Banana"]
    assert with_state(lists_run.moved, SELECTED) == ["Apple", "Blueberry"]


def test_space_toggles_the_row_that_has_the_focus_and_the_focus_stays_there(lists_run: SimpleNamespace) -> None:
    assert with_state(lists_run.chosen, SELECTED) == ["Apple", "Banana", "Blueberry"]
    assert with_state(lists_run.chosen, FOCUSED) == ["Banana"]
    assert with_state(lists_run.released, SELECTED) == ["Apple", "Banana"]
    assert with_state(lists_run.released, FOCUSED) == ["Blueberry"]


def test_the_selected_state_changes_are_signalled_in_the_order_they_happened(lists_run: SimpleNamespace) -> None:
    assert in_order(
        lists_run.events,
        [
            {("Apple", "focused", 0), ("Banana", "focused", 1)},
            {("Banana", "selected", 1)},
            {("Banana", "focused", 0), ("Blueberry", "focused", 1)},
            {("Blueberry", "selected", 0)},
        ],
    ), lists_run.events


def test_the_engine_announces_the_count_of_selected_rows_once_per_change_and_politely(lists_run: SimpleNamespace) -> None:
    texts = [t for t, _ in lists_run.spoken]
    assert texts[-2:] == ["3 selected", "2 selected"], lists_run.spoken  # AC-SLT-9: once, after the quiet period
    assert texts.count("3 selected") == 1 and all(p == 1 for _, p in lists_run.spoken)  # polite


# -- a tooltip that turns blank: the Description a reader reads -----------------------------------------------------------------


def tooltip_script(live: Live, rec: SimpleNamespace) -> None:
    reader = live.reader
    live.start_reading()

    def said(name: str) -> str | None:
        """The AT-SPI Description of the button `name` (`None` while there is no such button)."""
        return next((reader.env.description(n.dest, n.path) for n in reader.nodes() if (n.role, n.name) == (BUTTON, name)), None)

    def heard(name: str, expected: str, what: str) -> None:
        live.until(lambda: said(name) == expected, f"the Description of {name}: {what}")
        getattr(rec, name.lower()).append(said(name))

    live.until(lambda: any(n.name == "Cycle" and FOCUSED in reader.env.states(n.dest, n.path) for n in reader.nodes()), "Cycle holding the focus")
    rec.bound, rec.translated = [], []
    heard("Bound", "Hint", "the words at the start")
    heard("Translated", "Hint", "the words at the start")
    for expected, what in (("", "empty"), ("Hint", "refilled"), ("", "None"), ("Hint", "refilled after None"), ("", "whitespace"), ("Hint", "refilled after whitespace")):
        live.keys("-k", "Return")
        heard("Bound", expected, what)
    live.keys("-k", "Tab")
    live.until(lambda: any(n.name == "Language" and FOCUSED in reader.env.states(n.dest, n.path) for n in reader.nodes()), "Language holding the focus")
    live.keys("-k", "Return")
    heard("Translated", "", "a translation that is blank")
    live.keys("-k", "Return")
    heard("Translated", "Hint", "the translation restored")


@pytest.fixture(scope="module")
def tooltip_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SimpleNamespace]:
    yield from run("tooltip", tmp_path_factory.mktemp("atspi-tooltip"), tooltip_script)


def test_a_tooltip_that_turns_empty_none_or_whitespace_leaves_no_description_and_a_refilled_one_is_read_again(tooltip_run: SimpleNamespace) -> None:
    assert tooltip_run.bound == ["Hint", "", "Hint", "", "Hint", "", "Hint"]


def test_a_tooltip_translated_to_blank_leaves_no_description_and_the_restored_one_is_read_again(tooltip_run: SimpleNamespace) -> None:
    assert tooltip_run.translated == ["Hint", "", "Hint"]


# -- the Autocomplete: the keyboard stays in the field, the active row has the focused state ----------------------------------


def autocomplete_script(live: Live, rec: SimpleNamespace) -> None:
    reader = live.reader
    live.start_reading()

    def options():
        return reader.rows(LIST_ITEM)
    def entry():
        return reader.rows(ENTRY)

    live.until(lambda: len(entry()) == 1, "the field of the Autocomplete")
    live.until(lambda: FOCUSED in entry()[0].states, "the field holding the focus (so the window has the keyboard)")
    reader.alias[entry()[0].path] = "field"  # the field, the box and the list share one label
    rec.combobox = reader.box(COMBO_BOX, "Fruit")
    rec.field_closed = entry()[0]
    rec.options_closed = options()
    live.keys("-k", "Down")
    live.until(lambda: named(options()) == FRUIT, "Down opens the list: its rows are options")
    live.until(lambda: with_state(options(), FOCUSED) == ["Banana"], "the value's row is the active one")
    rec.open = options()
    rec.field_open = entry()[0]
    live.keys("-k", "Down")
    live.until(lambda: with_state(options(), FOCUSED) == ["Cherry"], "Down makes Cherry the active row")
    rec.second = options()
    rec.field_second = entry()[0]
    live.keys("-k", "Escape")
    live.until(lambda: options() == [], "Escape closes the list")
    live.until(lambda: FOCUSED in entry()[0].states, "the field has the focused state again")
    rec.options_after = options()
    rec.field_after = entry()[0]
    # AC-ACP-9, for the gap test: select all, type "av" (one result), and what is announced. Nothing here may fail the run.
    live.keys("-M", "ctrl", "-k", "a", "-m", "ctrl")
    live.keys("av")
    rec.narrowed = live.waited(lambda: named(options()) == ["Avocado"], 10)


@pytest.fixture(scope="module")
def autocomplete_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SimpleNamespace]:
    yield from run("autocomplete", tmp_path_factory.mktemp("atspi-autocomplete"), autocomplete_script)


def test_the_field_is_a_named_combo_box_with_an_entry_and_no_rows_while_the_list_is_closed(autocomplete_run: SimpleNamespace) -> None:
    assert autocomplete_run.combobox is not None  # AC-ACP-8: role combobox
    assert autocomplete_run.field_closed.name == "Fruit" and FOCUSED in autocomplete_run.field_closed.states
    assert autocomplete_run.options_closed == []


def test_the_open_list_has_one_option_per_choice_and_selected_is_the_value_alone(autocomplete_run: SimpleNamespace) -> None:
    assert named(autocomplete_run.open) == FRUIT  # AC-ACP-8: rows are options with their names
    assert with_state(autocomplete_run.open, SELECTED) == ["Banana"]


def test_the_active_row_has_the_focused_state_and_the_keyboard_stays_in_the_field(autocomplete_run: SimpleNamespace) -> None:
    # the toolkit's `active_descendant` on the field: tre moves FOCUSED to the row; the application's keyboard focus (and the caret) stays
    assert with_state(autocomplete_run.open, FOCUSED) == ["Banana"] and FOCUSED not in autocomplete_run.field_open.states
    assert with_state(autocomplete_run.second, FOCUSED) == ["Cherry"] and FOCUSED not in autocomplete_run.field_second.states
    assert with_state(autocomplete_run.second, SELECTED) == ["Banana"]  # moving the active row chooses nothing
    assert with_state(autocomplete_run.options_after, FOCUSED) == [] and FOCUSED in autocomplete_run.field_after.states  # AC-ACP-11


def test_the_relation_is_the_focused_state_moving_in_order_and_never_the_active_descendant_signal_of_a_row(autocomplete_run: SimpleNamespace) -> None:
    assert in_order(
        autocomplete_run.events,
        [
            {("Banana", "focused", 1)},
            {("Banana", "focused", 0), ("Cherry", "focused", 1)},
            {("Cherry", "focused", 0), ("field", "focused", 1)},
        ],
    ), autocomplete_run.events
    # AccessKit sends ActiveDescendantChanged for a window becoming active, from the application root, and for nothing else
    assert set(autocomplete_run.active) <= {ROOT[1]}, autocomplete_run.active


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="AC-ACP-9: typing `av` announces '1 result' once, politely, after 300 ms of quiet. The Autocomplete does not announce a result count "
    "(its view says so: not built); only the empty list shows 'No matches' in an alert region",
)
def test_gap_typing_announces_the_number_of_results_once(autocomplete_run: SimpleNamespace) -> None:
    assert autocomplete_run.spoken == [("1 result", 1)], (autocomplete_run.narrowed, autocomplete_run.spoken)
