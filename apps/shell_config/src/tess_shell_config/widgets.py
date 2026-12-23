"""The widget registry: which widget edits a key of which schema kind, and how it reads and writes TDL.

A `Widget` is made for one key (`factory(key, context)`). It does three things and knows no key by name:

- `empty()`: what the cell shows while the key is absent (the schema's default, as TDL text, is the placeholder);
- `read(value, text)`: what the cell shows for a value that is in the file, or `None` when this widget cannot show it (a call, a list it does not understand, a token reference): the form then shows
  the value as TDL text and never rewrites it unless the person edits it;
- `write(edit)`: the TDL text of the value the person made, `None` to remove the property, or `Refused` (with the message to show) when the value is not allowed and nothing is written.

`ui` is the cell shape the window's view draws (`switch`, `choice`, `field`, `length`, `sides`, `colour`, `icon`, `font`, `chord`, `list`). The registry maps a schema kind to a widget factory; a kind with no entry (a kind a higher schema
minor version adds) and a kind with no widget yet get the generic TDL text field, and the form reports which keys did (`Widget.reason`). A widget of another branch (the icon picker, the font list, the key-chord recorder, the list
editor) plugs in with one line: `registry.register("icon", IconWidget)`, plus the `ui` branch its cell needs in `Views/Main_View.tdl`. The registry ships with all of them.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from tess_dl import List, Number, Percent, String, Value, Word
from tess_ui import filesystem
from tess_ui.i18n import T
from tess_ui.key_chords import normalise as normal_chord

from tess_shell_config.schema import KeyInfo, Schema
from tess_shell_config.values import colour_text, format_number, is_reference, normal_colour, parse_number, quote

__all__ = ["Refused", "Context", "Widget", "WidgetFactory", "WidgetRegistry", "TdlWidget", "SwitchWidget", "ChoiceWidget", "NumberWidget", "LengthWidget", "SidesWidget", "ColourWidget",
           "TextWidget", "PathWidget", "IconWidget", "FontWidget", "KeyChordWidget", "ListWidget", "BlockWidget", "list_widget", "fallback", "default_registry"]


#: What `BlockWidget.write` returns for its button; `form.BlockStore` adds the block for it.
ADD_BLOCK = "\0add-block"


class Refused(Exception):
    """A value the key does not allow; `str(error)` says why and what is allowed. Nothing is written."""


class Incomplete(Exception):
    """A value the person has not finished (a list item just added or emptied, still blank): nothing is written and nothing is said; the editor keeps what they have, and the value is checked
    when it is complete."""


@dataclass(frozen=True)
class Context:
    """What a widget may need beyond its key: the schema (enums, tokens) and the folder of the open file (a path widget's start and relative paths)."""

    schema: Schema
    file_dir: Path | None = None
    folder: Path | None = None


type WidgetFactory = Callable[[KeyInfo, Context], "Widget"]


#: Labels that are not the key's name with spaces for underscores (a name that would wrap in the label column), by that spaced name (the code names no key of the schema: `test_the_code_writes_no_key_name`).
LABELS: dict[str, Callable[[], str]] = {"Tooltip When Disabled": lambda: T("Disabled Tooltip", context="key label")}


def key_label(name: str) -> str:
    """What a key is called on its row of the form."""
    spaced = name.replace("_", " ")
    shorter = LABELS.get(spaced)
    return spaced if shorter is None else shorter()


def _label(key: KeyInfo) -> str:
    return key_label(key.name)


class Widget:
    """The base: a generic TDL text field. `reason` is set on a widget the registry used because the kind has no widget of its own."""

    ui = "field"
    reason: str | None = None

    def __init__(self, key: KeyInfo, context: Context) -> None:
        self.key = key
        self.context = context

    @property
    def default(self) -> str:
        """The schema's default, as TDL text, shown as the placeholder ('' when the schema has none)."""
        return self.key.default or ""

    def empty(self) -> dict[str, Any]:
        """The cell's own properties for an absent key."""
        return {"field": "", "placeholder": self.default}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        """The cell's own properties for the value `value` whose TDL text is `text`; `None` when this widget cannot show it."""
        return {"field": text, "placeholder": self.default}

    def write(self, edit: Mapping[str, Any]) -> str | None:
        """The TDL text of the edit (`edit["text"]` for a field); `None` removes the property. Raises `Refused`."""
        text = str(edit.get("text", "")).strip()
        return text or None

    def sample_edit(self) -> dict[str, Any]:
        """An edit this widget writes without refusing it, for a test that walks the schema: the schema's default as text when it is one value, else an empty string."""
        default = self.default
        return {"text": default if default and "{" not in default and "\n" not in default else '""'}


class TdlWidget(Widget):
    """The generic field: the value as TDL text, written as typed (`tess_dl` refuses text that is not one value)."""

    def __init__(self, key: KeyInfo, context: Context, reason: str | None = None) -> None:
        super().__init__(key, context)
        self.reason = reason


class TooltipField(TdlWidget):
    """The generic field for a `tooltip` key: a Popup's name, a short quoted text or an inline block. Its sample is a text: the shell refuses an empty one ("a Tooltip text is a string that is not empty")."""

    def sample_edit(self) -> dict[str, Any]:
        return {"text": '"Tooltip text"'}


def fallback(reason: str) -> WidgetFactory:
    """A factory for a kind that has no widget of its own: the generic TDL field, with the reason the form reports."""
    return lambda key, context: TdlWidget(key, context, reason)


# -- switch ------------------------------------------------------------------------------------------------------------------------

class SwitchWidget(Widget):
    ui = "switch"

    def empty(self) -> dict[str, Any]:
        return {"checked": self.default.strip().lower() == "true", "placeholder": self.default}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, Word) and value.text in ("true", "false"):
            return {"checked": value.text == "true", "placeholder": self.default}
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        return "true" if edit.get("checked") else "false"

    def sample_edit(self) -> dict[str, Any]:
        return {"checked": True}


