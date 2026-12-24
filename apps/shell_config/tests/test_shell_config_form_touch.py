"""The Properties form's validation on `tess_ui.forms`: a value is checked and touched when it is committed (the focus leaving the field, or Enter), and the message under the row is the field's error."""

from test_shell_config_form_window import FormWindow, folder  # noqa: F401 - `folder` is a fixture

MESSAGE = "Elevation must be from 0 to 100 %."


def _window(folder, tmp_path, schema, **options):  # noqa: F811
    w = FormWindow(folder, tmp_path, schema, **options)
    w.open()
    w.select("Bar  Top_Bar")
    w.open_group("Fill")
    return w


def test_a_refused_value_says_nothing_until_the_field_is_left(folder, tmp_path, schema):  # noqa: F811
    w = _window(folder, tmp_path, schema)
    before = w.session.model.text
    w.focus("k:Elevation", "field")
    w.type_over("101")
    assert w.error_text() == [], "typing does not touch"
    w.tab()
    assert w.error_text() == [MESSAGE]
    assert w.node("k:Elevation", "field").get("text") == "101", "the typed text stays, to be corrected"
    assert w.session.model.text == before


def test_the_message_goes_when_the_value_is_corrected_and_the_field_left(folder, tmp_path, schema):  # noqa: F811
    w = _window(folder, tmp_path, schema)
    w.focus("k:Elevation", "field")
    w.type_over("101")
    w.key("Enter")
    assert w.error_text() == [MESSAGE], "Enter commits, so it touches too"
    w.focus("k:Elevation", "field")
    w.type_over("40")
    assert w.error_text() == [MESSAGE], "the message waits for the commit"
    w.tab()
    assert w.error_text() == [] and "Elevation: 40%" in w.session.model.text


def test_a_message_stays_while_the_form_is_built_again_and_goes_with_another_block(folder, tmp_path, schema):  # noqa: F811
    w = _window(folder, tmp_path, schema)
    w.focus("k:Elevation", "field")
    w.type_over("101")
    w.tab()
    w.vm.form_group("Fill")  # closed
    w.vm.form_group("Fill")  # and open again
    w.settle()
    assert w.error_text() == [MESSAGE]
    w.select("Monitor  Primary")
    w.select("Bar  Top_Bar")
    w.open_group("Fill")
    assert w.error_text() == []


def test_a_message_already_shown_stays_as_said_after_a_language_switch(folder, tmp_path, schema, pseudo_locale):  # noqa: F811
    w = _window(folder, tmp_path, schema, locale_dir=pseudo_locale())
    w.focus("k:Elevation", "field")
    w.type_over("101")
    w.tab()
    try:
        w.built.app.set_locale("xx")
        w.settle(6)
        assert w.error_text() == [MESSAGE]
    finally:
        w.built.app.set_locale("en")
