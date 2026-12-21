"""The rules of the Command Palette (the `CommandPalette` view; ux spec Command Palette), with no window.

`PaletteModel` holds what the palette knows: the commands as they were when it opened, the query, the rows that match (with the group headers an empty query shows), the active
row, the commands run so far, and what each key and each pointer move means. `geometry` and `row_height` are the sizes of the spec's tables.

Matching (spec, Behavior): case is folded; the query is split at runs of spaces into words; a command matches when every word is a substring of its title or of one of its
keywords (the group is not searched). A word is of class 0 when the title starts with it, 1 when it starts at a word start inside the title (after a space, hyphen, underscore,
slash, period, colon or opening parenthesis), 2 when it is elsewhere in the title, 3 when only a keyword holds it; the class of the command is the largest class of its words.
The order is the class, then the commands run recently first (the last 5), then the order the host gave. The matched runs of the title (the leftmost word-start occurrence of
each word of class 0 to 2, the leftmost occurrence when there is none; touching runs merged) are in weight 500; a keyword-only match emphasizes nothing.

With no query the rows are a "Recent" header and up to 5 recent commands, then one header per group in order of first appearance, the commands of a group in the order the host
gave, commands with no group last under "Other"; a recent command is not repeated in its group.

Not built here (the spec leaves them out of the first version): the Go to modes (`@`, `:`), commands with arguments, recents kept across runs of the app, matching by subsequence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from loguru import logger

from tess_ui import i18n, tokens
from tess_ui.breadcrumb import text_width  # the engine's own measure of a text, in the toolkit's font (`breadcrumb.measure_with(window)` says which window)
from tess_ui.i18n import N_, T

__all__ = ["Command", "MAX_RECENT", "NOT_AVAILABLE", "PaletteModel", "WORD_START", "announcement", "geometry", "level_of", "prepare", "row_height", "runs_of", "words_of"]

#: How many of the last commands run are kept, and shown under "Recent".
MAX_RECENT = 5
#: The reason a disabled command shows when the host gave none.
NOT_AVAILABLE = N_("Not available")
#: The characters after which a title has a new word.
WORD_START = " -_/.:("
#: The header of the commands that have no group.
OTHER = N_("Other")
RECENT = N_("Recent")
#: The window's edge margin, the container's padding and the line under the field.
EDGE = 8.0
PADDING = 8.0
DIVIDER = 1.0
#: The share of the window's height the container may take, and the top edge's share and bounds.
MAX_SHARE = 0.6
TOP_SHARE = 0.10
TOP_MIN = 24.0
TOP_MAX = 96.0


def level_of(density: Any) -> str:
    """The density level (`default`, `compact`, `dense`) of the view's `density` (empty is the default)."""
    return density if density in tokens.DENSITY_LEVELS else "default"


def row_height(level: str, *, reason: bool = False) -> float:
    """The height of a command row: 40, 32, 24 dp, and 60, 48, 40 with a second line for the reason."""
    return tokens.density_token(level_of(level), "palette_row_reason" if reason else "row_height")


def header_height(level: str) -> float:
    return tokens.density_token(level_of(level), "palette_header")


def geometry(window_width: float, window_height: float, level: str, content: float, max_results: int = 8) -> dict[str, float]:
    """Where the container is and how tall its list is: `width` (560, 480 or 420 dp, at most the window less 8 dp on each side), `top` (a tenth of the window's height, between 24 and 96 dp),
    `max_height` (at most 60 percent of the window's height and 8 dp from the window's bottom) and `list_height`: the smaller of `content` (the height of every row), `max_results`
    single-line rows and the room `max_height` leaves under the field."""
    level = level_of(level)
    width = max(0.0, min(tokens.density_token(level, "palette_width"), window_width - 2 * EDGE))
    top = max(TOP_MIN, min(TOP_MAX, window_height * TOP_SHARE))
    max_height = max(0.0, min(window_height * MAX_SHARE, window_height - EDGE - top))
    gap = tokens.density_token(level, "icon_label_gap")
    room = max_height - 2 * PADDING - tokens.density_token(level, "control_height") - DIVIDER - 2 * gap
    rows = max(1, int(max_results)) * row_height(level)
    return {"width": width, "top": top, "max_height": max_height, "list_height": max(0.0, min(content, rows, room))}


