"""
parser.py
=========

The Kardo++ parser: a hand-written recursive descent parser that turns
the flat token stream produced by `lexer.py` into an AST (see
`ast_nodes.py`).

Because several Kardo++ keywords are made of multiple word-tokens
(e.g. "Assign karo", "print kardo please", "jab tak", "har dafa",
"wapis bhejo", "bas karo", "chalty raho"), the parser is responsible
for recognising those sequences -- the lexer only ever hands us single
words.

Operator precedence (lowest to highest binding power):

    1. logical or       ya
    2. logical and      aur
    3. logical not       nahi        (unary prefix)
    4. equality          == !=
    5. comparison        < > <= >=
    6. term              + -
    7. factor            * / %
    8. power             **          (right-associative)
    9. unary             - (numeric negation)
   10. call / primary    identifiers, literals, function calls, ( expr )
"""

from __future__ import annotations

from .ast_nodes import (
    ASTNode,
    Assignment,
    BinaryOperation,
    Block,
    Boolean,
    Break,
    Comparison,
    Continue,
    ExpressionStatement,
    For,
    Function,
    FunctionCall,
    If,
    LogicalOperation,
    Null,
    Number,
    Print,
    Program,
    Return,
    String,
    UnaryOperation,
    Variable,
    While,
)
from .errors import ParserError
from .tokens import Token, TokenType

# Token types that map directly onto a BinaryOperation operator symbol.
_ARITH_OPS = {
    TokenType.PLUS: "+",
    TokenType.MINUS: "-",
    TokenType.STAR: "*",
    TokenType.SLASH: "/",
    TokenType.PERCENT: "%",
    TokenType.DOUBLE_STAR: "**",
}

_COMPARISON_OPS = {
    TokenType.LESS: "<",
    TokenType.GREATER: ">",
    TokenType.LESS_EQUAL: "<=",
    TokenType.GREATER_EQUAL: ">=",
}

_EQUALITY_OPS = {
    TokenType.EQUAL_EQUAL: "==",
    TokenType.NOT_EQUAL: "!=",
}


