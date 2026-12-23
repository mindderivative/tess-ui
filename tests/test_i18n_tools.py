"""The translator tools (`tess_ui.i18n_tools`): extraction, the `.po` reader and writer, init, update, compile and check."""

import gettext

import pytest

from tess_ui import i18n, key_chords
from tess_ui.i18n_tools import (
    Catalog, Entry, check, compile_catalog, dump_po, extract, init, main, nplurals, parse_po, plural_forms, quote, scan_tdl, unquote, update,
    toolkit_root,
)

VIEW = """---
TDL: 0.2
Name: main
---
Column {
  Text { Name: title, Text: <| T('Settings') |> }
  Text { Name: count, Text: <| T('{n} file', '{n} files', count) |> }
  Text { Name: open, Text: <| T('Open', context='menu') |> }
  Text { Name: hello, Text: <| T('Hello, {name}', name=user) |> }
  Text { Name: bad, Text: <| T(label) |> }
  Text { Name: plain, Text: <| 'T(skipped)' + other.T(x) |> }
  Text { Name: again, Text: <| T('Settings') |> }
}
"""

CODE = '''
from tess_ui.i18n import N_, T, translate
import tess_ui.i18n as i18n

A = N_("Cancel")
x = translate("Open", context="door")
y = i18n.T("{n} item", "{n} items", 3)
z = T(name)
w = translate(f"a{x}")
'''


@pytest.fixture
def project(tmp_path):
    (tmp_path / "views").mkdir()
    (tmp_path / "views" / "main.tdl").write_text(VIEW)
    (tmp_path / "app.py").write_text(CODE)
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "skip.py").write_text("T('hidden')")
    return tmp_path


def test_extract_finds_literals_plurals_contexts_and_warns(project):
    catalog, warnings = extract(project, "demo")
    got = {(e.context, e.msgid, e.plural): e.refs for e in catalog.entries}
    assert got == {
        (None, "Cancel", None): ["app.py:5"],
        ("door", "Open", None): ["app.py:6"],
        (None, "{n} item", "{n} items"): ["app.py:7"],
        (None, "Settings", None): ["views/main.tdl:6", "views/main.tdl:12"],
        (None, "{n} file", "{n} files"): ["views/main.tdl:7"],
        ("menu", "Open", None): ["views/main.tdl:8"],
        (None, "Hello, {name}", None): ["views/main.tdl:9"],
    }
    assert sorted(warnings) == ["app.py:8: the message is not a string literal, so it is not extracted",
                                "app.py:9: the message is not a string literal, so it is not extracted",
                                "views/main.tdl:10: the message is not a string literal, so it is not extracted"]
    assert [e.msgstr for e in catalog.entries if e.plural] == [["", ""], ["", ""]]
    assert catalog.header["Project-Id-Version"] == "demo"


def test_extract_is_deterministic_and_the_pot_round_trips(project):
    first = dump_po(extract(project, "demo")[0])
    assert first == dump_po(extract(project, "demo")[0])
    back = parse_po(first)
    assert dump_po(back) == first
    assert "#: views/main.tdl:6 views/main.tdl:12" in first
    assert 'msgctxt "menu"' in first and 'msgid_plural "{n} files"' in first and "msgstr[1] \"\"" in first
    assert 'charset=UTF-8' in back.header["Content-Type"] and "INTEGER" in back.header["Plural-Forms"]


def test_scan_tdl_follows_lines_in_a_multiline_slot():
    found = scan_tdl("A { B: <|\n  T('x',\n    context='c')\n|> }", "f.tdl")
    assert [(f.msgid, f.context, f.line) for f in found] == [("x", "c", 2)]