# -- choice ------------------------------------------------------------------------------------------------------------------------

class ChoiceWidget(Widget):
    ui = "choice"

    @property
    def choices(self) -> tuple[str, ...]:
        found = [str(c) for c in self.key.choices] if self.key.choices else []
        if not found and self.key.enum:
            found = list(self.context.schema.enums.get(self.key.enum, ()))
        return tuple(found)

    def _options(self) -> list[dict[str, str]]:
        docs = self.key.extra.get("choice_docs") or {}
        return [{"value": c, "label": c, "doc": str(docs.get(c, ""))} for c in self.choices]

    def empty(self) -> dict[str, Any]:
        return {"choices": self._options(), "current": "", "shown": self.default or T("choose", context="placeholder"), "placeholder": self.default}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, Word) and value.text in self.choices:
            return {"choices": self._options(), "current": value.text, "shown": value.text, "placeholder": self.default}
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        chosen = str(edit.get("value", ""))
        if chosen not in self.choices:
            raise Refused(T("{name} takes one of: {choices}.", name=_label(self.key), choices=", ".join(self.choices)))
        return chosen

    def sample_edit(self) -> dict[str, Any]:
        return {"value": self.choices[0] if self.choices else ""}


# -- numbers -----------------------------------------------------------------------------------------------------------------------

#: How a range reads in each place a message needs it. Each entry is a whole sentence (or a whole hint) of its own, never a range spliced into another message.
_RANGES: dict[str, dict[str, Callable[..., str]]] = {
    "between": {
        "bare": lambda **v: T("from {low} to {high}", **v),
        "whole": lambda **v: T("a whole number from {low} to {high}", **v),
        "must": lambda **v: T("{name} must be from {low} to {high}.", **v),
        "takes_whole": lambda **v: T("{name} takes a whole number, from {low} to {high}.", **v),
        "takes_number": lambda **v: T("{name} takes a number, from {low} to {high}; {text} is not one.", **v),
    },
    "above": {
        "bare": lambda **v: T("more than {low}", **v),
        "whole": lambda **v: T("a whole number more than {low}", **v),
        "must": lambda **v: T("{name} must be more than {low}.", **v),
        "takes_whole": lambda **v: T("{name} takes a whole number, more than {low}.", **v),
        "takes_number": lambda **v: T("{name} takes a number, more than {low}; {text} is not one.", **v),
    },
    "least": {
        "bare": lambda **v: T("at least {low}", **v),
        "whole": lambda **v: T("a whole number at least {low}", **v),
        "must": lambda **v: T("{name} must be at least {low}.", **v),
        "takes_whole": lambda **v: T("{name} takes a whole number, at least {low}.", **v),
        "takes_number": lambda **v: T("{name} takes a number, at least {low}; {text} is not one.", **v),
    },
    "most": {
        "bare": lambda **v: T("at most {high}", **v),
        "whole": lambda **v: T("a whole number at most {high}", **v),
        "must": lambda **v: T("{name} must be at most {high}.", **v),
        "takes_whole": lambda **v: T("{name} takes a whole number, at most {high}.", **v),
        "takes_number": lambda **v: T("{name} takes a number, at most {high}; {text} is not one.", **v),
    },
}


