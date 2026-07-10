"""
errors.py
=========

Defines the Kardo++ exception hierarchy. All errors raised while
lexing, parsing, or interpreting Kardo++ source code are subclasses of
`KardoError`, and always carry a line number so the CLI can print
friendly, precise diagnostics instead of raw Python tracebacks.
"""

from __future__ import annotations


class KardoError(Exception):
    """Base class for every Kardo++ error.

    Attributes:
        message: A short, human-friendly description of the error.
        line: The 1-based source line the error occurred on, or None
            if unknown (should be rare).
    """

    def __init__(self, message: str, line: int | None = None) -> None:
        self.message = message
        self.line = line
        super().__init__(self.format())

    def format(self) -> str:
        """Render the error the way the CLI shows it to the user."""
        if self.line is not None:
            return f"Line {self.line}:\n\n{self.message}"
        return self.message


class LexerError(KardoError):
    """Raised when the lexer encounters invalid characters/syntax."""


class ParserError(KardoError):
    """Raised when the parser encounters an unexpected token/structure."""


class InterpreterError(KardoError):
    """Raised for runtime errors while executing a Kardo++ program."""


class KardoNameError(InterpreterError):
    """Raised when a variable or function name cannot be resolved."""

    def __init__(self, name: str, line: int | None = None) -> None:
        super().__init__(f'Unknown variable "{name}"', line)


class KardoTypeError(InterpreterError):
    """Raised for illegal operations between incompatible types."""


class KardoZeroDivisionError(InterpreterError):
    """Raised on division (or modulo) by zero."""


# --- Internal, non-user-facing control-flow signals -----------------------
#
# These are *not* KardoError subclasses: they are used internally by the
# interpreter to implement `wapis bhejo` (return), `bas karo` (break), and
# `chalty raho` (continue) by unwinding the Python call stack via
# exceptions. They should always be caught inside interpreter.py and never
# bubble up to the CLI.


class BreakSignal(Exception):
    """Internal signal used to implement `bas karo` (break)."""


class ContinueSignal(Exception):
    """Internal signal used to implement `chalty raho` (continue)."""


class ReturnSignal(Exception):
    """Internal signal used to implement `wapis bhejo` (return)."""

    def __init__(self, value: object) -> None:
        self.value = value
        super().__init__("return")
