"""The words the toolkit showed in English only, now routed through `T`: key and modifier names, a file's size unit and date form, the default title of a window, the label a Fab
takes from its icon, the output of the `tesserae` command and the words of the project templates. With no catalog each reads as it always did; with one, it changes."""

import time

import pytest

from tess_ui import App, ViewModel, cli, file_browser, i18n, key_chords
from tess_ui.chord_controls import ChordRecorder
from tess_ui.i18n_tools import write_mo
from tess_ui.reactive import Signal


@pytest.fixture
def german(tmp_path, monkeypatch):
    """A translator whose `tess_ui` domain has `messages` in `de`; the locale is `en` until a test turns to `de`."""

    def make(messages):
        write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "tess_ui.mo", messages)
        translator = i18n.Translator("en")
        translator.add_catalog_dir("tess_ui", tmp_path / "locale")
        monkeypatch.setattr(i18n, "translator", translator)
        return translator

    return make


# -- key and modifier names ----------------------------------------------------------------------------------------------------------------


KEYS = {"key name\x04Ctrl": "Strg", "key name\x04Escape": "Esc", "key name\x04PageUp": "Bild auf", "key name\x04Shift": "Umschalt"}


def test_a_chord_reads_as_it_always_did_with_no_catalog():
    assert key_chords.display("Ctrl+Shift+PageUp") == "Ctrl+Shift+PageUp" and key_chords.display("Ctrl+F1") == "Ctrl+F1"
    assert key_chords.display("ctrl+f1") == "ctrl+f1"  # not a canonical chord: as written


def test_a_catalog_changes_the_names_of_the_modifiers_and_the_named_keys(german):
    translator = german(KEYS)
    translator.set_locale("de")
    assert key_chords.display("Ctrl+Shift+PageUp") == "Strg+Umschalt+Bild auf"
    assert key_chords.display("Escape") == "Esc" and key_chords.display("Ctrl+A") == "Strg+A" and key_chords.display("Alt+F4") == "Alt+F4"  # a letter and an F key are not words
    assert key_chords.display("ctrl+a") == "ctrl+a"


def test_the_shown_names_are_read_back_and_the_english_ones_still_are(german):
    german(KEYS).set_locale("de")
    assert key_chords.normalise("Strg+Umschalt+Bild auf") == "Ctrl+Shift+PageUp"
    assert key_chords.normalise("strg+esc") == "Ctrl+Escape"
    assert key_chords.normalise("Ctrl+Shift+PageUp") == "Ctrl+Shift+PageUp" and key_chords.normalise("ctrl+esc") == "Ctrl+Escape"
    assert key_chords.normalise("Strg+Nope") is None


def test_the_stored_chord_is_english_whatever_the_language(german):
    german(KEYS).set_locale("de")
    assert key_chords.from_event("escape", ctrl=True) == "Ctrl+Escape"


class _Window:
    """What a `Mind` needs of a window for these tests: nothing it reads."""

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _recorder(value=""):
    recorder = ChordRecorder.__new__(ChordRecorder)
    recorder.value, recorder.draft, recorder.recording = Signal(value), Signal(value), Signal(False)
    recorder.preview, recorder.invalid, recorder.message = Signal(""), Signal(False), Signal("")
    recorder._finish = lambda chord: None
    return recorder


def test_the_chord_field_shows_the_language_and_keeps_the_english_value(german):
    translator = german(KEYS)
    recorder = _recorder()
    recorder._set("Ctrl+Escape")
    assert (recorder.value.get(), recorder.draft.get()) == ("Ctrl+Escape", "Ctrl+Escape")
    translator.set_locale("de")
    recorder._set("Ctrl+Escape")
    assert (recorder.value.get(), recorder.draft.get()) == ("Ctrl+Escape", "Strg+Esc")
    recorder._show("Ctrl+PageUp")
    assert recorder.draft.get() == "Strg+Bild auf" and not recorder.invalid.get()
    recorder._typed("Strg+Esc")  # what the field shows is a chord when it is typed back
    assert recorder.value.get() == "Ctrl+Escape" and not recorder.invalid.get()


def test_the_preview_of_the_held_modifiers_is_in_the_language(german):
    german(KEYS).set_locale("de")
    recorder = _recorder()
    recorder.recording.set(True)
    recorder._key("shift", {"ctrl": True, "alt": False, "shift": True, "meta": False})
    assert recorder.preview.get() == "Strg+Umschalt+"


# -- a file's size and date in the file dialog ---------------------------------------------------------------------------------------------


def test_sizes_and_dates_read_as_they_always_did_with_no_catalog():
    assert [file_browser.size_text(n) for n in (None, 0, 1023, 1536, 20 * 1024, 5 * 1024**2)] == ["", "0 B", "1023 B", "1.5 KB", "20 KB", "5.0 MB"]
    when = time.mktime((2026, 11, 13, 9, 30, 0, 0, 0, -1))
    assert file_browser.time_text(when) == "2026-11-13 09:30" and file_browser.time_text(None) == ""


