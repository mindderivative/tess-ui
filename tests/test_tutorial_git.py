"""Section 2 of the Code Editor tutorial is git: the steps that need no Forgejo run here against a local bare repository standing in for it. What the page says
git does is what git does: the `.gitignore` of the section keeps `.vscode/`, `.tesserae/` and `__pycache__/` out of the first commit, and after a squash merge and a `git pull --prune`
`git branch -d` refuses and `git branch -D` works. Nothing leaves the temporary folder (a private HOME, no system or user git config)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

GITIGNORE = Path(__file__).resolve().parent.parent / "docs" / "code-editor-tutorial" / "code" / "s02" / "gitignore"
pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed here")


@pytest.fixture
def env(tmp_path):
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = Tutorial Reader\n\temail = reader@example.com\n[init]\n\tdefaultBranch = main\n")
    return {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C"}


def git(env, cwd, *args, check=True):
    done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
    if check:
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
    return done


def test_the_first_commit_leaves_out_what_the_gitignore_names(tmp_path, env):
    project = tmp_path / "tess-editor"
    (project / "Views").mkdir(parents=True)
    (project / ".vscode").mkdir()
    (project / ".tesserae").mkdir()
    (project / "__pycache__").mkdir()
    for name in ("app.py", "Views/Main_View.tdl", "notes.fish", "NOTES.md", ".vscode/settings.json", ".tesserae/schema.json", "__pycache__/app.cpython-314.pyc"):
        (project / name).write_text("x\n")
    shutil.copy(GITIGNORE, project / ".gitignore")
    git(env, project, "init", "-b", "main")
    before = git(env, project, "status", "--short").stdout
    assert ".vscode" not in before and ".tesserae" not in before and "__pycache__" not in before
    git(env, project, "add", ".gitignore", "app.py", "Views", "notes.fish", "NOTES.md")
    git(env, project, "commit", "-m", "Section 1: a first window")
    kept = git(env, project, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()
    assert sorted(kept) == [".gitignore", "NOTES.md", "Views/Main_View.tdl", "app.py", "notes.fish"]


def test_after_a_squash_merge_branch_d_refuses_and_branch_D_works(tmp_path, env):
    remote = tmp_path / "forgejo.git"
    git(env, tmp_path, "init", "--bare", "-b", "main", str(remote))
    mine = tmp_path / "mine"
    mine.mkdir()
    git(env, mine, "init", "-b", "main")
    (mine / "NOTES.md").write_text("one\n")
    git(env, mine, "add", "NOTES.md")
    git(env, mine, "commit", "-m", "Section 1: a first window")
    git(env, mine, "remote", "add", "origin", str(remote))
    git(env, mine, "push", "-u", "origin", "main")
    git(env, mine, "switch", "-c", "notes-section-2")
    (mine / "NOTES.md").write_text("one\ntwo\n")
    git(env, mine, "add", "NOTES.md")
    git(env, mine, "commit", "-m", "Notes for section 2")
    (mine / "NOTES.md").write_text("one\ntwo\nthree\n")
    git(env, mine, "commit", "-am", "More notes")
    git(env, mine, "push", "-u", "origin", "notes-section-2")
    # what Forgejo's "Squash and merge" does: one new commit on main with the branch's changes, and the branch deleted
    server = tmp_path / "server"
    git(env, tmp_path, "clone", str(remote), str(server))
    git(env, server, "merge", "--squash", "origin/notes-section-2")
    git(env, server, "commit", "-m", "Notes for section 2 (#1)")
    git(env, server, "push", "origin", "main")
    git(env, server, "push", "origin", "--delete", "notes-section-2")
    # back on the reader's side
    git(env, mine, "switch", "main")
    git(env, mine, "pull", "--prune")
    assert git(env, mine, "log", "--oneline").stdout.splitlines()[0].endswith("Notes for section 2 (#1)")
    refused = git(env, mine, "branch", "-d", "notes-section-2", check=False)
    assert refused.returncode != 0 and "not fully merged" in refused.stderr
    git(env, mine, "branch", "-D", "notes-section-2")
    names = {line.strip() for line in git(env, mine, "branch", "-a").stdout.splitlines()}
    assert {"* main", "remotes/origin/main"} <= names and not any("notes-section-2" in name for name in names)
