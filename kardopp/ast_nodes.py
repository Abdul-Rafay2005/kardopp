"""
ast_nodes.py
============

Defines every AST (Abstract Syntax Tree) node used by Kardo++.

Each node is a `dataclass` carrying only the data needed to describe
that piece of syntax, plus a `line` attribute for error reporting.
Nodes are pure data -- all behaviour lives in `interpreter.py`, which
walks the tree.

The base class `ASTNode` exists purely so type hints like
`list[ASTNode]` are meaningful, and so `isinstance(node, ASTNode)`
checks work generically (e.g. in tests or tooling).
"""

from __future__ import annotations

from dataclasses import dataclass, field


class ASTNode:
    """Marker base class for every AST node."""
    line: int


# --------------------------------------------------------------------------
# Top level
# --------------------------------------------------------------------------

@dataclass
class Program(ASTNode):
    """The root node: a sequence of top-level statements."""
    statements: list[ASTNode]
    line: int = 0


@dataclass
class Block(ASTNode):
    """A `{ ... }` sequence of statements, introducing a new scope."""
    statements: list[ASTNode]
    line: int = 0


# --------------------------------------------------------------------------
# Literals / simple expressions
# --------------------------------------------------------------------------

@dataclass
class Number(ASTNode):
    """An integer or float literal."""
    value: int | float
    line: int = 0


@dataclass
class String(ASTNode):
    """A string literal."""
    value: str
    line: int = 0


@dataclass
class Boolean(ASTNode):
    """A `sahi` (true) / `galat` (false) literal."""
    value: bool
    line: int = 0


@dataclass
class Null(ASTNode):
    """The `khali` (null) literal."""
    line: int = 0


@dataclass
class Variable(ASTNode):
    """A reference to a variable by name, e.g. `x`."""
    name: str
    line: int = 0


# --------------------------------------------------------------------------
# Compound expressions
# --------------------------------------------------------------------------

@dataclass
class BinaryOperation(ASTNode):
    """An arithmetic binary op: `left OP right` (+, -, *, /, %, **)."""
    left: ASTNode
    operator: str
    right: ASTNode
    line: int = 0


@dataclass
class Comparison(ASTNode):
    """A comparison op: `left OP right` (==, !=, <, >, <=, >=)."""
    left: ASTNode
    operator: str
    right: ASTNode
    line: int = 0


@dataclass
class LogicalOperation(ASTNode):
    """A logical op: `left aur right`, `left ya right`, or `nahi operand`.

    For unary `nahi`, `left` holds the operand and `right` is None.
    """
    left: ASTNode
    operator: str
    right: ASTNode | None = None
    line: int = 0


@dataclass
class UnaryOperation(ASTNode):
    """A unary op: `-value` or `nahi value`."""
    operator: str
    operand: ASTNode
    line: int = 0


@dataclass
class FunctionCall(ASTNode):
    """A function call: `name(arg1, arg2, ...)`."""
    name: str
    arguments: list[ASTNode]
    line: int = 0


@dataclass
class Assignment(ASTNode):
    """An assignment expression: `name = expr`.

    `is_declaration` is True for `Assign karo name = expr` (creates a
    new binding in the current scope) and False for plain
    `name = expr` (mutates an existing binding, searching outward
    through enclosing scopes).
    """
    name: str
    value: ASTNode
    is_declaration: bool = False
    line: int = 0


# --------------------------------------------------------------------------
# Statements
# --------------------------------------------------------------------------

@dataclass
class ExpressionStatement(ASTNode):
    """A bare expression used as a statement (e.g. a function call)."""
    expression: ASTNode
    line: int = 0


@dataclass
class Print(ASTNode):
    """`print kardo please <expr>`."""
    expression: ASTNode
    line: int = 0


@dataclass
class If(ASTNode):
    """`agar (cond) { ... } warna { ... }` (else branch optional)."""
    condition: ASTNode
    then_branch: Block
    else_branch: Block | None = None
    line: int = 0


@dataclass
class While(ASTNode):
    """`jab tak (cond) { ... }`."""
    condition: ASTNode
    body: Block
    line: int = 0


@dataclass
class For(ASTNode):
    """`har dafa (init; cond; update) { ... }`."""
    init: ASTNode | None
    condition: ASTNode | None
    update: ASTNode | None
    body: Block = field(default_factory=lambda: Block(statements=[]))
    line: int = 0


@dataclass
class Function(ASTNode):
    """A function declaration: `kaam name(params) { ... }`."""
    name: str
    params: list[str]
    body: Block
    line: int = 0


@dataclass
class Return(ASTNode):
    """`wapis bhejo <expr>` (expr optional -> returns khali/null)."""
    value: ASTNode | None
    line: int = 0


@dataclass
class Break(ASTNode):
    """`bas karo`."""
    line: int = 0


@dataclass
class Continue(ASTNode):
    """`chalty raho`."""
    line: int = 0
