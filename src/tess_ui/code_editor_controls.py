"""The code editor's mind (`CodeSyntax`, the control of the `CodeEditor` view; ux spec Code Editor).

`CodeSyntaxControl` is given the view's `text` and `language` and tells the view what the text looks like: `spans` (the colors, `[start, end, role]` in characters), `folds` (the blocks that can fold,
`[first line, last line]`) and `of` (the text they were found from: the view leaves them alone while its text is another, because the engine moves colors and folds with an edit). The rules are
`tess_ui.code_editor.look`'s. A text the program sets is looked at at once; a text being typed (the view's `typed` counts the edits the person made) is looked at `REST_MS` after the last key, each key
restarting the wait.

Which of the two a change of the text was is only known after the view has run its handlers for it (the bound text is written first, `typed` is raised after it), so a change is decided on the window's next turn, except a change that rewrites more than a key can (`REWRITE` characters: a file opened or closed, an undo, a paste), which is looked at at once so that no turn has the old text's colors and blocks on the new text.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from tess_ui import code_editor
from tess_ui.mind import Mind
from tess_ui.reactive import Signal

__all__ = ["CodeSyntaxControl"]


#: A change of the text that rewrites more characters than this (the part that differs between the text before and after, whichever is longer) is not one key's.
REWRITE = 16


def rewritten(before: str, after: str) -> int:
    """How many characters differ between `before` and `after` once what they share at the start and at the end is left out: the longer of the two middles."""
    limit = min(len(before), len(after))
    head = 0
    while head < limit and before[head] == after[head]:
        head += 1
    tail = 0
    while tail < limit - head and before[len(before) - 1 - tail] == after[len(after) - 1 - tail]:
        tail += 1
    return max(len(before) - head - tail, len(after) - head - tail)


class CodeSyntaxControl(Mind):
    """The control of the widget kind `CodeSyntax` (made by the view builder; `values` are the node's properties).

    Read: `text`, `language` and `typed` (a number the view raises at each edit the person makes). Out: `spans`, `folds`, `of`."""

    READ = ("text", "language", "typed")

    def __init__(self, window: Any, values: dict[str, Any], *, theme: Any = None, listen: Any = None) -> None:
        super().__init__(window, values, theme=theme, listen=listen)
        self.spans = Signal([])
        self.folds = Signal([])
        self.of = Signal("")
        self._typed = int(values.get("typed") or 0)  # how many edits the person had made when the last change of the text was decided
        self._turn = 0  # which change of the text is being decided or waited for: only the last one is looked at
        self._language = ""
        self._last_text = ""  # the text of the last change `_follow` saw: a change that rewrites more than a key can is the program's
        self.start_soon()

    # -- what the view says ----------------------------------------------------------------------------------------------------

    def _begin(self, values: dict[str, Any]) -> None:
        self._language = self._language_of(values)
        self._turn += 1
        self._last_text = str(values.get("text") or "")
        self._typed = int(values.get("typed") or 0)
        self._look(self._last_text)

    def _follow(self, values: dict[str, Any], edited: Callable[[str], bool]) -> bool:
        language = self._language_of(values)
        text = str(values.get("text") or "")
        if language != self._language:
            self._language = language
            self._turn += 1
            self._last_text = text
            self._look(text)
            return True
        if not edited("text"):
            return False
        before, self._last_text = self._last_text, text
        if language != "TDL":  # nothing to find: the colors and the blocks are none, at once
            self._turn += 1
            self._look(text)
            return True
        if rewritten(before, text) > REWRITE:
            # More than a key or a few can change: a file opened or closed, an undo, a paste. The person's keys are told apart from the program's only after the view's handlers have
            # run (the bound text is written first, `typed` is raised after it), so the colors and the blocks of the text before would stand for one turn: the old file's fold arrows on the new text,
            # which is drawn uncolored. Looked at at once instead (a paste is one look, not one a key).
            self._turn += 1
            self._typed = int(values.get("typed") or 0)
            self._look(text)
            return True
        self._turn += 1
        turn, typed = self._turn, self._typed
        self.window.after(0, lambda: self._decide(turn, typed))
        return False

    @staticmethod
    def _language_of(values: dict[str, Any]) -> str:
        language = str(values.get("language") or "NONE").upper()
        return language if language in code_editor.LANGUAGES else "NONE"

    # -- the look --------------------------------------------------------------------------------------------------------------

    def _decide(self, turn: int, typed: int) -> None:
        """The change of the text made in turn `turn`: the person's when the view counted an edit since (`typed` was the count then), else the program's."""
        if self._dead or turn != self._turn:
            return
        mark = int(self._values.get("typed") or 0)
        if mark == typed:
            self._look_now()
            return
        self._typed = mark
        self.window.after(code_editor.REST_MS, lambda: self._rested(turn))

    def _rested(self, turn: int) -> None:
        if not self._dead and turn == self._turn:
            self._look_now()

    def _look_now(self) -> None:
        self._look(str(self._values.get("text") or ""))
        self._flush_soon()

    def _look(self, text: str) -> None:
        """Finds the colors and the blocks of `text`: the colors follow it always, the blocks only while it is read without a mistake (else the last good ones stay)."""
        spans, blocks = code_editor.look(text, self._language)
        self.spans.set(spans)
        if blocks is not None:
            self.folds.set(blocks)
        self.of.set(text)
