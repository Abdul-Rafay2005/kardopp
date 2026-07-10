"""
lexer.py
========

The Kardo++ lexer (tokenizer). Converts raw `.kpp` source text into a
flat list of `Token` objects, which the parser then consumes.

The lexer is a straightforward hand-written character scanner. It:

  * Skips whitespace.
  * Skips `// line` and `/* block */` comments.
  * Recognises number literals (integers and floats).
  * Recognises string literals (double-quoted, with common escapes).
  * Recognises identifiers and keywords (see `tokens.KEYWORDS`).
  * Recognises operators and punctuation, always preferring the
    longest match (e.g. `**` before `*`, `==` before `=`).

It does NOT understand multi-word constructs like "Assign karo" --
that composition happens in the parser. This keeps the lexer dumb,
simple, and easy to extend.
"""

from __future__ import annotations

from .errors import LexerError
from .tokens import KEYWORDS, Token, TokenType

# Single-character punctuation/operators that never combine with a
# following character to form a longer operator.
_SINGLE_CHAR_TOKENS: dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "%": TokenType.PERCENT,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ",": TokenType.COMMA,
    ";": TokenType.SEMICOLON,
}


class Lexer:
    """Scans Kardo++ source text into a list of tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []

    # -- low level character helpers ---------------------------------

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return "\0"

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _at_end(self) -> bool:
        return self.pos >= len(self.source)

    def _add(self, type_: TokenType, value: object, line: int, column: int) -> None:
        self.tokens.append(Token(type_, value, line, column))

    # -- main entry point ----------------------------------------------

    def tokenize(self) -> list[Token]:
        """Scan the entire source and return the list of tokens (EOF-terminated)."""
        while not self._at_end():
            self._skip_whitespace_and_comments()
            if self._at_end():
                break

            start_line, start_col = self.line, self.column
            ch = self._peek()

            if ch.isdigit():
                self._scan_number(start_line, start_col)
            elif ch == '"':
                self._scan_string(start_line, start_col)
            elif ch.isalpha() or ch == "_":
                self._scan_identifier(start_line, start_col)
            else:
                self._scan_operator(start_line, start_col)

        self._add(TokenType.EOF, None, self.line, self.column)
        return self.tokens

    # -- whitespace / comments -------------------------------------------

    def _skip_whitespace_and_comments(self) -> None:
        while not self._at_end():
            ch = self._peek()
            if ch in " \t\r\n":
                self._advance()
            elif ch == "/" and self._peek(1) == "/":
                # Single-line comment: consume until newline.
                while not self._at_end() and self._peek() != "\n":
                    self._advance()
            elif ch == "/" and self._peek(1) == "*":
                # Multi-line comment: consume until closing */
                start_line = self.line
                self._advance()  # consume '/'
                self._advance()  # consume '*'
                closed = False
                while not self._at_end():
                    if self._peek() == "*" and self._peek(1) == "/":
                        self._advance()
                        self._advance()
                        closed = True
                        break
                    self._advance()
                if not closed:
                    raise LexerError("Unterminated block comment", start_line)
            else:
                break

    # -- literal scanners --------------------------------------------------

    def _scan_number(self, line: int, col: int) -> None:
        start = self.pos
        is_float = False
        while not self._at_end() and self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            self._advance()  # consume '.'
            while not self._at_end() and self._peek().isdigit():
                self._advance()
        text = self.source[start:self.pos]
        value: float | int = float(text) if is_float else int(text)
        self._add(TokenType.NUMBER, value, line, col)

    def _scan_string(self, line: int, col: int) -> None:
        self._advance()  # consume opening quote
        chars: list[str] = []
        while not self._at_end() and self._peek() != '"':
            ch = self._advance()
            if ch == "\\":
                if self._at_end():
                    break
                esc = self._advance()
                mapping = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
                chars.append(mapping.get(esc, esc))
            else:
                chars.append(ch)
        if self._at_end():
            raise LexerError("Unterminated string literal", line)
        self._advance()  # consume closing quote
        self._add(TokenType.STRING, "".join(chars), line, col)

    def _scan_identifier(self, line: int, col: int) -> None:
        start = self.pos
        while not self._at_end() and (self._peek().isalnum() or self._peek() == "_"):
            self._advance()
        text = self.source[start:self.pos]
        token_type = KEYWORDS.get(text, TokenType.IDENTIFIER)
        value = text if token_type == TokenType.IDENTIFIER else text
        self._add(token_type, value, line, col)

    def _scan_operator(self, line: int, col: int) -> None:
        ch = self._advance()

        # Two-character operators first (longest match wins).
        if ch == "*" and self._peek() == "*":
            self._advance()
            self._add(TokenType.DOUBLE_STAR, "**", line, col)
            return
        if ch == "=" and self._peek() == "=":
            self._advance()
            self._add(TokenType.EQUAL_EQUAL, "==", line, col)
            return
        if ch == "!" and self._peek() == "=":
            self._advance()
            self._add(TokenType.NOT_EQUAL, "!=", line, col)
            return
        if ch == "<" and self._peek() == "=":
            self._advance()
            self._add(TokenType.LESS_EQUAL, "<=", line, col)
            return
        if ch == ">" and self._peek() == "=":
            self._advance()
            self._add(TokenType.GREATER_EQUAL, ">=", line, col)
            return

        # Single-character operators.
        if ch == "*":
            self._add(TokenType.STAR, "*", line, col)
            return
        if ch == "/":
            self._add(TokenType.SLASH, "/", line, col)
            return
        if ch == "=":
            self._add(TokenType.EQUAL, "=", line, col)
            return
        if ch == "<":
            self._add(TokenType.LESS, "<", line, col)
            return
        if ch == ">":
            self._add(TokenType.GREATER, ">", line, col)
            return
        if ch in _SINGLE_CHAR_TOKENS:
            self._add(_SINGLE_CHAR_TOKENS[ch], ch, line, col)
            return

        raise LexerError(f"Unexpected character {ch!r}", line)
