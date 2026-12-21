"""The toolkit's own words (a button's label, a picker's month names, an announcement) go through `T`, so the `tess_ui` catalogs can translate them.

Two scans keep it so: no shipped view writes a word as plain text, and no toolkit module hands a word to a label or an announcement as a plain string. A third group loads a small German catalog and
shows a shipped view, a picker's names and an announcement in German after `app.set_locale("de")`.
"""

import ast
import datetime
import re
from pathlib import Path

import pytest

import tess_ui
from tess_ui import App, Signal, ViewModel, daterange, i18n, reorder
from tess_ui.i18n_tools import write_mo

pytest.importorskip("tess_dl")
pytest.importorskip("tess_el")

from tess_ui.spec.tdl import load_tdl_file
from tess_ui.tel import Parts

PACKAGE = Path(tess_ui.__file__).parent
VIEWS = sorted([*(PACKAGE / "views").glob("*_View.tdl"), PACKAGE / "inspector_window.tdl"])

#: The properties of a node that hold text a person reads (or a screen reader says).
WORD_PROPERTIES = {"label", "text", "title", "placeholder", "headline", "tooltip", "description", "supporting", "error", "value_text", "message", "announce", "selection_announce"}
#: The params whose default is a word: a default the view gives must be `null` and resolved in the view body with `T`, so the default follows the language.
WORD_PARAMS = WORD_PROPERTIES | {"empty", "empty_text", "add_label", "clear_label", "leading_label", "overflow_label"}

#: A plain text a view may keep: (file, property, text) to why it is not a word. Nothing is allowed today: a symbol such as `/`, `…` or `:` has no letter, and so is not a word.
ALLOWED_LITERALS: dict[tuple[str, str, str], str] = {}
#: Plain text in a Python module that is shown but not translated: (file, text) to why.
ALLOWED_PYTHON: dict[tuple[str, str], str] = {
    ("app.py", "-- fps"): "the developer's frame-rate overlay: numbers and the unit fps",
}
#: Python modules that are not the toolkit's user interface: the `tesserae` command line prints to a console.
NOT_INTERFACE = {"cli.py"}
#: A text with a letter in it is a word; one with none (`/`, `…`, `:`, `–`) is a symbol.
LETTERS = re.compile("[A-Za-z]")


def _walk(node, path=()):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, (*path, str(key)))
    elif isinstance(node, (list, tuple)):
        for index, value in enumerate(node):
            yield from _walk(value, (*path, str(index)))
    else:
        yield path, node


def _slot_words(source: str) -> list[str]:
    """The string constants of an expression that are words shown as they are: not under `T(...)`, not a dict key, subscript, comparison operand, `get` key or `format_date` pattern."""
    tree = ast.parse(source, mode="eval")
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str) and LETTERS.search(node.value)):
            continue
        parent, skip = parents.get(node), False
        while parent is not None:
            if isinstance(parent, ast.Call):
                name = parent.func.attr if isinstance(parent.func, ast.Attribute) else getattr(parent.func, "id", "")
                skip = skip or name in ("T", "format_date")
            parent = parents.get(parent)
        direct = parents.get(node)
        if isinstance(direct, (ast.Compare, ast.Subscript)) or (isinstance(direct, ast.Dict) and node in direct.keys):
            skip = True
        if isinstance(direct, ast.Call) and isinstance(direct.func, ast.Attribute) and direct.func.attr in ("get", "replace") and direct.args and direct.args[0] is node:
            skip = True
        if not skip:
            found.append(node.value)
    return found


@pytest.mark.parametrize("view", VIEWS, ids=lambda path: path.name)
def test_a_shipped_view_writes_no_word_as_plain_text(view):
    document = load_tdl_file(view)
    plain, params = [], document.get("params") or {}
    for name, spec in params.items():
        default = spec.get("default")
        if name in WORD_PARAMS and spec.get("type") == "str" and isinstance(default, str) and LETTERS.search(default):
            plain.append(f"param {name} defaults to {default!r}: make it null and write {name} if {name} is not None else T(...) where it is used")
    for path, value in _walk({key: value for key, value in document.items() if key != "params"}):
        key = next((part for part in reversed(path) if not part.isdigit()), "")
        if key not in WORD_PROPERTIES:
            continue
        if isinstance(value, Parts):
            plain.extend(f"{'.'.join(path)}: {word!r} is in an expression and not in T(...)" for source in re.findall(r"<\|(.*?)\|>", str(value), re.DOTALL) for word in _slot_words(source.strip()))
        elif isinstance(value, str) and LETTERS.search(value) and (view.name, key, value) not in ALLOWED_LITERALS:
            plain.append(f"{'.'.join(path)}: {value!r} is plain text: write <| T({value!r}) |>")
    assert not plain, f"{view.name} shows words that cannot be translated:\n" + "\n".join(plain)


