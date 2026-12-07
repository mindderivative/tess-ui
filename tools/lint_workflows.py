"""Checks the workflow files (`.forgejo/workflows` and `.github/workflows`): valid YAML, a runner for every job, every `needs` naming a job of the file, every step a mapping that
runs or uses something. Stdlib and PyYAML only, so it runs on a plain runner in seconds:   python3 tools/lint_workflows.py

An invalid workflow starts NO job (the pull request shows two failed statuses named after the commit), so a check inside that same file can never report it: this file is run by
its own workflow, `.forgejo/workflows/lint-workflows.yml`."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def workflow_files(root: Path) -> list[Path]:
    return sorted([*(root / ".forgejo" / "workflows").glob("*.y*ml"), *(root / ".github" / "workflows").glob("*.y*ml")])


def problems(root: Path = ROOT) -> list[str]:
    found: list[str] = []
    for path in workflow_files(root):
        name = path.relative_to(root)
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            lines = str(error).splitlines()
            found.append(f"{name}: {lines[0]} {lines[-1].strip() if len(lines) > 1 else ''}".strip())
            continue
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), dict) or not data["jobs"]:
            found.append(f"{name}: no jobs")
            continue
        jobs = data["jobs"]
        for job_id, job in jobs.items():
            if not isinstance(job, dict):
                found.append(f"{name}: job {job_id} is not a mapping")
                continue
            if "runs-on" not in job and "uses" not in job:
                found.append(f"{name}: job {job_id} has no runs-on")
            needs = job.get("needs", [])
            for need in [needs] if isinstance(needs, str) else needs:
                if need not in jobs:
                    found.append(f"{name}: job {job_id} needs {need!r}, which is not a job of the file")
            for number, step in enumerate(job.get("steps") or [], 1):
                if not isinstance(step, dict) or not ("run" in step or "uses" in step):
                    found.append(f"{name}: job {job_id}, step {number} neither runs nor uses anything")
                elif "name" in step and not isinstance(step["name"], str):
                    found.append(f"{name}: job {job_id}, step {number} has a name that is not text ({step['name']!r})")
    return found


def main() -> int:
    found = problems()
    files = len(workflow_files(ROOT))
    for line in found:
        print(line)
    print(f"workflow files: {files} checked, " + ("all valid" if not found else f"{len(found)} problem(s)"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
