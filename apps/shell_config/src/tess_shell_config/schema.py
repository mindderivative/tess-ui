"""The shell's exported schema, read into typed classes.

`tesserae-shell schema --json` says what can be written: every root block, block, setting, module, token, event and action, with each key's
kind, choices, default (as TDL text), doc and range. This module reads that JSON and nothing else: **no key name, enum value or default
is written in this application's code**; a form, an "add" menu or a default is looked up here.

Versions. `schema_version` is `major.minor`. A major version the application does not know is refused (`UnsupportedSchemaVersion`, naming
both versions); a higher minor is read, and what it adds is kept in each class's `extra` so a later form can show it with the generic
widget of its kind.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from fnmatch import fnmatchcase
from typing import Any

from tess_ui.i18n import T

__all__ = [
    "SUPPORTED_MAJOR", "SchemaError", "UnsupportedSchemaVersion", "Schema", "KindInfo", "KeyInfo", "BlockInfo", "TokenInfo", "ModuleInfo", "ParamInfo", "PopupInfo",
    "EventInfo", "ActionInfo", "ActionArg", "parse_version", "load_schema",
]

#: The one major version of the schema this application reads.
SUPPORTED_MAJOR = 1


#: The message for a part of the schema that is not a table, by what the part is; `{name}` is the schema's own name for it. A whole sentence each, so that a language can order it.
_NOT_A_TABLE: dict[str, Callable[..., str]] = {
    "document": lambda **v: T("The schema's document is not a table."),
    "key": lambda **v: T("The schema's key {name} is not a table.", **v),
    "param": lambda **v: T("The schema's param {name} is not a table.", **v),
    "block": lambda **v: T("The schema's block {name} is not a table.", **v),
    "keys": lambda **v: T("The schema's {name} keys is not a table.", **v),
    "style": lambda **v: T("The schema's {name} style is not a table.", **v),
    "token": lambda **v: T("The schema's token {name} is not a table.", **v),
    "popup": lambda **v: T("The schema's popup {name} is not a table.", **v),
    "module": lambda **v: T("The schema's module {name} is not a table.", **v),
    "params": lambda **v: T("The schema's {name} params is not a table.", **v),
    "values": lambda **v: T("The schema's {name} values is not a table.", **v),
    "event": lambda **v: T("The schema's event {name} is not a table.", **v),
    "settings": lambda **v: T("The schema's settings is not a table."),
    "settings section": lambda **v: T("The schema's settings {name} is not a table.", **v),
    "tokens": lambda **v: T("The schema's tokens is not a table."),
    "token group": lambda **v: T("The schema's tokens {name} is not a table.", **v),
    "popups": lambda **v: T("The schema's popups is not a table."),
    "popups list": lambda **v: T("The schema's popups list is not a table."),
    "kinds": lambda **v: T("The schema's kinds is not a table."),
    "roots": lambda **v: T("The schema's roots is not a table."),
    "blocks": lambda **v: T("The schema's blocks is not a table."),
    "events": lambda **v: T("The schema's events is not a table."),
    "enums": lambda **v: T("The schema's enums is not a table."),
    "modules": lambda **v: T("The schema's modules is not a table."),
    "action": lambda **v: T("The schema's action is not a table."),
}


class SchemaError(ValueError):
    """The schema is not the shape this application reads."""


class UnsupportedSchemaVersion(SchemaError):
    """The schema's major version is not the one this application knows."""

    def __init__(self, found: str, supported_major: int = SUPPORTED_MAJOR) -> None:
        self.found = found
        self.supported_major = supported_major
        super().__init__(T("The shell exports schema {found}; this application reads schema {major}.x. Update the application or use a shell that exports schema {major}.x.", found=found, major=supported_major))


def parse_version(text: Any) -> tuple[int, int]:
    """`"1.1"` -> `(1, 1)`; a bare `"2"` is `(2, 0)`. Raises `SchemaError` for anything else."""
    try:
        parts = str(text).strip().split(".")
        major = int(parts[0])
        minor = int(parts[1]) if len(parts) > 1 else 0
    except (ValueError, IndexError):
        raise SchemaError(T("The schema's version {version} is not major.minor.", version=repr(text))) from None
    return major, minor


def _tuple(value: Any) -> tuple[Any, ...]:
    return tuple(value) if isinstance(value, (list, tuple)) else ()


def _strings(value: Any) -> tuple[str, ...]:
    return tuple(str(v) for v in value) if isinstance(value, (list, tuple)) else ()


