"""Shared fixtures."""

import sys
import threading
import time

import pytest
from loguru import logger

# -- A bare run never reaches the person's own session ------------------------------------------------------------------------------
#
# The guard lives in `tests/real_session.py` (see its note), shared with `apps/shell_config/tests/conftest.py`; it runs here, before anything else, and `test_real_session_guard.py`
# reads the names re-exported below.
import real_session  # noqa: E402
from real_session import REAL_SESSION_VARIABLES, keep_off_the_real_session  # noqa: E402,F401

REMOVED_FROM_ENVIRONMENT = real_session.ensure()


def pytest_report_header(config):
    if REMOVED_FROM_ENVIRONMENT:
        return "real session kept out of the tests (dropped " + ", ".join(sorted(REMOVED_FROM_ENVIRONMENT)) + "); TESS_UI_ALLOW_REAL_SESSION=1 allows it"


class LogRecords:
    """Every loguru record at DEBUG and above while a test runs, as
    `(level, message)` pairs. Watcher threads log too, so it's locked."""

    def __init__(self):
        self._lock = threading.Lock()
        self._records: list[tuple[str, str]] = []

    def sink(self, message):
        record = message.record
        with self._lock:
            self._records.append((record["level"].name, record["message"]))

    @property
    def records(self) -> list[tuple[str, str]]:
        with self._lock:
            return list(self._records)

    def messages(self, level: str) -> list[str]:
        return [m for lvl, m in self.records if lvl == level]

    def clear(self) -> None:
        with self._lock:
            self._records.clear()

    def edit_until(self, path, text: str, level: str, contains: str, attempts: int = 40) -> str:
        """Writes `text` to `path` until a `level` record containing
        `contains` is logged -- a background watcher can miss an edit made
        before it started listening."""
        for _ in range(attempts):
            path.write_text(text)
            try:
                return self.wait_for(level, contains, timeout=0.25)
            except AssertionError:
                continue
        raise AssertionError(f"no {level} log containing {contains!r} after editing {path}; got {self.records}")

    def wait_for(self, level: str, contains: str, timeout: float = 5.0) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for message in self.messages(level):
                if contains in message:
                    return message
            time.sleep(0.02)
        raise AssertionError(f"no {level} log containing {contains!r}; got {self.records}")


@pytest.fixture
def logs():
    captured = LogRecords()
    handler_id = logger.add(captured.sink, level="DEBUG", format="{message}")
    yield captured
    logger.remove(handler_id)


# -- M43: tess_re's recorded answers (tests/reference.py) -----------------------

import reference  # noqa: E402


@pytest.fixture(autouse=True)
def _tre_reference(request):
    """Keys `reference.tess_re()` answers by the running test."""
    reference.begin(request.module.__name__, request.node.name)
    yield


@pytest.fixture(autouse=True)
def _no_press_carried_over():
    """`tel.press_twice` remembers the last press on a tree row (a double click is two presses within 0.4 s): a press of one test must not be the first half of a double click in the next."""
    from tess_ui import tel

    tel._last_press[:] = [None, 0.0]
    yield


def pytest_sessionfinish(session, exitstatus):
    """Recording: saved only if every test passed, so a mismatch is never
    written in as `tess_re`'s answer. An xdist worker also hands its peak memory to the run."""
    if hasattr(session.config, "workeroutput"):
        session.config.workeroutput["peak_mb"] = _peak_mb()
    if reference.RECORDING and exitstatus == 0:
        reference.STORE.save()


@pytest.fixture(autouse=True)
def os_appearance(monkeypatch):
    """The OS's light/dark appearance, as `App(dark="system")` reads it
    (M53): unknown (`None`) by default, so an app starts dark whatever the
    desktop running the tests uses. A test sets `os_appearance.dark`."""
    import tess_ui.app

    class Appearance:
        dark = None

    appearance = Appearance()
    monkeypatch.setattr(tess_ui.app, "_os_dark", lambda window: appearance.dark)
    return appearance


@pytest.fixture(autouse=True)
def _the_os_does_not_ask_for_reduced_motion(monkeypatch):
    """An `App` that follows the OS (the default) would read reduced motion from the machine running the tests: GitHub's Windows and macOS
    runners ask for it, so every animation finished at once and the tests that watch one in progress failed. A test that cares passes
    `reduced_motion=True` or `False` itself; `test_os_preferences.py` drives the OS events directly."""
    from tess_ui.app import App

    wanted = App._wanted

    def not_reduced(self, name, mode):
        return False if (name == "reduced_motion" and mode == "system") else wanted(self, name, mode)

    monkeypatch.setattr(App, "_wanted", not_reduced)


@pytest.fixture(autouse=True)
def _the_apps_density_does_not_outlive_its_test():
    """`App(density=...)` sets the expression scope's `density` (`tel._app_density`), which is module state: a later test that builds a spec with no `App` (`test_lower`)
    then saw `density: dense` on a Checkbox. Every test starts and ends with no level."""
    from tess_ui import tel

    tel._app_density.set("")
    yield
    tel._app_density.set("")


@pytest.fixture(autouse=True)
def _the_translator_does_not_outlive_its_test():
    """`T(...)` reads the shared translator (`tess_ui.i18n.translator`: catalog folders and the locale, module state): a test starts and ends with the toolkit's domain and the locale
    of the (test) environment."""
    from tess_ui import i18n

    i18n.translator.reset()
    yield
    i18n.translator.reset()


@pytest.fixture(autouse=True)
def _a_tests_apps_do_not_outlive_it():
    """An `App` listens on its window and on the language, both through module state (`listeners._WINDOWS`, `i18n.translator.locale`), and a test does not close what it makes: every
    app of a worker stayed in memory until the CI job was killed at its limit (exit 137). What a test adds to either is dropped after it; what was there before (a wider fixture's) stays."""
    from tess_ui import i18n, listeners

    windows = set(listeners._WINDOWS)
    heard = list(i18n.translator.locale._subscribers)
    yield
    for key in set(listeners._WINDOWS) - windows:
        del listeners._WINDOWS[key]
    subscribers = i18n.translator.locale._subscribers
    subscribers[:] = [callback for callback in subscribers if callback in heard]


@pytest.fixture(autouse=True)
def _the_apps_actions_do_not_outlive_its_test():
    """The `action_*` functions of an expression read the action table of the app made last (`tel._actions`, module state): a test starts and ends with none."""
    from tess_ui import tel

    tel._actions[0] = None
    yield
    tel._actions[0] = None


# -- How much memory the run took ----------------------------------------------------------------------------------------------
#
# The CI Tests job has a memory limit, and a run over it is killed with exit 137 and no name of a test. Each passing run says how close it came.

_PEAKS: dict[str, int] = {}  # xdist worker id -> its peak resident memory in MB


def _peak_mb() -> int | None:
    try:
        import resource
    except ImportError:  # Windows
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak // (1024 * 1024 if sys.platform == "darwin" else 1024)


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node, error):
    peak = getattr(node, "workeroutput", {}).get("peak_mb")
    if peak is not None:
        _PEAKS[node.gateway.id] = peak


def pytest_terminal_summary(terminalreporter):
    peaks = _PEAKS or {"main": _peak_mb()}
    if None not in peaks.values():
        terminalreporter.write_line("peak memory (MB): " + ", ".join(f"{name} {peak}" for name, peak in sorted(peaks.items())) + f"; sum {sum(peaks.values())}")