def _fold(text: str) -> str:
    """Unicode lowercase, a character at a time so every character keeps its place (a few lower to two characters: those stay as they are)."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in text)


def words_of(query: str) -> list[str]:
    """The words of a query: trimmed, case folded and split at runs of spaces."""
    return [w for w in _fold(query).split(" ") if w]


def _keywords(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    parts = value.split(",") if isinstance(value, str) else [str(v) for v in value] if isinstance(value, (list, tuple)) else []
    return tuple(p for p in (_fold(part).strip() for part in parts) if p)


@dataclass(frozen=True)
class Command:
    """One command of the snapshot: the fields the host gave, and its place in the host's list."""
    place: int
    title: str
    description: str
    shortcut: str
    group: str
    icon: str
    enabled: bool
    keywords: tuple[str, ...]
    item: Any  # what the host gave, handed back to it when the command is run

    @property
    def key(self) -> tuple[str, str]:
        return (self.group, self.title)

    @property
    def reason(self) -> str:
        """The second line of a disabled row."""
        return "" if self.enabled else (self.description.strip() or i18n.translate(NOT_AVAILABLE))


def prepare(items: Any, said: Optional[set[Any]] = None) -> list[Command]:
    """The commands of the host's `Commands`: an item with no `Title` is ignored and a repeated `Group` and `Title` pair is ignored after the first, each with one warning (`said` keeps
    what has been said, so a palette says it once)."""
    said = said if said is not None else set()
    out: list[Command] = []
    seen: set[tuple[str, str]] = set()
    for place, item in enumerate(items if isinstance(items, (list, tuple)) else []):
        data = item if isinstance(item, dict) else {}
        title = str(data.get("title", data.get("Title", "")) or "")
        if not title.strip():
            if ("title", place) not in said:
                said.add(("title", place))
                logger.warning("CommandPalette: command {} has no Title and is ignored", place)
            continue

        def get(name: str, default: Any = "") -> Any:
            return data.get(name.lower(), data.get(name, default))

        group = str(get("Group") or "")
        if (group, title) in seen:
            if ("twice", group, title) not in said:
                said.add(("twice", group, title))
                logger.warning("CommandPalette: the command {!r} of the group {!r} is given twice; the later one is ignored", title, group)
            continue
        seen.add((group, title))
        enabled = get("Enabled", True)
        out.append(Command(place, title, str(get("Description") or ""), str(get("Shortcut") or ""), group, str(get("Icon") or ""), enabled is not False,
                           _keywords(get("Keywords", "")), item))
    return out


def _occurrences(text: str, word: str) -> list[int]:
    found, at = [], text.find(word)
    while at >= 0:
        found.append(at)
        at = text.find(word, at + 1)
    return found


def _word_start(title: str, at: int) -> bool:
    return at == 0 or title[at - 1] in WORD_START