def _limit(number: float, unit: str) -> str:
    """One end of a range, with its unit: `%` is the application's to word, any other unit is the shell's and is shown as given."""
    text = format_number(Decimal(str(number)))
    if unit == "%":
        return T("{value} %", context="unit", value=text)
    return f"{text} {unit}" if unit else text


def _range(use: str, low: float | None, high: float | None, *, unit: str = "", exclusive: bool = False, **values: str) -> str:
    """The message of the range from `low` to `high` for `use` (a key of `_RANGES`' entries); '' when there is no limit. The unit follows the last number."""
    if low is not None and high is not None:
        return _RANGES["between"][use](low=_limit(low, ""), high=_limit(high, unit), **values)
    if low is not None:
        return _RANGES["above" if exclusive else "least"][use](low=_limit(low, unit), **values)
    return _RANGES["most"][use](high=_limit(high, unit), **values) if high is not None else ""


class NumberWidget(Widget):
    """number, whole, duration and percent: a number field with the schema's minimum, maximum, step and unit; a value outside them is refused with the range."""

    def __init__(self, key: KeyInfo, context: Context) -> None:
        super().__init__(key, context)
        self.whole = key.kind == "whole"
        self.percent = key.kind == "percent"
        self.suffix = "%" if self.percent else str(key.unit or "")
        self.exclusive = bool(key.extra.get("min_exclusive"))

    def _ranged(self, use: str, **values: str) -> str:
        return _range(use, self.key.minimum, self.key.maximum, unit=self.suffix, exclusive=self.exclusive, **values)

    @property
    def range_text(self) -> str:
        return self._ranged("bare")

    def _hint(self) -> str:
        return (self._ranged("whole") or T("a whole number")) if self.whole else self.range_text

    @property
    def shown_suffix(self) -> str:
        return T("%", context="unit") if self.percent else self.suffix

    def empty(self) -> dict[str, Any]:
        return {"field": "", "placeholder": self.default, "suffix": self.shown_suffix, "hint": self._hint(), "stepping": True}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, Number) or (isinstance(value, Percent) and self.percent):
            shown = text[:-1] if isinstance(value, Percent) else text
            return {"field": shown, "placeholder": self.default, "suffix": self.shown_suffix, "hint": self._hint(), "stepping": True}
        return None

    def check(self, number: Decimal) -> None:
        name = _label(self.key)
        if self.whole and number != number.to_integral_value():
            raise Refused(self._ranged("takes_whole", name=name) or T("{name} takes a whole number.", name=name))
        low, high = self.key.minimum, self.key.maximum
        below = low is not None and (number <= Decimal(str(low)) if self.exclusive else number < Decimal(str(low)))
        if below or (high is not None and number > Decimal(str(high))):
            raise Refused(self._ranged("must", name=name))

    def write(self, edit: Mapping[str, Any]) -> str | None:
        text = str(edit.get("text", "")).strip()
        if not text:
            return None
        if self.key.tokens and is_reference(text):
            return text
        if self.percent and text.endswith("%"):
            text = text[:-1].strip()
        number = parse_number(text)
        if number is None:
            name = _label(self.key)
            raise Refused(self._ranged("takes_number", name=name, text=repr(text)) or T("{name} takes a number; {text} is not one.", name=name, text=repr(text)))
        self.check(number)
        return format_number(number) + ("%" if self.percent else "")

    def step(self, text: str, direction: int) -> str | None:
        """The text one step up (`direction` 1) or down (-1) from `text`, kept inside the range. An empty field steps from the default, or from the minimum (else 0) when the default is not a number."""
        step = Decimal(str(self.key.step)) if self.key.step else Decimal(1)
        number = parse_number(text) if text.strip() else parse_number(self.default.rstrip("%"))
        if number is None:
            number = Decimal(str(self.key.minimum)) if self.key.minimum is not None else Decimal(0)
        moved = number + step * direction
        low, high = self.key.minimum, self.key.maximum
        if low is not None:
            moved = max(moved, Decimal(str(low)) + (step if self.exclusive and moved <= Decimal(str(low)) else 0))
        if high is not None:
            moved = min(moved, Decimal(str(high)))
        return format_number(moved)

    def sample_edit(self) -> dict[str, Any]:
        low, step = self.key.minimum, Decimal(str(self.key.step)) if self.key.step else Decimal(1)
        number = (Decimal(str(low)) + (step if self.exclusive else 0)) if low is not None else Decimal(1)
        if self.key.maximum is not None:
            number = min(number, Decimal(str(self.key.maximum)))
        return {"text": format_number(number)}


