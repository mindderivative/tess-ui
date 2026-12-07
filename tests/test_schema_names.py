"""The schema's `x-names` (what a slot of a view can read) and `x-globals` (what an expression can call), for the language server."""

import json
from pathlib import Path

import jsonschema
import pytest

pytest.importorskip("tess_dl", reason="the views are TDL, which needs tess_dl (Python 3.14)")

from tess_ui import cli  # noqa: E402
from tess_ui.spec.names import viewmodel_names  # noqa: E402

SCHEMAS = Path(__file__).resolve().parent.parent / "src" / "tess_ui" / "schema"
WIDGET = json.loads((SCHEMAS / "tess-ui-widget-schema.json").read_text(encoding="utf-8"))


def names_of(schema, view):
    (branch,) = [b for b in schema["allOf"] if b["if"]["properties"]["widget"]["const"] == view]
    return branch["then"]["x-names"]


def test_a_shipped_view_has_its_params_and_state_as_names():
    pagination = names_of(WIDGET, "Pagination")
    assert {k: v["type"] for k, v in pagination.items()} == {"page": "number", "pages": "number", "compact": "boolean", "dots": "boolean"}
    assert pagination["page"]["doc"] == "The page showing, from 1; choosing another writes it back."
    assert pagination["page"]["default"] == 1
    breadcrumb = names_of(WIDGET, "Breadcrumb")  # State { Avail: 0, Menu_Open: false, ... } too, by their snake_case names
    assert breadcrumb["avail"] == {"type": "number", "doc": ""} and breadcrumb["menu_open"]["type"] == "boolean"
    assert breadcrumb["items"]["type"] == "array" and breadcrumb["variant"]["type"] == "string"


def test_a_built_in_widget_has_no_names_branch():
    assert all("x-names" not in b["then"] for b in WIDGET["allOf"] if b["if"]["properties"]["widget"]["const"] in {"Container", "Text", "Window"})


def test_the_globals_have_the_host_functions_the_built_ins_and_density():
    globals_ = WIDGET["x-globals"]
    assert globals_["format_number"] == {"type": "function", "signature": "format_number(x, digits=0)",
                                         "doc": "A number written with `digits` decimal places and thousands separators."}
    assert globals_["date_weekday"]["doc"] == "0 for a Monday to 6 for a Sunday."  # the first sentence of the docstring
    assert globals_["len"]["type"] == "function" and globals_["len"]["doc"]
    assert globals_["density"]["type"] == "string" and globals_["density"]["doc"]
    from tess_ui import tel

    assert set(tel.BUILTIN_NAMES) | {"density"} == set(globals_)
    assert all(v["doc"] and (v["type"] != "function" or v["signature"].startswith(k + "(")) for k, v in globals_.items())


def _project(tmp_path, view_text, viewmodel_text=None, name="Stat"):
    (tmp_path / "Views").mkdir()
    (tmp_path / "Views" / f"{name}_View.tdl").write_text(f"---\nTDL: 0.2\nName: {name}\n---\n{view_text}\n")
    if viewmodel_text is not None:
        (tmp_path / "ViewModels").mkdir()
        (tmp_path / "ViewModels" / f"{name}_ViewModel.py").write_text(viewmodel_text)
    return cli.project_schema_data(tmp_path)


VIEW = "Container {\n  Params { Label { Type: str, Doc: \"The caption.\" } Size { Type: int, Default: 3 } }\n  State { Open: false, Items: [] }\n}"
VIEWMODEL = '''
from tess_ui import Computed, Signal, ViewModel


class StatViewModel(ViewModel):
    total: Signal[float]
    ready = Signal(False)  # whether it loaded

    def __init__(self):
        super().__init__()
        self.count = Signal(0)
        self.title = Signal("x")
        self.rows = Signal([])
        self.by_key: Signal[dict] = Signal(None)
        self.maybe = Signal(None)
        self.shown = Computed(lambda: self.count.get() + 1)
        self.plain = 5  # not reactive: not a name
        self.level = Signal(-1)
        """How deep."""

    def refresh(self):
        pass
'''


def test_a_project_view_has_params_state_and_the_viewmodel_members(tmp_path):
    names = names_of(_project(tmp_path, VIEW, VIEWMODEL), "Stat")
    types = {k: v["type"] for k, v in names.items()}
    assert types == {"label": "string", "size": "number", "open": "boolean", "items": "array", "total": "number", "ready": "boolean", "count": "number",
                     "title": "string", "rows": "array", "by_key": "object", "maybe": "any", "shown": "any", "level": "number"}
    assert names["label"]["doc"] == "The caption." and names["ready"]["doc"] == "whether it loaded" and names["level"]["doc"] == "How deep."
    assert names["count"]["doc"] == ""


def test_a_view_without_a_viewmodel_has_params_and_state_only(tmp_path):
    assert set(names_of(_project(tmp_path, VIEW), "Stat")) == {"label", "size", "open", "items"}


def test_the_viewmodel_is_read_not_run(tmp_path):
    marker = tmp_path / "ran"
    source = f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n" + VIEWMODEL
    names = names_of(_project(tmp_path, VIEW, source), "Stat")
    assert "count" in names and not marker.exists()
    assert viewmodel_names(tmp_path / "ViewModels" / "Stat_ViewModel.py", "Stat")["count"]["type"] == "number" and not marker.exists()


def test_an_unreadable_viewmodel_has_no_names(tmp_path):
    (tmp_path / "bad.py").write_text("class StatViewModel(:\n")
    assert viewmodel_names(tmp_path / "bad.py", "Stat") == {}
    assert viewmodel_names(tmp_path / "missing.py", "Stat") == {}
    (tmp_path / "other.py").write_text("class OtherViewModel:\n    x = Signal(1)\n")
    assert viewmodel_names(tmp_path / "other.py", "Stat") == {}


def test_the_project_schema_keeps_the_globals_and_still_validates(tmp_path):
    schema = _project(tmp_path, VIEW, VIEWMODEL)
    assert schema["x-globals"] == WIDGET["x-globals"]
    jsonschema.Draft7Validator.check_schema(schema)
    assert not list(jsonschema.Draft7Validator(schema).iter_errors({"widget": "Stat", "label": "x", "size": 2}))
