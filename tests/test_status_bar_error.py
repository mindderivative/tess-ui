"""Status Bar AC-STB-5, 7, 10, 12: the error message variant and how messages are announced."""

from test_status_bar import opened, role, text


def error_bar(tmp_path, items):
    return opened(tmp_path, items=items)


def test_an_error_item_has_error_text_a_leading_icon_and_is_an_alert_AC_STB_10(tmp_path):
    view, _ = error_bar(tmp_path, "Items { Item { Text: Ready } Item { Text: Disk full, Error: true, Side: end } }")
    assert text(view, "section[end].note[0].error_note").get("role") == "alert"
    assert text(view, "section[end].note[0].error_note.error_text").get("fill") == role(view, "error")
    assert text(view, "section[end].note[0].note_icon").get("layout_width") == 16.0
    assert text(view, "section[start].note[0].note_text").get("fill") == role(view, "on_surface_variant")


def test_kind_error_is_the_same_and_an_icon_of_its_own_wins_AC_STB_5(tmp_path):
    view, _ = error_bar(tmp_path, "Items { Item { Text: Bad, Kind: error, Icon: home } }")
    assert text(view, "section[start].note[0].error_note.error_text").get("fill") == role(view, "error")
    assert text(view, "section[start].note[0].note_icon").get("fill") == role(view, "error")


def test_an_error_is_assertive_and_other_text_polite_AC_STB_7(tmp_path):
    view, _ = error_bar(tmp_path, "Items { Item { Text: Ready } Item { Text: Disk full, Error: true, Side: end } }")
    assert text(view, "section[end].note[0].error_note.error_text").get("live") == "assertive"
    assert text(view, "section[start].note[0].note_text").get("live") == "polite"


def test_the_same_text_set_twice_changes_nothing_so_it_is_announced_once_AC_STB_7(tmp_path):
    view, vm = opened(tmp_path, "Text: <| msg |>", items="")
    note = text(view, "section[start].note[0].note_text")
    vm.msg.set("Saved")
    view.window.advance(16)
    vm.msg.set("Saved")
    view.window.advance(16)
    assert text(view, "section[start].note[0].note_text") is note and note.get("text") == "Saved"