def _kind(raw: Mapping[str, Any]) -> str:
    """A record's kind: `string` when the record names none at all, `""` when the schema says `null` (a key that is not built has no kind)."""
    kind = raw.get("kind", "string")
    return "" if kind is None else str(kind)


def _mapping(value: Any, what: str, name: str = "") -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise SchemaError(_NOT_A_TABLE[what](name=name))
    return value


#: The fields every record reads itself; anything else lands in `extra`.
_KEY_FIELDS = ("kind", "choices", "enum", "default", "doc", "slot", "required", "built", "group", "tokens", "preferred_tokens")


@dataclass(frozen=True)
class KindInfo:
    """One entry of the `kinds` table: the widget family (`ui`) a key of this kind gets, with a note and the shell's own kinds it covers."""

    name: str
    ui: str
    note: str
    model_kinds: tuple[str, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class KeyInfo:
    """A key of a root block, block, style, setting or module param. `extra` holds the optional hints (range, units, arity, ...) by their schema names."""

    name: str
    kind: str
    doc: str
    default: str | None
    choices: tuple[Any, ...] | None
    enum: str | None
    slot: bool
    required: bool
    built: bool
    group: str | None
    tokens: tuple[str, ...]
    preferred_tokens: tuple[str, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)

    @property
    def minimum(self) -> float | None:
        return self.extra.get("min")

    @property
    def maximum(self) -> float | None:
        return self.extra.get("max")

    @property
    def step(self) -> float | None:
        return self.extra.get("step")

    @property
    def unit(self) -> str | None:
        return self.extra.get("unit")

    @property
    def units(self) -> tuple[str, ...]:
        return _strings(self.extra.get("units"))

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> KeyInfo:
        raw = _mapping(raw, "key", name)
        choices = raw.get("choices")
        return cls(
            name=name, kind=_kind(raw), doc=str(raw.get("doc") or ""),
            default=None if raw.get("default") is None else str(raw["default"]),
            choices=tuple(choices) if isinstance(choices, (list, tuple)) else None,
            enum=None if raw.get("enum") is None else str(raw["enum"]),
            slot=bool(raw.get("slot", False)), required=bool(raw.get("required", False)), built=bool(raw.get("built", True)),
            group=None if raw.get("group") is None else str(raw["group"]),
            tokens=_strings(raw.get("tokens")), preferred_tokens=_strings(raw.get("preferred_tokens")),
            extra={k: v for k, v in raw.items() if k not in _KEY_FIELDS})


def _declared_events(value: Any) -> Mapping[str, str]:
    """The events a module raises itself as `{name: doc}`: the export writes either that table or a list of `{name, doc}` records."""
    if isinstance(value, Mapping):
        return {str(k): str(v or "") for k, v in value.items()}
    return {str(e["name"]): str(e.get("doc") or "") for e in _tuple(value) if isinstance(e, Mapping) and "name" in e}


@dataclass(frozen=True)
class ParamInfo:
    """A param of a shipped module: its declared `type` and `kind` (the widget family), default text and doc."""

    name: str
    type: str
    kind: str
    doc: str
    default: str | None
    required: bool
    extra: Mapping[str, Any] = field(default_factory=dict)

    @property
    def minimum(self) -> float | None:
        return self.extra.get("min")

    @property
    def maximum(self) -> float | None:
        return self.extra.get("max")

    @property
    def step(self) -> float | None:
        return self.extra.get("step")

    @property
    def unit(self) -> str | None:
        return self.extra.get("unit")

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> ParamInfo:
        raw = _mapping(raw, "param", name)
        return cls(name=name, type=str(raw.get("type", "")), kind=_kind(raw), doc=str(raw.get("doc") or ""),
                   default=None if raw.get("default") is None else str(raw["default"]), required=bool(raw.get("required", False)),
                   extra={k: v for k, v in raw.items() if k not in ("type", "kind", "doc", "default", "required")})


@dataclass(frozen=True)
class BlockInfo:
    """A root block or a block: its head words, keys, style keys, events, the sets of keys of which one set is required (`required`), the blocks it may hold."""

    name: str
    doc: str
    heads: tuple[str, ...]
    keys: Mapping[str, KeyInfo]
    style: Mapping[str, KeyInfo]
    events: tuple[str, ...]
    required: tuple[tuple[str, ...], ...]
    repeatable: bool
    allowed_children: tuple[str, ...]
    module_calls: bool
    example: str
    not_built: tuple[str, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)

    def all_keys(self) -> dict[str, KeyInfo]:
        """The keys, then the style keys (a style key is a key of the block's `Style` block)."""
        return {**self.keys, **self.style}

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> BlockInfo:
        raw = _mapping(raw, "block", name)
        known = ("doc", "heads", "keys", "style", "events", "required", "repeatable", "allowed_children", "module_calls", "example", "not_built")
        return cls(
            name=name, doc=str(raw.get("doc") or ""), heads=_strings(raw.get("heads")),
            keys={k: KeyInfo.read(k, v) for k, v in _mapping(raw.get("keys") or {}, "keys", name).items()},
            style={k: KeyInfo.read(k, v) for k, v in _mapping(raw.get("style") or {}, "style", name).items()},
            events=_strings(raw.get("events")), required=tuple(_strings(group) for group in _tuple(raw.get("required"))),
            repeatable=bool(raw.get("repeatable", False)), allowed_children=_strings(raw.get("allowed_children")),
            module_calls=bool(raw.get("module_calls", False)), example=str(raw.get("example") or ""), not_built=_strings(raw.get("not_built")),
            extra={k: v for k, v in raw.items() if k not in known})


@dataclass(frozen=True)
class TokenInfo:
    """A theme token: `group` and `name` make the reference `ref` (`$group.name`); `modes` are the modes that override it in the shell's own theme."""

    group: str
    name: str
    kind: str
    ref: str
    default: str | None
    doc: str
    modes: tuple[str, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)

    @property
    def minimum(self) -> float | None:
        return self.extra.get("min")

    @property
    def maximum(self) -> float | None:
        return self.extra.get("max")

    @classmethod
    def read(cls, group: str, name: str, raw: Mapping[str, Any]) -> TokenInfo:
        raw = _mapping(raw, "token", f"{group}.{name}")
        return cls(group=group, name=name, kind=_kind(raw), ref=str(raw.get("ref") or f"${group}.{name}"),
                   default=None if raw.get("default") is None else str(raw["default"]), doc=str(raw.get("doc") or ""), modes=_strings(raw.get("modes")),
                   extra={k: v for k, v in raw.items() if k not in ("kind", "ref", "default", "doc", "modes")})


@dataclass(frozen=True)
class PopupInfo:
    """One popup a module opens by default (schema 1.2 `popups`): the module that shows it, the block it holds, and its placement. `values` are the defaults by the schema's own
    names (the keys of the `Popup` root block, in lower case), a `max_height` as written: `{"value": 60.0, "unit": "%"}`."""

    name: str
    shown_by: str
    content: str
    doc: str
    values: Mapping[str, Any]

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> PopupInfo:
        raw = _mapping(raw, "popup", name)
        return cls(name=name, shown_by=str(raw.get("shown_by") or ""), content=str(raw.get("content") or ""), doc=str(raw.get("doc") or ""),
                   values={k: v for k, v in raw.items() if k not in ("shown_by", "content", "doc")})


@dataclass(frozen=True)
class ModuleInfo:
    """A shipped module: its params, the block it is rooted in, the events it raises, the common keys of a call and the actions it takes."""

    name: str
    doc: str
    params: Mapping[str, ParamInfo]
    root_block: str
    events: tuple[str, ...]
    common_keys: tuple[str, ...]
    actions: tuple[Any, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)
    #: Schema 1.70: what the module sends and its layout reads, `{name: {"type", "doc"[, "fields"]}}` (help for an expression; the form shows it read-only).
    values: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    #: Schema 1.70: the events the module raises itself, `{name: doc}`; a call takes the handler `On_<name>`.
    declared_events: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> ModuleInfo:
        raw = _mapping(raw, "module", name)
        known = ("doc", "params", "root_block", "events", "common_keys", "actions", "values", "declared_events")
        return cls(name=name, doc=str(raw.get("doc") or ""),
                   params={k: ParamInfo.read(k, v) for k, v in _mapping(raw.get("params") or {}, "params", name).items()},
                   root_block=str(raw.get("root_block") or ""), events=_strings(raw.get("events")), common_keys=_strings(raw.get("common_keys")),
                   actions=_tuple(raw.get("actions")), extra={k: v for k, v in raw.items() if k not in known},
                   values={str(k): v for k, v in _mapping(raw.get("values") or {}, "values", name).items() if isinstance(v, Mapping)},
                   declared_events=_declared_events(raw.get("declared_events")))


@dataclass(frozen=True)
class EventInfo:
    name: str
    doc: str
    module_only: bool
    needs: tuple[str, ...]
    raised_by: tuple[str, ...]
    extra: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def read(cls, name: str, raw: Mapping[str, Any]) -> EventInfo:
        raw = _mapping(raw, "event", name)
        return cls(name=name, doc=str(raw.get("doc") or ""), module_only=bool(raw.get("module_only", False)), needs=_strings(raw.get("needs")),
                   raised_by=_strings(raw.get("raised_by")), extra={k: v for k, v in raw.items() if k not in ("doc", "module_only", "needs", "raised_by")})


@dataclass(frozen=True)
class ActionArg:
    name: str
    kind: str
    required: bool
    doc: str
    extra: Mapping[str, Any] = field(default_factory=dict)  # what else the export says of the argument: a list's `item_kind`, `min_length`, `one_or_list`


@dataclass(frozen=True)
class ActionInfo:
    name: str
    doc: str
    args: tuple[ActionArg, ...]
    built: bool

    @classmethod
    def read(cls, raw: Mapping[str, Any]) -> ActionInfo:
        raw = _mapping(raw, "action")
        args = tuple(ActionArg(str(a.get("name", "")), str(a.get("kind", "string")), bool(a.get("required", False)), str(a.get("doc") or ""),
                               {k: v for k, v in a.items() if k not in ("name", "kind", "required", "doc")})
                     for a in _tuple(raw.get("args")) if isinstance(a, Mapping))
        return cls(name=str(raw.get("name", "")), doc=str(raw.get("doc") or ""), args=args, built=bool(raw.get("built", True)))


_KNOWN_TOP = ("schema_version", "shell_version", "kinds", "roots", "blocks", "settings", "events", "actions", "enums", "tokens", "modules")
_OPTIONAL_TOP = ("popups",)


@dataclass(frozen=True)
class Schema:
    """The whole schema. Tables keep the shell's order."""

    version: tuple[int, int]
    shell_version: str
    kinds: Mapping[str, KindInfo]
    roots: Mapping[str, BlockInfo]
    blocks: Mapping[str, BlockInfo]
    settings: Mapping[str, Mapping[str, KeyInfo]]
    events: Mapping[str, EventInfo]
    actions: tuple[ActionInfo, ...]
    enums: Mapping[str, tuple[str, ...]]
    tokens: Mapping[str, Mapping[str, TokenInfo]]
    modules: Mapping[str, ModuleInfo]
    extra: Mapping[str, Any] = field(default_factory=dict)
    #: Schema 1.2: the popups the modules open by default; empty for a 1.1 schema.
    popups: Mapping[str, PopupInfo] = field(default_factory=dict)
    #: Schema 1.2: how those popups reach the monitors, in words (empty for 1.1).
    popup_note: str = ""

    @property
    def popup_layouts(self) -> frozenset[str]:
        """The modules that are the layout of a shipped Popup and nothing a person adds: a module whose name ends in `_List` and is the `content` of a popup of the export (`Power_Menu_List` is the content of `Power_Menu_Popup`)."""
        return frozenset(p.content for p in self.popups.values() if p.content.endswith("_List") and p.content in self.modules)

    @property
    def version_text(self) -> str:
        return f"{self.version[0]}.{self.version[1]}"

    @classmethod
    def from_data(cls, data: Any) -> Schema:
        """Read a decoded schema. Raises `UnsupportedSchemaVersion` for a major version this application does not know, `SchemaError` for a missing or misshapen part."""
        data = _mapping(data, "document")
        if "schema_version" not in data:
            raise SchemaError(T("The shell's answer has no schema_version, so it is not a schema."))
        version = parse_version(data["schema_version"])
        if version[0] != SUPPORTED_MAJOR:
            raise UnsupportedSchemaVersion(str(data["schema_version"]))
        missing = [name for name in _KNOWN_TOP[2:] if name not in data]
        if missing:
            raise SchemaError(T("The schema lacks {names}.", names=", ".join(missing)))
        settings = {section: {k: KeyInfo.read(k, v) for k, v in _mapping(keys, "settings section", section).items()}
                    for section, keys in _mapping(data["settings"], "settings").items()}
        tokens = {group: {k: TokenInfo.read(group, k, v) for k, v in _mapping(entries, "token group", group).items()}
                  for group, entries in _mapping(data["tokens"], "tokens").items()}
        popup_table = data.get("popups")
        popup_table = _mapping(popup_table, "popups") if popup_table is not None else {}
        listed = popup_table.get("popups")
        return cls(
            popups={k: PopupInfo.read(k, v) for k, v in _mapping(listed, "popups list").items()} if listed is not None else {},
            popup_note=str(popup_table.get("monitors") or ""),
            version=version, shell_version=str(data.get("shell_version", "")),
            kinds={k: KindInfo(k, str(v.get("ui", "text")), str(v.get("note") or ""), _strings(v.get("model_kinds")),
                               {a: b for a, b in v.items() if a not in ("ui", "note", "model_kinds")})
                   for k, v in _mapping(data["kinds"], "kinds").items()},
            roots={k: BlockInfo.read(k, v) for k, v in _mapping(data["roots"], "roots").items()},
            blocks={k: BlockInfo.read(k, v) for k, v in _mapping(data["blocks"], "blocks").items()},
            settings=settings, events={k: EventInfo.read(k, v) for k, v in _mapping(data["events"], "events").items()},
            actions=tuple(ActionInfo.read(a) for a in _tuple(data["actions"])),
            enums={k: _strings(v) for k, v in _mapping(data["enums"], "enums").items()}, tokens=tokens,
            modules={k: ModuleInfo.read(k, v) for k, v in _mapping(data["modules"], "modules").items()},
            extra={k: v for k, v in data.items() if k not in _KNOWN_TOP and k not in _OPTIONAL_TOP})

    @classmethod
    def from_json(cls, text: str | bytes) -> Schema:
        try:
            data = json.loads(text)
        except ValueError as error:
            raise SchemaError(T("The shell's schema is not JSON: {error}", error=error)) from None
        return cls.from_data(data)

    # -- lookups -----------------------------------------------------------------------------------------------------------------

    def with_modules(self, extra: Mapping[str, ModuleInfo]) -> Schema:
        """This schema with more modules (the user's own, read from the configuration folder). A shipped module is never replaced by one of the same name."""
        if not extra:
            return self
        return replace(self, modules={**self.modules, **{k: v for k, v in extra.items() if k not in self.modules}})

    def kind(self, name: str) -> KindInfo:
        """The kind called `name`. A kind a higher minor version adds, which this table does not have, reads as the generic text kind."""
        found = self.kinds.get(name)
        return found if found is not None else KindInfo(name, "text", "", ())

    def block(self, name: str) -> BlockInfo | None:
        """The root block or block with the head word `name`, or `None`."""
        return self.roots.get(name) or self.blocks.get(name) or next((b for b in (*self.roots.values(), *self.blocks.values()) if name in b.heads), None)

    def is_root(self, name: str) -> bool:
        return name in self.roots

    def token_groups(self) -> tuple[str, ...]:
        return tuple(self.tokens)

    def tokens_for(self, key: KeyInfo) -> list[TokenInfo]:
        """The tokens a key accepts: those of the groups its `tokens` names, the ones its `preferred_tokens` name first. A preferred entry is a group (`color`), one token (`elevation.max`) or a pattern
        over the dotted name (`type.*.font_weight`)."""
        found = [t for group in key.tokens for t in self.tokens.get(group, {}).values()]
        none = len(key.preferred_tokens)

        def rank(token: TokenInfo) -> int:
            dotted = f"{token.group}.{token.name}"
            return next((i for i, p in enumerate(key.preferred_tokens) if p == token.group or fnmatchcase(dotted, p)), none)

        return sorted(found, key=rank)

    def preferred_refs(self, key: KeyInfo) -> list[str]:
        """The refs of the tokens `key` prefers, in the order `tokens_for` lists them (the ones the token button puts first)."""
        none = len(key.preferred_tokens)
        found = []
        for token in self.tokens_for(key):
            dotted = f"{token.group}.{token.name}"
            if any(p == token.group or fnmatchcase(dotted, p) for p in key.preferred_tokens):
                found.append(token.ref)
        return found if none else []

    def module_names(self) -> tuple[str, ...]:
        return tuple(self.modules)

    def walk_keys(self) -> Iterable[tuple[str, KeyInfo]]:
        """Every key of every root block, block, setting section and module param, as `(where, key)`: the walk a coverage test makes."""
        for table in (self.roots, self.blocks):
            for block in table.values():
                for key in block.all_keys().values():
                    yield block.name, key
        for section, keys in self.settings.items():
            for key in keys.values():
                yield section, key

    def walk_popups(self) -> Iterable[tuple[str, str, KeyInfo | None]]:
        """Every default a popup states, as `(popup, field, key)`: `key` is the `Popup` root block's key it sets (found without regard to case), or `None` when the root has none."""
        keys = {name.lower(): key for name, key in (self.roots["Popup"].all_keys().items() if "Popup" in self.roots else ())}
        for popup in self.popups.values():
            for name in popup.values:
                yield popup.name, name, keys.get(name.lower())


def load_schema(text: str | bytes) -> Schema:
    """`Schema.from_json`, under the name a caller reads."""
    return Schema.from_json(text)
