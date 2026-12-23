"""The point under the pointer in a rich editor (UI-11): `RichBinding.offset_at` and `link_at` ask the engine's text input where a point is (`Node.offset_at`, when it has it), and the hand cursor over a link follows.
Part of it runs with a stand-in node (any engine); the rest needs an engine whose text input has `offset_at` and link spans, and is skipped otherwise."""

import pytest

from tess_ui.rich_editor import RichBinding
from tess_ui.richtext_model import Marks, RichDoc
from tess_ui.spec import richtext
from tests.test_rich_editor import Rig


class FakeNode:
    """A text input of 10 pixels a letter on one row, with the call the newest engine adds (`offset_at`: UTF-8 bytes) when `has_offset` is true."""

    def __init__(self, text, has_offset=True):
        self.props = {"text": text, "selection": (0, 0), "cursor": "text"}
        if has_offset:
            self.offset_at = self._offset_at

    def get(self, name):
        return self.props[name]

    def set(self, **props):
        self.props.update(props)

    def _byte_of(self, char):
        return len(self.props["text"][:char].encode())

    def _offset_at(self, x, y):
        if x != x or x in (float("inf"), float("-inf")):
            raise ValueError("not finite")
        chars = max(0, min(len(self.props["text"]), round(x / 10)))
        return self._byte_of(chars)

    def text_rects(self, start, end):
        a, b = len(self.props["text"].encode()[:start].decode()), len(self.props["text"].encode()[:end].decode())
        return [(a * 10.0, 0.0, (b - a) * 10.0, 20.0)]


def binding(text, marks, *, has_offset=True, read_only=False):
    node = FakeNode(text, has_offset)
    return node, RichBinding(None, node, RichDoc(text, marks), scheme=lambda: None, listen=lambda *a: (lambda: None), read_only=read_only)


class Event:
    def __init__(self, x=None, y=None, ctrl=False):
        self.x, self.y, self.ctrl = x, y, ctrl


@pytest.fixture
def links(monkeypatch):
    monkeypatch.setattr(richtext, "engine_keys", lambda window: frozenset({"link", "font_size", "font_family"}))


def test_offset_at_gives_characters_of_the_doc_from_the_engines_bytes(links):
    _, b = binding("é😀 ab", [])
    assert [b.offset_at(x, 5) for x in (0, 10, 20, 30, 1000)] == [0, 1, 2, 3, 5]  # the engine counts bytes (é is 2, the emoji 4), the doc characters


def test_without_the_call_there_is_no_offset_and_no_link(monkeypatch):
    monkeypatch.setattr(richtext, "engine_keys", lambda window: frozenset())
    node, b = binding("hello world", [(0, 5, Marks(link="https://example.org/terms"))], has_offset=False)
    assert b.offset_at(5, 5) is None and b.link_at(5, 5) is None
    b._hover(Event(5, 5, ctrl=True))
    assert node.get("cursor") == "text"


def test_a_point_that_is_not_a_number_is_no_offset(links):
    _, b = binding("hello", [])
    assert b.offset_at(float("nan"), 0) is None and b.offset_at("a", 0) is None


def test_link_at_names_the_link_the_point_is_in(links):
    _, b = binding("hello world", [(0, 5, Marks(link="https://example.org/terms")), (6, 11, Marks(link="https://example.org/more"))])
    terms, more = "https://example.org/terms", "https://example.org/more"
    assert [b.link_at(x, 5) for x in (2, 28, 49, 52, 65, 108)] == [terms, terms, terms, None, more, more]
    assert b.link_at(2, 25) is None  # below the row


def test_the_cursor_is_a_hand_over_a_link_a_click_would_follow(links):
    node, b = binding("hello world", [(0, 5, Marks(link="https://example.org/terms"))])
    b._hover(Event(12, 5))
    assert node.get("cursor") == "text"  # an editable input: Ctrl+click follows
    b._hover(Event(12, 5, ctrl=True))
    assert node.get("cursor") == "pointer"
    b._hover(Event(80, 5, ctrl=True))
    assert node.get("cursor") == "text"
    b._hover(Event(12, 5, ctrl=True))
    b._hover(Event())  # the pointer left
    assert node.get("cursor") == "text"
    node, b = binding("hello world", [(0, 5, Marks(link="https://example.org/terms"))], read_only=True)
    b._hover(Event(12, 5))
    assert node.get("cursor") == "pointer"


def test_the_real_engine_finds_the_offset_and_the_link_of_a_point(tmp_path):
    rig = Rig(tmp_path, RichDoc("héllo world", [(0, 5, Marks(link="https://example.org/terms"))]))
    if not (callable(getattr(rig.field, "offset_at", None)) and "link" in richtext.engine_keys(rig.view.window)):
        pytest.skip("the engine's text input has no offset_at or no link in its spans")
    binding_ = rig.view._rich["root.notes.body.editor"][1]
    left, top, width, height = rig.field.text_rects(0, 1)[0]
    assert binding_.offset_at(left + 1, top + height / 2) == 0
    assert binding_.offset_at(left + 1000, top + height / 2) == 11  # past the end of the row: the end of the text
    assert binding_.link_at(left + width / 2, top + height / 2) == "https://example.org/terms"
    last = rig.field.text_rects(10, 11)[0]
    assert binding_.link_at(last[0] + 1, last[1] + 1) is None


def test_the_real_engine_shows_a_hand_over_a_link_with_ctrl_held(tmp_path):
    rig = Rig(tmp_path, RichDoc("hello world", [(0, 5, Marks(link="https://example.org/terms"))]))
    if not (callable(getattr(rig.field, "offset_at", None)) and "link" in richtext.engine_keys(rig.view.window)):
        pytest.skip("the engine's text input has no offset_at or no link in its spans")
    window = rig.view.window
    window.simulate("pointer_move", rig.field, x=14, y=14, ctrl=True)
    rig.settle(2)
    assert rig.field.get("cursor") == "pointer"
    window.simulate("pointer_move", rig.field, x=300, y=100, ctrl=True)
    rig.settle(2)
    assert rig.field.get("cursor") == "text"