def test_the_python_of_the_toolkit_hands_no_plain_word_to_a_label_or_an_announcement():
    words = {"label", "text", "title", "placeholder", "tooltip", "description", "value_text", "message", "headline", "supporting", "announce", "caption", "summary", "empty_text",
             "clear_label", "overflow_label", "add_label", "fab_label", "selection_announce"}
    plain = []
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in NOT_INTERFACE and path.parent == PACKAGE:
            continue
        relative = path.relative_to(PACKAGE).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if name in ("T", "translate"):
                continue
            given = [(keyword.arg, keyword.value) for keyword in node.keywords if keyword.arg in words]
            if name == "announce" and node.args:
                given.append(("announce", node.args[0]))
            for key, value in given:
                for part in [value] if isinstance(value, ast.Constant) else (value.values if isinstance(value, ast.JoinedStr) else []):
                    if isinstance(part, ast.Constant) and isinstance(part.value, str) and LETTERS.search(part.value) and (relative, part.value) not in ALLOWED_PYTHON:
                        plain.append(f"{relative}:{node.lineno}: {key}= has the plain text {part.value!r}: write T(...)")
    assert not plain, "words that cannot be translated:\n" + "\n".join(plain)


# -- the words in German ---------------------------------------------------------------------------------------------------------------------------

GERMAN = {
    "Select date": "Datum auswählen", "No date": "Kein Datum", "Cancel": "Abbrechen", "OK": "OK", "Switch to typing": "Zur Eingabe wechseln", "Close": "Schließen",
    "Date": "Datum", "year-month-day": "Jahr-Monat-Tag",
    "Enter a date as year-month-day between {earliest} and {latest}": "Datum als Jahr-Monat-Tag zwischen {earliest} und {latest}",
    "October": "Oktober", "March": "März", "Monday": "Montag", "Tuesday": "Dienstag", "Wednesday": "Mittwoch", "Thursday": "Donnerstag", "Friday": "Freitag", "Saturday": "Samstag",
    "Sunday": "Sonntag",
    "weekday abbreviation\x04Fri": "Fr", "month abbreviation\x04Oct": "Okt",
    "{weekday}, {day} {month} {year}": "{weekday}, {day}. {month} {year}", "{month} {day}": "{day}. {month}",
    "Moved to position {position} of {count}": "Auf Platz {position} von {count} verschoben",
    "{n} result\0{n} results": "{n} Ergebnis\0{n} Ergebnisse",
    "Today": "Heute", "Last 7 days": "Letzte 7 Tage",
    "Monday initial\x04M": "M", "Tuesday initial\x04T": "D", "Wednesday initial\x04W": "M", "Thursday initial\x04T": "D", "Friday initial\x04F": "F", "Saturday initial\x04S": "S",
    "Sunday initial\x04S": "S",
}


class Host(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open = Signal(False)
        self.date = Signal("2026-10-09")


def german_app(tmp_path, body, **options):
    """An app whose `tess_ui` domain has the German test catalog, in English to start with, showing `body` (TDL blocks) in a 600 x 700 view."""
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", GERMAN)
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        f"---\nTDL: 0.2\nName: main\n---\nContainer {{\n  Name: main\n  Style {{ Width: 600, Height: 700 }}\n  Children {{\n{body}\n  }}\n}}\n")
    app = App(root=tmp_path, width=600, height=700, domain="tess_ui", locale_dir=tmp_path / "locale", locale="en", **options)
    app.bind(Host)
    view = app.open_view("Main")
    host = app.bindings.viewmodel_for("main")
    app.show("main")
    settle(view)
    host.open.set(True)
    settle(view, 40)
    return app, view


def settle(view, frames=6):
    for _ in range(frames):
        view.window.advance(16)


