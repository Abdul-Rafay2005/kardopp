# Kardo++

Kardo++ is a small, real, interpreted programming language whose keywords
read like Urdu/Hinglish. It's implemented from scratch in pure Python 3
— no `eval()`, no `exec()` — with a classic four-stage pipeline:

```
source (.kpp)  ->  Lexer  ->  Parser  ->  AST  ->  Interpreter  ->  output
```

```text
Assign karo x = 10
Assign karo y = 20

print kardo please x + y
```

```
30
```

---

## 1. Installation

Kardo++ requires **Python 3.12+** and has **zero third-party
dependencies**.

```bash
git clone <this-repo>
cd kardopp
python3 main.py examples/hello.kpp
```

That's it — there's nothing to `pip install`.

---

## 2. Project structure

```
kardopp/
├── main.py                 # Root CLI launcher: python main.py file.kpp
├── kardopp/                 # The language implementation (a Python package)
│   ├── __init__.py          # Public API re-exports
│   ├── tokens.py             # TokenType enum + Token dataclass + keyword table
│   ├── lexer.py               # Source text -> list[Token]
│   ├── ast_nodes.py           # AST node dataclasses (Program, If, While, ...)
│   ├── parser.py               # list[Token] -> AST (recursive descent)
│   ├── environment.py           # Scoped symbol table (variable storage)
│   ├── interpreter.py            # Walks the AST and executes it directly
│   ├── errors.py                  # KardoError hierarchy + control-flow signals
│   └── main.py                    # `run_source()` + CLI plumbing
├── examples/                # Sample .kpp programs
│   ├── hello.kpp
│   ├── variables.kpp
│   ├── if_else.kpp
│   ├── loops.kpp
│   ├── functions.kpp
│   └── fizzbuzz.kpp
├── tests/
│   └── test_kardopp.py       # 37 unit tests covering every language feature
└── README.md
```

Running a program:

```bash
python main.py examples/hello.kpp
```

Running the test suite:

```bash
python -m unittest tests/test_kardopp.py -v
# or, if you have pytest installed:
python -m pytest tests/test_kardopp.py -v
```

---

## 3. Language syntax

### 3.1 Variables

Declare a variable with `Assign karo`. Reassign it later with plain
`name = value` (no `Assign karo` needed — that prefix only *declares*).

```text
Assign karo x = 5
Assign karo name = "Ali"

x = x + 10
print kardo please x       // 15
```

### 3.2 Printing

```text
print kardo please x
print kardo please "Hello"
print kardo please x + y
```

### 3.3 Data types

| Type      | Example              |
|-----------|----------------------|
| Integer   | `10`, `-3`           |
| Float     | `3.14`               |
| String    | `"hello"`            |
| Boolean   | `sahi` (true), `galat` (false) |
| Null      | `khali`              |

### 3.4 Operators

**Arithmetic**: `+  -  *  /  %  **`
`+` also concatenates when either side is a string:
`"Age: " + 20` → `"Age: 20"`.

**Comparison**: `==  !=  <  >  <=  >=`

**Logical**: `aur` (and), `ya` (or), `nahi` (not) — `aur`/`ya` short-circuit.

```text
agar (age > 18 aur score > 80) { ... }
```

Operator precedence (low → high):
`ya` < `aur` < `nahi` < `== !=` < `< > <= >=` < `+ -` < `* / %` < `**` (right-assoc.) < unary `-`.

```text
print kardo please 2 + 3 * 4        // 14, not 20
print kardo please 2 ** 3 ** 2      // 512  ( 2 ** (3 ** 2) )
```

### 3.5 If / else

```text
agar (x > 5) {
    print kardo please "Big"
}
warna {
    print kardo please "Small"
}
```

### 3.6 While loop — `jab tak`

```text
Assign karo i = 0
jab tak (i < 5) {
    print kardo please i
    i = i + 1
}
```

### 3.7 For loop — `har dafa`

```text
har dafa (Assign karo i = 0; i < 10; i = i + 1) {
    print kardo please i
}
```

### 3.8 Functions — `kaam` / `wapis bhejo`

```text
kaam add(a, b) {
    wapis bhejo a + b
}

print kardo please add(5, 10)   // 15
```

Functions have **local scope** and form **closures**: a nested function
captures variables from its enclosing function, so this works
(a classic counter closure):

```text
kaam makeCounter() {
    Assign karo count = 0
    kaam increment() {
        count = count + 1
        wapis bhejo count
    }
    wapis bhejo increment
}

Assign karo counter = makeCounter()
print kardo please counter()   // 1
print kardo please counter()   // 2
```

Recursion works normally:

```text
kaam factorial(n) {
    agar (n <= 1) { wapis bhejo 1 }
    wapis bhejo n * factorial(n - 1)
}
```