class LengthWidget(Widget):
    """A number and a unit: pixels (a whole number), a percentage, or one of the words the key allows (`AUTO`, `EXPAND`)."""

    ui = "length"

    def __init__(self, key: KeyInfo, context: Context) -> None:
        super().__init__(key, context)
        self.units = key.units or ("px", "%")
        self.words = tuple(u for u in self.units if u not in ("px", "%"))
        self.negative = bool(key.extra.get("negative"))

    def _units(self) -> list[dict[str, str]]:
        shown = {"px": T("px", context="unit"), "%": T("%", context="unit")}  # (any other unit is a word of the language: `AUTO`, `EXPAND`)
        return [{"value": u, "label": shown.get(u, u)} for u in self.units]

    def _props(self, number: str, unit: str) -> dict[str, Any]:
        return {"field": number, "unit": unit, "units": self._units(), "number_enabled": unit in ("px", "%"), "placeholder": self.default, "hint": self._hint()}

    def _hint(self) -> str:
        if not self.words:
            return T("a whole number of pixels, or a percentage")
        words = self.words[0]
        for word in self.words[1:]:
            words = T("{first} or {second}", context="list", first=words, second=word)
        return T("a whole number of pixels, or a percentage, or {words}", words=words)

    def empty(self) -> dict[str, Any]:
        default = self.default
        unit = default if default in self.words else "%" if default.endswith("%") else "px"
        return self._props("", unit)

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, Percent):
            return self._props(text[:-1], "%")
        if isinstance(value, Number):
            return self._props(text, "px")
        if isinstance(value, Word) and value.text in self.words:
            return self._props("", value.text)
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        unit = str(edit.get("unit") or "px")
        text = str(edit.get("text", "")).strip()
        name = _label(self.key)
        if unit in self.words:
            return unit
        if not text:
            return None
        if self.key.tokens and is_reference(text):
            return text
        number = parse_number(text)
        if number is None:
            if unit == "px":
                raise Refused(T("{name} takes a number of pixels; {text} is not a number.", name=name, text=repr(text)))
            raise Refused(T("{name} takes a number of percent; {text} is not a number.", name=name, text=repr(text)))
        if unit == "px" and number != number.to_integral_value():
            raise Refused(T("{name} in pixels takes a whole number.", name=name))
        if number < 0 and not self.negative:
            raise Refused(T("{name} cannot be negative.", name=name))
        return format_number(number) + ("%" if unit == "%" else "")

    def sample_edit(self) -> dict[str, Any]:
        return {"text": "10", "unit": "px"}


class SidesWidget(Widget):
    """One number for all four sides, or four in the schema's order (left, top, right, bottom; a corner key lists its own corners)."""

    ui = "sides"

    def __init__(self, key: KeyInfo, context: Context) -> None:
        super().__init__(key, context)
        arity = key.extra.get("arity") or (1, 4)
        self.arity = tuple(int(a) for a in arity)
        self.order = tuple(str(o).replace("_", " ") for o in (key.extra.get("order") or ("1", "2", "3", "4")))
        self.negative = bool(key.extra.get("negative"))
        self.auto = bool(key.extra.get("auto"))

    @property
    def can_link(self) -> bool:
        return 1 in self.arity and 4 in self.arity

    def _props(self, fields: list[str], linked: bool) -> dict[str, Any]:
        return {"fields": fields, "linked": linked, "can_link": self.can_link, "labels": list(self.order), "placeholder": self.default, "unit": str(self.key.extra.get("unit") or "")}

    def empty(self) -> dict[str, Any]:
        linked = 1 in self.arity
        return self._props([""] if linked else ["", "", "", ""], linked)

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, Number) and 1 in self.arity:
            return self._props([text], True)
        if isinstance(value, List) and len(value.items) == 4 and 4 in self.arity and all(isinstance(i, Number) or (isinstance(i, Word) and self.auto and i.text == "AUTO") for i in value.items):
            return self._props([i.text for i in value.items if isinstance(i, (Number, Word))], False)
        return None

    def _side(self, text: str, position: int) -> str:
        name = self.order[position] if position < len(self.order) else str(position + 1)
        text = text.strip() or "0"
        if self.auto and text == "AUTO":
            return text
        number = parse_number(text)
        if number is None:
            raise Refused(T("{key}: the {side} side takes a number; {text} is not one.", key=self.key.name.replace("_", " "), side=name, text=repr(text)))
        if number < 0 and not self.negative:
            raise Refused(T("{key}: the {side} side cannot be negative.", key=self.key.name.replace("_", " "), side=name))
        return format_number(number)

    def write(self, edit: Mapping[str, Any]) -> str | None:
        fields = [str(f) for f in (edit.get("fields") or [])]
        linked = bool(edit.get("linked")) and 1 in self.arity or 4 not in self.arity
        if not any(f.strip() for f in fields):
            return None
        if linked:
            return self._side(fields[0], 0)
        fields = (fields + [""] * 4)[:4]
        return "[" + ", ".join(self._side(f, i) for i, f in enumerate(fields)) + "]"

    def sample_edit(self) -> dict[str, Any]:
        return {"fields": ["4"], "linked": True}