def test_po_quoting_escapes_and_multiline():
    for text in ['say "hi"', "back\\slash", "tab\there", "line1\nline2\n", "ends\n", "üñí ✓", ""]:
        back = parse_po('msgid "k"\nmsgstr ' + quote(text) + "\n")
        assert back.entries[0].msgstr == [text]
    assert unquote(r'"a\"b\\c\n"') == 'a"b\\c\n'
    cat = Catalog({"Language": "de"}, [Entry('say "hi"\nthen\\go\n', ["a\tb\nc\n"], context='c"x')])
    text = dump_po(cat)
    assert 'msgid ""\n"say \\"hi\\"\\n"\n"then\\\\go\\n"' in text
    back = parse_po(text)
    assert back.entries[0].msgid == 'say "hi"\nthen\\go\n'
    assert back.entries[0].msgstr == ["a\tb\nc\n"]
    assert back.entries[0].context == 'c"x'
    assert back.header == {"Language": "de"}


def test_po_reads_plurals_obsolete_flags_and_comments():
    text = '''# translator note
#: a.py:1
#, fuzzy, python-format
msgid "{n} file"
msgid_plural "{n} files"
msgstr[0] "{n} Datei"
msgstr[1] "{n} Dateien"

#~ msgid "Old"
#~ msgstr "Alt"
'''
    cat = parse_po(text)
    one, old = cat.entries
    assert (one.plural, one.msgstr, one.flags, one.refs, one.comments) == ("{n} files", ["{n} Datei", "{n} Dateien"], ["fuzzy", "python-format"], ["a.py:1"], ["# translator note"])
    assert old.obsolete and old.msgstr == ["Alt"]
    assert parse_po(dump_po(cat)).entries == cat.entries
    with pytest.raises(ValueError, match="line 1"):
        parse_po("bogus word")


@pytest.mark.parametrize("lang, count", [("de", 2), ("fr", 2), ("ja", 1), ("ru", 3), ("pl", 3), ("cs", 3), ("ar", 6), ("he", 3), ("pt_BR", 2), ("xx", 2)])
def test_init_header_per_language(project, lang, count):
    pot = extract(project, "demo")[0]
    po = init(pot, lang)
    assert po.header["Language"] == lang and nplurals(po.header["Plural-Forms"]) == count
    assert all(len(e.msgstr) == (count if e.plural else 1) and not e.translated for e in po.entries)
    assert parse_po(dump_po(po)).header["Plural-Forms"] == po.header["Plural-Forms"]
    assert plural_forms("fr") == "nplurals=2; plural=(n > 1);" and plural_forms("pt-BR") == plural_forms("pt_BR") != plural_forms("pt")


def test_update_keeps_translations_adds_and_obsoletes(project):
    po = init(extract(project, "demo")[0], "de")
    for e in po.entries:
        if e.msgid == "Cancel":
            e.msgstr = ["Abbrechen"]
        if e.plural:
            e.msgstr = ["{n} Element", "{n} Elemente"]
    (project / "app.py").write_text('from tess_ui.i18n import T\nT("Cancel")\nT("Brand new")\nT("{n} item", "{n} things", 2)\n')
    new = update(extract(project / "app.py", "demo")[0], po)
    live = {e.msgid: e for e in new.entries if not e.obsolete}
    assert live["Cancel"].msgstr == ["Abbrechen"] and live["Cancel"].refs == ["app.py:2"]
    assert live["Brand new"].msgstr == [""]
    assert live["{n} item"].msgstr == ["{n} Element", "{n} Elemente"] and live["{n} item"].flags == ["fuzzy"]
    gone = [e.msgid for e in new.entries if e.obsolete]
    assert "Settings" in gone and "Cancel" not in gone
    assert new.header["Language"] == "de"
    text = dump_po(new)
    assert '#~ msgid "Settings"' in text
    assert [e.obsolete for e in parse_po(text).entries].count(True) == len(gone)