### 3.9 Break / continue

```text
bas karo       // break
chalty raho    // continue
```

### 3.10 Comments

```text
// single line comment

/*
   multi-line
   comment
*/
```

---

## 4. How the lexer works (`lexer.py`)

The `Lexer` class scans the raw source text one character at a time and
produces a flat `list[Token]`:

1. Whitespace and comments (`// ...` and `/* ... */`) are skipped.
2. Digits start a number literal (`_scan_number`), supporting both
   integers and floats.
3. A `"` starts a string literal (`_scan_string`), with basic escape
   sequences (`\n`, `\t`, `\"`, `\\`).
4. A letter/underscore starts an identifier (`_scan_identifier`), which
   is then checked against the `KEYWORDS` table in `tokens.py` — if it
   matches a keyword word (like `Assign`, `karo`, `agar`, `aur`...) it
   becomes that keyword's token type, otherwise it's a plain
   `IDENTIFIER`.
5. Everything else falls to `_scan_operator`, which always tries the
   **longest match first** (`**` before `*`, `==` before `=`, etc.)

Crucially, the lexer only ever produces **single-word tokens**. Kardo++
keywords like `Assign karo` or `print kardo please` are sequences of
*several* keyword tokens — recognising that sequence is the parser's job,
not the lexer's. This keeps the lexer trivial to extend.

---

## 5. How the parser works (`parser.py`)

`Parser` is a hand-written **recursive descent parser**. Each grammar
rule is one method:

* `_statement()` looks at the current token and dispatches to the right
  statement parser (`_assign_declaration`, `_print_statement`,
  `_if_statement`, `_while_statement`, `_for_statement`,
  `_function_declaration`, `_return_statement`, `_break_statement`,
  `_continue_statement`, or falls back to
  `_expression_statement` for plain reassignment/expression statements).

* Multi-word keywords are recognised by simply calling `_expect()`
  multiple times in a row — e.g. `_print_statement` expects `PRINT` then
  `KARDO` then `PLEASE`.

* Expression parsing uses classic **precedence climbing**: each
  precedence level is a method that calls the next-higher-precedence
  method for its operands, so precedence and associativity naturally
  fall out of the call structure:

  ```
  _logical_or -> _logical_and -> _logical_not -> _equality ->
  _comparison -> _term -> _factor -> _power -> _unary -> _call -> _primary
  ```

  `_power` recurses into itself (not `_unary`) on the right-hand side,
  which is what makes `**` right-associative.

* `_call()` sits between `_unary` and `_primary`: after parsing a
  primary expression, if it was a bare identifier immediately followed
  by `(`, it's turned into a `FunctionCall` node.

The result is a `Program` AST node (see `ast_nodes.py`) — a plain data
structure with no behaviour, ready for the interpreter to walk.

---

## 6. How the AST works (`ast_nodes.py`)

Every node is a small, explicit `@dataclass` (e.g. `If`, `While`, `For`,
`Function`, `BinaryOperation`, `Comparison`, `LogicalOperation`, ...),
carrying just the data needed to describe that piece of syntax plus a
`line` number for error reporting. Nodes have **no methods** — all
behaviour lives in the interpreter, which keeps the tree simple to
serialize, inspect, test, or feed to other tools later (e.g. a future
bytecode compiler).

---

## 7. How the interpreter works (`interpreter.py`)

`Interpreter` is a **tree-walking interpreter**: it directly executes
the AST without ever compiling to bytecode or calling `eval`/`exec`.

* A dispatch table (`self._dispatch: dict[type, Callable]`) maps each
  AST node *type* to a handler method, so `_execute(node, env)` is just
  `self._dispatch[type(node)](node, env)`. This makes adding a new node
  type a one-line addition (see section 9 below).

* **Scoping** is handled by `Environment` (`environment.py`): a simple
  chain of `{name: value}` dictionaries. Every block, loop iteration,
  and function call creates a **new child `Environment`**. Variable
  *declaration* (`Assign karo`) always binds in the *current* scope;
  plain reassignment (`x = ...`) walks *outward* through parent scopes
  to find (and mutate) an existing binding, raising `KardoNameError` if
  none exists.

* **Functions** are represented at runtime by `KardoFunction`, which
  stores its parameter list, body, and — crucially — the `Environment`
  it was *defined* in (its **closure**). Calling a function creates a
  new `Environment` whose parent is that closure (not the caller's
  environment!), which is exactly what gives Kardo++ correct lexical
  scoping and working closures/nested functions.