# -- colour ------------------------------------------------------------------------------------------------------------------------

class ColourWidget(Widget):
    """The shipped ColourPicker, with alpha when the key allows it."""

    ui = "colour"

    def _props(self, colour: str) -> dict[str, Any]:
        return {"colour": colour, "alpha": bool(self.key.extra.get("alpha")), "placeholder": self.default}

    def empty(self) -> dict[str, Any]:
        default = self.default.strip()
        shown = normal_colour(default[1:-1]) if len(default) > 1 and default[0] == default[-1] == '"' else None
        return self._props(shown or "#808080")

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, String):
            shown = normal_colour(value.value)
            if shown is not None and (len(shown) == 7 or self.key.extra.get("alpha")):
                return self._props(shown)
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        picked = str(edit.get("value", "")).strip()
        shown = normal_colour(picked)
        if shown is None:
            raise Refused(T("{name} takes a colour such as {example}; {text} is not one.", name=_label(self.key), example="#4682B4", text=repr(picked)))
        if len(shown) == 9 and not self.key.extra.get("alpha"):
            raise Refused(T("{name} takes no alpha: choose an opaque colour.", name=_label(self.key)))
        return colour_text(shown)

    def sample_edit(self) -> dict[str, Any]:
        return {"value": "#336699"}


# -- text and paths ----------------------------------------------------------------------------------------------------------------

_BARE = ("name", "name_ref")


class TextWidget(Widget):
    """string, text, name, name_ref and the kinds that read as text: a text field; a `pattern` in the schema is checked before anything is written."""

    def empty(self) -> dict[str, Any]:
        return {"field": "", "placeholder": self.default}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, String):
            return {"field": value.value, "placeholder": self.default}
        if isinstance(value, (Word, Number, Percent)) and not (isinstance(value, Word) and value.text.startswith("$")):
            return {"field": text, "placeholder": self.default}
        return None

    def _check_pattern(self, text: str) -> None:
        pattern = self.key.extra.get("pattern")
        if pattern and not re.fullmatch(str(pattern), text):
            raise Refused(T("{name} must match {pattern}; {text} does not.", name=_label(self.key), pattern=pattern, text=repr(text)))

    def write(self, edit: Mapping[str, Any]) -> str | None:
        text = str(edit.get("text", ""))
        if not text.strip():
            return None
        if self.key.tokens and is_reference(text):
            return text.strip()
        if self.key.kind in _BARE:
            text = text.strip()
            self._check_pattern(text)
            return text
        self._check_pattern(text)
        if self.key.kind in ("text_or_number", "monitor_index"):
            if parse_number(text) is not None:
                low = self.key.minimum
                if low is not None and parse_number(text) < Decimal(str(low)):  # type: ignore[operator]
                    raise Refused(T("{name} must be at least {low}.", name=_label(self.key), low=low))
                return text.strip()
            if self.key.kind == "monitor_index":
                word = self.key.extra.get("word")
                if text.strip() != word:
                    raise Refused(T("{name} takes a whole number or the word {word}.", name=_label(self.key), word=word))
                return text.strip()
        return quote(text)

    def sample_edit(self) -> dict[str, Any]:
        if self.key.kind in _BARE:
            return {"text": "Sample_Name"}
        if self.key.kind == "monitor_index":
            return {"text": "0"}
        return {"text": "sample"}


class PathWidget(TextWidget):
    """A text field with a Browse button that opens the shipped FileDialog in the key's mode and filters."""

    def empty(self) -> dict[str, Any]:
        return {**super().empty(), **self._dialog()}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        shown = super().read(value, text)
        return None if shown is None else {**shown, **self._dialog()}

    def _dialog(self) -> dict[str, Any]:
        filters = self.key.extra.get("filters") or []
        return {"browse": True, "mode": str(self.key.extra.get("mode") or "open"), "filters": [{"label": " ".join(filters), "patterns": list(filters)}] if filters else []}

    def from_dialog(self, chosen: str) -> str:
        """The path the dialog gave, as the text a field commits: relative to the open file's folder when it lies under it (a path in a shell file is relative to that file), unless the key is absolute."""
        if self.key.extra.get("absolute") or self.context.file_dir is None:
            return chosen
        try:
            return Path(chosen).relative_to(self.context.file_dir).as_posix()
        except ValueError:
            return chosen

    def sample_edit(self) -> dict[str, Any]:
        return {"text": "sample.file"}


