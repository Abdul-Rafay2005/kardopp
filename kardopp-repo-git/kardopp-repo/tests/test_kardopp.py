"""
test_kardopp.py
=================

Comprehensive test suite for Kardo++. Contains 30+ small Kardo++
"test programs" (each as a source string), covering:

    * Variables & mutation
    * Arithmetic (all operators, precedence, associativity)
    * Strings & concatenation
    * If / else
    * While loops
    * For loops (incl. break/continue)
    * Functions (incl. default-less params, multiple returns)
    * Nested functions & closures
    * Recursion
    * Scope (shadowing, globals vs locals)
    * Errors (unknown variable, division by zero, wrong arg count,
      type errors) -- verified via friendly KardoError messages,
      never raw Python tracebacks.

Run with:

    python -m pytest tests/test_kardopp.py -v

or plainly:

    python tests/test_kardopp.py
"""

from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kardopp.errors import KardoError
from kardopp.interpreter import Interpreter
from kardopp.lexer import Lexer
from kardopp.parser import Parser


def run(source: str) -> str:
    """Run Kardo++ source and return everything it printed to stdout."""
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        Interpreter().interpret(program)
    return buf.getvalue()


class TestVariables(unittest.TestCase):
    """1-4: Variable declaration, mutation, and multiple variables."""

    def test_01_declare_and_print(self):
        self.assertEqual(run('Assign karo x = 5\nprint kardo please x\n'), "5\n")

    def test_02_mutate_variable(self):
        src = 'Assign karo x = 5\nx = x + 10\nprint kardo please x\n'
        self.assertEqual(run(src), "15\n")

    def test_03_multiple_variables(self):
        src = (
            "Assign karo a = 1\n"
            "Assign karo b = 2\n"
            "Assign karo c = a + b\n"
            "print kardo please c\n"
        )
        self.assertEqual(run(src), "3\n")

    def test_04_float_variable(self):
        src = "Assign karo pi = 3.14\nprint kardo please pi\n"
        self.assertEqual(run(src), "3.14\n")


class TestArithmetic(unittest.TestCase):
    """5-11: Arithmetic operators, precedence, associativity."""

    def test_05_addition(self):
        self.assertEqual(run("print kardo please 2 + 3\n"), "5\n")

    def test_06_precedence_mul_before_add(self):
        self.assertEqual(run("print kardo please 2 + 3 * 4\n"), "14\n")

    def test_07_parentheses_override_precedence(self):
        self.assertEqual(run("print kardo please (2 + 3) * 4\n"), "20\n")

    def test_08_power_right_associative(self):
        # 2 ** (3 ** 2) == 2 ** 9 == 512, NOT (2**3)**2 == 64
        self.assertEqual(run("print kardo please 2 ** 3 ** 2\n"), "512\n")

    def test_09_modulo(self):
        self.assertEqual(run("print kardo please 10 % 3\n"), "1\n")

    def test_10_division_by_zero_error(self):
        with self.assertRaises(KardoError) as ctx:
            run("print kardo please 5 / 0\n")
        self.assertIn("Division by zero", ctx.exception.message)

    def test_11_unary_minus(self):
        self.assertEqual(run("Assign karo x = 5\nprint kardo please -x\n"), "-5\n")


class TestStrings(unittest.TestCase):
    """12-14: String literals and concatenation."""

    def test_12_string_literal(self):
        self.assertEqual(run('print kardo please "Hello"\n'), "Hello\n")

    def test_13_string_concat_with_variable(self):
        src = 'Assign karo name = "Ali"\nprint kardo please "Hello " + name\n'
        self.assertEqual(run(src), "Hello Ali\n")

    def test_14_string_concat_with_number(self):
        src = 'Assign karo age = 20\nprint kardo please "Age: " + age\n'
        self.assertEqual(run(src), "Age: 20\n")


class TestConditionals(unittest.TestCase):
    """15-18: If / else and logical operators."""

    def test_15_if_true_branch(self):
        src = "Assign karo x = 10\nagar (x > 5) {\n print kardo please \"big\"\n}\n"
        self.assertEqual(run(src), "big\n")

    def test_16_if_else_false_branch(self):
        src = (
            "Assign karo x = 2\n"
            "agar (x > 5) {\n print kardo please \"big\"\n}\n"
            "warna {\n print kardo please \"small\"\n}\n"
        )
        self.assertEqual(run(src), "small\n")

    def test_17_logical_and_or(self):
        src = (
            "Assign karo age = 20\nAssign karo score = 90\n"
            "agar (age > 18 aur score > 80) {\n print kardo please \"eligible\"\n}\n"
            "agar (age < 18 ya score > 80) {\n print kardo please \"also eligible\"\n}\n"
        )
        self.assertEqual(run(src), "eligible\nalso eligible\n")

    def test_18_logical_not(self):
        self.assertEqual(run("print kardo please nahi galat\n"), "sahi\n")


