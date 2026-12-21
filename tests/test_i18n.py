"""Translation (`tess_ui.i18n`): catalogs read with gettext, the locale from the environment, fallbacks, plurals, context, placeholders, and `T(...)` in a view following `app.set_locale`."""

import struct

import pytest
from loguru import logger

from tess_ui import App, i18n
from tess_ui.spec.nodes import LoadError
from tess_ui.tel import ExprError, compile_expr
from tests.helpers import MapScope

HEADER = "---\nTDL: 0.2\nName: main\n---\n"


def write_mo(path, entries, plural_forms="nplurals=2; plural=(n != 1);"):
    """Writes a gettext catalog: `entries` maps a key (`'msgid'`, `'ctx\\x04msgid'`, `'one\\0many'`) to its text (plural forms joined with `\\0`)."""
    entries = {"": f"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: {plural_forms}\n", **entries}
    keys = sorted(entries)
    ids = b"".join(k.encode() + b"\0" for k in keys)
    texts = b"".join(entries[k].encode() + b"\0" for k in keys)
    count, start = len(keys), 28
    id_table, text_table = start, start + 8 * count
    id_data, text_data = text_table + 8 * count, text_table + 8 * count + len(ids)
    table_ids, table_texts, at_id, at_text = b"", b"", id_data, text_data
    for k in keys:
        table_ids += struct.pack("<II", len(k.encode()), at_id)
        table_texts += struct.pack("<II", len(entries[k].encode()), at_text)
        at_id += len(k.encode()) + 1
        at_text += len(entries[k].encode()) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<IIIIIII", 0x950412DE, 0, count, id_table, text_table, 0, 0) + table_ids + table_texts + ids + texts)


@pytest.fixture
def catalogs(tmp_path):
    folder = tmp_path / "locale"
    write_mo(folder / "de" / "LC_MESSAGES" / "demo.mo", {
        "Cancel": "Abbrechen", "menu\x04Open": "Öffnen (Menü)", "{n} file\0{n} files": "{n} Datei\0{n} Dateien",
        "Hello, {name}": "Hallo, {name}", "Brace {{x}}": "Klammer {{x}}", "Two {a} {b}": "Zwei {a} {b}", "Bad {}": "Schlecht {}",
    })
    write_mo(folder / "ru" / "LC_MESSAGES" / "demo.mo", {"{n} file\0{n} files": "{n} файл\0{n} файла\0{n} файлов"},
             "nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);")
    translator = i18n.Translator("de")
    translator.add_catalog_dir("demo", folder)
    return translator


def test_the_locale_comes_from_the_explicit_name_then_lc_all_lc_messages_lang(monkeypatch):
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(key, raising=False)
    assert i18n.resolve_locale() == "en"
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    assert i18n.resolve_locale() == "fr_FR"
    monkeypatch.setenv("LC_MESSAGES", "de_AT.UTF-8@euro")
    assert i18n.resolve_locale() == "de_AT"
    monkeypatch.setenv("LC_ALL", "ru")
    assert i18n.resolve_locale() == "ru"
    assert i18n.resolve_locale("pt-br") == "pt_BR"
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    assert i18n.resolve_locale() == "en"


def test_a_region_falls_back_to_its_language_then_to_the_source_text(catalogs):
    catalogs.set_locale("de_AT.UTF-8")
    assert i18n.languages("de_AT.UTF-8") == ["de_AT", "de"]
    assert catalogs.translate("Cancel") == "Abbrechen"
    catalogs.set_locale("fr")
    assert catalogs.translate("Cancel") == "Cancel"


def test_a_missing_message_is_the_msgid_and_is_noted_once(catalogs):
    said = []
    sink = logger.add(lambda m: said.append(str(m)), level="DEBUG", format="{message}")
    try:
        assert [catalogs.translate("Not in the catalog") for _ in range(3)] == ["Not in the catalog"] * 3
    finally:
        logger.remove(sink)
    assert len([s for s in said if "Not in the catalog" in s]) == 1