# -- icon, font, key chord ---------------------------------------------------------------------------------------------------------

class _QuotedWidget(Widget):
    """A value that is one quoted string, chosen with a toolkit widget that holds it as text (`draft` in the cell): shown from a string, written as a string, an empty one removes the property."""

    def empty(self) -> dict[str, Any]:
        return {"field": "", "placeholder": self.default}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        if isinstance(value, String):
            return {"field": value.value, "placeholder": self.default}
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        text = str(edit.get("text", "")).strip()
        return quote(text) if text else None


class IconWidget(_QuotedWidget):
    """The shipped `IconPicker` over the built-in icons and the `Icons` folder of the configuration folder, when it has one (found through the toolkit's file system, so a test can swap it)."""

    ui = "icon"

    def _folder(self) -> str:
        folder = self.context.folder
        if folder is None:
            return ""
        icons = str(folder / "Icons")
        try:
            return icons if filesystem.default().is_dir(icons) else ""
        except filesystem.FileSystemError:
            return ""

    def empty(self) -> dict[str, Any]:
        return {**super().empty(), "icons_folder": self._folder()}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        shown = super().read(value, text)
        return None if shown is None else {**shown, "icons_folder": self._folder()}

    def sample_edit(self) -> dict[str, Any]:
        return {"text": "home"}


class FontWidget(_QuotedWidget):
    """The shipped `FontList`: one family, written as a string. A list of families (the key allows a fallback order) is shown as TDL text and kept as it is."""

    ui = "font"

    def sample_edit(self) -> dict[str, Any]:
        return {"text": "Roboto"}


class KeyChordWidget(_QuotedWidget):
    """The shipped `KeyChordField`: the chord as `Ctrl+Alt+Shift+Meta+Key` (the recorder writes that order; a typed chord in any case is written in it). Text that is not a chord is refused."""

    ui = "chord"

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        shown = super().read(value, text)
        return shown if shown is not None and normal_chord(shown["field"]) is not None else None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        text = str(edit.get("text", "")).strip()
        if not text:
            return None
        chord = normal_chord(text)
        if chord is None:
            # (the chord and its modifiers are what a person types in the file, so they are values, never translated)
            raise Refused(T("{name} takes a key chord such as {example}: modifiers ({modifiers}) and one key; {text} is not one.", name=_label(self.key), example="Ctrl+Shift+F1",
                            modifiers="Ctrl, Alt, Shift, Meta", text=repr(text)))
        return quote(chord)

    def sample_edit(self) -> dict[str, Any]:
        return {"text": "Ctrl+Shift+F1"}


# -- lists -------------------------------------------------------------------------------------------------------------------------

#: The schema's list item kinds the shipped `ListEditor` has a row for, and the editor's name for each.
_ITEM_UI = {"string": "text", "text": "text", "name": "text", "number": "number", "whole": "number", "bool": "bool", "enum": "enum", "color": "colour"}
_NOT_NAME = re.compile(r"[\s,\[\]{}\":#]")