def _score(command: Command, words: list[str]) -> Optional[tuple[int, list[tuple[int, int]]]]:
    """`(class, spans)` of the command for the words, or None when a word is nowhere in it; `spans` are the title's matched ranges, merged."""
    title = _fold(command.title)
    worst = 0
    spans: list[tuple[int, int]] = []
    for word in words:
        at = _occurrences(title, word)
        if at:
            starts = [i for i in at if _word_start(title, i)]
            kind = 0 if at[0] == 0 else 1 if starts else 2
            first = starts[0] if starts else at[0]
            spans.append((first, first + len(word)))
        elif any(word in keyword for keyword in command.keywords):
            kind = 3
        else:
            return None
        worst = max(worst, kind)
    spans.sort()
    merged: list[tuple[int, int]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return worst, merged


def runs_of(title: str, spans: list[tuple[int, int]]) -> list[Any]:
    """The title as the runs of a `Text`: the matched ranges in weight 500, the rest as it is."""
    if not spans:
        return [title]
    out: list[Any] = []
    at = 0
    for start, end in spans:
        if start > at:
            out.append(title[at:start])
        out.append({"text": title[start:end], "weight": 500})
        at = end
    if at < len(title):
        out.append(title[at:])
    return out


def announcement(query: str, matches: int, total: int) -> str:
    """What is said once the person stops typing: "5 results", "1 result", "No commands match"; an emptied query says how many commands there are."""
    if not words_of(query):
        return T("No commands available") if total == 0 else T("{n} command", "{n} commands", total)
    if matches == 0:
        return T("No commands match")
    return T("{n} result", "{n} results", matches)


class PaletteModel:
    """See the module's note. `rows` is what the list draws, each `{kind, ...}`: a `header` (`label`) or a `row` (a command: `index` its place in the snapshot, `title`, `runs`, `group`,
    `shortcut`, `description`, `reason`, `icon`, `enabled`), every one with its `height`. `active` is the place of the active row among `rows`, -1 for none."""

    def __init__(self, level: str = "default") -> None:
        self.level = level_of(level)
        self.commands: list[Command] = []
        self.query = ""
        self.open = False
        self.recent: list[tuple[str, str]] = []
        self.rows: list[dict[str, Any]] = []
        self.active = -1
        self.count = 0  # how many commands match
        self.said: set[Any] = set()
        self.result: Optional[Command] = None

    # -- the snapshot and the query -------------------------------------------------------------------------------------------

    def begin(self, items: Any, level: Any) -> None:
        """The palette opens: the commands are these (and stay so while it is open), the query is empty and the first enabled row is active."""
        self.level = level_of(level)
        self.commands = prepare(items, self.said)
        self.query, self.open, self.result = "", True, None
        self._build()

    def set_level(self, level: Any) -> None:
        """The density changed while the palette is open: the rows take the new heights and the active row stays."""
        if level_of(level) != self.level:
            self.level = level_of(level)
            self._build(keep=True)

    def type(self, query: str) -> bool:
        """The person's edit: the list follows at once and the first enabled row is active. False when the query is as it was."""
        if query == self.query:
            return False
        self.query = query
        self._build()
        return True

    @property
    def has_icons(self) -> bool:
        """Whether any command of the snapshot has an icon: then every row keeps the icon column."""
        return any(c.icon for c in self.commands)

    def height(self) -> float:
        """The height of every row together."""
        return sum(r["height"] for r in self.rows)

    def _row(self, command: Command, words: list[str], spans: list[tuple[int, int]]) -> dict[str, Any]:
        reason = command.reason
        parts = [command.group] if command.group else []
        if command.description.strip() or reason:
            parts.append(reason or command.description.strip())
        if command.shortcut:
            parts.append(command.shortcut)
        return {"kind": "row", "index": command.place, "title": command.title, "runs": runs_of(command.title, spans),
                "group": "", "name": command.group, "tip": "", "shortcut": command.shortcut, "reason": reason, "description": ", ".join(parts), "icon": command.icon,
                "enabled": command.enabled, "height": row_height(self.level, reason=bool(reason))}

    def _header(self, label: str) -> dict[str, Any]:
        return {"kind": "header", "label": label, "height": header_height(self.level)}

    def _build(self, keep: bool = False) -> None:
        words = words_of(self.query)
        by_key = {c.key: c for c in self.commands}
        recent_keys = [k for k in self.recent if k in by_key]  # a command the snapshot lacks stays in `recent` for a later opening
        rows: list[dict[str, Any]] = []
        if words:
            scored = []
            for command in self.commands:
                got = _score(command, words)
                if got is not None:
                    rank = recent_keys.index(command.key) if command.key in recent_keys else MAX_RECENT
                    scored.append((got[0], rank, command.place, command, got[1]))
            scored.sort(key=lambda s: s[:3])
            rows = [self._row(command, words, spans) for _, _, _, command, spans in scored]
            self.count = len(rows)
        else:
            recent = [by_key[k] for k in recent_keys[:MAX_RECENT]]
            if recent:
                rows.append(self._header(i18n.translate(RECENT)))
                rows += [self._row(c, words, []) for c in recent]
            shown = {c.key for c in recent}
            groups: dict[str, list[Command]] = {}
            for command in self.commands:
                if command.key not in shown:
                    groups.setdefault(command.group, []).append(command)
            for group in [g for g in groups if g] + ([""] if "" in groups else []):
                rows.append(self._header(group or i18n.translate(OTHER)))
                rows += [self._row(c, words, []) for c in groups[group]]
            self.count = len(self.commands)
        self.rows = rows
        if keep and 0 <= self.active < len(rows) and rows[self.active]["kind"] == "row":
            return
        self.active = next((i for i, r in enumerate(rows) if r["kind"] == "row" and r["enabled"]), -1)

    def fit(self, width: float) -> None:
        """Lays the text of each row out in a container `width` wide: the group label shows only while there is a query and only if it fits beside the whole title (it hides before the title is
        cut); a title that is still cut keeps its full text as `tip` (the tooltip), the shortcut never shrinks."""
        level = self.level
        body = tokens.dense_text_size(level) or 14.0
        small = 11.0 if level == "dense" else 12.0
        gap = tokens.density_token(level, "icon_label_gap")
        inner = width - 2 * PADDING - 2 * tokens.density_token(level, "row_padding_x")
        if self.has_icons:
            inner -= tokens.density_token(level, "icon_button_icon") + gap
        querying = bool(words_of(self.query))
        for place, row in enumerate(self.rows):
            if row["kind"] != "row":
                continue
            room = inner - (text_width(row["shortcut"], small, 500.0) + gap if row["shortcut"] else 0.0)
            title = text_width(row["title"], body, 500.0 if any(isinstance(r, dict) for r in row["runs"]) else 400.0)
            group = row["name"] if querying and row["name"] else ""
            if group and title + gap + text_width(group, small, 400.0) > room:
                group = ""
            tip = row["title"] if title > room - (text_width(group, small, 400.0) + gap if group else 0.0) else ""
            if group != row["group"] or tip != row["tip"]:
                self.rows[place] = {**row, "group": group, "tip": tip}

    # -- the rows ----------------------------------------------------------------------------------------------------------------

    def reachable(self) -> list[int]:
        """The rows the keys stop at: every command row, a disabled one too (its reason is read); never a header."""
        return [i for i, r in enumerate(self.rows) if r["kind"] == "row"]

    def top_of(self, index: int) -> float:
        """How far below the top of the list row `index` starts."""
        return sum(r["height"] for r in self.rows[:index])

    def reveal(self, offset: float, viewport: float) -> float:
        """The scroll offset that shows the active row by the least scroll (the header above the first row comes with it)."""
        if not 0 <= self.active < len(self.rows):
            return offset
        if self.active == self.reachable()[0] and self.active > 0:
            top = 0.0
        else:
            top = self.top_of(self.active)
        bottom = self.top_of(self.active) + self.rows[self.active]["height"]
        if top < offset:
            return top
        if bottom > offset + viewport:
            return max(0.0, bottom - viewport)
        return offset

    # -- keys and the pointer --------------------------------------------------------------------------------------------------

    def key(self, name: str, viewport: float = 0.0) -> bool:
        """A key the field heard. Returns whether the palette used it: Down and Up wrap over the reachable rows, Page Down and Page Up go a viewport less a row without wrapping, Home and End
        are the first and the last row when the query is empty (with a query they are the text's), Enter runs the active enabled row (see `run`). Escape is the layer's."""
        name = name.casefold()
        reachable = self.reachable()
        if name in ("arrow_down", "arrow_up"):
            if not reachable:
                return True
            step = 1 if name == "arrow_down" else -1
            if self.active in reachable:
                self.active = reachable[(reachable.index(self.active) + step) % len(reachable)]
            else:
                self.active = reachable[0] if step > 0 else reachable[-1]
            return True
        if name in ("page_down", "page_up"):
            if not reachable:
                return True
            far = max(viewport - row_height(self.level), row_height(self.level))
            here = self.top_of(self.active) if self.active in reachable else (0.0 if name == "page_down" else self.height())
            if name == "page_down":
                ahead = [i for i in reachable if i > self.active]
                landing = [i for i in ahead if self.top_of(i) <= here + far]
                self.active = landing[-1] if landing else (ahead[0] if ahead else self.active if self.active in reachable else reachable[-1])
            else:
                behind = [i for i in reachable if i < self.active] if self.active in reachable else list(reachable)
                landing = [i for i in behind if self.top_of(i) >= here - far]
                self.active = landing[0] if landing else (behind[-1] if behind else self.active if self.active in reachable else reachable[0])
            return True
        if name in ("home", "end") and not words_of(self.query):
            if reachable:
                self.active = reachable[0] if name == "home" else reachable[-1]
            return True
        if name == "enter":
            self.run(self.active)
            return True
        return False

    def hover(self, index: int) -> None:
        """The pointer is over row `index`: it becomes the active row."""
        if 0 <= index < len(self.rows) and self.rows[index]["kind"] == "row":
            self.active = index

    def run(self, index: int) -> Optional[Command]:
        """Runs the command of row `index` (Enter or a press): the palette closes, the command joins the recents, and `result` is it. A disabled row, a header and no row run nothing and leave it open."""
        if not self.open or not 0 <= index < len(self.rows):
            return None
        row = self.rows[index]
        if row["kind"] != "row" or not row["enabled"]:
            return None
        command = next(c for c in self.commands if c.place == row["index"])
        self.recent = [command.key] + [k for k in self.recent if k != command.key]
        self.recent = self.recent[:MAX_RECENT]
        self.result, self.open = command, False
        return command