class TestLoops(unittest.TestCase):
    """19-23: While loops, for loops, break, continue."""

    def test_19_while_loop_counts(self):
        src = (
            "Assign karo i = 0\n"
            "jab tak (i < 3) {\n"
            "    print kardo please i\n"
            "    i = i + 1\n"
            "}\n"
        )
        self.assertEqual(run(src), "0\n1\n2\n")

    def test_20_for_loop_counts(self):
        src = (
            "har dafa (Assign karo i = 0; i < 3; i = i + 1) {\n"
            "    print kardo please i\n"
            "}\n"
        )
        self.assertEqual(run(src), "0\n1\n2\n")

    def test_21_break_in_for_loop(self):
        src = (
            "har dafa (Assign karo i = 0; i < 10; i = i + 1) {\n"
            "    agar (i == 3) {\n        bas karo\n    }\n"
            "    print kardo please i\n"
            "}\n"
        )
        self.assertEqual(run(src), "0\n1\n2\n")

    def test_22_continue_in_for_loop(self):
        src = (
            "har dafa (Assign karo i = 0; i < 5; i = i + 1) {\n"
            "    agar (i == 2) {\n        chalty raho\n    }\n"
            "    print kardo please i\n"
            "}\n"
        )
        self.assertEqual(run(src), "0\n1\n3\n4\n")

    def test_23_break_in_while_loop(self):
        src = (
            "Assign karo i = 0\n"
            "jab tak (sahi) {\n"
            "    agar (i == 3) {\n        bas karo\n    }\n"
            "    print kardo please i\n"
            "    i = i + 1\n"
            "}\n"
        )
        self.assertEqual(run(src), "0\n1\n2\n")


class TestFunctions(unittest.TestCase):
    """24-27: Functions, nested functions, recursion."""

    def test_24_simple_function(self):
        src = (
            "kaam add(a, b) {\n    wapis bhejo a + b\n}\n"
            "print kardo please add(5, 10)\n"
        )
        self.assertEqual(run(src), "15\n")

    def test_25_recursive_factorial(self):
        src = (
            "kaam fact(n) {\n"
            "    agar (n <= 1) {\n        wapis bhejo 1\n    }\n"
            "    wapis bhejo n * fact(n - 1)\n"
            "}\n"
            "print kardo please fact(5)\n"
        )
        self.assertEqual(run(src), "120\n")

    def test_26_nested_function_closure(self):
        src = (
            "kaam outer() {\n"
            "    Assign karo x = 5\n"
            "    kaam inner() {\n        wapis bhejo x + 1\n    }\n"
            "    wapis bhejo inner()\n"
            "}\n"
            "print kardo please outer()\n"
        )
        self.assertEqual(run(src), "6\n")

    def test_27_closure_captures_state_across_calls(self):
        src = (
            "kaam makeCounter() {\n"
            "    Assign karo count = 0\n"
            "    kaam increment() {\n"
            "        count = count + 1\n"
            "        wapis bhejo count\n"
            "    }\n"
            "    wapis bhejo increment\n"
            "}\n"
            "Assign karo counter = makeCounter()\n"
            "print kardo please counter()\n"
            "print kardo please counter()\n"
            "print kardo please counter()\n"
        )
        self.assertEqual(run(src), "1\n2\n3\n")

    def test_27b_recursive_fibonacci(self):
        src = (
            "kaam fib(n) {\n"
            "    agar (n < 2) {\n        wapis bhejo n\n    }\n"
            "    wapis bhejo fib(n - 1) + fib(n - 2)\n"
            "}\n"
            "print kardo please fib(10)\n"
        )
        self.assertEqual(run(src), "55\n")


class TestScope(unittest.TestCase):
    """28-30: Scope rules -- shadowing and global vs local."""

    def test_28_function_local_scope_does_not_leak(self):
        src = (
            "Assign karo x = 100\n"
            "kaam changeLocal() {\n    Assign karo x = 1\n    wapis bhejo x\n}\n"
            "print kardo please changeLocal()\n"
            "print kardo please x\n"
        )
        self.assertEqual(run(src), "1\n100\n")

    def test_29_global_mutation_from_function(self):
        src = (
            "Assign karo total = 0\n"
            "kaam addToTotal(n) {\n    total = total + n\n}\n"
            "addToTotal(5)\n"
            "addToTotal(10)\n"
            "print kardo please total\n"
        )
        self.assertEqual(run(src), "15\n")

    def test_30_block_scope_in_if(self):
        src = (
            "Assign karo x = 1\n"
            "agar (sahi) {\n    Assign karo x = 2\n    print kardo please x\n}\n"
            "print kardo please x\n"
        )
        self.assertEqual(run(src), "2\n1\n")


class TestErrors(unittest.TestCase):
    """31-34: Friendly error handling (never a raw Python traceback)."""

    def test_31_unknown_variable_error(self):
        with self.assertRaises(KardoError) as ctx:
            run("print kardo please doesNotExist\n")
        self.assertIn('Unknown variable "doesNotExist"', ctx.exception.message)
        self.assertIsNotNone(ctx.exception.line)

    def test_32_wrong_argument_count_error(self):
        src = (
            "kaam add(a, b) {\n    wapis bhejo a + b\n}\n"
            "print kardo please add(1, 2, 3)\n"
        )
        with self.assertRaises(KardoError) as ctx:
            run(src)
        self.assertIn("expects 2 argument(s), got 3", ctx.exception.message)

    def test_33_type_error_on_bad_arithmetic(self):
        src = 'print kardo please sahi + 5\n'
        # sahi (True) is treated as a boolean, not numeric, for arithmetic.
        with self.assertRaises(KardoError):
            run(src)

    def test_34_error_message_includes_line_number(self):
        src = "Assign karo x = 1\nAssign karo y = 2\nprint kardo please z\n"
        with self.assertRaises(KardoError) as ctx:
            run(src)
        self.assertEqual(ctx.exception.line, 3)
        self.assertIn("Line 3:", ctx.exception.format())


class TestMisc(unittest.TestCase):
    """35-36: Comments and khali (null)."""

    def test_35_comments_are_ignored(self):
        src = (
            "// this sets x\n"
            "Assign karo x = 5\n"
            "/* this is\n   a multi-line comment */\n"
            "print kardo please x\n"
        )
        self.assertEqual(run(src), "5\n")

    def test_36_khali_null_value(self):
        self.assertEqual(run("print kardo please khali\n"), "khali\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