def test_plurals_follow_the_catalogs_rule_and_english_without_one(catalogs, tmp_path):
    assert [catalogs.translate("{n} file", "{n} files", n) for n in (0, 1, 2)] == ["0 Dateien", "1 Datei", "2 Dateien"]
    catalogs.set_locale("ru")
    assert [catalogs.translate("{n} file", "{n} files", n) for n in (1, 2, 5, 11, 21)] == ["1 файл", "2 файла", "5 файлов", "11 файлов", "21 файл"]
    catalogs.set_locale("fr")
    assert [catalogs.translate("{n} file", "{n} files", n) for n in (0, 1, 2)] == ["0 files", "1 file", "2 files"]


def test_context_picks_the_message_with_that_context(catalogs):
    assert catalogs.translate("Open", context="menu") == "Öffnen (Menü)"
    assert catalogs.translate("Open", context="door") == "Open"


def test_params_fill_placeholders_and_a_missing_key_stays_as_written(catalogs):
    assert catalogs.translate("Hello, {name}", params={"name": "Ada"}) == "Hallo, Ada"
    assert catalogs.translate("Two {a} {b}", params={"a": 1}) == "Zwei 1 {b}"
    assert catalogs.translate("Brace {{x}}") == "Klammer {x}"
    assert catalogs.translate("Bad {}") == "Schlecht {}"
    catalogs.set_locale("en")
    assert catalogs.translate("Value {v:>4}", params={}) == "Value {v:>4}"
    assert catalogs.translate("{n} left", n=3) == "3 left"


def test_a_plural_without_n_is_a_value_error_from_python(catalogs):
    with pytest.raises(ValueError, match="plural needs n"):
        catalogs.translate("{n} file", "{n} files")


def test_a_plural_without_n_in_an_expression_is_an_error_when_it_is_compiled():
    for text in ("T('{n} file', '{n} files')", "T('{n} file', plural='{n} files')"):
        with pytest.raises(ExprError, match="plural and no n"):
            compile_expr(text)
    compile_expr("T('{n} file', '{n} files', 2)")
    compile_expr("T('{n} file', '{n} files', n=2)")
    compile_expr("T('Open', context='menu')")
    assert compile_expr("T('Hi {who}', who=w)").evaluate(MapScope({"w": "you"})) == "Hi you"


def view_app(tmp_path, body, **args):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(
        HEADER + "Container {\n  Name: main\n  Style { Flex_Direction: vertical, Width: 300, Height: 200 }\n  Children {\n" + body + "\n  }\n}\n")
    app = App(root=tmp_path, **args)
    view = app.open_view("Main")
    app.show("main")
    for _ in range(4):
        view.window.advance(16)
    return app, view


def settle(view, n=4):
    for _ in range(n):
        view.window.advance(16)


def test_a_view_text_follows_set_locale(tmp_path, catalogs):
    folder = tmp_path / "locale"
    app, view = view_app(tmp_path, "    Text { Name: a, Text: <| T('Cancel') |>, Typography_Role: body_large, Style { Foreground: on_surface } }\n    Text { Name: b, Text: <| T('{n} file', '{n} files', 2) |>, Typography_Role: body_large, Style { Foreground: on_surface } }\n"
                                   "    Text { Name: c, Text: <| T('Hello, {name}', name='Ada') |>, Typography_Role: body_large, Style { Foreground: on_surface } }",
                         domain="demo", locale_dir=folder, locale="en")
    assert [view.node(f"root.{k}").get("text") for k in "abc"] == ["Cancel", "2 files", "Hello, Ada"]
    assert app.locale.get() == "en"
    app.set_locale("de")
    settle(view)
    assert [view.node(f"root.{k}").get("text") for k in "abc"] == ["Abbrechen", "2 Dateien", "Hallo, Ada"]
    assert app.locale.get() == "de"
    app.set_locale("fr")
    settle(view)
    assert view.node("root.a").get("text") == "Cancel"


def test_a_view_with_a_plural_and_no_n_does_not_load(tmp_path):
    with pytest.raises(LoadError, match="plural and no n"):
        view_app(tmp_path, "    Text { Name: a, Text: <| T('{n} file', '{n} files') |>, Typography_Role: body_large, Style { Foreground: on_surface } }")


def test_the_locale_of_the_app_starts_from_the_argument_or_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("LC_ALL", "de_AT.UTF-8")
    assert App(root=tmp_path).locale.get() == "de_AT"
    assert App(root=tmp_path, locale="fr").locale.get() == "fr"
    with pytest.raises(ValueError, match="domain and locale_dir go together"):
        App(root=tmp_path, domain="demo")
