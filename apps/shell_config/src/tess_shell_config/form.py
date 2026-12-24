"""The form generator: the keys of the selected block (or setting, module call, token group) as rows, built from the schema and nothing else.

`Form.build(model)` reads the selected block of the open file and makes `FormView`: the schema's groups, each key one row (label, a cell with the key's widget, the token button, the expression toggle and
the reset button), with the value the file has or the schema's default as the placeholder. A row's cell is a plain dict (`Cell.view`) that the window's view draws; every action (`commit`, `reset`,
`toggle_expression`, `use_token`) is one `DocumentModel` edit, so only that line of the file changes. No key name, enum value or default is written here: the registry (`widgets.py`) maps a schema kind
to a widget, and the schema says everything else. The coverage report (`coverage`) walks the whole schema and says which keys got the generic TDL text field and why.

What a row can be:

- a **key** of a root block, block, setting section or module call (a call's params, then the keys every module takes): the property of the selected block;
- a **token** of a theme group, with one cell for the base and one for each mode the file defines: the property of the nested block `Group { Name { Key: value } }` (and the same under `Modes { Mode { ... } }`).
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from decimal import Decimal
from pathlib import Path
from typing import Any

from tess_dl import Block, Document, For, If, Property, Slot, Value
from tess_ui import forms
from tess_ui.i18n import T
from tess_ui.key_chords import display
from tess_ui.reactive import untrack

from tess_shell_config.model import DocumentModel, EditError, block_names
from tess_shell_config.schema import BlockInfo, EventInfo, KeyInfo, ModuleInfo, ParamInfo, Schema, TokenInfo
from tess_shell_config.tdl import IndexPath, child_entries, child_named, properties_of
from tess_shell_config.values import EXPRESSION_STUB, format_number, is_reference, key_problem, normal_colour, value_text
from tess_shell_config.widgets import ADD_BLOCK, key_label, BlockWidget, Context, Incomplete, PathWidget, Refused, TdlWidget, Widget, WidgetRegistry, default_registry

__all__ = ["Outcome", "Fallback", "Coverage", "Cell", "Row", "FormView", "Form", "coverage", "key_of_param", "key_of_token", "file_name"]

NOT_BUILT = "Not built"
NOT_IN_SCHEMA = "Not in the schema"
PARAMS = "Parameters"
COMMON = "Common to every module"
EVENT = "Event"
VALUES = "Values"
ACTION = "Action"
OTHER = "Other"

#: What the application's own groups are called on their headers (the names above stay as they are: they tell the groups apart and remember which are open). A group of the schema is the shell's word.
GROUP_LABELS: dict[str, Callable[[], str]] = {
    NOT_BUILT: lambda: T("Not built", context="group"),
    NOT_IN_SCHEMA: lambda: T("Not in the schema", context="group"),
    PARAMS: lambda: T("Parameters", context="group"),
    COMMON: lambda: T("Common to every module", context="group"),
    EVENT: lambda: T("Event", context="group"),
    VALUES: lambda: T("Values", context="group"),
    ACTION: lambda: T("Action", context="group"),
    OTHER: lambda: T("Other", context="group"),
    "Selector builder": lambda: T("Selector builder", context="group"),
}


def _group_label(group: str) -> str:
    shown = GROUP_LABELS.get(group)
    return group if shown is None else shown()


@dataclass(frozen=True)
class Outcome:
    """What an action did: `changed` (the file's text changed), and the message for the status line (`ok` false for a refusal or an edit `tess_dl` would not make)."""

    changed: bool = False
    message: str = ""
    ok: bool = True


@dataclass(frozen=True)
class Fallback:
    """A key that got the generic TDL text field, and why."""

    where: str
    key: str
    kind: str
    reason: str


def key_of_param(param: ParamInfo) -> KeyInfo:
    """A module param as a key: the same record the schema keeps for a block's key, so one widget code path serves both."""
    return KeyInfo(name=param.name, kind=param.kind, doc=param.doc, default=param.default, choices=param.extra.get("choices"), enum=None, slot=False, required=param.required, built=True,
                   group=PARAMS, tokens=(), preferred_tokens=(), extra={**param.extra, "param": True})


def key_of_token(token: TokenInfo) -> KeyInfo:
    """A theme token as a key, named by its dotted path (`type.body.font_size`)."""
    return KeyInfo(name=token.name, kind=token.kind, doc=token.doc, default=token.default, choices=None, enum=None, slot=False, required=False, built=True, group=token.group, tokens=(),
                   preferred_tokens=(), extra={**token.extra, "token": True})


def file_name(part: str) -> str:
    """How the files write a name part: `surface_raised` -> `Surface_Raised`."""
    return "_".join(word.capitalize() for word in part.split("_"))


# -- where a value lives ----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Found:
    """What the file has for a cell: a `value`, or a child `block` of the key's name (a composite value), or neither."""

    value: Value | None = None
    block: Block | None = None
    key: str = ""
    text: str | None = None


class Store:
    """Where one cell's value is in the file, and how to change it."""

    def read(self, document: Document) -> Found:
        raise NotImplementedError

    def write(self, model: DocumentModel, text: str) -> None:
        raise NotImplementedError

    def remove(self, model: DocumentModel) -> None:
        raise NotImplementedError


@dataclass(frozen=True)
class PropertyStore(Store):
    """The property `key` of the block at `path`."""

    path: IndexPath
    key: str

    def _block(self, document: Document) -> Block | None:
        try:
            found = document.at(self.path)
        except (IndexError, ValueError):
            return None
        return found if isinstance(found, Block) else None

    def read(self, document: Document) -> Found:
        block = self._block(document)
        if block is None:
            return Found()
        prop = properties_of(block).get(self.key)
        if prop is not None:
            return Found(value=prop.value, key=self.key)
        return Found(block=child_named(block, self.key), key=self.key)

    def write(self, model: DocumentModel, text: str) -> None:
        model.set_value(self.path, self.key, text)

    def remove(self, model: DocumentModel) -> None:
        model.clear_value(self.path, self.key)


@dataclass(frozen=True)
class StyleKeyStore(PropertyStore):
    """A style key: written on the block (the shorthand) or inside the block's `Style { }`. A key that is already in the `Style` block is read and changed there, because writing it in both places is an
    error in the shell (Block Reference, R2); a key that is in neither is added on the block, or, for a surface (`inner`: a Bar, Panel, Popup, Frame: the real checker refuses the shorthand there,
    "unknown key in Bar Background"), in its `Style` block, which a first key makes."""

    inner: bool = False

    def _style(self, document: Document) -> Block | None:
        block = self._block(document)
        return child_named(block, "Style") if block is not None else None

    def _in_style(self, document: Document | None) -> bool:
        if document is None:
            return False
        direct = PropertyStore.read(self, document)
        style = self._style(document)
        return direct.value is None and direct.block is None and style is not None and (self.key in properties_of(style) or child_named(style, self.key) is not None)

    def read(self, document: Document) -> Found:
        if not self._in_style(document):
            return PropertyStore.read(self, document)
        style = self._style(document)
        assert style is not None
        prop = properties_of(style).get(self.key)
        return Found(value=prop.value, key=self.key) if prop is not None else Found(block=child_named(style, self.key), key=self.key)

    def _written_in_style(self, document: Document | None) -> bool:
        return self._in_style(document) or (self.inner and document is not None and PropertyStore.read(self, document).value is None)

    def write(self, model: DocumentModel, text: str) -> None:
        if self._written_in_style(model.document):
            model.set_nested_value(self.path, ("Style",), self.key, text)
        else:
            model.set_value(self.path, self.key, text)

    def remove(self, model: DocumentModel) -> None:
        if self._in_style(model.document):
            model.clear_nested_value(self.path, ("Style",), self.key)
        else:
            model.clear_value(self.path, self.key)

@dataclass(frozen=True)
class BlockStore(PropertyStore):
    """A key whose value is a child block of the key's name: a write adds the block (the schema's `spec` says what it holds; its required keys are written), a removal takes the block out."""

    spec: str = ""
    schema: Schema | None = None
    inner: bool = False  # a surface keeps its block keys (`Shadows`) in its `Style { }`, as it does its style keys

    def child(self, document: Document) -> Block | None:
        block = self._block(document)
        if block is None:
            return None
        direct = child_named(block, self.key)
        style = child_named(block, "Style") if self.inner else None
        return direct if direct is not None or style is None else child_named(style, self.key)

    def read(self, document: Document) -> Found:
        found = PropertyStore.read(self, document)
        if not self.inner or found.value is not None or found.block is not None:
            return found
        block = self._block(document)
        style = child_named(block, "Style") if block is not None else None
        if style is None:
            return found
        prop = properties_of(style).get(self.key)
        return Found(value=prop.value, key=self.key) if prop is not None else Found(block=child_named(style, self.key), key=self.key)

    def write(self, model: DocumentModel, text: str) -> None:
        from tess_shell_config.blocks import new_block_text

        document = model.document
        assert document is not None and self.schema is not None
        if text != ADD_BLOCK:  # a plain value the key takes instead of the block (a token reference): the key's own property
            direct = PropertyStore.read(self, document)
            if self.inner and direct.value is None and self.read(document).block is None:
                model.set_nested_value(self.path, ("Style",), self.key, text)
            else:
                super().write(model, text)
            return
        found = self.read(document)
        if found.value is not None or found.block is not None:
            if found.block is not None:
                raise EditError(T("{key} is there already: open it in the structure.", key=self.key))
            raise EditError(T("{key} is there already: reset it first to add the block.", key=self.key))
        written = self.key + new_block_text(self.schema, self.spec, block_names(document))[len(self.spec):]
        style = child_named(self._block(document), "Style") if self.inner and self._block(document) is not None else None  # type: ignore[arg-type]
        if not self.inner:
            model.add_block(self.path, written)
        elif style is None:
            model.add_block(self.path, f"Style {{ {written} }}")
        else:
            model.add_block(tuple(style.index_path), written)

    def remove(self, model: DocumentModel) -> None:
        document = model.document
        child = self.child(document) if document is not None else None
        if child is None:
            if self.inner and document is not None and PropertyStore.read(self, document).value is None:
                model.clear_nested_value(self.path, ("Style",), self.key)
            else:
                super().remove(model)
            return
        model.remove_block(tuple(child.index_path))


@dataclass(frozen=True)
class TokenStore(Store):
    """The property `leaf` of the block reached from the block at `path` through the child blocks `chain` (names compared without regard to case)."""

    path: IndexPath
    chain: tuple[str, ...]
    leaf: str

    def _walk(self, document: Document) -> Block | None:
        try:
            block = document.at(self.path)
        except (IndexError, ValueError):
            return None
        if not isinstance(block, Block):
            return None
        for name in self.chain:
            block = child_named(block, name)  # type: ignore[assignment]
            if block is None:
                return None
        return block

    def read(self, document: Document) -> Found:
        block = self._walk(document)
        if block is None:
            return Found()
        wanted = self.leaf.lower()
        for prop in (e for e in block.entries if isinstance(e, Property)):
            if prop.key.lower() == wanted:
                return Found(value=prop.value, key=prop.key)
        return Found(block=child_named(block, self.leaf), key=self.leaf)

    def write(self, model: DocumentModel, text: str) -> None:
        document = model.document
        found = self.read(document) if document is not None else Found()
        model.set_nested_value(self.path, self.chain, found.key if found.value is not None else file_name(self.leaf), text)

    def remove(self, model: DocumentModel) -> None:
        document = model.document
        found = self.read(document) if document is not None else Found()
        model.clear_nested_value(self.path, self.chain, found.key or self.leaf)


@dataclass(frozen=True)
class FlowStore(Store):
    """One part of an `If` or `For`: the `condition`, or the `items`, `key` or `variable` (the names of the loop, `i, item` for a pair). The node is found by its index path, which comes from `node.index_path` and is never counted by hand."""

    path: IndexPath
    part: str

    def read(self, document: Document) -> Found:
        try:
            node = document.at(self.path)
        except (IndexError, ValueError):
            return Found()
        if not isinstance(node, (If, For)):
            return Found()
        value = ", ".join(node.variables) if isinstance(node, For) and self.part == "variable" else getattr(node, self.part, None)
        if isinstance(value, Slot):
            return Found(value=value, key=self.part)
        if isinstance(value, str):
            return Found(text=value, key=self.part)
        return Found()

    def write(self, model: DocumentModel, text: str) -> None:
        model.set_flow(self.path, self.part, text)

    def remove(self, model: DocumentModel) -> None:
        if self.part == "condition":
            raise EditError(T("A If cannot be without its condition."))
        if self.part == "items":
            raise EditError(T("A For cannot be without its items."))
        if self.part == "key":
            raise EditError(T("A For cannot be without its key."))
        raise EditError(T("A For cannot be without its variable."))


# -- cells and rows ---------------------------------------------------------------------------------------------------------------

@dataclass(eq=False)
class Cell:
    """One value slot of a row: a key's value, or a token's value in one mode (`column`)."""

    id: str
    widget: Widget
    store: Store | None
    column: str = ""
    present: bool = False
    text: str = ""
    shown: dict[str, Any] = field(default_factory=dict)
    tdl: bool = False
    is_slot: bool = False
    readonly: bool = False
    note: str = ""
    error: str = ""
    expression: bool = False
    slot: bool = False
    tokens: bool = False
    token_groups: list[dict[str, Any]] = field(default_factory=list)
    token_preferred: list[str] = field(default_factory=list)

    def view(self) -> dict[str, Any]:
        """The cell as the window's view draws it."""
        ui = "field" if (self.tdl or self.expression or self.readonly) else self.widget.ui
        column = T("base", context="token column") if self.column == "base" else self.column  # (any other column is a mode's name)
        data: dict[str, Any] = {
            "id": self.id, "ui": ui, "column": column, "present": self.present, "text": self.text, "default": self.widget.default, "error": self.error, "expression": self.expression,
            "slot": self.slot, "tokens": self.tokens, "token_groups": self.token_groups, "token_preferred": self.token_preferred,
            "token_ref": self.text.strip() if self.present and is_reference(self.text) else "", "readonly": self.readonly, "note": self.note, "fallback": self.widget.reason is not None, "stepping": False, "browse": False, "suffix": "",
            "hint": "", "mono": False, "placeholder": self.widget.default, "label": "", "exists": False,
        }
        data.update(self.shown)
        if self.expression:
            data.update(field=self.text if self.is_slot else EXPRESSION_STUB, placeholder=T("<| expression |>"), suffix="", stepping=False, browse=False, mono=True)
        elif self.tdl or self.readonly:
            data.update(field=self.text, mono=True, stepping=False, browse=False, suffix="")
        return data


@dataclass(eq=False)
class Row:
    """One key (or token): a label, its doc, and its cells."""

    id: str
    label: str
    doc: str
    cells: list[Cell]
    group: str = ""
    key: KeyInfo | None = None
    required: bool = False
    markers: list[str] = field(default_factory=list)

    @property
    def missing(self) -> bool:
        """A required key that is absent."""
        return self.required and not any(c.present for c in self.cells)

    def view(self) -> dict[str, Any]:
        error = next((c.error for c in self.cells if c.error), "")
        return {"type": "row", "id": self.id, "label": self.label, "doc": self.doc, "required": self.required, "missing": self.missing, "markers": list(self.markers),
                "error": error, "cells": (cells := [c.view() for c in self.cells]), "columns": [c["column"] for c in cells], "many": len(self.cells) > 1}


@dataclass(eq=False)
class FormView:
    """The form of one selected block: its rows in the schema's groups, notes about the block, and the view's flat list of items."""

    title: str = ""
    rows: list[Row] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    items: list[dict[str, Any]] = field(default_factory=list)
    #: What the module of a call sends (schema 1.70 `values`): read-only help, built into rows only when the person opens the `VALUES` group.
    values: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @property
    def groups(self) -> dict[str, list[Row]]:
        found: dict[str, list[Row]] = {}
        for row in self.rows:
            found.setdefault(row.group, []).append(row)
        return found

    def row(self, key: str) -> Row:
        """The row of the key (or token) called `key`."""
        for row in self.rows:
            if row.key is not None and row.key.name == key or row.id == key:
                return row
        raise KeyError(key)

    def cell(self, key: str, column: str = "") -> Cell:
        return next(c for c in self.row(key).cells if c.column == column)

    def fallbacks(self) -> list[Fallback]:
        """The rows of this form whose widget is the generic TDL field because the kind has none of its own."""
        return [Fallback(r.group, r.key.name, r.key.kind, r.cells[0].widget.reason or "") for r in self.rows if r.key is not None and r.cells and r.cells[0].widget.reason]


# -- the form ---------------------------------------------------------------------------------------------------------------------

class Form:
    """Builds the form for the selected block and applies the edits made in it. One per window; it holds what the form remembers between builds (the cells switched to an expression field,
    the text of a value that was refused, the token chooser's cell)."""

    def __init__(self, schema: Schema, registry: WidgetRegistry | None = None) -> None:
        self.schema = schema
        self.registry = registry if registry is not None else default_registry()
        self.expressions: set[str] = set()
        self.opened: set[str] = set()
        self.closed: set[str] = set()
        self._held: dict[str, forms.Form] = {}  # a cell whose typed value is not in the file -> its one field, `typed`: the edit, touched when committed, with what is wrong with it
        self.view: FormView = FormView()
        self._model: DocumentModel | None = None
        self._cells: dict[str, Cell] = {}
        self._scope: tuple[str, IndexPath | None] = ("", None)
        self._seen: dict[str, tuple[Any, int]] = {}
        self._folder: Path | None = None
        self._token_lists: dict[tuple[tuple[str, ...], tuple[str, ...]], tuple[list[dict[str, Any]], list[str]]] = {}

    # -- what was typed and is not in the file ------------------------------------------------------------------------------------

    @property
    def errors(self) -> dict[str, str]:
        """The message under each refused cell, by cell id."""
        return {cell_id: message for cell_id, held in self._held.items() if (message := held["typed"].error.get())}

    @property
    def drafts(self) -> dict[str, Mapping[str, Any]]:
        """The edit of each cell that is not in the file (refused, or not finished), by cell id."""
        return {cell_id: held["typed"].value.get() for cell_id, held in self._held.items()}

    @staticmethod
    def _typed(edit: Mapping[str, Any], rule: Callable[[Mapping[str, Any]], str | None]) -> forms.Form:
        """A committed edit as a field: `rule` says what is wrong with it. The person has committed it (Enter, or the focus leaving), so it is touched and its error shows.
        The rule runs untracked, once: a message stays as it was said when the language changes."""
        field_ = forms.Field("typed", dict(edit), validators=[lambda value, _form: untrack(lambda: rule(value))])
        held = forms.Form([field_])
        field_.touch()
        return held

    def _hold(self, cell_id: str, held: forms.Form) -> None:
        self._drop(cell_id)
        self._held[cell_id] = held

    def _drop(self, cell_id: str) -> None:
        held = self._held.pop(cell_id, None)
        if held is not None:
            held.dispose()

    # -- building ----------------------------------------------------------------------------------------------------------------

    def build(self, model: DocumentModel | None, folder: Path | None = None) -> FormView:
        """The form for what `model` has selected. With no file, no tree or no block selected (an `If` or `For` has no keys of its own) the form is empty, with a note that says why."""
        self._model, self._folder = model, folder
        view = FormView()
        self._cells = {}
        if model is None:
            self.view = view
            return view
        scope = (model.relative, model.selection)
        if scope != self._scope:
            for cell_id in list(self._held):
                self._drop(cell_id)
            self.expressions.clear()
            self._scope = scope
        document, node = model.document, model.selected
        if document is None:
            view.notes.append(T("This file has syntax errors: fix them in the text view and the form returns."))
        elif isinstance(node, (If, For)):
            self._fill_flow(view, document, node)
        elif not isinstance(node, Block):
            view.notes.append(T("Select a block in the structure to edit its keys."))
        else:
            self._fill(view, document, node, tuple(model.selection or ()))
        for row in view.rows:
            for cell in row.cells:
                self._cells[cell.id] = cell
        view.items = self._items(view)
        self.view = view
        return view

    #: The label and the description of each part of an `If` or `For`, worded when the row is made so they follow `set_locale`. The part's `name` in the form stays English.
    FLOW_LABELS = {"condition": "Condition", "items": "In", "key": "Key", "variable": "Variables"}
    FLOW_SHOWN: dict[str, Callable[[], str]] = {
        "condition": lambda: T("Condition", context="key label"),
        "items": lambda: T("In", context="key label"),
        "key": lambda: T("Key", context="key label"),
        "variable": lambda: T("Variables", context="key label"),
    }
    FLOW_DOCS: dict[str, Callable[[], str]] = {
        "condition": lambda: T("The expression that decides whether the body is built, written <| ... |>."),
        "items": lambda: T("The list the For repeats over, written <| ... |>."),
        "key": lambda: T("What tells one repeat from another, written <| ... |>; the body is kept for an item as long as its key stays."),
        "variable": lambda: T("The name the body uses for one item, or several names separated by commas when the list holds pairs (`i, item` for `enumerate(items)`). Only these words change: their uses inside the <| |> slots below are not renamed."),
    }

    def _fill_flow(self, view: FormView, document: Document, node: If | For) -> None:
        """The rows of an `If` (its condition) or a `For` (its variable, list and key): one cell each, the node's own text, written back with `tess_dl`'s own edits."""
        kind = type(node).__name__
        view.title = kind
        context = self._context()
        path = tuple(node.index_path)
        for part in DocumentModel.FLOW_PARTS[kind]:
            key = KeyInfo(self.FLOW_LABELS[part], "", self.FLOW_DOCS[part](), None, None, None, part != "variable", True, True, kind, (), ())
            store = FlowStore(path, part)
            cell_id = f"f:{part}|"
            cell = Cell(cell_id, TdlWidget(key, context, "part of an If or For"), store, "", slot=False)
            found = store.read(document)
            if found.value is not None:
                cell.present, cell.text, cell.is_slot, cell.expression = True, value_text(document, found.value), True, True
            elif found.text is not None:
                cell.present, cell.text, cell.tdl = True, found.text, True
            cell.error = self.errors.get(cell_id, "")
            view.rows.append(Row(f"f:{part}", self.FLOW_SHOWN[part](), key.doc, [cell], kind, key, True))
        if kind == "For":
            view.notes.append(T("Renaming the variables does not rename their uses inside the <| |> slots of the body: change those yourself."))
        view.notes.append(T("An If holds blocks; its Else body, if it has one, is under the Else node of the structure.") if kind == "If" else T("A For repeats its body for each item of the list."))

    def _context(self) -> Context:
        model = self._model
        file_dir = model.path.parent if model is not None and model.path is not None else None
        return Context(self.schema, file_dir, self._folder)

    def _fill(self, view: FormView, document: Document, block: Block, path: IndexPath) -> None:
        schema = self.schema
        root = document.root
        view.title = f"{block.type}  {block.name}" if block.name else block.type
        context = self._context()
        if root.type.lower() == "theme" and self._token_group(document, path) is not None:
            self._fill_tokens(view, document, block, path, context)
            return
        if root.type == "Settings" or (root.type.lower() == "settings" and block.type in schema.settings):
            section = schema.settings.get(block.type)
            if section is not None:
                self._fill_keys(view, document, block, path, context, list(section.values()))
                view.notes.append(T("The {section} section of settings.tdl.", section=block.type))
                return
        module = schema.modules.get(block.type)
        info = schema.block(block.type)
        event = schema.events.get(block.type) or (self._declared_event(document, path, block.type) if info is None and module is None else None)
        if event is not None and info is None and module is None:  # `On_Click { Action: Run, Command: [...] }`: the action's own arguments, from the export
            self._fill_keys(view, document, block, path, context, self._event_keys(document, block))
            view.notes.append(event.doc)
            return
        if module is not None and (info is None or self._takes_module_calls(document, path)):  # `Monitor` is a shell block and, since schema 1.56, a module: it is the module inside a block that takes calls
            root_info = schema.block(module.root_block)
            self._fill_keys(view, document, block, path, context, self._module_keys(module), set(root_info.style) if root_info is not None else ())
            view.notes.append(module.doc)
            view.values = module.values
            return
        if info is None:
            if root.type.lower() == "theme":
                view.notes.append(T("A theme: choose one of its token groups ({groups}) to edit the tokens.", groups="Color, Type, Shape, Space, Elevation, Motion"))
            else:
                view.notes.append(T("The schema has no entry for a {block} block, so there are no keys to show. Its text is in the text view.", block=block.type))
            self._fill_unknown(view, document, block, path, context, ())
            return
        keys = list(info.all_keys().values())
        notes: list[str] = []
        if "Selector" in info.keys:
            keys = self._rule_keys(view, document, block, path, context, info, keys, notes)
        elif info.name == "Popup" and self.schema.popups:
            keys = self._popup_keys(block, keys, notes)
        from tess_shell_config.blocks import is_surface

        self._fill_keys(view, document, block, path, context, keys, set(info.style), is_surface(schema, info.name))
        if info.doc:
            view.notes.append(info.doc)
        view.notes.extend(notes)
        satisfied = [group for group in info.required if all(self._has(block, name) for name in group)]
        if info.required and not satisfied:
            view.notes.append(T("Needs one of: {choices}.", choices="; ".join(_all_of(group) for group in info.required)))

    def _rule_keys(self, view: FormView, document: Document, block: Block, path: IndexPath, context: Context, info: BlockInfo, keys: list[KeyInfo], notes: list[str]) -> list[KeyInfo]:
        """A stylesheet rule: the selector builder's rows first; then the style keys the selector's block type takes (every style key when the selector is a class or a name, or the builder cannot read it).
        A style key the rule already has stays shown whatever the type."""
        from tess_shell_config.selector import parse_selector, selector_rows

        text = self._property_text(document, path, "Selector")
        selector = parse_selector(text.strip().strip('"')) if text is not None else None
        if text is not None and selector is None:
            notes.append(T("The selector builder cannot read {selector}, so the form shows the selector as written and the style keys of every block type.", selector=text.strip()))
        else:
            view.rows.extend(selector_rows(path, selector, context, self.errors, self.drafts))
        notes.append(T("Rules apply in the order they are written; of two rules that match equally the later one wins. Move a rule with {up} and {down}.", up=display("Alt+Up"), down=display("Alt+Down")))
        take = self._style_keys_of(selector.target) if selector is not None and selector.base == "Block or module" else None
        if take is None:
            return keys
        shown = [k for k in keys if k.name not in info.style or k.name in take or self._has_style_key(document, path, k.name)]
        styled = len([k for k in shown if k.name in info.style])
        notes.append(T("Showing the {n} style key a {target} takes (a key this rule already has stays shown).", "Showing the {n} style keys a {target} takes (a key this rule already has stays shown).", styled,
                       target=selector.target))  # type: ignore[union-attr]
        return shown

    def _style_keys_of(self, target: str) -> set[str] | None:
        """The style keys a block type or a module takes (the keys of its root block), or `None` when the schema knows no such block or module."""
        found = self.schema.block(target)
        if found is None and target in self.schema.modules:
            found = self.schema.block(self.schema.modules[target].root_block)
        return set(found.style) if found is not None and found.style else None

    @staticmethod
    def _property_text(document: Document, path: IndexPath, key: str) -> str | None:
        found = PropertyStore(path, key).read(document)
        return document.text[found.value.start:found.value.end] if found.value is not None else None

    @staticmethod
    def _has_style_key(document: Document, path: IndexPath, key: str) -> bool:
        found = StyleKeyStore(path, key).read(document)
        return found.value is not None or found.block is not None

    def _popup_keys(self, block: Block, keys: list[KeyInfo], notes: list[str]) -> list[KeyInfo]:
        """A `Popup` whose `Name` is one a module opens by default (schema 1.2 `popups`) replaces that popup: the keys show the default's values as their placeholders."""
        popup = self.schema.popups.get(block.name or "")
        if popup is None:
            popups = ", ".join(f"{p.name} ({p.shown_by})" for p in self.schema.popups.values())
            notes.append(T("The popups the modules open by default: {popups}. A Popup with one of these names replaces it whole.", popups=popups))
            return keys
        notes.append(T("The default {popup} popup of the {module} module: {doc} This block replaces it whole; the placeholders are its values.", popup=popup.name, module=popup.shown_by, doc=popup.doc))
        if self.schema.popup_note:
            notes.append(self.schema.popup_note[:1].upper() + self.schema.popup_note[1:] + ".")
        by_name = {name.lower(): value for name, value in popup.values.items()}
        return [replace(k, default=text) if (text := _popup_text(by_name.get(k.name.lower()))) is not None else k for k in keys]

    @staticmethod
    def _has(block: Block, name: str) -> bool:
        return name in properties_of(block) or child_named(block, name) is not None

    def _declared_event(self, document: Document, path: IndexPath, name: str) -> EventInfo | None:
        """`On_Finished` in a Timer call: an event the module raises itself (`declared_events`), as the event block the form already knows. The module is the nearest block above that is not a `Children` holder."""
        from tess_shell_config.blocks import HOLDER

        parent = next((b for b in reversed(self._chain(document, path)[:-1]) if b.type != HOLDER), None)
        module = self.schema.modules.get(parent.type) if parent is not None else None
        doc = module.declared_events.get(name.removeprefix("On_")) if module is not None and name.startswith("On_") else None
        return EventInfo(name, doc, False, (), (module.name,)) if module is not None and doc is not None else None

    def _takes_module_calls(self, document: Document, path: IndexPath) -> bool:
        """Whether the block at `path` stands where a module call does: the nearest block above it (not a `Children` holder, an `If` or a `For`) takes module calls (a Bar, a Panel, a layout block)."""
        from tess_shell_config.blocks import HOLDER

        parent = document.root
        node: Any = document.root
        for index in path[:-1]:
            entries = child_entries(node)
            if index >= len(entries):
                return False
            node = entries[index]
            if isinstance(node, Block) and node.type != HOLDER:
                parent = node
        info = self.schema.block(parent.type) if isinstance(parent, Block) else None
        return info is not None and info.module_calls

    def _event_keys(self, document: Document, block: Block) -> list[KeyInfo]:
        """The keys of an event block (`On_Click`): `Action`, one of the schema's actions, then the arguments of the action the block names (a list argument such as `Run`'s `Command` is a list editor)."""
        names = tuple(action.name for action in self.schema.actions if action.built)
        written = properties_of(block).get("Action")
        word = value_text(document, written.value).strip() if written is not None and written.value is not None else ""
        chosen = next((a for a in self.schema.actions if a.name == word), None)
        keys = [KeyInfo("Action", "enum", chosen.doc if chosen is not None else T("What the event does."), None, names, None, False, True, True, EVENT, (), ())]
        if chosen is not None:
            keys += [KeyInfo(arg.name, arg.kind, arg.doc, None, None, None, False, arg.required, True, ACTION, (), (), dict(arg.extra)) for arg in chosen.args]
        return keys

    def _module_keys(self, module: ModuleInfo) -> list[KeyInfo]:
        keys = [key_of_param(p) for p in module.params.values()]
        root = self.schema.block(module.root_block)
        known = root.all_keys() if root is not None else {}
        taken = {key.name for key in keys}
        for name in module.common_keys:
            if name in taken:  # a parameter of the module with the name of a common key (the CPU, Memory and Disk modules have `Label`): it is one key, the parameter, not two rows with one id
                continue
            found = known.get(name)
            keys.append(_regrouped(found, COMMON) if found is not None else KeyInfo(name, "", "", None, None, None, False, False, True, COMMON, (), ()))
        return keys

    def _fill_keys(self, view: FormView, document: Document, block: Block, path: IndexPath, context: Context, keys: Sequence[KeyInfo], style: Collection[str] = (), inner: bool = False) -> None:
        for key in keys:
            row = self._key_row(document, path, key, context, key.name in style, inner)
            view.rows.append(row)
        self._fill_unknown(view, document, block, path, context, [k.name for k in keys])
        order: dict[str, int] = {}
        for row in view.rows:
            order.setdefault(row.group, len(order))
        trailing = {NOT_BUILT: 1, NOT_IN_SCHEMA: 2}
        view.rows.sort(key=lambda r: (trailing.get(r.group, 0), order[r.group]))

    def _fill_unknown(self, view: FormView, document: Document, block: Block, path: IndexPath, context: Context, known: Sequence[str]) -> None:
        """Properties the file has that the schema does not name: shown as TDL text, so nothing the person wrote is hidden."""
        names = set(known)
        for name in properties_of(block):
            if name in names:
                continue
            key = KeyInfo(name, "", T("Not named in the schema of this shell version."), None, None, None, False, False, True, NOT_IN_SCHEMA, (), ())
            cell = self._cell(f"k:{name}|", TdlWidget(key, context, "the schema does not name this key"), PropertyStore(path, name), document, "", key)
            view.rows.append(Row(f"k:{name}", key_label(name), key.doc, [cell], NOT_IN_SCHEMA, key))

    def _key_row(self, document: Document | None, path: IndexPath, key: KeyInfo, context: Context, styled: bool = False, inner: bool = False) -> Row:
        widget = self.registry.create(key, context)
        group = NOT_BUILT if not key.built else (key.group or OTHER)
        store: Store = BlockStore(path, key.name, str(key.extra.get("block") or key.name), self.schema, inner=inner and styled) if isinstance(widget, BlockWidget) else StyleKeyStore(path, key.name, inner) if styled else PropertyStore(path, key.name)
        cell = self._cell(f"k:{key.name}|", widget, store, document, "", key)
        markers = []
        if not key.built:
            markers.append(T("not built in this shell version"))
        if key.extra.get("refused"):
            markers.append(T("the shell refuses this key"))
            cell.readonly = True
        if key.extra.get("module_only"):
            markers.append(T("set by a module"))
            if document is not None and document.root.type != "Module":  # the real checker: "Value is accessibility state, set by the module that has it, not written in a shell file"
                markers.append(T("written in a module's file, not here"))
                cell.readonly, cell.note = True, T("Set by a module: it is written in the module's own file, not in a shell, stylesheet or style file.")
        if key.extra.get("user_module"):
            declared = key.extra.get("type")
            markers.append(T("type {type}", type=declared) if declared else T("type not given"))
        problem = key_problem(key.name)
        if problem:  # a word the language reserves cannot be written as a property by `tess_dl`'s edits: the row says so instead of offering a field that always fails
            markers.append(T("cannot be written here"))
            cell.readonly, cell.note = True, T("tess_dl: {problem}. Write it in the text view.", problem=problem)
        return Row(f"k:{key.name}", key_label(key.name), key.doc, [cell], group, key, key.required, markers)

    def _cell(self, cell_id: str, widget: Widget, store: Store | None, document: Document | None, column: str, key: KeyInfo) -> Cell:
        cell = Cell(cell_id, widget, store, column, slot=key.slot, tokens=bool(key.tokens))
        if key.tokens:
            cell.token_groups, cell.token_preferred = self._token_data(key)
        found = store.read(document) if store is not None and document is not None else Found()
        if found.value is not None:
            cell.present, cell.text = True, value_text(document, found.value)  # type: ignore[arg-type]
            cell.is_slot = isinstance(found.value, Slot)
            shown = None if cell.is_slot else widget.read(found.value, cell.text)
            if shown is None:
                cell.tdl = True
                cell.note = T("an expression") if cell.is_slot else T("shown as TDL text: this widget cannot show it")
                shown = {}
            cell.shown = shown
        elif found.block is not None:
            cell.present = True
            cell.text = document.text[found.block.start:found.block.end]  # type: ignore[union-attr]
            if isinstance(widget, BlockWidget):
                cell.shown = {"label": T("Open {name}", context="button", name=key.name), "exists": True, "placeholder": ""}
            else:
                cell.readonly = True
                cell.note = T("a block: edit it in the structure")
        else:
            cell.shown = widget.empty()
        cell.expression = cell.is_slot or cell.id in self.expressions
        cell.error = self.errors.get(cell.id, "")
        draft = self.drafts.get(cell.id)
        if draft is not None and not cell.expression:
            cell.shown = {**cell.shown, **_overlay(draft)}
        return cell

    # -- tokens ------------------------------------------------------------------------------------------------------------------

    def _token_group(self, document: Document, path: IndexPath) -> tuple[str, int] | None:
        """The token group the block at `path` is in (a group block of the theme, or a block inside one) and the depth of that group block in `path`."""
        blocks = self._chain(document, path)
        for depth, block in enumerate(blocks[1:], start=1):
            if block.type.lower() in self.schema.tokens:
                return block.type.lower(), depth
        return None

    @staticmethod
    def _chain(document: Document, path: IndexPath) -> list[Block]:
        found: list[Block] = [document.root]
        for i in range(1, len(path) + 1):
            node = document.at(path[:i])
            if not isinstance(node, Block):
                break
            found.append(node)
        return found

    def _fill_tokens(self, view: FormView, document: Document, block: Block, path: IndexPath, context: Context) -> None:
        group, depth = self._token_group(document, path)  # type: ignore[misc]
        chain = self._chain(document, path)
        prefix = [b.type.lower() for b in chain[depth + 1:]]
        group_path = path[:depth]
        columns: list[tuple[str, IndexPath, tuple[str, ...]]] = []
        group_block = chain[depth]
        if depth == 1:  # a group block directly under the theme: the base, then one column per mode the file defines
            columns.append(("base", group_path, ()))
            modes = child_named(document.root, "Modes")
            if modes is not None:
                for mode in (e for e in modes.entries if isinstance(e, Block)):
                    columns.append((mode.type, (), ("Modes", mode.type, group_block.type)))
        else:
            columns.append((chain[depth - 1].type if depth > 1 else "base", group_path, ()))
        view.notes.append(T("The {group} tokens: one column for the base and one for each mode this theme defines.", group=group) if len(columns) > 1
                          else T("The {group} tokens: one column for the base.", group=group))
        for token in self.schema.tokens[group].values():
            parts = token.name.split(".")
            if parts[: len(prefix)] != prefix:
                continue
            rest = parts[len(prefix):]
            key = key_of_token(token)
            widget = self.registry.create(key, context)
            cells = []
            for column, base, names in columns:
                folders = tuple(file_name(p) for p in parts[:-1])
                store: Store = TokenStore(base, (*names, *folders), parts[-1])
                cells.append(self._cell(f"t:{token.name}|{column}", widget, store, document, column, key))
            view.rows.append(Row(f"t:{token.name}", ".".join(rest), token.doc, cells, group, key))

    # -- the flat list the view draws -----------------------------------------------------------------------------------------------

    def is_open(self, view: FormView, group: str) -> bool:
        """Whether a group shows its rows: the ones the person opened, the first group, and a group with a required key that is absent or a refused value, unless the person closed it."""
        if group in self.opened:
            return True
        if group in self.closed:
            return False
        rows = view.groups.get(group, [])
        first = next(iter(view.groups), None) == group
        return first or any(r.missing or any(c.error for c in r.cells) for r in rows)

    def toggle_group(self, group: str) -> None:
        """Open a closed group or close an open one (what the person chose is remembered by the group's name, from block to block)."""
        if self.is_open(self.view, group):
            self.opened.discard(group)
            self.closed.add(group)
        else:
            self.closed.discard(group)
            self.opened.add(group)
        self.view.items = self._items(self.view)

    def open_group(self, group: str) -> None:
        """Show the rows of `group`: it is opened, and stays so from block to block like a group the person opened."""
        self.closed.discard(group)
        self.opened.add(group)
        self.view.items = self._items(self.view)

    def _items(self, view: FormView) -> list[dict[str, Any]]:
        """Each group is a header; only an open group builds its rows, which keeps the window light (every row is a dozen nodes the toolkit lays out again after any change)."""
        items: list[dict[str, Any]] = []
        seen: dict[str, tuple[Any, int]] = {}
        for group, rows in view.groups.items():
            opened = self.is_open(view, group)
            items.append(self._stamped({"type": "group", "id": f"g:{group}", "name": group, "label": _group_label(group), "open": opened, "count": len(rows), "present": sum(1 for r in rows if any(c.present for c in r.cells))}, seen))
            if opened:
                items.extend(self._stamped(row.view(), seen) for row in rows)
        if view.values:
            opened = VALUES in self.opened
            items.append(self._stamped({"type": "group", "id": f"g:{VALUES}", "name": VALUES, "label": _group_label(VALUES), "open": opened, "count": len(view.values), "present": 0}, seen))
            if opened:
                items.extend(self._stamped(self._value_row(name, info).view(), seen) for name, info in view.values.items())
        self._seen = seen
        return items

    def _value_row(self, name: str, info: Mapping[str, Any]) -> Row:
        """One value a module sends, as a read-only row: its name, its doc, and its type (with the keys of a map) in a field that cannot be edited."""
        fields = info.get("fields")
        text = str(info.get("type") or "") + (" {" + ", ".join(str(k) for k in fields) + "}" if isinstance(fields, Mapping) and fields else "")
        key = KeyInfo(name, "", str(info.get("doc") or ""), None, None, None, False, False, True, VALUES, (), ())
        cell = Cell(f"v:{name}|", TdlWidget(key, self._context()), None, readonly=True, text=text, note=T("A value the module sends: help for an expression, not something to write here."))
        return Row(f"v:{name}", name, key.doc, [cell], VALUES, key)

    def _stamped(self, item: dict[str, Any], seen: dict[str, tuple[Any, int]]) -> dict[str, Any]:
        """Gives the item its `key` for the view's `for:`: the same while the item is unchanged, new when it changed, so a row whose value changed is built again (its field starts from the file)."""
        before = self._seen.get(item["id"])
        stamp = 0 if before is None else before[1] + (0 if before[0] == item else 1)
        seen[item["id"]] = (item, stamp)
        return {**item, "key": f"{item['id']}#{stamp}"}

    # -- the edits ----------------------------------------------------------------------------------------------------------------

    def cell(self, cell_id: str) -> Cell:
        try:
            return self._cells[cell_id]
        except KeyError:
            raise KeyError(T("The form has no cell {cell}.", cell=repr(cell_id))) from None

    def commit(self, cell_id: str, edit: Mapping[str, Any]) -> Outcome:
        """Write what the person made in a cell. A refused value (out of range, not a number, a pattern) writes nothing, says why, and keeps the typed text in the field."""
        cell = self.cell(cell_id)
        written: list[str | None | _Skip] = []  # what to write; empty when the edit is refused or not finished

        def rule(typed: Mapping[str, Any]) -> str | None:
            try:
                written.append(self._text_of(cell, typed))
            except _Skip as nothing:
                written.append(nothing)
            except Incomplete:  # not finished: keep it in the editor, write nothing, say nothing (it is checked when it is whole)
                pass
            except Refused as error:
                return str(error)
            return None

        held = self._typed(edit, rule)
        if not written:
            self._hold(cell_id, held)
            self._rebuild()
            message = held["typed"].error.get()
            return Outcome(False, message, False) if message else Outcome()
        held.dispose()
        text = written[0]
        return Outcome() if isinstance(text, _Skip) else self._apply(cell, text)

    def _text_of(self, cell: Cell, edit: Mapping[str, Any]) -> str | None:
        if cell.readonly:
            raise Refused(cell.note or T("This value cannot be edited here."))
        raw = str(edit.get("text", "")).strip()
        if cell.expression:
            if not raw or raw.replace(" ", "") == "<||>":
                raise _Skip
            if not (raw.startswith("<|") and raw.endswith("|>")):
                raise Refused(T("An expression is written <| ... |>."))
            return raw
        if cell.tdl and "text" in edit:
            return raw or None
        return cell.widget.write(edit)

    def _apply(self, cell: Cell, text: str | None) -> Outcome:
        model = self._model
        assert model is not None and cell.store is not None
        self._drop(cell.id)
        try:
            if text is None:
                if cell.present:
                    cell.store.remove(model)
                    self.expressions.discard(cell.id)
                else:
                    self._rebuild()
                    return Outcome()
            elif cell.present and text == cell.text:  # unchanged: nothing is written
                self._rebuild()
                return Outcome()
            else:
                cell.store.write(model, text)
                if text.startswith("<|"):
                    self.expressions.add(cell.id)
                else:
                    self.expressions.discard(cell.id)
        except EditError as error:
            message = str(error)
            self._hold(cell.id, self._typed({}, lambda _typed: message))
            self._rebuild()
            return Outcome(False, str(error), False)
        self._rebuild()
        return Outcome(True, "")

    def reset(self, cell_id: str) -> Outcome:
        """Reset to the default: remove the property (an absent key gives the schema's default)."""
        cell = self.cell(cell_id)
        if not cell.present:
            return Outcome()
        return self._apply(cell, None)

    def toggle_expression(self, cell_id: str) -> Outcome:
        """Swap the cell between its widget and an expression field holding `<| ... |>`. Switching an expression that is in the file back to the widget removes it (the property goes back to its default)."""
        cell = self.cell(cell_id)
        if not cell.slot:
            return Outcome(False, T("This key does not take an expression."), False)
        if cell.is_slot:
            return self._apply(cell, None)
        if cell_id in self.expressions:
            self.expressions.discard(cell_id)
        else:
            self.expressions.add(cell_id)
        self._rebuild()
        return Outcome()

    def tokens_for(self, cell_id: str) -> list[dict[str, Any]]:
        """The tokens the key accepts for the token list: `{group, name, ref, value, colour, doc}`, the preferred ones first, a colour's swatch in `colour`."""
        cell = self.cell(cell_id)
        key = cell.widget.key
        found = self.schema.tokens_for(key)
        return [{"group": t.group, "name": t.name, "ref": t.ref, "value": (t.default or ""), "doc": t.doc, "colour": _swatch(t), "label": f"{t.group}.{t.name}"} for t in found]

    def _token_data(self, key: KeyInfo) -> tuple[list[dict[str, Any]], list[str]]:
        """What the shipped `TokenButton` is given for a key: its tokens in one set for each group the key accepts (each `{name, ref, kind, value, doc}`; a colour's value is `#rrggbb`), and the refs it
        prefers, in the order they are listed first. The same for every key with the same groups, so it is made once."""
        cache_key = (key.tokens, key.preferred_tokens)
        found = self._token_lists.get(cache_key)
        if found is None:
            groups = []
            for group in key.tokens:
                entries = []
                for token in self.schema.tokens.get(group, {}).values():
                    swatch = _swatch(token)
                    entries.append({"name": f"{token.group}.{token.name}", "ref": token.ref, "kind": "colour" if swatch else token.kind, "value": swatch or (token.default or ""), "doc": token.doc})
                if entries:
                    groups.append({"name": group, "tokens": entries})
            found = self._token_lists[cache_key] = (groups, self.schema.preferred_refs(key))
        return found

    def use_token(self, cell_id: str, ref: str) -> Outcome:
        """Write `$group.name` for the cell (a reference is a plain word, written as it is)."""
        cell = self.cell(cell_id)
        if not cell.tokens:
            return Outcome(False, T("This key takes no theme token."), False)
        self.expressions.discard(cell_id)
        return self._apply(cell, ref)

    def use_path(self, cell_id: str, chosen: str) -> Outcome:
        """The file dialog's answer for a path cell: written as a path relative to the open file's folder when it lies under it."""
        cell = self.cell(cell_id)
        if not isinstance(cell.widget, PathWidget):
            return Outcome(False, T("This key is not a path."), False)
        return self.commit(cell_id, {"text": cell.widget.from_dialog(chosen)})

    def step(self, cell_id: str, direction: int, text: str) -> Outcome:
        """Up or down in a number field: one step of the schema's `step`, kept inside its range."""
        cell = self.cell(cell_id)
        stepper: Callable[[str, int], str | None] | None = getattr(cell.widget, "step", None)
        if stepper is None or cell.expression or cell.tdl:
            return Outcome()
        moved = stepper(text, direction)
        return self.commit(cell_id, {"text": moved or ""})

    def _rebuild(self) -> None:
        self.build(self._model, self._folder)


class _Skip(Exception):
    """An edit that asks for nothing (an empty expression): nothing is written and nothing is said."""


def _all_of(keys: Sequence[str]) -> str:
    """The keys of one alternative that are needed together, as a list of names."""
    found = keys[0]
    for name in keys[1:]:
        found = T("{first} and {second}", context="list", first=found, second=name)
    return found


def _regrouped(key: KeyInfo, group: str) -> KeyInfo:
    return replace(key, group=group)


def _overlay(edit: Mapping[str, Any]) -> dict[str, Any]:
    """What a refused edit shows again: the typed text, unit and sides, so the person corrects it instead of retyping it."""
    shown: dict[str, Any] = {}
    if "text" in edit:
        shown["field"] = str(edit["text"])
    if "unit" in edit:
        shown["unit"] = str(edit["unit"])
        shown["number_enabled"] = shown["unit"] in ("px", "%")
    if "fields" in edit:
        shown["fields"] = [str(f) for f in edit["fields"]]
    if "linked" in edit:
        shown["linked"] = bool(edit["linked"])
    if "items" in edit:
        shown["items"] = list(edit["items"])
    return shown


def _popup_text(value: Any) -> str | None:
    """A default of the `popups` table as the TDL text the key shows as its placeholder: a word as it is, a number without a stray `.0`, a length with its unit (`60%`; pixels are the bare number)."""
    if isinstance(value, Mapping):
        number = _popup_text(value.get("value"))
        unit = str(value.get("unit") or "")
        return None if number is None else number + ("" if unit in ("", "px") else unit)
    if isinstance(value, bool) or value is None:
        return None if value is None else str(value).lower()
    if isinstance(value, (int, float)):
        return format_number(Decimal(str(value)))
    return str(value)


def _swatch(token: TokenInfo) -> str:
    """A colour token's colour for the token list's swatch (`#rrggbb`), or ''."""
    default = (token.default or "").strip()
    if token.kind == "color" and len(default) > 1 and default[0] == default[-1] == '"':
        return normal_colour(default[1:-1]) or ""
    return ""


# -- the coverage report ----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Coverage:
    """Every key the schema has (root blocks, blocks, settings, module params, tokens), with the widget it gets. `fallbacks` are those that got the generic TDL text field, each with its reason."""

    entries: tuple[tuple[str, KeyInfo, Widget], ...]

    @property
    def fallbacks(self) -> list[Fallback]:
        return [Fallback(where, key.name, key.kind, widget.reason or "") for where, key, widget in self.entries if widget.reason]


def coverage(schema: Schema, registry: WidgetRegistry | None = None) -> Coverage:
    """Walk the whole schema and make a widget for every key. Nothing is read from a file."""
    registry = registry if registry is not None else default_registry()
    context = Context(schema)
    entries: list[tuple[str, KeyInfo, Widget]] = []
    for where, key in schema.walk_keys():
        entries.append((where, key, registry.create(key, context)))
    for name, module in schema.modules.items():
        for param in module.params.values():
            key = key_of_param(param)
            entries.append((f"module {name}", key, registry.create(key, context)))
    for group, tokens in schema.tokens.items():
        for token in tokens.values():
            key = key_of_token(token)
            entries.append((f"tokens {group}", key, registry.create(key, context)))
    return Coverage(tuple(entries))