class ListWidget(Widget):
    """The shipped `ListEditor`: rows of the schema's item kind (`item_kind`: text, name, number, whole, bool, enum, colour), with the schema's range, choices and length. A lone item where the key says
    `one_or_list` reads as a list of one; the list is written `[a, b]`. An empty list is written `[]` where the key allows it (`min_length` 0), else it removes the property."""

    ui = "list"

    def __init__(self, key: KeyInfo, context: Context) -> None:
        super().__init__(key, context)
        self.kind = str(key.extra.get("item_kind") or "")
        if self.kind == "string" and "key names" in str(key.extra.get("note") or "").lower():
            self.kind = "name"  # a list of key names (Transition) is written as words: the real checker refuses quoted names: "expected a key name or a list of key names"
        self.editor = _ITEM_UI[self.kind]
        self.whole = self.kind == "whole"
        self.length = key.extra.get("length")
        self.least_items = int(self.length) if self.length else int(key.extra.get("min_length") or 0)
        self.most_items = int(self.length) if self.length else int(key.extra.get("max_length") or 0)
        self.unique = bool(key.extra.get("unique"))
        self.one_or_list = bool(key.extra.get("one_or_list"))

    @property
    def choices(self) -> tuple[str, ...]:
        found = [str(c) for c in self.key.choices] if self.key.choices else []
        if not found and self.key.enum:
            found = list(self.context.schema.enums.get(self.key.enum, ()))
        return tuple(found)

    def _props(self, items: list[Any]) -> dict[str, Any]:
        step = self.key.step or 1
        return {"items": items, "item_kind": self.editor, "choices": list(self.choices), "least": self.key.minimum, "most": self.key.maximum, "step": step,
                "min_items": self.length or 0, "max_items": self.most_items, "placeholder": self.default, "hint": self._hint()}

    def _hint(self) -> str:
        if self.length:
            return T("exactly {n} item", "exactly {n} items", int(self.length))
        parts = []
        if self.kind == "enum" and self.choices:
            parts.append(T("each one of: {choices}", choices=", ".join(self.choices)))
        if self.unique:
            parts.append(T("no repeats"))
        return ", ".join(parts)

    def empty(self) -> dict[str, Any]:
        return self._props([])

    def _item(self, value: Value) -> Any:
        """One item of a list in the file as the editor holds it, or raises `ValueError` when this item kind cannot show it."""
        if self.kind in ("string", "text"):
            if isinstance(value, String):
                return value.value
        elif self.kind == "name":
            if isinstance(value, Word) and not value.text.startswith("$"):
                return value.text
        elif self.kind in ("number", "whole"):
            if isinstance(value, Number):
                number = parse_number(value.text)
                if number is not None:
                    return int(number) if number == number.to_integral_value() else float(number)
        elif self.kind == "bool":
            if isinstance(value, Word) and value.text in ("true", "false"):
                return value.text == "true"
        elif self.kind == "enum":
            if isinstance(value, Word) and value.text in self.choices:
                return value.text
        elif self.kind == "color":
            if isinstance(value, String):
                shown = normal_colour(value.value)
                if shown is not None:
                    return shown
        raise ValueError(value.text if hasattr(value, "text") else "")

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        entries = list(value.items) if isinstance(value, List) else [value] if self.one_or_list else None
        if entries is None:
            return None
        try:
            return self._props([self._item(e) for e in entries])
        except ValueError:
            return None

    def _text_of(self, item: Any, position: int) -> str:
        name = T("{name}, item {position}", name=_label(self.key), position=position)
        if self.kind in ("string", "text"):
            return quote(str(item))
        if self.kind == "name":
            word = str(item).strip()
            if not word:
                raise Incomplete(name)  # a blank name is an item that is still being typed
            if _NOT_NAME.search(word):
                raise Refused(T("{name} takes a name (letters, digits and underscores, no spaces); {text} is not one.", name=name, text=repr(word)))
            pattern = self.key.extra.get("pattern")
            if pattern and not re.fullmatch(str(pattern), word):
                raise Refused(T("{name} must match {pattern}; {text} does not.", name=name, pattern=pattern, text=repr(word)))
            return word
        if self.kind in ("number", "whole"):
            number = parse_number(str(item))
            if number is None:
                raise Refused(T("{name} takes a number; {text} is not one.", name=name, text=repr(str(item))))
            if self.whole and number != number.to_integral_value():
                raise Refused(T("{name} takes a whole number.", name=name))
            low, high = self.key.minimum, self.key.maximum
            if (low is not None and number < Decimal(str(low))) or (high is not None and number > Decimal(str(high))):
                raise Refused(_range("must", low, high, name=name))
            return format_number(number)
        if self.kind == "bool":
            return "true" if item else "false"
        if self.kind == "enum":
            if str(item) not in self.choices:
                raise Refused(T("{name} takes one of: {choices}.", name=name, choices=", ".join(self.choices)))
            return str(item)
        shown = normal_colour(str(item))
        if shown is None:
            raise Refused(T("{name} takes a colour such as {example}; {text} is not one.", name=name, example="#4682B4", text=repr(str(item))))
        return colour_text(shown)

    def write(self, edit: Mapping[str, Any]) -> str | None:
        items = list(edit.get("items") or [])
        name = _label(self.key)
        if not items:
            return "[]" if self.key.extra.get("min_length") == 0 else None
        if self.length and len(items) != self.length:
            raise Refused(T("{name} takes exactly {n} item; there are {count}.", "{name} takes exactly {n} items; there are {count}.", int(self.length), name=name, count=len(items)))
        if self.least_items and len(items) < self.least_items:
            raise Refused(T("{name} takes at least {n} item.", "{name} takes at least {n} items.", self.least_items, name=name))
        if self.most_items and len(items) > self.most_items:
            raise Refused(T("{name} takes at most {n} item.", "{name} takes at most {n} items.", self.most_items, name=name))
        texts = [self._text_of(item, i) for i, item in enumerate(items, start=1)]
        if self.unique and len(set(texts)) != len(texts):
            raise Refused(T("{name} takes no repeated item.", name=name))
        return "[" + ", ".join(texts) + "]"

    def sample_edit(self) -> dict[str, Any]:
        count = int(self.length) if self.length else 1
        low = self.key.minimum
        sample: Any = {"text": "sample", "number": low if low is not None else 0, "bool": True, "enum": self.choices[0] if self.choices else "", "colour": "#336699"}[self.editor]
        if self.kind == "name":
            sample = "Sample_Name"
        return {"items": [sample] * count if self.editor != "enum" else [sample]}


