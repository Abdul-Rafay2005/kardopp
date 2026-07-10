"""
Kardo++ (kardopp)
==================

A small interpreted programming language with Urdu/Hinglish inspired
keywords, implemented in pure Python 3 (no `eval`/`exec`).

Public API re-exported here for convenience:

    from kardopp import Lexer, Parser, Interpreter
"""

from .errors import (
    InterpreterError,
    KardoError,
    KardoNameError,
    KardoTypeError,
    KardoZeroDivisionError,
    LexerError,
    ParserError,
)
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser

__all__ = [
    "Lexer",
    "Parser",
    "Interpreter",
    "KardoError",
    "LexerError",
    "ParserError",
    "InterpreterError",
    "KardoNameError",
    "KardoTypeError",
    "KardoZeroDivisionError",
]

__version__ = "0.1.0"
