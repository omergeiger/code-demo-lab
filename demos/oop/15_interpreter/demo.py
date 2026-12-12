#!/usr/bin/env python3
"""
Interpreter — define a grammar and an interpreter for a simple language.

Evaluates arithmetic expressions from a token stream.
Grammar:
  expr   → term (('+' | '-') term)*
  term   → factor (('*' | '/') factor)*
  factor → NUMBER | '(' expr ')'

Each grammar rule maps to a class that knows how to interpret itself.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


# ── Abstract Expression ───────────────────────────────────────────────────────

class Expr(ABC):
    @abstractmethod
    def interpret(self) -> float: ...

    @abstractmethod
    def __str__(self) -> str: ...


# ── Terminal expressions ───────────────────────────────────────────────────────

@dataclass
class Number(Expr):
    value: float

    def interpret(self) -> float:
        return self.value

    def __str__(self) -> str:
        return str(int(self.value) if self.value == int(self.value) else self.value)


# ── Non-terminal expressions ──────────────────────────────────────────────────

@dataclass
class BinaryOp(Expr):
    left:  Expr
    op:    str
    right: Expr

    def interpret(self) -> float:
        l, r = self.left.interpret(), self.right.interpret()
        if self.op == "+": return l + r
        if self.op == "-": return l - r
        if self.op == "*": return l * r
        if self.op == "/":
            if r == 0:
                raise ZeroDivisionError("division by zero in expression")
            return l / r
        raise ValueError(f"Unknown operator: {self.op}")

    def __str__(self) -> str:
        return f"({self.left} {self.op} {self.right})"


# ── Tokeniser ─────────────────────────────────────────────────────────────────

def tokenise(text: str) -> list[str]:
    tokens: list[str] = []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text[i].isdigit() or (text[i] == '.' and i + 1 < len(text) and text[i+1].isdigit()):
            j = i
            while j < len(text) and (text[j].isdigit() or text[j] == '.'):
                j += 1
            tokens.append(text[i:j])
            i = j
        elif text[i] in "+-*/()":
            tokens.append(text[i])
            i += 1
        else:
            raise SyntaxError(f"Unknown character: {text[i]!r}")
    return tokens


# ── Recursive descent parser ──────────────────────────────────────────────────

class Parser:
    def __init__(self, tokens: list[str]) -> None:
        self._tokens = tokens
        self._pos    = 0

    def _peek(self) -> str | None:
        return self._tokens[self._pos] if self._pos < len(self._tokens) else None

    def _consume(self, expected: str | None = None) -> str:
        token = self._tokens[self._pos]
        if expected and token != expected:
            raise SyntaxError(f"Expected {expected!r}, got {token!r}")
        self._pos += 1
        return token

    def parse(self) -> Expr:
        expr = self._expr()
        if self._peek() is not None:
            raise SyntaxError(f"Unexpected token: {self._peek()!r}")
        return expr

    def _expr(self) -> Expr:
        node = self._term()
        while self._peek() in ("+", "-"):
            op   = self._consume()
            node = BinaryOp(node, op, self._term())
        return node

    def _term(self) -> Expr:
        node = self._factor()
        while self._peek() in ("*", "/"):
            op   = self._consume()
            node = BinaryOp(node, op, self._factor())
        return node

    def _factor(self) -> Expr:
        tok = self._peek()
        if tok == "(":
            self._consume("(")
            node = self._expr()
            self._consume(")")
            return node
        if tok is None or not (tok.replace(".", "").isdigit()):
            raise SyntaxError(f"Expected number or '(', got {tok!r}")
        self._consume()
        return Number(float(tok))


def evaluate(expression: str) -> tuple[Expr, float]:
    tokens = tokenise(expression)
    tree   = Parser(tokens).parse()
    return tree, tree.interpret()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Interpreter: Arithmetic Expression Evaluator ===\n")

expressions = [
    "3 + 5",
    "10 - 3 * 2",
    "(10 - 3) * 2",
    "2 * (3 + 4) * (5 - 1)",
    "100 / (2 + 3) / 4",
    "(1 + 2) * (3 + 4) - (5 * 6 / 2)",
]

for expr_str in expressions:
    tree, result = evaluate(expr_str)
    print(f"  Input : {expr_str}")
    print(f"  AST   : {tree}")
    r = int(result) if result == int(result) else result
    print(f"  Value : {r}\n")
