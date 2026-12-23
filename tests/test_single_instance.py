"""One running copy of an app (`tess_ui.single_instance`, `App(single_instance=...)`): the lock, the socket, the request a second start sends and what `run()` does with it.

Real sockets, flocks and threads, all inside `tmp_path` as the runtime folder (never the user's own); the event loop is a fake that records what is posted to it, so no
window opens."""

import errno
import json
import os
import queue
import socket
import stat
import sys
import threading
import time

import pytest
from loguru import logger

import tess_ui.app as app_module
import tess_ui.single_instance as single
from tess_ui import App
from tess_ui.single_instance import MAX_REQUEST, SingleInstance

ID = "org.example.Mail"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """A start that finds nobody listening gives up in a fraction of a second, and nothing of the real command line or environment decides what a run does.

    A line that is being read is waited for until it comes or the connection ends, never by the clock: on a loaded runner the first instance's threads can be
    scheduled later than `REPLY_TIMEOUT`, and then the second start runs as an ordinary instance although its request was delivered (and, in the tests that start
    it from `FakeTre.script`, runs that script again, so one start is delivered several times)."""
    monkeypatch.setattr(single, "REPLY_TIMEOUT", 0.4)
    read_line = single._read_line

    def wait_for_the_line(sock, limit):
        sock.settimeout(None)
        return read_line(sock, limit)

    monkeypatch.setattr(single, "_read_line", wait_for_the_line)
    monkeypatch.setattr(sys, "argv", ["prog"])
    monkeypatch.delenv("TESS_UI_MAX_FRAMES", raising=False)


@pytest.fixture
def runtime(tmp_path):
    return tmp_path / "run"


@pytest.fixture
def first(runtime):
    """A first instance listening; `first.requests` gets `(args, cwd)` of each request it is handed."""
    instance = SingleInstance(ID, runtime)
    assert instance.acquire()
    instance.requests = queue.Queue()
    instance.listen(lambda args, cwd: instance.requests.put((args, cwd)))
    yield instance
    instance.close()


