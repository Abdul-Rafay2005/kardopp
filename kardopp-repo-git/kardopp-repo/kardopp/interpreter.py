"""
interpreter.py
===============

The Kardo++ tree-walking interpreter. Walks the AST produced by
`parser.py`, executing statements and evaluating expressions directly
-- no `eval()`/`exec()` anywhere.

Design notes:

  * Dispatch is done via a `{node type: handler method}` table built
    once in `__init__`, avoiding long if/elif chains and making it easy
    to add new node types later (see README "How to add a new
    statement").
  * Scoping is implemented with `Environment` (environment.py): every
    block, loop iteration, and function call gets its own child scope.
  * `wapis bhejo` / `bas karo` / `chalty raho` are implemented by
    raising and catching internal signal exceptions
    (`ReturnSignal`/`BreakSignal`/`ContinueSignal`) defined in
    errors.py -- this is a common, clean way to implement non-local
    control flow in a tree-walking interpreter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from . import ast_nodes as nodes
from .ast_nodes import ASTNode
from .environment import Environment
from .errors import (
    BreakSignal,
    ContinueSignal,
    InterpreterError,
    KardoTypeError,
    KardoZeroDivisionError,
    ReturnSignal,
)


@dataclass
class KardoFunction:
    """A user-defined Kardo++ function value (`kaam ...`).

    Stores its own defining environment (`closure`) so that nested
    functions correctly capture variables from their enclosing scope,
    giving Kardo++ proper lexical closures.
    """

    name: str
    params: list[str]
    body: nodes.Block
    closure: Environment

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<function {self.name}>"


def is_truthy(value: object) -> bool:
    """Kardo++ truthiness rules, used by `agar`, `jab tak`, `aur`, `ya`, `nahi`.

    - `khali` (None) and `galat` (False) are falsy.
    - Numeric 0 / 0.0 is falsy.
    - Empty string is falsy.
    - Everything else is truthy.
    """
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return len(value) > 0
    return True


def stringify(value: object) -> str:
    """Convert a Kardo++ runtime value to its printed representation."""
    if value is None:
        return "khali"
    if isinstance(value, bool):
        return "sahi" if value else "galat"
    if isinstance(value, float) and value.is_integer():
        # Print whole-number floats without a trailing ".0" only if they
        # actually originated as a float division result -- but to keep
        # things predictable we show floats with their fractional part
        # collapsed only when it is exactly whole, matching common
        # scripting-language print behaviour.
        return str(value)
    return str(value)


class Interpreter:
    """Walks a Kardo++ AST and executes it directly (no eval/exec)."""

    def __init__(self) -> None:
        self.globals = Environment()
        self._dispatch: dict[type, Callable[[ASTNode, Environment], object]] = {
            nodes.Program: self._exec_program,
            nodes.Block: self._exec_block_new_scope,
            nodes.ExpressionStatement: self._exec_expression_statement,
            nodes.Print: self._exec_print,
            nodes.If: self._exec_if,
            nodes.While: self._exec_while,
            nodes.For: self._exec_for,
            nodes.Function: self._exec_function_decl,
            nodes.Return: self._exec_return,
            nodes.Break: self._exec_break,
            nodes.Continue: self._exec_continue,
            nodes.Assignment: self._eval_assignment,
            nodes.Number: self._eval_number,
            nodes.String: self._eval_string,
            nodes.Boolean: self._eval_boolean,
            nodes.Null: self._eval_null,
            nodes.Variable: self._eval_variable,
            nodes.BinaryOperation: self._eval_binary,
            nodes.Comparison: self._eval_comparison,
            nodes.LogicalOperation: self._eval_logical,
            nodes.UnaryOperation: self._eval_unary,
            nodes.FunctionCall: self._eval_call,
        }

    # -- public API ----------------------------------------------------

    def interpret(self, program: nodes.Program) -> None:
        """Execute a full program against a fresh global environment."""
        self._execute(program, self.globals)

    # -- generic execute/evaluate dispatch ----------------------------

    def _execute(self, node: ASTNode, env: Environment) -> object:
        handler = self._dispatch.get(type(node))
        if handler is None:  # pragma: no cover - defensive
            raise InterpreterError(f"No handler for AST node {type(node).__name__}", getattr(node, "line", None))
        return handler(node, env)

    # -- statements ------------------------------------------------------

    def _exec_program(self, node: nodes.Program, env: Environment) -> None:
        for stmt in node.statements:
            self._execute(stmt, env)

    def _exec_block(self, node: nodes.Block, env: Environment) -> None:
        """Execute a block's statements in an *already created* scope."""
        for stmt in node.statements:
            self._execute(stmt, env)

    def _exec_block_new_scope(self, node: nodes.Block, env: Environment) -> None:
        """Execute a block, creating a brand-new child scope for it."""
        block_env = Environment(parent=env)
        self._exec_block(node, block_env)

    def _exec_expression_statement(self, node: nodes.ExpressionStatement, env: Environment) -> None:
        self._execute(node.expression, env)

    def _exec_print(self, node: nodes.Print, env: Environment) -> None:
        value = self._execute(node.expression, env)
        print(stringify(value))

    def _exec_if(self, node: nodes.If, env: Environment) -> None:
        condition = self._execute(node.condition, env)
        if is_truthy(condition):
            self._exec_block_new_scope(node.then_branch, env)
        elif node.else_branch is not None:
            self._exec_block_new_scope(node.else_branch, env)

    def _exec_while(self, node: nodes.While, env: Environment) -> None:
        while is_truthy(self._execute(node.condition, env)):
            try:
                self._exec_block_new_scope(node.body, env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _exec_for(self, node: nodes.For, env: Environment) -> None:
        for_env = Environment(parent=env)
        if node.init is not None:
            self._execute(node.init, for_env)

        while node.condition is None or is_truthy(self._execute(node.condition, for_env)):
            try:
                self._exec_block_new_scope(node.body, for_env)
            except BreakSignal:
                break
            except ContinueSignal:
                pass  # fall through to update clause, then re-check condition
            if node.update is not None:
                self._execute(node.update, for_env)

    def _exec_function_decl(self, node: nodes.Function, env: Environment) -> None:
        function = KardoFunction(name=node.name, params=node.params, body=node.body, closure=env)
        env.define(node.name, function)

    def _exec_return(self, node: nodes.Return, env: Environment) -> None:
        value = self._execute(node.value, env) if node.value is not None else None
        raise ReturnSignal(value)

    def _exec_break(self, node: nodes.Break, env: Environment) -> None:
        raise BreakSignal()

    def _exec_continue(self, node: nodes.Continue, env: Environment) -> None:
        raise ContinueSignal()

    # -- expressions -------------------------------------------------------

    def _eval_assignment(self, node: nodes.Assignment, env: Environment) -> object:
        value = self._execute(node.value, env)
        if node.is_declaration:
            env.define(node.name, value)
        else:
            env.assign(node.name, value, node.line)
        return value

    def _eval_number(self, node: nodes.Number, env: Environment) -> object:
        return node.value

    def _eval_string(self, node: nodes.String, env: Environment) -> object:
        return node.value

    def _eval_boolean(self, node: nodes.Boolean, env: Environment) -> object:
        return node.value

    def _eval_null(self, node: nodes.Null, env: Environment) -> object:
        return None

    def _eval_variable(self, node: nodes.Variable, env: Environment) -> object:
        return env.get(node.name, node.line)

    def _eval_unary(self, node: nodes.UnaryOperation, env: Environment) -> object:
        operand = self._execute(node.operand, env)
        if node.operator == "-":
            if not isinstance(operand, (int, float)) or isinstance(operand, bool):
                raise KardoTypeError(f"Cannot negate non-numeric value {operand!r}", node.line)
            return -operand
        raise InterpreterError(f"Unknown unary operator {node.operator!r}", node.line)  # pragma: no cover

    def _eval_logical(self, node: nodes.LogicalOperation, env: Environment) -> object:
        if node.operator == "nahi":
            operand = self._execute(node.left, env)
            return not is_truthy(operand)

        left = self._execute(node.left, env)
        if node.operator == "aur":
            if not is_truthy(left):
                return False
            right = self._execute(node.right, env)
            return is_truthy(right)
        if node.operator == "ya":
            if is_truthy(left):
                return True
            right = self._execute(node.right, env)
            return is_truthy(right)
        raise InterpreterError(f"Unknown logical operator {node.operator!r}", node.line)  # pragma: no cover

    def _eval_comparison(self, node: nodes.Comparison, env: Environment) -> object:
        left = self._execute(node.left, env)
        right = self._execute(node.right, env)
        op = node.operator
        try:
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
        except TypeError as exc:
            raise KardoTypeError(
                f"Cannot compare {type(left).__name__} with {type(right).__name__} using '{op}'", node.line
            ) from exc
        raise InterpreterError(f"Unknown comparison operator {op!r}", node.line)  # pragma: no cover

    def _eval_binary(self, node: nodes.BinaryOperation, env: Environment) -> object:
        left = self._execute(node.left, env)
        right = self._execute(node.right, env)
        op = node.operator

        # '+' doubles as both numeric addition and string concatenation.
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return stringify(left) + stringify(right)
            self._require_numeric(left, right, op, node.line)
            return left + right

        self._require_numeric(left, right, op, node.line)

        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise KardoZeroDivisionError("Division by zero", node.line)
            result = left / right
            if isinstance(left, int) and isinstance(right, int) and result.is_integer():
                return int(result)
            return result
        if op == "%":
            if right == 0:
                raise KardoZeroDivisionError("Modulo by zero", node.line)
            return left % right
        if op == "**":
            return left ** right

        raise InterpreterError(f"Unknown binary operator {op!r}", node.line)  # pragma: no cover

    def _require_numeric(self, left: object, right: object, op: str, line: int) -> None:
        for value in (left, right):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise KardoTypeError(
                    f"Operator '{op}' requires numbers, got {type(left).__name__} and {type(right).__name__}", line
                )

    def _eval_call(self, node: nodes.FunctionCall, env: Environment) -> object:
        callee = env.get(node.name, node.line)
        if not isinstance(callee, KardoFunction):
            raise KardoTypeError(f'"{node.name}" is not a function', node.line)

        args = [self._execute(arg, env) for arg in node.arguments]
        if len(args) != len(callee.params):
            raise InterpreterError(
                f"Function '{callee.name}' expects {len(callee.params)} argument(s), got {len(args)}",
                node.line,
            )

        # New scope for the call, parented to the function's *closure*
        # (where it was defined), not the caller -- this gives correct
        # lexical scoping for nested/recursive functions.
        call_env = Environment(parent=callee.closure)
        for param_name, arg_value in zip(callee.params, args):
            call_env.define(param_name, arg_value)

        try:
            self._exec_block(callee.body, call_env)
        except ReturnSignal as ret:
            return ret.value
        return None  # implicit return khali if no `wapis bhejo` was hit