* **Control flow** (`wapis bhejo`, `bas karo`, `chalty raho`) is
  implemented by raising small internal exceptions
  (`ReturnSignal`, `BreakSignal`, `ContinueSignal`, defined in
  `errors.py`) that are caught exactly where they need to be — e.g. a
  `while`/`for` loop catches `BreakSignal`/`ContinueSignal`, and a
  function call catches `ReturnSignal` to get the returned value. These
  never escape to the CLI.

* **Errors** are friendly: `KardoNameError`, `KardoTypeError`,
  `KardoZeroDivisionError`, etc. all carry a line number, and `main.py`
  catches any `KardoError` and prints:

  ```
  Line 12:

  Unknown variable "age"
  ```

  instead of a raw Python traceback.

---

## 8. How to add a new keyword

Say you want to add a new single-word keyword, e.g. `sabit` for a
constant declaration. Steps:

1. **`tokens.py`** — add a new `TokenType` member (e.g. `SABIT`) and add
   `"sabit": TokenType.SABIT` to the `KEYWORDS` dict.
2. **`parser.py`** — write a `_const_declaration()` method (modelled on
   `_assign_declaration`), and add a branch for `TokenType.SABIT` in
   `_statement()`.
3. **`ast_nodes.py`** — add a node class if the semantics differ enough
   from `Assignment` to need one (or reuse `Assignment` with a new flag).
4. **`interpreter.py`** — register a handler in the `self._dispatch`
   dict and implement it.

For a **multi-word** keyword (like `Assign karo`), the same steps apply,
except the parser method calls `self._expect()` once per word in the
sequence, in order — see `_print_statement()` for the simplest example
(`PRINT`, then `KARDO`, then `PLEASE`).

---

## 9. How to add a new statement

Example: adding a `dohrao N { ... }` "repeat N times" loop.

1. **`ast_nodes.py`**:
   ```python
   @dataclass
   class Repeat(ASTNode):
       count: ASTNode
       body: Block
       line: int = 0
   ```

2. **`tokens.py`**: add `DOHRAO = auto()` and `"dohrao": TokenType.DOHRAO`.

3. **`parser.py`**:
   ```python
   def _repeat_statement(self) -> Repeat:
       line = self._current().line
       self._expect(TokenType.DOHRAO, "Expected 'dohrao'")
       count = self._expression()
       body = self._block()
       return Repeat(count=count, body=body, line=line)
   ```
   and add `if tok.type == TokenType.DOHRAO: return self._repeat_statement()`
   inside `_statement()`.

4. **`interpreter.py`**:
   ```python
   def _exec_repeat(self, node: nodes.Repeat, env: Environment) -> None:
       n = self._execute(node.count, env)
       for _ in range(int(n)):
           try:
               self._exec_block_new_scope(node.body, env)
           except BreakSignal:
               break
           except ContinueSignal:
               continue
   ```
   and register it: `nodes.Repeat: self._exec_repeat` in `self._dispatch`.

That's the whole recipe — the modular lexer → parser → AST → interpreter
separation means each new feature touches a small, predictable set of
places.

---

## 10. Designed to grow

The architecture intentionally leaves room for future features without
major refactoring:

* **Lists / Dictionaries** — add `List`/`Dict` AST nodes and matching
  runtime Python `list`/`dict` values; extend `_primary()` for literal
  syntax and add indexing as a new expression node.
* **Classes / Objects** — add a `ClassDecl` AST node and a
  `KardoInstance` runtime type (similar to `KardoFunction`); method
  calls reuse the existing `FunctionCall`/`Environment` machinery.
* **Modules / Imports** — `main.py` already isolates "load source, run
  it" in `run_source()`; an import statement can recursively lex/parse/
  interpret another file's `Program` into a shared or child
  `Environment`.
* **Exception handling** — the internal `BreakSignal`/`ContinueSignal`/
  `ReturnSignal` pattern generalizes directly to a `try`/`catch`
  construct: user-level exceptions can be raised/caught the same way.
* **Standard library / packages** — `KardoFunction` can be joined by a
  `NativeFunction` wrapper around plain Python callables, registered
  into `Interpreter.globals` at start-up.

---

## 11. Error handling reference

| Error class               | Raised when                                  |
|----------------------------|-----------------------------------------------|
| `LexerError`                | Invalid character, unterminated string/comment |
| `ParserError`               | Unexpected token / malformed syntax            |
| `KardoNameError`            | Reading or assigning an undeclared variable    |
| `KardoTypeError`            | Arithmetic/comparison on incompatible types, calling a non-function |
| `KardoZeroDivisionError`    | Division or modulo by zero                     |
| `InterpreterError`          | Other runtime errors (e.g. wrong argument count) |

All of these are subclasses of `KardoError` and are caught by
`main.py`, which prints:

```
Line <N>:

<message>
```

instead of ever showing a Python traceback to the user.

---

## 12. License

This project is provided as-is for educational purposes.
