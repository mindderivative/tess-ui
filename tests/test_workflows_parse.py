"""The workflow files are valid YAML with a runner for every job (an invalid workflow runs no job at all, so `tools/check.py` also checks this before a push)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check  # noqa: E402


def test_every_workflow_file_parses_and_every_job_has_a_runner():
    assert check.workflow_problems() == []


def test_a_workflow_with_a_colon_in_a_step_name_is_found(tmp_path, monkeypatch):
    folder = tmp_path / ".forgejo" / "workflows"
    folder.mkdir(parents=True)
    (folder / "ci.yml").write_text("jobs:\n  a:\n    runs-on: x\n    steps:\n      - name: Install it (not this: a section)\n        run: echo\n")
    monkeypatch.setattr(check, "ROOT", tmp_path)
    assert any("ci.yml" in line for line in check.workflow_problems())