def test_compile_loads_with_gettext_and_translator(tmp_path):
    pot = Catalog({"Project-Id-Version": "demo"}, [
        Entry("Cancel"), Entry("{n} file", ["", ""], "{n} files"), Entry("Open", context="menu"), Entry("Skipped"), Entry("Fuzzy"),
    ])
    po = init(pot, "de")
    by_id = {e.msgid: e for e in po.entries}
    by_id["Cancel"].msgstr = ["Abbrechen"]
    by_id["{n} file"].msgstr = ["{n} Datei", "{n} Dateien"]
    by_id["Open"].msgstr = ["Öffnen"]
    by_id["Fuzzy"].msgstr, by_id["Fuzzy"].flags = ["x"], ["fuzzy"]
    folder = tmp_path / "locale"
    mo = folder / "de" / "LC_MESSAGES" / "demo.mo"
    mo.parent.mkdir(parents=True)
    mo.write_bytes(compile_catalog(po))
    catalog = gettext.translation("demo", str(folder), ["de"])
    assert catalog.gettext("Cancel") == "Abbrechen"
    assert catalog.pgettext("menu", "Open") == "Öffnen"
    assert catalog.ngettext("{n} file", "{n} files", 1) == "{n} Datei"
    assert catalog.ngettext("{n} file", "{n} files", 5) == "{n} Dateien"
    assert catalog.gettext("Skipped") == "Skipped" and catalog.gettext("Fuzzy") == "Fuzzy"
    translator = i18n.Translator()
    translator.add_catalog_dir("demo", folder)
    translator.set_locale("de")
    assert translator.translate("Cancel") == "Abbrechen"
    assert translator.translate("{n} file", "{n} files", 3) == "3 Dateien"


def test_command_line_runs_the_whole_workflow(project, tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["extract", str(project), "--domain", "demo", "-o", "locale/demo.pot"]) == 0
    assert "warning:" in capsys.readouterr().err
    assert main(["init", "locale/demo.pot", "ru", "-o", "locale/ru/LC_MESSAGES/demo.po"]) == 0
    po = tmp_path / "locale/ru/LC_MESSAGES/demo.po"
    assert main(["update", "locale/demo.pot", str(po)]) == 0
    assert main(["compile", str(po), "-o", str(tmp_path / "ru.mo")]) == 0
    assert (tmp_path / "ru.mo").read_bytes()[:4] == b"\xde\x12\x04\x95"
    assert main(["check", str(po)]) == 0
    assert main(["extract"]) == 2


def test_check_catches_placeholders_and_plural_counts():
    po = Catalog({"Plural-Forms": "nplurals=3; plural=(n%10==1 ? 0 : 1);"}, [
        Entry("Hello, {name}", ["Hallo"]),
        Entry("Hello again, {name}", ["Hallo, {who}, {name}"]),
        Entry("{n} file", ["{n} Datei", "{n} Dateien"], "{n} files"),
        Entry("Fine {a}", ["Gut {a}"]),
        Entry("Brace {{x}}", ["Klammer {{x}}"]),
        Entry("Untranslated {a}"),
        Entry("Old {a}", ["Alt"], obsolete=True),
    ])
    problems = check(po)
    assert len(problems) == 3
    assert any("'Hello, {name}'" in p and "{name} is missing" in p for p in problems)
    assert any("{who}" in p and "which the message does not" in p for p in problems)
    assert any("2 plural forms, the header says 3" in p for p in problems)


def test_the_toolkit_template_lists_every_table_word_with_the_context_it_is_looked_up_with():
    catalog, _ = extract(toolkit_root(), "tess_ui")
    listed = {(e.context, e.msgid) for e in catalog.entries}
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    wanted = {("key name", name) for name in (*key_chords.MODIFIERS, *key_chords._KEY_WORDS)}
    wanted |= {("month abbreviation", m) for m in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}
    wanted |= {("weekday abbreviation", d[:3]) for d in days} | {(f"{d} initial", d[0]) for d in days}
    wanted |= {("file size unit", u) for u in ("B", "KB", "MB", "GB", "TB")} | {("file date format", "%Y-%m-%d %H:%M")}
    wanted |= {("color channel abbreviation", w) for w in ("Hex", "R", "G", "B", "A")}
    assert wanted <= listed, sorted(wanted - listed)
