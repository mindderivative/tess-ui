"""Every fenced `fish` block of the Code Editor tutorial is valid fish syntax (`fish -n`): the tutorial is written fish-first for a fish user, and a line that does not parse
is a line he cannot paste. Skipped where fish is not installed."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAGES = sorted((Path(__file__).resolve().parent.parent / "docs" / "code-editor-tutorial").glob("*.md"))
FENCE = re.compile(r"^(?P<indent> *)```fish[^\n]*\n(?P<body>.*?)^(?P=indent)```", re.M | re.S)
FISH = shutil.which("fish")


def blocks():
    for page in PAGES:
        for number, match in enumerate(FENCE.finditer(page.read_text(encoding="utf-8")), 1):
            indent = len(match.group("indent"))
            body = "\n".join(line[indent:] for line in match.group("body").splitlines())
            yield pytest.param(body, id=f"{page.name}#{number}")


@pytest.mark.skipif(FISH is None, reason="fish is not installed here")
@pytest.mark.parametrize("body", list(blocks()))
def test_a_fish_block_of_the_tutorial_parses(body):
    result = subprocess.run([FISH, "--no-config", "-n"], input=body + "\n", capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_the_tutorial_has_fish_blocks():
    assert len(list(blocks())) >= 10
