"""
main.py
=======

Command-line entry point for Kardo++.

Usage:

    python main.py path/to/program.kpp

Reads the given `.kpp` file, runs it through the lexer -> parser ->
interpreter pipeline, and prints the program's output. Any Kardo++
error (lexer/parser/runtime) is caught and shown as a friendly
"Line N: message" report instead of a raw Python traceback.
"""

from __future__ import annotations

import sys
from pathlib import Path

from kardopp.errors import KardoError
from kardopp.interpreter import Interpreter
from kardopp.lexer import Lexer
from kardopp.parser import Parser


def run_source(source: str) -> None:
    """Run a Kardo++ source string end-to-end."""
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    Interpreter().interpret(program)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        # argv[0] differs depending on how we were invoked: "main.py" when
        # run directly from the repo, or "kardopp" when installed via pip
        # (see pyproject.toml's [project.scripts] entry).
        prog = Path(argv[0]).name if argv else "kardopp"
        print(f"Usage: {prog} <file.kpp>", file=sys.stderr)
        return 1

    path = Path(argv[1])
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1

    source = path.read_text(encoding="utf-8")

    try:
        run_source(source)
    except KardoError as exc:
        print(exc.format(), file=sys.stderr)
        return 1

    return 0


def cli_entry() -> None:
    """Console-script entry point (registered as `kardopp` after pip install).

    Takes no arguments itself -- reads `sys.argv` directly -- because
    that is the calling convention `pyproject.toml`'s
    `[project.scripts]` expects.
    """
    sys.exit(main(sys.argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