def test_the_date_picker_shows_german_after_set_locale(tmp_path, monkeypatch):
    from tess_ui import tel

    monkeypatch.setattr(tel, "_local_today", lambda: datetime.date(2001, 1, 1))
    app, view = german_app(tmp_path, "    DatePicker { Name: dp, Open: <| open |>, Date: <| date |>, Week_Starts: monday }")

    def read():
        panel = lambda part: view.node("root.dp.panel." + part)
        weekdays = [panel(f"grid.weekdays.weekday[{k}]").get("label") for k in range(7)]
        initials = [panel(f"grid.weekdays.weekday[{k}].initial").get("text") for k in range(7)]
        return (panel("heading").get("text"), panel("header.chosen").get("text"), panel("month_bar.month").get("text"), weekdays, initials,
                panel("footer.ok").get("label"), panel("footer.cancel").get("label"))

    assert read() == ("Select date", "Fri, Oct 9", "October 2026", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], list("MTWTFSS"), "OK", "Cancel")
    app.set_locale("de")
    settle(view)
    assert read() == ("Datum auswählen", "Fr, Okt 9", "Oktober 2026", ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"], list("MDMDFSS"), "OK", "Abbrechen")
    day = next(key for key in view._built.specs if key.startswith("root.dp.panel.grid.week[") and key.endswith(".day[2026-10-09]"))
    assert view.node(day).get("label") == "Freitag, 9 Oktober 2026"
    app.set_locale("fr")
    settle(view)
    assert read()[0] == "Select date", "a language with no catalog reads in English"


def test_a_full_screen_dialog_names_its_close_button_in_german(tmp_path):
    body = "    Dialog { Name: d, Open: <| open |>, Fullscreen: true, Headline: Discard?, Actions { Item { Label: Save, Value: save } } }"
    app, view = german_app(tmp_path, body)
    close = view.node("root.d.panel.bar.close")
    assert close.get("label") == "Close"
    app.set_locale("de")
    settle(view)
    assert close.get("label") == "Schließen"


def test_the_error_of_a_typed_date_range_and_the_names_of_its_calendar_follow_the_language(tmp_path):
    app, _ = german_app(tmp_path, "    Container { Name: filler }")
    day = datetime.date(2026, 3, 3)
    model = daterange.RangeModel()
    model.presets = ["TODAY", "LAST_7_DAYS"]
    model.begin("", "", panels=1, today=day)
    english = (daterange.validate("2025-01-01", "", earliest="2026-01-01", latest="2026-12-31").message, daterange.day_name(day), daterange.short_date(day),
               [row["label"] for row in model.preset_rows()], [(w["initial"], w["name"]) for w in model.panels()[0]["weekdays"]][:2])
    assert english == ("Enter a date as year-month-day between 2026-01-01 and 2026-12-31", "Tuesday, 3 March 2026", "March 3", ["Today", "Last 7 days"], [("M", "Monday"), ("T", "Tuesday")])
    app.set_locale("de")
    german = (daterange.validate("2025-01-01", "", earliest="2026-01-01", latest="2026-12-31").message, daterange.day_name(day), daterange.short_date(day),
              [row["label"] for row in model.preset_rows()], [(w["initial"], w["name"]) for w in model.panels()[0]["weekdays"]][:2])
    assert german == ("Datum als Jahr-Monat-Tag zwischen 2026-01-01 und 2026-12-31", "Dienstag, 3. März 2026", "3. März", ["Heute", "Letzte 7 Tage"], [("M", "Montag"), ("D", "Dienstag")])


def test_an_announcement_is_made_in_the_language_of_the_moment_and_takes_its_plural_from_the_catalog(tmp_path):
    app, _ = german_app(tmp_path, "    Container { Name: filler }")
    assert reorder.announcement(2, 5) == "Moved to position 2 of 5"
    app.set_locale("de")
    assert reorder.announcement(2, 5) == "Auf Platz 2 von 5 verschoben"
    assert [i18n.translate("{n} result", "{n} results", n) for n in (1, 2)] == ["1 Ergebnis", "2 Ergebnisse"]


def test_format_date_writes_the_names_of_the_app_language(tmp_path):
    from tess_ui.tel import compile_expr
    from tests.helpers import MapScope

    app, _ = german_app(tmp_path, "    Container { Name: filler }")
    expression = compile_expr("format_date('2026-10-09', '%A, %e %B %Y') + ' / ' + format_date('2026-10-09', '%a, %b')")
    assert expression.evaluate(MapScope({})) == "Friday, 9 October 2026 / Fri, Oct"
    app.set_locale("de")
    assert expression.evaluate(MapScope({})) == "Freitag, 9 Oktober 2026 / Fr, Okt"
