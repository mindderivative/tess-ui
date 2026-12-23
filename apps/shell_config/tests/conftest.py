"""Fixtures of the Configuration Application's tests.

Every test works in its own `tmp_path`. The real-session guard of the repository's tests (`tests/real_session.py`) is applied first: no DISPLAY, no session bus, and the XDG folders
(the application's state folder among them) point at a private temporary folder. The shell is never run: the schema, `check` and `status` answers are recorded files in
`fixtures/`, and the `tesserae-shell` the application starts is a script written under `tmp_path`.

`tess_dl` needs Python 3.14; on an older Python these tests are not collected (the repository's own suite still runs there).
"""

import importlib.util
import json
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests"))
import real_session  # noqa: E402

real_session.ensure()

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"

UNAVAILABLE = importlib.util.find_spec("tess_dl") is None or sys.platform != "linux"
if UNAVAILABLE:
    collect_ignore_glob = ["test_*.py"]  # a directory run; a file named on the command line (CI's partial run) is not ignored, so the hook below skips it


def pytest_collection_modifyitems(config, items):
    """The Configuration Application is Linux only (it configures the shell, which runs on Linux). A directory run never collects its tests elsewhere (`collect_ignore_glob`), but a file named on the command
    line (CI's partial run) is collected: skip its tests on every other platform."""
    if sys.platform == "linux":
        return
    skip = pytest.mark.skip(reason="the Configuration Application is Linux only")
    for item in items:
        if HERE in Path(str(item.path)).parents:
            item.add_marker(skip)


@pytest.hookimpl(hookwrapper=True)
def pytest_make_collect_report(collector):
    """A test module of the application that cannot be imported here (no `tess_dl`: it needs Python 3.14; it is Linux only) is skipped, not an error."""
    outcome = yield
    report = outcome.get_result()
    path = getattr(collector, "path", None)
    if UNAVAILABLE and report.failed and path is not None and HERE in Path(path).parents:
        report.outcome = "skipped"
        report.longrepr = (str(path), 0, "Skipped: the Configuration Application needs tess_dl (Python 3.14) and is Linux only")


@pytest.fixture(scope="session")
def schema_text():
    return (FIXTURES / "schema.json").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def schema_data(schema_text):
    return json.loads(schema_text)


@pytest.fixture(scope="session")
def schema(schema_text):
    from tess_shell_config.schema import Schema

    return Schema.from_json(schema_text)


FAKE_SHELL = """#!/bin/sh
# A stand-in for `tesserae-shell`: it prints the recorded answers that sit beside it and logs every call. It never reads or writes anything else.
here=$(dirname "$0")
echo "$@" >> "$here/calls.log"
[ -f "$here/delay" ] && sleep "$(cat "$here/delay")"
case "$1" in
  schema) cat "$here/schema.json" ;;
  check) cat "$here/check.json"; [ -f "$here/check.fails" ] && exit 1; exit 0 ;;
  status) cat "$here/status.json"; [ -f "$here/status.fails" ] && exit 3; exit 0 ;;
  reload) cat "$here/reload.json" 2>/dev/null; [ -f "$here/reload.fails" ] && exit 3; exit 0 ;;
  *) echo "unknown command $1" >&2; exit 2 ;;
esac
"""


class FakeShell:
    """A `tesserae-shell` script in `folder`, answering with the recorded files beside it. `calls()` is what the application asked, one line per call."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "tesserae-shell"
        self.path.write_text(FAKE_SHELL)
        self.path.chmod(self.path.stat().st_mode | stat.S_IXUSR)
        (folder / "schema.json").write_text((FIXTURES / "schema.json").read_text(encoding="utf-8"))
        self.answer("check", {"ok": True, "config_dir": "<config_dir>", "files": 0, "errors": [], "omitted": 0})
        self.answer("status", {"config_dir": None})

    def answer(self, command: str, data, *, fails: bool = False) -> None:
        (self.folder / f"{command}.json").write_text(data if isinstance(data, str) else json.dumps(data))
        marker = self.folder / f"{command}.fails"
        if fails:
            marker.write_text("")
        elif marker.exists():
            marker.unlink()

    def delay(self, seconds: float) -> None:
        (self.folder / "delay").write_text(str(seconds))

    def calls(self) -> list[str]:
        log = self.folder / "calls.log"
        return log.read_text().splitlines() if log.exists() else []


@pytest.fixture
def fake_shell(tmp_path):
    return FakeShell(tmp_path / "bin")


@pytest.fixture(autouse=True)
def _keep_the_density_of_the_app_to_this_test():
    """`App(density=...)` sets the density every view and stylesheet reads (`tess_ui.tel._app_density`, one per process): the configuration window is compact, so a test that built it left every later
    test of the same process (the toolkit's, in one pytest worker) at compact. Put back what it was."""
    from tess_ui import tel

    before = tel._app_density.get()
    yield
    tel._app_density.set(before)


@pytest.fixture(autouse=True)
def _the_translator_does_not_outlive_its_test():
    """`T(...)` reads the shared translator (module state: the catalog folders and the locale). A test starts and ends with the toolkit's own domain and the locale of the environment, so a test that
    set `xx` cannot change the English of a later one."""
    from tess_ui import i18n

    i18n.translator.reset()
    yield
    i18n.translator.reset()


def pseudo_entries(catalog, forms: int = 2) -> dict[str, str]:
    """The `.mo` entries of the pseudo-locale of `catalog` (a parsed `.pot`): every message is its text between brackets (`[Save]`), and a plural message has one marker per form (`[{n} file]`,
    `[{n} files]`, then `[{n} files #2]`, ...). A test that routes a string reads the marker to prove the string went through `T`."""
    entries: dict[str, str] = {}
    for entry in catalog.entries:
        if entry.obsolete:
            continue
        key = entry.msgid if entry.plural is None else f"{entry.msgid}\0{entry.plural}"
        if entry.context is not None:
            key = f"{entry.context}\x04{key}"
        if entry.plural is None:
            entries[key] = f"[{entry.msgid}]"
        else:
            texts = [entry.msgid, entry.plural] + [f"{entry.plural} #{index}" for index in range(2, forms)]
            entries[key] = "\0".join(f"[{text}]" for text in texts[:forms])
    return entries


@pytest.fixture
def pseudo_locale(tmp_path):
    """`pseudo_locale(language="xx", pot=None, forms=2)` writes a catalog of the domain `tess_shell_config` for `language` from the committed template (or `pot`, a parsed catalog) and returns its
    folder: pass it as `build(..., locale_dir=folder)` (the domain is the app's), then `built.app.set_locale("xx")`. Every message the template holds reads as `[message]`; text that shows no
    brackets in that locale did not go through `T`."""
    from tess_shell_config.app import DOMAIN, LOCALE_DIR
    from tess_ui.i18n_tools import load_po, write_mo

    def make(language="xx", pot=None, forms=2):
        catalog = pot if pot is not None else load_po(LOCALE_DIR / f"{DOMAIN}.pot")
        folder = tmp_path / "pseudo_locale"
        plural = "nplurals=2; plural=(n != 1);" if forms == 2 else f"nplurals={forms}; plural=(n % 10 == 1 && n % 100 != 11 ? 0 : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? 1 : 2);"
        write_mo(folder / language / "LC_MESSAGES" / f"{DOMAIN}.mo", pseudo_entries(catalog, forms), plural)
        return folder

    return make