def list_widget(key: KeyInfo, context: Context) -> Widget:
    """The list editor for a list whose item kind it has a row for; any other list keeps the generic TDL field, and the report says which item kind and why."""
    kind = str(key.extra.get("item_kind") or "")
    if kind not in _ITEM_UI:
        return TdlWidget(key, context, f"the list editor has no row for the item kind {kind or '(none given)'!r}: the list is edited as TDL text")
    return ListWidget(key, context)


# -- the registry ------------------------------------------------------------------------------------------------------------------

class BlockWidget(Widget):
    """block and shadows: a key whose value is a block of its own (`Shadows { Shadow { ... } }`, `Inner_Border { Width: 2 }`), not a value on the line. The cell is one button: Add (the block is written with its required
    keys, one edit) or Open (the block is chosen in the structure, where its own keys and children are edited). Reset removes the block. A plain value the key takes instead (a token reference such as `$elevation.max`)
    is shown as TDL text."""

    ui = "block"

    def empty(self) -> dict[str, Any]:
        return {"label": T("Add {name}", context="button", name=self.key.name), "exists": False, "placeholder": ""}

    def read(self, value: Value, text: str) -> dict[str, Any] | None:
        return None

    def write(self, edit: Mapping[str, Any]) -> str | None:
        if not edit.get("add"):
            raise Refused(T("{name} is a block: add it with the button, then edit it in the structure.", name=_label(self.key)))
        return ADD_BLOCK

    def sample_edit(self) -> dict[str, Any]:
        return {"add": True}


def block_widget(key: KeyInfo, context: Context) -> Widget:
    """The button of a key of a block; a theme token or a module param whose value is a block has no block to add to, so it is the generic TDL field."""
    if key.extra.get("token") or key.extra.get("param"):
        return TdlWidget(key, context, "a theme token or a module param whose value is a block: edited as TDL text")
    return BlockWidget(key, context)


@dataclass
class WidgetRegistry:
    """Schema kind -> widget factory. `create` never fails: a kind with no entry gets the generic TDL field and a reason."""

    factories: dict[str, WidgetFactory] = field(default_factory=dict)

    def register(self, kind: str, factory: WidgetFactory) -> None:
        """One line to plug a widget in: `registry.register("icon", IconPickerWidget)`."""
        self.factories[kind] = factory

    def create(self, key: KeyInfo, context: Context) -> Widget:
        if key.kind is None or key.kind == "":
            return TdlWidget(key, context, "the schema gives this key no kind (a key that is not built)")
        factory = self.factories.get(key.kind)
        if factory is None:
            return TdlWidget(key, context, f"the kind {key.kind!r} is not one this application knows (a newer schema minor version); shown with the generic TDL field")
        return factory(key, context)


def default_registry() -> WidgetRegistry:
    """The kinds of schema 1.1 and the widgets they get."""
    registry = WidgetRegistry()
    for kind in ("bool", "enabled"):
        registry.register(kind, SwitchWidget)
    for kind in ("enum", "input_region"):
        registry.register(kind, ChoiceWidget)
    for kind in ("number", "whole", "percent", "duration"):
        registry.register(kind, NumberWidget)
    registry.register("length", LengthWidget)
    for kind in ("sides", "radius"):
        registry.register(kind, SidesWidget)
    registry.register("color", ColourWidget)
    for kind in ("string", "text", "name", "name_ref", "text_or_number", "monitor_index", "token_ref"):
        registry.register(kind, TextWidget)
    registry.register("path", PathWidget)
    for kind in ("shadows", "block"):
        registry.register(kind, block_widget)
    registry.register("tooltip", lambda key, context: TooltipField(key, context, "a Popup's name (a bare word), a short quoted text or an inline Tooltip block: what is typed does not say which, so it is edited as TDL text"))
    registry.register("icon", IconWidget)
    registry.register("font", FontWidget)
    registry.register("key_chord", KeyChordWidget)
    registry.register("list", list_widget)
    registry.register("expression", fallback("an expression is TDL text"))
    return registry
