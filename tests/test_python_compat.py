"""The scripts run on the user's own computer, whose python3 may be old:
macOS ships 3.9. f-strings that only Python 3.12 can read (PEP 701) broke
render.py on every older Python from 2026-10-21 to 2026-12-03, and a test
suite run on 3.12 alone never saw it, because 3.12 parses them fine.

This reads every shipped script's f-strings with the 3.12+ tokenizer and
fails on the two PEP 701 forms an older Python rejects: a backslash inside a
replacement field, and the f-string's own quote reused inside one.
"""
from __future__ import annotations

import sys
import tokenize
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = sorted((REPO / "scripts").glob("*.py")) + [REPO / "tests" / "contract.py"]

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 12),
    reason="older Pythons reject these f-strings when the script is imported",
)


def pep701_problems(path: Path) -> list[str]:
    problems: list[str] = []
    stack: list[tuple[str, int]] = []  # (opening quote, brace depth) per open f-string
    with path.open("rb") as f:
        for tok in tokenize.tokenize(f.readline):
            kind = tokenize.tok_name.get(tok.type, "")
            if kind == "FSTRING_START":
                quote = tok.string.lstrip("rRbBfFuU")
                stack.append((quote, 0))
            elif kind == "FSTRING_END":
                stack.pop()
            elif stack:
                quote, depth = stack[-1]
                if tok.type == tokenize.OP and tok.string == "{":
                    stack[-1] = (quote, depth + 1)
                elif tok.type == tokenize.OP and tok.string == "}":
                    stack[-1] = (quote, max(depth - 1, 0))
                elif depth and kind != "FSTRING_MIDDLE":
                    shown = path.relative_to(REPO) if path.is_relative_to(REPO) else path.name
                    where = f"{shown}:{tok.start[0]}"
                    if "\\" in tok.string:
                        problems.append(f"{where}: backslash inside an f-string expression")
                    if tok.type == tokenize.STRING and quote in tok.string:
                        problems.append(f"{where}: the f-string's own quote reused inside it")
    return problems


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_scripts_read_on_python_3_9(path: Path) -> None:
    assert pep701_problems(path) == []


def test_the_check_catches_the_render_slip(tmp_path: Path) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("import re\nv = ' a '\nx = f\"{re.sub(r'\\s+', ' ', v)}\"\n"
                   "y = f'{\"a\" + 'b'}'\n")
    found = pep701_problems(bad)
    assert any("backslash" in p for p in found)
    assert any("own quote" in p for p in found)
