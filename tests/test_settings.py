"""The preferences store (`tess_ui.settings`): defaults, checks, the file, migration, the debounce on the engine clock, and the TOML writer."""

import datetime
import math
import tomllib

import pytest
from loguru import logger

from tess_ui import App, Effect, Signal
from tess_ui.settings import Field, Settings, write

FIELDS = {"theme": Field("system", choices=("system", "light", "dark")), "font_size": Field(14, min=8, max=32), "wrap": True,
          "scale": 1.0, "recent": Field([], type=list[str])}


@pytest.fixture
def path(tmp_path):
    return tmp_path / "app" / "settings.toml"


@pytest.fixture
def warnings():
    seen = []
    handle = logger.add(lambda message: seen.append(str(message)), level="WARNING", format="{message}")
    yield seen
    logger.remove(handle)


def window():
    import tess_re

    return tess_re.Window(width=100, height=100)


def run(win, ms, step=10):
    for _ in range(ms // step):
        win.advance(step)


# --- values ---------------------------------------------------------------------------------------------------------------------------------------


def test_defaults_are_signals(path):
    prefs = Settings("t", FIELDS, path=path)
    assert isinstance(prefs.wrap, Signal)
    assert (prefs.theme.get(), prefs.font_size.get(), prefs.wrap.get(), prefs.scale.get(), prefs.recent.get()) == ("system", 14, True, 1.0, [])
    assert not path.exists()  # a store nobody changed leaves no file


def test_a_default_is_not_shared_between_stores(path, tmp_path):
    a, b = Settings("t", {"recent": []}, path=path), Settings("t", {"recent": []}, path=tmp_path / "b.toml")
    a.recent.get().append("x")
    assert b.recent.get() == []
    a.reset("recent")
    assert a.recent.get() == []


def test_set_and_get_and_subscribers(path):
    prefs = Settings("t", FIELDS, path=path)
    seen = []
    effect = Effect(lambda: seen.append(prefs.font_size.get()))
    prefs.font_size.set(20)
    prefs.font_size.update(lambda n: n + 1)
    assert prefs.font_size.get() == 21 and seen == [14, 20, 21]
    del effect


@pytest.mark.parametrize("name,value", [
    ("font_size", 7), ("font_size", 33), ("font_size", 20.5), ("font_size", "20"), ("font_size", True), ("font_size", float("nan")),
    ("theme", "neon"), ("theme", 3), ("wrap", 1), ("wrap", "yes"), ("scale", "1"), ("scale", True), ("recent", ["a", 1]), ("recent", "a"),
])
def test_a_bad_set_raises_and_names_the_field(path, name, value):
    prefs = Settings("t", FIELDS, path=path)
    before = getattr(prefs, name).get()
    with pytest.raises(ValueError, match=name):
        getattr(prefs, name).set(value)
    assert getattr(prefs, name).get() == before
    assert prefs.flush() and not path.exists()


def test_only_int_and_float_convert(path):
    prefs = Settings("t", FIELDS, path=path)
    prefs.scale.set(3)
    assert prefs.scale.get() == 3.0 and isinstance(prefs.scale.get(), float)
    prefs.font_size.set(20.0)
    assert prefs.font_size.get() == 20 and isinstance(prefs.font_size.get(), int)
    prefs.recent.set(("a", "b"))
    assert prefs.recent.get() == ["a", "b"]


def test_bounds_are_inclusive(path):
    prefs = Settings("t", FIELDS, path=path)
    prefs.font_size.set(8)
    prefs.font_size.set(32)
    assert prefs.font_size.get() == 32


def test_declarations_are_checked(path):
    with pytest.raises(ValueError, match="default"):
        Field(5, min=10)
    with pytest.raises(ValueError, match="default"):
        Field("a", choices=("b",))
    with pytest.raises(ValueError, match="size"):
        Settings("t", {"size": [object()]}, path=path)
    with pytest.raises(ValueError):
        Settings("t", {"flush": 1}, path=path)  # a method of the store
    with pytest.raises(ValueError):
        Settings("t", {"x": None}, path=path)
    with pytest.raises(ValueError):
        Field("a", min=1)
    prefs = Settings("t", {"a": 1}, path=path)
    with pytest.raises(AttributeError):
        prefs.a = 2  # the Signal is not replaced
    with pytest.raises(AttributeError):
        prefs.nothing


def test_reset_and_reset_all_and_on_change(path):
    prefs = Settings("t", FIELDS, path=path)
    log = []
    stop = prefs.on_change(lambda name, value: log.append((name, value)))
    prefs.wrap.set(False)
    prefs.wrap.set(False)  # no change, no call
    prefs.font_size.set(10)
    prefs.reset("wrap")
    prefs.reset_all()
    assert log == [("wrap", False), ("font_size", 10), ("wrap", True), ("font_size", 14)]
    assert prefs.wrap.get() is True
    stop()
    prefs.wrap.set(False)
    assert len(log) == 4
    with pytest.raises(ValueError, match="nope"):
        prefs.reset("nope")


# --- the file -------------------------------------------------------------------------------------------------------------------------------------


def test_round_trip_through_a_file(path):
    prefs = Settings("t", FIELDS, path=path)
    prefs.theme.set("dark")
    prefs.recent.set(["a b", 'q"uote', "日本語"])
    prefs.scale.set(2.5)
    assert not path.exists()  # no window: written by flush only
    assert prefs.flush()
    assert tomllib.loads(path.read_text(encoding="utf-8"))["_version"] == 1
    again = Settings("t", FIELDS, path=path)
    assert (again.theme.get(), again.recent.get(), again.scale.get(), again.font_size.get()) == ("dark", ["a b", 'q"uote', "日本語"], 2.5, 14)


def test_the_write_is_atomic_and_leaves_no_temp_file(path):
    prefs = Settings("t", FIELDS, path=path)
    for n in range(5):
        prefs.font_size.set(10 + n)
        prefs.flush()
    assert sorted(p.name for p in path.parent.iterdir()) == ["settings.toml"]
    assert Settings("t", FIELDS, path=path).font_size.get() == 14


def test_a_failed_write_keeps_the_old_file_and_says_so(path, warnings, monkeypatch):
    prefs = Settings("t", FIELDS, path=path)
    prefs.font_size.set(20)
    prefs.flush()
    prefs.font_size.set(21)

    def boom(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", boom)
    assert prefs.flush() is False
    monkeypatch.undo()
    assert sorted(p.name for p in path.parent.iterdir()) == ["settings.toml"]  # the temp file is gone
    assert Settings("t", FIELDS, path=path).font_size.get() == 20 and len(warnings) == 1
    assert prefs.flush() and Settings("t", FIELDS, path=path).font_size.get() == 21  # tried again


def test_unknown_keys_survive(path):
    path.parent.mkdir(parents=True)
    path.write_text('future = {a = [1, 2], b = "x"}\nwhen = 1979-05-27T07:32:00Z\nwrap = false\n[other]\nk = 1\n', encoding="utf-8")
    prefs = Settings("t", FIELDS, path=path)
    assert prefs.wrap.get() is False
    prefs.theme.set("light")
    prefs.flush()
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    assert data["future"] == {"a": [1, 2], "b": "x"} and data["other"] == {"k": 1}
    assert data["when"] == datetime.datetime(1979, 5, 27, 7, 32, tzinfo=datetime.timezone.utc)
    assert data["theme"] == "light" and data["wrap"] is False


def test_an_invalid_stored_value_becomes_the_default_with_one_warning(path, warnings):
    path.parent.mkdir(parents=True)
    path.write_text('font_size = 99\ntheme = "dark"\nwrap = "yes"\nscale = 3\n', encoding="utf-8")
    prefs = Settings("t", FIELDS, path=path)
    assert (prefs.font_size.get(), prefs.theme.get(), prefs.wrap.get(), prefs.scale.get()) == (14, "dark", True, 3.0)
    assert len(warnings) == 2 and "font_size" in warnings[0] and "wrap" in warnings[1]


def test_a_corrupt_file_is_moved_aside(path, warnings):
    path.parent.mkdir(parents=True)
    path.write_text("this = is [not toml", encoding="utf-8")
    prefs = Settings("t", FIELDS, path=path)
    assert prefs.font_size.get() == 14 and len(warnings) == 1
    assert not path.exists() and (path.parent / "settings.toml.bad").read_text(encoding="utf-8") == "this = is [not toml"
    prefs.font_size.set(9)
    prefs.flush()
    assert Settings("t", FIELDS, path=path).font_size.get() == 9


def test_a_file_that_is_not_utf8_is_moved_aside(path, warnings):
    path.parent.mkdir(parents=True)
    path.write_bytes(b"theme = '\xff\xfe'")
    assert Settings("t", FIELDS, path=path).theme.get() == "system"
    assert (path.parent / "settings.toml.bad").exists() and len(warnings) == 1


def test_the_default_place_follows_xdg_config_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr("sys.platform", "linux")
    prefs = Settings("my-app", {"a": 1})
    assert prefs.path == tmp_path / "my-app" / "settings.toml"
    with pytest.raises(ValueError):
        Settings("../x", {"a": 1})


# --- migration ------------------------------------------------------------------------------------------------------------------------------------


def test_migration_runs_in_order_for_older_files(path):
    path.parent.mkdir(parents=True)
    path.write_text('font = 12\n', encoding="utf-8")  # no _version: version 1
    calls = []

    def one(data):
        calls.append(1)
        data["font_size"] = data.pop("font")
        return data

    def two(data):
        calls.append(2)
        data["theme"] = "dark"
        return data

    prefs = Settings("t", FIELDS, version=3, migrate={1: one, 2: two, 3: lambda d: pytest.fail("not older")}, path=path)
    assert calls == [1, 2] and prefs.font_size.get() == 12 and prefs.theme.get() == "dark"
    prefs.flush()  # the migrated file is written even though nothing was set
    assert tomllib.loads(path.read_text(encoding="utf-8"))["_version"] == 3
    calls.clear()
    Settings("t", FIELDS, version=3, migrate={1: one, 2: two}, path=path)
    assert calls == []


def test_a_migration_starts_from_the_stored_version(path):
    path.parent.mkdir(parents=True)
    path.write_text('_version = 2\nfont_size = 12\n', encoding="utf-8")
    calls = []
    Settings("t", FIELDS, version=3, migrate={1: lambda d: calls.append(1) or d, 2: lambda d: calls.append(2) or d}, path=path)
    assert calls == [2]


def test_a_failing_migration_sets_the_file_aside(path, warnings):
    path.parent.mkdir(parents=True)
    path.write_text('font_size = 12\n', encoding="utf-8")

    def broken(data):
        raise KeyError("font")

    prefs = Settings("t", FIELDS, version=2, migrate={1: broken}, path=path)
    assert prefs.font_size.get() == 14 and (path.parent / "settings.toml.bad").exists() and len(warnings) == 1


def test_a_newer_file_keeps_its_version(path):
    path.parent.mkdir(parents=True)
    path.write_text('_version = 5\nfont_size = 12\n', encoding="utf-8")
    prefs = Settings("t", FIELDS, version=2, path=path)
    prefs.font_size.set(13)
    prefs.flush()
    assert tomllib.loads(path.read_text(encoding="utf-8"))["_version"] == 5


# --- the debounce, on the engine clock ------------------------------------------------------------------------------------------------------------


def test_a_change_is_written_after_the_debounce_on_the_window_clock(path):
    win = window()
    prefs = Settings("t", FIELDS, path=path, window=win)
    prefs.font_size.set(20)
    run(win, 200)
    assert not path.exists()  # well before the debounce
    run(win, 1000)
    assert Settings("t", FIELDS, path=path).font_size.get() == 20


def test_each_change_restarts_the_debounce(path):
    win = window()
    prefs = Settings("t", FIELDS, path=path, window=win)
    for n in range(8):
        prefs.font_size.set(10 + n)
        run(win, 200)  # 1600 ms in all, never 500 ms between two changes
    assert not path.exists()
    run(win, 1000)
    assert Settings("t", FIELDS, path=path).font_size.get() == 17


def test_wall_time_does_not_write(path):
    import time

    win = window()
    prefs = Settings("t", FIELDS, path=path, window=win, debounce_ms=50)
    prefs.font_size.set(20)
    time.sleep(0.3)
    assert not path.exists()  # the engine clock did not move
    run(win, 300)
    assert path.exists()


def test_close_writes_at_once_and_stops_the_timer(path):
    win = window()
    prefs = Settings("t", FIELDS, path=path, window=win)
    prefs.font_size.set(20)
    prefs.close()
    assert Settings("t", FIELDS, path=path).font_size.get() == 20
    prefs.font_size.set(21)
    run(win, 1500)
    assert Settings("t", FIELDS, path=path).font_size.get() == 20  # after close only flush() writes
    assert prefs.flush() and Settings("t", FIELDS, path=path).font_size.get() == 21


def test_app_settings_is_on_the_app_window_and_flushes_when_the_run_ends(path):
    app = App(title="t")
    prefs = app.settings("t", FIELDS, path=path)
    prefs.font_size.set(22)
    assert not path.exists()
    app.window.simulate("closed")  # the engine says so once the window has gone
    assert Settings("t", FIELDS, path=path).font_size.get() == 22
    prefs.font_size.set(23)
    app.run(max_frames=1)  # a run that ends without the event flushes too
    assert Settings("t", FIELDS, path=path).font_size.get() == 23


# --- the writer -----------------------------------------------------------------------------------------------------------------------------------


def trip(data):
    text = write(data)
    assert tomllib.loads(text) == data, text
    return text


CONTROLS = "".join(chr(c) for c in range(0x20)) + "\x7f"


@pytest.mark.parametrize("data", [
    {},
    {"a": []},
    {"a": {}},
    {"a": [1, 2, 3], "b": ["x", "y"], "c": [True, False], "d": [1.5, 2.5]},
    {"a": [[1, 2], [], [[3], ["x"]]]},
    {"a": [{"x": 1}, {"y": [1, {"z": 2}]}, {}]},
    {"a": [1, "two", 3.0, [4], {"five": 5}]},
    {"s": 'say "hi"', "t": "back\\slash", "u": "\\", "v": '"', "w": '\\"'},
    {"s": "line1\nline2\r\nline3", "t": "a\tb", "u": "\n", "v": ""},
    {"s": CONTROLS, "t": "x" + CONTROLS + "y"},
    {"s": "日本語のテキスト", "t": "emoji 😀🎉👩‍👩‍👧", "u": "שלום עולם مرحبا بالعالم", "v": "e\u0301 \ufeff \u202e \u2028"},
    {"s": "x" * 200_000, "t": "ab\n" * 50_000},
    {"a b": 1, "a.b": 2, "日本": 3, "": 4, '"q"': 5, "a\nb": 6, "back\\": 7, "plain-key_1": 8, "1": 9},
    {"a b": {"c.d": {"e f": {"g": 1}}, "h": [1]}, "z": 2},
    {"t": {"a": 1, "sub": {"b": 2}, "c": 3}, "top": 0},
    {"t": {"sub": {"deep": {}}}},
    {"i": 0, "n": -1, "big": 2**63 - 1, "small": -(2**63), "huge": 10**40, "neg": -(10**40)},
    {"t": True, "f": False},
    {"a": 0.1, "b": 1e300, "c": -1e-300, "d": 5e-324, "e": 1.7976931348623157e308, "f": 1e16, "g": 123456789.123456789, "h": 0.0},
    {"a": {"x": [0.1, {"y": 1e300}]}},
])
def test_the_writer_round_trips(data):
    trip(data)


def test_the_writer_round_trips_special_floats():
    loaded = tomllib.loads(write({"a": float("inf"), "b": float("-inf"), "c": float("nan"), "d": -0.0, "e": [float("nan"), float("inf")]}))
    assert loaded["a"] == math.inf and loaded["b"] == -math.inf and math.isnan(loaded["c"])
    assert loaded["d"] == 0.0 and math.copysign(1, loaded["d"]) == -1
    assert math.isnan(loaded["e"][0]) and loaded["e"][1] == math.inf


def test_the_writer_writes_dates_and_tuples():
    when = datetime.datetime(2026, 12, 21, 8, 30, 15, 250000, tzinfo=datetime.timezone.utc)
    data = {"a": when, "b": datetime.date(2026, 12, 21), "c": datetime.time(8, 30), "d": datetime.datetime(2026, 1, 2, 3, 4, 5), "e": (1, 2)}
    assert tomllib.loads(write(data)) == {**data, "e": [1, 2]}


def test_plain_values_come_before_tables(path):
    text = write({"t": {"a": 1}, "top": 2})
    assert text.index("top") < text.index("[t]")


def test_the_writer_refuses_what_toml_cannot_hold():
    for bad in ({"a": None}, {"a": {1: 2}}, {1: 2}, {"a": {"b": {3}}}, {"a": [None]}, {"a": object()}):
        with pytest.raises(TypeError):
            write(bad)
    with pytest.raises(TypeError):
        write([1])


def test_text_that_cannot_be_encoded_fails_the_write_not_the_app(path, warnings):
    prefs = Settings("t", {"s": ""}, path=path)
    prefs.s.set("\ud800")  # a lone surrogate is a str, but not UTF-8
    assert prefs.flush() is False and len(warnings) == 1
    assert not path.exists() and not list(path.parent.iterdir())
