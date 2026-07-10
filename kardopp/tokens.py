"""
tokens.py
=========

Defines the `TokenType` enumeration and the `Token` dataclass used
throughout the Kardo++ lexer and parser.

Kardo++ keywords are made of *English/Urdu/Hinglish words*. Some language
constructs are made of **multiple keyword tokens in sequence**
(e.g. "Assign karo", "print kardo please", "jab tak", "har dafa",
"wapis bhejo", "bas karo", "chalty raho"). The lexer only ever emits
*single word* tokens -- it is the parser's job to recognise the
multi-word sequences. This keeps the lexer simple and keeps the door
open for future keywords that reuse existing words (e.g. `karo` is
shared between "Assign karo" and "bas karo").
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Every distinct kind of token the Kardo++ lexer can produce."""

    # Literals
    NUMBER = auto()          # 10, 3.14
    STRING = auto()          # "hello"
    IDENTIFIER = auto()      # x, add, count

    # Keywords - variables
    ASSIGN = auto()          # Assign
    KARO = auto()            # karo   (shared by "Assign karo" and "bas karo")

    # Keywords - printing
    PRINT = auto()           # print
    KARDO = auto()           # kardo
    PLEASE = auto()          # please

    # Keywords - conditionals
    AGAR = auto()            # agar   (if)
    WARNA = auto()           # warna  (else)

    # Keywords - loops
    JAB = auto()             # jab    (while: "jab tak")
    TAK = auto()             # tak
    HAR = auto()              # har    (for: "har dafa")
    DAFA = auto()            # dafa

    # Keywords - functions
    KAAM = auto()            # kaam   (function)
    WAPIS = auto()           # wapis  (return: "wapis bhejo")
    BHEJO = auto()           # bhejo

    # Keywords - control flow
    BAS = auto()             # bas    (break: "bas karo")
    CHALTY = auto()          # chalty (continue: "chalty raho")
    RAHO = auto()            # raho

    # Keywords - booleans / null
    SAHI = auto()            # sahi   (true)
    GALAT = auto()           # galat  (false)
    KHALI = auto()           # khali  (null)

    # Keywords - logical operators
    AUR = auto()             # aur    (and)
    YA = auto()              # ya     (or)
    NAHI = auto()            # nahi   (not)

    # Arithmetic operators
    PLUS = auto()            # +
    MINUS = auto()           # -
    STAR = auto()            # *
    SLASH = auto()           # /
    PERCENT = auto()         # %
    DOUBLE_STAR = auto()     # **

    # Comparison operators
    EQUAL_EQUAL = auto()     # ==
    NOT_EQUAL = auto()       # !=
    LESS = auto()            # <
    GREATER = auto()         # >
    LESS_EQUAL = auto()      # <=
    GREATER_EQUAL = auto()   # >=

    # Assignment
    EQUAL = auto()           # =

    # Punctuation
    LPAREN = auto()          # (
    RPAREN = auto()          # )
    LBRACE = auto()          # {
    RBRACE = auto()          # }
    COMMA = auto()           # ,
    SEMICOLON = auto()       # ;

    # Special
    EOF = auto()             # End of file marker


# Words that map directly to a keyword token type.
# NOTE: matching is case-sensitive on purpose, matching the spec's examples
# (e.g. "Assign" is capitalised, "karo" is lowercase).
KEYWORDS: dict[str, TokenType] = {
    "Assign": TokenType.ASSIGN,
    "karo": TokenType.KARO,
    "print": TokenType.PRINT,
    "kardo": TokenType.KARDO,
    "please": TokenType.PLEASE,
    "agar": TokenType.AGAR,
    "warna": TokenType.WARNA,
    "jab": TokenType.JAB,
    "tak": TokenType.TAK,
    "har": TokenType.HAR,
    "dafa": TokenType.DAFA,
    "kaam": TokenType.KAAM,
    "wapis": TokenType.WAPIS,
    "bhejo": TokenType.BHEJO,
    "bas": TokenType.BAS,
    "chalty": TokenType.CHALTY,
    "raho": TokenType.RAHO,
    "sahi": TokenType.SAHI,
    "galat": TokenType.GALAT,
    "khali": TokenType.KHALI,
    "aur": TokenType.AUR,
    "ya": TokenType.YA,
    "nahi": TokenType.NAHI,
}


@dataclass(frozen=True, slots=True)
class Token:
    """A single lexical token.

    Attributes:
        type: The kind of token (see `TokenType`).
        value: The literal/semantic value carried by the token
            (e.g. the parsed number, the string contents, or the
            keyword/operator text).
        line: The 1-based source line the token started on. Used to
            produce friendly, precise error messages.
        column: The 1-based source column the token started on.
    """

    type: TokenType
    value: object
    line: int
    column: int

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Token({self.type.name}, {self.value!r}, line={self.line})"