class Parser:
    """Recursive descent parser producing a `Program` AST from tokens."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # -- token stream helpers ------------------------------------------

    def _peek(self, offset: int = 0) -> Token:
        idx = min(self.pos + offset, len(self.tokens) - 1)
        return self.tokens[idx]

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _check(self, type_: TokenType) -> bool:
        return self._current().type == type_

    def _match(self, *types: TokenType) -> bool:
        if self._current().type in types:
            self._advance()
            return True
        return False

    def _expect(self, type_: TokenType, message: str) -> Token:
        if self._check(type_):
            return self._advance()
        tok = self._current()
        raise ParserError(
            f"{message} (found {tok.type.name} {tok.value!r} instead)", tok.line
        )

    # -- entry point -----------------------------------------------------

    def parse(self) -> Program:
        """Parse the entire token stream into a `Program` node."""
        statements: list[ASTNode] = []
        while not self._check(TokenType.EOF):
            statements.append(self._statement())
        return Program(statements=statements, line=1)

    # -- statements --------------------------------------------------------

    def _statement(self) -> ASTNode:
        tok = self._current()

        if tok.type == TokenType.ASSIGN:
            return self._assign_declaration()
        if tok.type == TokenType.PRINT:
            return self._print_statement()
        if tok.type == TokenType.AGAR:
            return self._if_statement()
        if tok.type == TokenType.JAB:
            return self._while_statement()
        if tok.type == TokenType.HAR:
            return self._for_statement()
        if tok.type == TokenType.KAAM:
            return self._function_declaration()
        if tok.type == TokenType.WAPIS:
            return self._return_statement()
        if tok.type == TokenType.BAS:
            return self._break_statement()
        if tok.type == TokenType.CHALTY:
            return self._continue_statement()
        if tok.type == TokenType.LBRACE:
            return self._block()

        # Plain assignment (`x = expr`) or a bare expression statement.
        return self._expression_statement()

    def _assign_declaration(self) -> Assignment:
        line = self._current().line
        self._expect(TokenType.ASSIGN, "Expected 'Assign'")
        self._expect(TokenType.KARO, "Expected 'karo' after 'Assign'")
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected variable name")
        self._expect(TokenType.EQUAL, "Expected '=' in variable declaration")
        value = self._expression()
        return Assignment(name=name_tok.value, value=value, is_declaration=True, line=line)

    def _print_statement(self) -> Print:
        line = self._current().line
        self._expect(TokenType.PRINT, "Expected 'print'")
        self._expect(TokenType.KARDO, "Expected 'kardo' after 'print'")
        self._expect(TokenType.PLEASE, "Expected 'please' after 'kardo'")
        value = self._expression()
        return Print(expression=value, line=line)

    def _if_statement(self) -> If:
        line = self._current().line
        self._expect(TokenType.AGAR, "Expected 'agar'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'agar'")
        condition = self._expression()
        self._expect(TokenType.RPAREN, "Expected ')' after condition")
        then_branch = self._block()
        else_branch = None
        if self._match(TokenType.WARNA):
            else_branch = self._block()
        return If(condition=condition, then_branch=then_branch, else_branch=else_branch, line=line)

    def _while_statement(self) -> While:
        line = self._current().line
        self._expect(TokenType.JAB, "Expected 'jab'")
        self._expect(TokenType.TAK, "Expected 'tak' after 'jab'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'jab tak'")
        condition = self._expression()
        self._expect(TokenType.RPAREN, "Expected ')' after condition")
        body = self._block()
        return While(condition=condition, body=body, line=line)

    def _for_statement(self) -> For:
        line = self._current().line
        self._expect(TokenType.HAR, "Expected 'har'")
        self._expect(TokenType.DAFA, "Expected 'dafa' after 'har'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'har dafa'")

        # init clause
        init: ASTNode | None = None
        if self._check(TokenType.ASSIGN):
            init = self._assign_declaration()
        elif not self._check(TokenType.SEMICOLON):
            init = self._assignment_or_expression()
        self._expect(TokenType.SEMICOLON, "Expected ';' after for-loop init")

        # condition clause
        condition: ASTNode | None = None
        if not self._check(TokenType.SEMICOLON):
            condition = self._expression()
        self._expect(TokenType.SEMICOLON, "Expected ';' after for-loop condition")

        # update clause
        update: ASTNode | None = None
        if not self._check(TokenType.RPAREN):
            update = self._assignment_or_expression()
        self._expect(TokenType.RPAREN, "Expected ')' after for-loop update")

        body = self._block()
        return For(init=init, condition=condition, update=update, body=body, line=line)

    def _function_declaration(self) -> Function:
        line = self._current().line
        self._expect(TokenType.KAAM, "Expected 'kaam'")
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected function name")
        self._expect(TokenType.LPAREN, "Expected '(' after function name")
        params: list[str] = []
        if not self._check(TokenType.RPAREN):
            params.append(self._expect(TokenType.IDENTIFIER, "Expected parameter name").value)
            while self._match(TokenType.COMMA):
                params.append(self._expect(TokenType.IDENTIFIER, "Expected parameter name").value)
        self._expect(TokenType.RPAREN, "Expected ')' after parameters")
        body = self._block()
        return Function(name=name_tok.value, params=params, body=body, line=line)

    def _return_statement(self) -> Return:
        line = self._current().line
        self._expect(TokenType.WAPIS, "Expected 'wapis'")
        self._expect(TokenType.BHEJO, "Expected 'bhejo' after 'wapis'")
        value: ASTNode | None = None
        if not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
            value = self._expression()
        return Return(value=value, line=line)

    def _break_statement(self) -> Break:
        line = self._current().line
        self._expect(TokenType.BAS, "Expected 'bas'")
        self._expect(TokenType.KARO, "Expected 'karo' after 'bas'")
        return Break(line=line)

    def _continue_statement(self) -> Continue:
        line = self._current().line
        self._expect(TokenType.CHALTY, "Expected 'chalty'")
        self._expect(TokenType.RAHO, "Expected 'raho' after 'chalty'")
        return Continue(line=line)

    def _block(self) -> Block:
        line = self._current().line
        self._expect(TokenType.LBRACE, "Expected '{' to start block")
        statements: list[ASTNode] = []
        while not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
            statements.append(self._statement())
        self._expect(TokenType.RBRACE, "Expected '}' to close block")
        return Block(statements=statements, line=line)

    def _expression_statement(self) -> ASTNode:
        """Parses either `name = expr` (reassignment) or a bare expression."""
        node = self._assignment_or_expression()
        if isinstance(node, Assignment):
            return node
        return ExpressionStatement(expression=node, line=node.line)

    def _assignment_or_expression(self) -> ASTNode:
        """Parses `IDENTIFIER = expression` or falls back to a full expression."""
        if self._check(TokenType.IDENTIFIER) and self._peek(1).type == TokenType.EQUAL:
            name_tok = self._advance()
            self._advance()  # consume '='
            value = self._expression()
            return Assignment(name=name_tok.value, value=value, is_declaration=False, line=name_tok.line)
        return self._expression()

    # -- expressions (precedence climbing) --------------------------------

    def _expression(self) -> ASTNode:
        return self._logical_or()

    def _logical_or(self) -> ASTNode:
        node = self._logical_and()
        while self._check(TokenType.YA):
            line = self._advance().line
            right = self._logical_and()
            node = LogicalOperation(left=node, operator="ya", right=right, line=line)
        return node

    def _logical_and(self) -> ASTNode:
        node = self._logical_not()
        while self._check(TokenType.AUR):
            line = self._advance().line
            right = self._logical_not()
            node = LogicalOperation(left=node, operator="aur", right=right, line=line)
        return node

    def _logical_not(self) -> ASTNode:
        if self._check(TokenType.NAHI):
            line = self._advance().line
            operand = self._logical_not()
            return LogicalOperation(left=operand, operator="nahi", right=None, line=line)
        return self._equality()

    def _equality(self) -> ASTNode:
        node = self._comparison()
        while self._current().type in _EQUALITY_OPS:
            tok = self._advance()
            right = self._comparison()
            node = Comparison(left=node, operator=_EQUALITY_OPS[tok.type], right=right, line=tok.line)
        return node

    def _comparison(self) -> ASTNode:
        node = self._term()
        while self._current().type in _COMPARISON_OPS:
            tok = self._advance()
            right = self._term()
            node = Comparison(left=node, operator=_COMPARISON_OPS[tok.type], right=right, line=tok.line)
        return node

    def _term(self) -> ASTNode:
        node = self._factor()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            tok = self._advance()
            right = self._factor()
            node = BinaryOperation(left=node, operator=_ARITH_OPS[tok.type], right=right, line=tok.line)
        return node

    def _factor(self) -> ASTNode:
        node = self._power()
        while self._current().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            tok = self._advance()
            right = self._power()
            node = BinaryOperation(left=node, operator=_ARITH_OPS[tok.type], right=right, line=tok.line)
        return node

    def _power(self) -> ASTNode:
        node = self._unary()
        if self._check(TokenType.DOUBLE_STAR):
            tok = self._advance()
            right = self._power()  # right-associative
            node = BinaryOperation(left=node, operator="**", right=right, line=tok.line)
        return node

    def _unary(self) -> ASTNode:
        if self._check(TokenType.MINUS):
            tok = self._advance()
            operand = self._unary()
            return UnaryOperation(operator="-", operand=operand, line=tok.line)
        return self._call()

    def _call(self) -> ASTNode:
        node = self._primary()
        if isinstance(node, Variable) and self._check(TokenType.LPAREN):
            line = self._advance().line  # consume '('
            args: list[ASTNode] = []
            if not self._check(TokenType.RPAREN):
                args.append(self._expression())
                while self._match(TokenType.COMMA):
                    args.append(self._expression())
            self._expect(TokenType.RPAREN, "Expected ')' after arguments")
            node = FunctionCall(name=node.name, arguments=args, line=line)
        return node

    def _primary(self) -> ASTNode:
        tok = self._current()

        if tok.type == TokenType.NUMBER:
            self._advance()
            return Number(value=tok.value, line=tok.line)

        if tok.type == TokenType.STRING:
            self._advance()
            return String(value=tok.value, line=tok.line)

        if tok.type == TokenType.SAHI:
            self._advance()
            return Boolean(value=True, line=tok.line)

        if tok.type == TokenType.GALAT:
            self._advance()
            return Boolean(value=False, line=tok.line)

        if tok.type == TokenType.KHALI:
            self._advance()
            return Null(line=tok.line)

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return Variable(name=tok.value, line=tok.line)

        if tok.type == TokenType.LPAREN:
            self._advance()
            node = self._expression()
            self._expect(TokenType.RPAREN, "Expected ')' to close expression")
            return node

        raise ParserError(f"Unexpected token {tok.type.name} {tok.value!r}", tok.line)
