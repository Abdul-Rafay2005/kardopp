"""
environment.py
===============

Implements the Kardo++ `Environment`: a scoped symbol table used by the
interpreter to store and resolve variable bindings.

Environments form a chain: every function call and block creates a new
child `Environment` whose `parent` points back to the enclosing scope.
Lookups walk outward through parents until the name is found (or a
`KardoNameError` is raised). This gives Kardo++ standard *lexical
scoping* with closures over the enclosing environment.
"""

from __future__ import annotations

from .errors import KardoNameError


class Environment:
    """A single lexical scope mapping variable names to values."""

    def __init__(self, parent: "Environment | None" = None) -> None:
        self.parent = parent
        self.values: dict[str, object] = {}

    def define(self, name: str, value: object) -> None:
        """Create (or overwrite) a binding in *this* scope only.

        Used for `Assign karo x = ...` declarations and for binding
        function parameters/loop variables.
        """
        self.values[name] = value

    def get(self, name: str, line: int | None = None) -> object:
        """Look up a variable, searching outward through parent scopes."""
        env: Environment | None = self
        while env is not None:
            if name in env.values:
                return env.values[name]
            env = env.parent
        raise KardoNameError(name, line)

    def assign(self, name: str, value: object, line: int | None = None) -> None:
        """Mutate an *existing* binding, searching outward through parents.

        Used for plain `x = expr` reassignment (as opposed to
        `Assign karo x = expr`, which always declares in the current
        scope). Raises `KardoNameError` if the name was never declared.
        """
        env: Environment | None = self
        while env is not None:
            if name in env.values:
                env.values[name] = value
                return
            env = env.parent
        raise KardoNameError(name, line)

    def is_defined(self, name: str) -> bool:
        env: Environment | None = self
        while env is not None:
            if name in env.values:
                return True
            env = env.parent
        return False