def test_a_catalog_changes_the_size_unit_and_the_date_form(german):
    translator = german({"file size unit\x04B": "Byte", "file size unit\x04KB": "KiB", "file date format\x04%Y-%m-%d %H:%M": "%d.%m.%Y %H:%M"})
    translator.set_locale("de")
    when = time.mktime((2026, 11, 13, 9, 30, 0, 0, 0, -1))
    assert file_browser.size_text(5) == "5 Byte" and file_browser.size_text(1536) == "1.5 KiB" and file_browser.size_text(5 * 1024**2) == "5.0 MB"
    assert file_browser.time_text(when) == "13.11.2026 09:30"


# -- the default title of a window ---------------------------------------------------------------------------------------------------------


def _app_catalog(tmp_path, messages):
    write_mo(tmp_path / "locale" / "de" / "LC_MESSAGES" / "demo.mo", messages)
    return dict(root=tmp_path, domain="demo", locale_dir=tmp_path / "locale", locale="en")


def test_the_default_window_title_follows_the_language(tmp_path):
    app = App(**_app_catalog(tmp_path, {"Tesserae App": "Tesserae-Anwendung"}))
    assert app._title == "Tesserae App"
    app.set_locale("de")
    assert app._title == "Tesserae-Anwendung" and app.window.get("title") == "Tesserae-Anwendung"
    assert App(**{**_app_catalog(tmp_path, {"Tesserae App": "Tesserae-Anwendung"}), "locale": "de"})._title == "Tesserae-Anwendung"
    assert App(**{**_app_catalog(tmp_path, {"Tesserae App": "Tesserae-Anwendung"}), "locale": "de"}, title="Mine")._title == "Mine"  # a title that was given is not translated


# -- the label of a Fab -------------------------------------------------------------------------------------------------------------------


def test_a_fab_takes_its_label_from_the_icon_name_in_the_language(tmp_path):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / "Main_View.tdl").write_text("---\nTDL: 0.2\nName: main\n---\nContainer { Name: main, Children { Fab { Name: f, Icon: music_note } } }\n", encoding="utf-8")
    app = App(**_app_catalog(tmp_path, {"icon name\x04music note": "Musiknote"}))
    app.bind(type("Main", (ViewModel,), {"views": "main"}))
    view = app.open_view("Main")
    assert view.node("root.f").get("label") == "music note"  # English with no translation
    app.set_locale("de")
    assert view.node("root.f").get("label") == "Musiknote"


# -- the tesserae command ------------------------------------------------------------------------------------------------------------------


def test_the_output_of_the_command_is_as_it_was_with_no_catalog(tmp_path, capsys):
    assert cli.main(["new", "my-notes", "--dir", str(tmp_path), "--no-venv"]) == 0
    assert capsys.readouterr().out.startswith(f"made {tmp_path / 'my-notes'}; run it with\n")
    assert cli.main(["new", "1bad", "--dir", str(tmp_path)]) == 2
    assert capsys.readouterr().err == "tesserae: '1bad' isn't a project name: start with a letter; then letters, digits, - or _\n"


def test_a_catalog_changes_what_the_command_says(german, tmp_path, capsys):
    translator = german({"made {folder}; run it with\n\n    {steps}\n": "{folder} angelegt; starten mit\n\n    {steps}\n",
                         "{name} isn't a project name: start with a letter; then letters, digits, - or _": "{name} ist kein Projektname",
                         "make a new app": "eine neue App anlegen"})
    translator.set_locale("de")
    assert cli.main(["new", "my-notes", "--dir", str(tmp_path), "--no-venv"]) == 0
    assert "angelegt; starten mit" in capsys.readouterr().out
    assert cli.main(["new", "1bad", "--dir", str(tmp_path)]) == 2
    assert capsys.readouterr().err == "tesserae: '1bad' ist kein Projektname\n"
    with pytest.raises(SystemExit):
        cli._parser().parse_args(["--help"])
    assert "eine neue App anlegen" in capsys.readouterr().out


# -- the words of the project templates ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("window", [False, True])
def test_the_words_of_a_new_project_are_calls_of_t(tmp_path, window):
    folder = cli.new("my-notes", tmp_path, venv=False, window=window)
    texts = "\n".join(path.read_text(encoding="utf-8") for path in sorted(folder.rglob("*")) if path.suffix in (".py", ".tdl"))
    assert "T('Click me')" in texts and 'T("Clicked {n} times"' in texts and 'T("Hello from {name}", name="My Notes")' in texts
    assert ("T('Main')" in texts and "T('Settings')" in texts) if window else True
    cli.add_screen("UserProfile", folder)
    view = next(folder.rglob("UserProfile_View.tdl")).read_text(encoding="utf-8")
    assert "T('Back')" in view and "T('User Profile')" in view