def raw(runtime, payload):
    """Sends bytes to the socket as a stranger would and returns the first line of the answer."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        sock.connect(str(runtime / f"{ID}.sock"))
        sock.sendall(payload)
        return sock.makefile("rb").readline()


# --- the lock -------------------------------------------------------------------------------------------------------------------------------------


def test_one_instance_holds_the_lock_and_the_next_is_refused_until_it_lets_go(runtime):
    one, two = SingleInstance(ID, runtime), SingleInstance(ID, runtime)
    assert one.acquire() and one.holds_lock
    assert not two.acquire() and not two.holds_lock
    assert SingleInstance("org.example.Other", runtime).acquire()  # another id has a lock of its own
    one.close()
    assert two.acquire()
    two.close()


def test_closing_removes_the_socket_and_frees_the_lock_but_keeps_the_lock_file(runtime, first):
    assert first.socket_path.exists()
    first.close()
    first.close()  # twice is fine
    assert not first.socket_path.exists() and first.lock_path.exists()
    assert not first.holds_lock
    again = SingleInstance(ID, runtime)
    assert again.acquire()
    again.close()


# --- a second start reaches the first ---------------------------------------------------------------------------------------------------------------


def test_a_second_instance_hands_its_arguments_and_folder_to_the_first(runtime, first):
    assert SingleInstance(ID, runtime).send(["a.txt", "--new", "ünï cödé"], cwd="/work")
    assert first.requests.get(timeout=2) == (["a.txt", "--new", "ünï cödé"], "/work")


def test_the_folder_defaults_to_the_senders_own(runtime, first, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert SingleInstance(ID, runtime).send([])
    assert first.requests.get(timeout=2) == ([], os.getcwd())


def test_the_socket_is_for_its_owner_only(first):
    assert stat.S_IMODE(first.socket_path.stat().st_mode) == 0o600


def test_a_second_instance_that_comes_while_the_first_is_still_starting_is_waited_for(runtime):
    """The first has the lock but has not bound the socket yet: the second retries until the timeout rather than giving up on the first refusal."""
    one = SingleInstance(ID, runtime)
    assert one.acquire()
    got = queue.Queue()
    threading.Timer(0.15, lambda: one.listen(lambda args, cwd: got.put(args))).start()
    try:
        assert SingleInstance(ID, runtime).send(["x"], timeout=2)
        assert got.get(timeout=2) == ["x"]
    finally:
        one.close()


def test_a_first_instance_that_does_not_listen_is_given_up_on_at_the_timeout(runtime):
    one = SingleInstance(ID, runtime)
    assert one.acquire()
    started = time.monotonic()
    assert not SingleInstance(ID, runtime).send(["x"], timeout=0.3)
    assert time.monotonic() - started < 2
    one.close()


def test_a_connection_that_says_nothing_does_not_hold_up_the_next(runtime, first):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stalled:
        stalled.connect(str(first.socket_path))
        assert SingleInstance(ID, runtime).send(["go"])
        assert first.requests.get(timeout=2) == (["go"], os.getcwd())


# --- what a first instance refuses -----------------------------------------------------------------------------------------------------------------


def line_of(size):
    """A valid request whose line is exactly `size` bytes."""
    frame = json.dumps({"cmd": "activate", "args": [""], "cwd": None})
    return json.dumps({"cmd": "activate", "args": ["a" * (size - len(frame))], "cwd": None}).encode()


def test_a_request_of_the_largest_size_is_taken_and_one_byte_more_is_not(runtime, first):
    assert json.loads(raw(runtime, line_of(MAX_REQUEST) + b"\n")) == {"ok": True}
    assert len(first.requests.get(timeout=2)[0][0]) > MAX_REQUEST - 100
    answer = json.loads(raw(runtime, line_of(MAX_REQUEST + 1) + b"\n"))
    assert answer["ok"] is False
    assert first.requests.empty()


def test_a_request_with_no_end_is_cut_off_at_the_limit(runtime, first):
    answer = json.loads(raw(runtime, b"x" * (MAX_REQUEST + 5000)))
    assert answer["ok"] is False and str(MAX_REQUEST) in answer["error"]
    assert first.requests.empty()


@pytest.mark.parametrize("payload", [
    b"not json\n",
    b"[1, 2]\n",
    b'{"cmd": "quit", "args": []}\n',
    b'{"cmd": "activate", "args": "a.txt"}\n',
    b'{"cmd": "activate", "args": ["a", 3]}\n',
    b'{"cmd": "activate", "args": [], "cwd": 7}\n',
])
def test_a_request_that_is_not_an_activate_is_refused_and_not_passed_on(runtime, first, payload):
    assert json.loads(raw(runtime, payload))["ok"] is False
    assert first.requests.empty()


def test_a_request_without_a_newline_ends_with_the_connection(runtime, first):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.connect(str(first.socket_path))
        sock.sendall(b'{"cmd": "activate", "args": ["z"]}')
        sock.shutdown(socket.SHUT_WR)
        assert json.loads(sock.makefile("rb").readline()) == {"ok": True}
    assert first.requests.get(timeout=2) == (["z"], None)


def test_a_handler_that_raises_makes_the_sender_hear_no(runtime):
    one = SingleInstance(ID, runtime)
    assert one.acquire()

    def refuse(args, cwd):
        raise RuntimeError("the loop is gone")

    one.listen(refuse)
    try:
        assert not SingleInstance(ID, runtime).send(["x"])
    finally:
        one.close()


# --- stale files ------------------------------------------------------------------------------------------------------------------------------------


def test_a_socket_file_nobody_listens_on_is_replaced(runtime):
    runtime.mkdir()
    old = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old.bind(str(runtime / f"{ID}.sock"))
    old.close()  # a crashed instance's leftover: the file stays, nothing listens
    assert (runtime / f"{ID}.sock").exists()
    one = SingleInstance(ID, runtime)
    assert one.acquire()
    got = queue.Queue()
    one.listen(lambda args, cwd: got.put(args))
    try:
        assert SingleInstance(ID, runtime).send(["fresh"])
        assert got.get(timeout=2) == ["fresh"]
    finally:
        one.close()


def test_a_socket_somebody_listens_on_is_not_taken_over(runtime):
    runtime.mkdir()
    other = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    other.bind(str(runtime / f"{ID}.sock"))
    other.listen(1)
    one = SingleInstance(ID, runtime)
    assert one.acquire()
    try:
        with pytest.raises(OSError) as raised:
            one.listen(lambda args, cwd: None)
        assert raised.value.errno == errno.EADDRINUSE
    finally:
        one.close()
        other.close()


def test_a_leftover_lock_file_is_no_lock(runtime):
    runtime.mkdir()
    (runtime / f"{ID}.lock").write_text("left behind by a crash")
    one = SingleInstance(ID, runtime)
    assert one.acquire()
    one.close()


# --- ids and folders --------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["", "a/b", "../x", ".hidden", "a b", "x" * 129, "ü"])
def test_an_id_that_cannot_name_a_file_is_refused_when_the_app_is_made(bad):
    with pytest.raises(ValueError, match="single_instance"):
        App(single_instance=bad)


def test_the_default_folder_is_the_runtime_dir_of_the_session(tmp_path):
    assert single.default_runtime_dir({"XDG_RUNTIME_DIR": str(tmp_path)}) == tmp_path


@pytest.mark.skipif(not hasattr(os, "getuid"), reason="the folder is named for the user's id")
def test_without_one_a_private_folder_of_the_user_is_made_and_a_shared_one_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(single.tempfile, "gettempdir", lambda: str(tmp_path))
    made = single.default_runtime_dir({})
    assert made == tmp_path / f"tess_ui-{os.getuid()}"
    assert stat.S_IMODE(made.stat().st_mode) == 0o700
    assert single.default_runtime_dir({"XDG_RUNTIME_DIR": "relative/path"}) == made
    made.chmod(0o755)  # somebody else could now put a socket in it
    with pytest.raises(OSError, match="private"):
        single.default_runtime_dir({})


def test_open_items_are_uris_as_given_and_paths_that_exist(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "sub").mkdir()
    items = single.open_items(["a.txt", "gone.txt", "https://example.org/x?y=1", "--flag", "sub/../a.txt", str(tmp_path / "sub"), "C:\\x"], str(tmp_path))
    assert items == [str(tmp_path / "a.txt"), "https://example.org/x?y=1", str(tmp_path / "a.txt"), str(tmp_path / "sub")]


# --- App.run ----------------------------------------------------------------------------------------------------------------------------------------


class FakeLoop:
    """`call_soon` from any thread; a test runs what was posted by `drain` (on the thread that stands in for the event loop)."""

    def __init__(self):
        self.posted = queue.SimpleQueue()

    def call_soon(self, fn):
        self.posted.put(fn)

    def drain(self):
        while not self.posted.empty():
            self.posted.get_nowait()()


class FakeTre:
    """The engine's loop that returns at once, after a test's `script(tre)` has run. The callbacks `run()` queues for the first frame are dropped."""

    created = []
    script = None

    def __init__(self):
        self.loop = FakeLoop()
        self.ran = 0
        FakeTre.created.append(self)

    def add_window(self, window):
        pass

    def thread_handle(self):
        return self.loop

    def run(self, max_frames=None):
        self.ran += 1
        self.loop.posted = queue.SimpleQueue()
        if FakeTre.script is not None:
            FakeTre.script(self)


@pytest.fixture(autouse=True)
def fake_loop(monkeypatch):
    FakeTre.created, FakeTre.script = [], None
    monkeypatch.setattr(app_module, "_TreApp", FakeTre)
    monkeypatch.delenv("TESS_UI_HOT_RELOAD", raising=False)


@pytest.fixture
def logs():
    seen = []
    handle = logger.add(lambda message: seen.append((message.record["level"].name, message.record["message"])), level="DEBUG")
    yield seen
    logger.remove(handle)


def make(tmp_path, runtime, **kw):
    return App(root=tmp_path, single_instance=ID, runtime_dir=runtime, **kw)


def test_making_the_app_and_its_views_takes_no_lock(tmp_path, runtime):
    make(tmp_path, runtime)
    assert not runtime.exists()


def test_a_second_start_gives_its_command_line_to_the_first_and_returns_without_running(tmp_path, runtime, monkeypatch):
    (tmp_path / "doc.txt").write_text("x")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["prog", "doc.txt", "--new", "https://example.org/a"])
    seen = []
    primary = make(tmp_path, runtime)
    primary.on_activate(lambda args: seen.append(("activate", args)))
    primary.on_open(lambda items: seen.append(("open", items)))
    second = make(tmp_path, runtime)

    def while_running(tre):
        second.run()  # the second start, while the first one is in its loop
        tre.loop.drain()

    FakeTre.script = while_running
    primary.run()
    assert seen == [("activate", ["doc.txt", "--new", "https://example.org/a"]),
                    ("open", [str(tmp_path / "doc.txt"), "https://example.org/a"])]
    assert primary.single_instance_primary and not second.single_instance_primary
    assert len(FakeTre.created) == 1 and FakeTre.created[0].ran == 1  # the second start never made a loop


def test_the_second_start_says_so_in_one_line(tmp_path, runtime, logs):
    primary, second = make(tmp_path, runtime), make(tmp_path, runtime)
    FakeTre.script = lambda tre: second.run()
    primary.run()
    assert [text for level, text in logs if level == "INFO" and "already running" in text] == [f"{ID} is already running and has been given this command line; this start ends"]


def test_an_app_with_no_open_handler_is_not_asked_to_open_anything(tmp_path, runtime, monkeypatch):
    (tmp_path / "doc.txt").write_text("x")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["prog", "doc.txt"])
    seen = []
    primary, second = make(tmp_path, runtime), make(tmp_path, runtime)
    primary.on_activate(seen.append)

    def while_running(tre):
        second.run()
        tre.loop.drain()

    FakeTre.script = while_running
    primary.run()
    assert seen == [["doc.txt"]]


def test_an_answer_later_than_the_reply_timeout_is_still_waited_for_here(tmp_path, runtime, monkeypatch):
    """Holds the answer back as a loaded runner does: the second start must still end as a second start, and its command line arrive once."""
    answer = SingleInstance._answer

    def late(self, line):
        reply = answer(self, line)  # the handler has run: the request is delivered
        time.sleep(single.REPLY_TIMEOUT * 1.5)
        return reply

    monkeypatch.setattr(SingleInstance, "_answer", late)
    seen = []
    primary, second = make(tmp_path, runtime), make(tmp_path, runtime)
    primary.on_activate(seen.append)

    def while_running(tre):
        second.run()
        tre.loop.drain()

    FakeTre.script = while_running
    primary.run()
    assert seen == [[]] and not second.single_instance_primary and len(FakeTre.created) == 1


def test_a_handler_that_fails_does_not_stop_the_next_or_the_loop(tmp_path, runtime, monkeypatch):
    (tmp_path / "doc.txt").write_text("x")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["prog", "doc.txt"])
    opened = []
    primary, second = make(tmp_path, runtime), make(tmp_path, runtime)

    def broken(args):
        raise RuntimeError("bad handler")

    primary.on_activate(broken)
    primary.on_open(opened.append)

    def while_running(tre):
        second.run()
        tre.loop.drain()

    FakeTre.script = while_running
    primary.run()
    assert opened == [[str(tmp_path / "doc.txt")]]


def test_without_a_handler_a_minimized_window_is_restored(tmp_path, runtime, monkeypatch):
    primary, second = make(tmp_path, runtime), make(tmp_path, runtime)
    restored = []
    monkeypatch.setattr(primary, "restore", lambda: restored.append(True))

    def while_running(tre):
        second.run()
        tre.loop.drain()
        restored.append("not minimized yet")
        primary.minimize()
        second.run()
        tre.loop.drain()

    FakeTre.script = while_running
    primary.run()
    assert restored == ["not minimized yet", True]


def test_the_first_instance_cleans_up_when_run_returns_and_when_it_fails(tmp_path, runtime):
    primary = make(tmp_path, runtime)
    FakeTre.script = lambda tre: (_ for _ in ()).throw(RuntimeError("the loop failed"))
    with pytest.raises(RuntimeError, match="the loop failed"):
        primary.run()
    assert not (runtime / f"{ID}.sock").exists()
    follower = SingleInstance(ID, runtime)
    assert follower.acquire()  # the lock went with the run
    follower.close()
    FakeTre.script = None
    primary.run()  # and the app can run again
    assert not (runtime / f"{ID}.sock").exists()


def test_the_socket_is_there_while_the_first_instance_runs(tmp_path, runtime):
    seen = []
    FakeTre.script = lambda tre: seen.append((runtime / f"{ID}.sock").exists())
    make(tmp_path, runtime).run()
    assert seen == [True]


@pytest.mark.parametrize("how", ["max_frames", "environment"])
def test_a_headless_run_never_takes_the_lock_or_hands_anything_over(tmp_path, runtime, monkeypatch, how):
    holder = SingleInstance(ID, runtime)
    assert holder.acquire()  # a first instance is running: a normal start would end here
    app = make(tmp_path, runtime)
    if how == "environment":
        monkeypatch.setenv("TESS_UI_MAX_FRAMES", "3")
        app.run()
    else:
        app.run(max_frames=3)
    holder.close()
    assert len(FakeTre.created) == 1 and FakeTre.created[0].ran == 1
    assert app.single_instance_primary
    assert not (runtime / f"{ID}.sock").exists()


def test_an_app_that_did_not_ask_for_it_leaves_the_runtime_folder_alone(tmp_path, runtime):
    App(root=tmp_path, runtime_dir=runtime).run()
    assert not runtime.exists() and FakeTre.created[0].ran == 1


def test_a_first_instance_that_does_not_answer_is_not_waited_for_and_the_start_is_not_lost(tmp_path, runtime, logs):
    holder = SingleInstance(ID, runtime)
    assert holder.acquire()  # has the lock, listens on nothing
    app = make(tmp_path, runtime)
    started = time.monotonic()
    app.run()
    holder.close()
    assert time.monotonic() - started < 3
    assert FakeTre.created[0].ran == 1  # it ran as an ordinary second instance
    assert not app.single_instance_primary
    assert any(level == "WARNING" and "did not answer" in text for level, text in logs)


def test_a_runtime_folder_that_cannot_be_made_turns_the_feature_off_and_the_app_runs(tmp_path, logs):
    blocked = tmp_path / "file"
    blocked.write_text("a file where the folder should be")
    app = make(tmp_path, blocked)
    app.run()
    assert FakeTre.created[0].ran == 1 and app.single_instance_primary
    assert any(level == "WARNING" and "single instance is off" in text for level, text in logs)


def test_a_socket_path_too_long_for_the_system_turns_the_feature_off_and_the_app_runs(tmp_path, logs):
    deep = tmp_path.joinpath(*["d" * 40] * 4)
    app = make(tmp_path, deep)
    app.run()
    assert FakeTre.created[0].ran == 1
    assert any(level == "WARNING" and "single instance is off" in text for level, text in logs)
    follower = SingleInstance(ID, deep)
    assert follower.acquire()  # no lock is left held
    follower.close()
