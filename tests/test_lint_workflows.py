"""`tools/lint_workflows.py`: the workflow files of the repository are valid, and each kind of mistake it looks for is found (the first one broke a pull request: a colon and a space in a
step name made the whole file invalid YAML, which starts no job at all)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import lint_workflows  # noqa: E402


def workflow(tmp_path, text):
    folder = tmp_path / ".forgejo" / "workflows"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "ci.yml").write_text(text)
    return lint_workflows.problems(tmp_path)


def test_the_repositorys_own_workflows_are_valid():
    assert lint_workflows.problems(ROOT) == []


def test_a_colon_in_an_unquoted_step_name_is_found(tmp_path):
    problems = workflow(tmp_path, "jobs:\n  a:\n    runs-on: x\n    steps:\n      - name: Install it (not this: a section)\n        run: echo\n")
    assert problems and "ci.yml" in problems[0]


def test_a_job_without_a_runner_a_needs_of_nothing_and_a_step_that_does_nothing_are_found(tmp_path):
    text = "jobs:\n  a:\n    steps:\n      - run: echo\n  b:\n    runs-on: x\n    needs: [gone]\n    steps:\n      - name: nothing\n"
    problems = "\n".join(workflow(tmp_path, text))
    assert "job a has no runs-on" in problems and "needs 'gone'" in problems and "neither runs nor uses" in problems
