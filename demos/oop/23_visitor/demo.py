#!/usr/bin/env python3
"""
Visitor — add new operations to an object structure without modifying the classes.

An arithmetic expression AST with three node types: Number, BinaryOp, UnaryOp.
Three visitors operate on the same tree without touching any node class:
  1. EvalVisitor   — evaluates the expression to a float
  2. PrettyPrinter — renders the expression as a readable string
  3. NodeCounter   — counts nodes by type

Adding a fourth visitor (e.g. TypeChecker) is a new class, not a diff to existing ones.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


# ── Node types (Element hierarchy) ───────────────────────────────────────────

class ASTNode(ABC):
    @abstractmethod
    def accept(self, visitor: "Visitor"): ...


@dataclass
class NumberNode(ASTNode):
    value: float

    def accept(self, visitor: "Visitor"):
        return visitor.visit_number(self)


@dataclass
class BinaryOpNode(ASTNode):
    op:    str
    left:  ASTNode
    right: ASTNode

    def accept(self, visitor: "Visitor"):
        return visitor.visit_binary_op(self)


@dataclass
class UnaryOpNode(ASTNode):
    op:      str   # "-" (negation) or "abs"
    operand: ASTNode

    def accept(self, visitor: "Visitor"):
        return visitor.visit_unary_op(self)


# ── Visitor interface ─────────────────────────────────────────────────────────

class Visitor(ABC):
    @abstractmethod
    def visit_number(self, node: NumberNode): ...

    @abstractmethod
    def visit_binary_op(self, node: BinaryOpNode): ...

    @abstractmethod
    def visit_unary_op(self, node: UnaryOpNode): ...


# ── Concrete visitors ─────────────────────────────────────────────────────────

class EvalVisitor(Visitor):
    def visit_number(self, node: NumberNode) -> float:
        return node.value

    def visit_binary_op(self, node: BinaryOpNode) -> float:
        l = node.left.accept(self)
        r = node.right.accept(self)
        if node.op == "+": return l + r
        if node.op == "-": return l - r
        if node.op == "*": return l * r
        if node.op == "/":
            if r == 0: raise ZeroDivisionError
            return l / r
        raise ValueError(f"Unknown op: {node.op}")

    def visit_unary_op(self, node: UnaryOpNode) -> float:
        v = node.operand.accept(self)
        if node.op == "-":   return -v
        if node.op == "abs": return abs(v)
        raise ValueError(f"Unknown unary op: {node.op}")


class PrettyPrinter(Visitor):
    def visit_number(self, node: NumberNode) -> str:
        v = node.value
        return str(int(v)) if v == int(v) else str(v)

    def visit_binary_op(self, node: BinaryOpNode) -> str:
        l = node.left.accept(self)
        r = node.right.accept(self)
        return f"({l} {node.op} {r})"

    def visit_unary_op(self, node: UnaryOpNode) -> str:
        v = node.operand.accept(self)
        if node.op == "abs": return f"abs({v})"
        return f"(-{v})"


class NodeCounter(Visitor):
    def __init__(self) -> None:
        self.numbers    = 0
        self.binary_ops = 0
        self.unary_ops  = 0

    @property
    def total(self) -> int:
        return self.numbers + self.binary_ops + self.unary_ops

    def visit_number(self, node: NumberNode) -> None:
        self.numbers += 1

    def visit_binary_op(self, node: BinaryOpNode) -> None:
        self.binary_ops += 1
        node.left.accept(self)
        node.right.accept(self)

    def visit_unary_op(self, node: UnaryOpNode) -> None:
        self.unary_ops += 1
        node.operand.accept(self)


# ── Helper to build trees ─────────────────────────────────────────────────────

def num(v):            return NumberNode(v)
def add(l, r):         return BinaryOpNode("+", l, r)
def sub(l, r):         return BinaryOpNode("-", l, r)
def mul(l, r):         return BinaryOpNode("*", l, r)
def div(l, r):         return BinaryOpNode("/", l, r)
def neg(x):            return UnaryOpNode("-", x)
def absolute(x):       return UnaryOpNode("abs", x)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Visitor: Expression AST ===\n")

evaluator = EvalVisitor()
printer   = PrettyPrinter()

trees = [
    # (3 + 5) * 2
    mul(add(num(3), num(5)), num(2)),
    # -(4 - 10) / 2
    div(neg(sub(num(4), num(10))), num(2)),
    # abs((3 - 7) * 5) + 1
    add(absolute(mul(sub(num(3), num(7)), num(5))), num(1)),
    # (10 / 2) + (3 * 4) - abs(-6)
    sub(add(div(num(10), num(2)), mul(num(3), num(4))), absolute(neg(num(6)))),
]

print(f"  {'Expression':35s}  {'Value':>8}")
print("  " + "-" * 47)

for tree in trees:
    expr  = tree.accept(printer)
    value = tree.accept(evaluator)
    v_str = f"{int(value)}" if value == int(value) else f"{value:.4f}"
    print(f"  {expr:35s}  {v_str:>8}")

print()

# Node counting visitor
counter = NodeCounter()
trees[3].accept(counter)
print(f"Last expression node counts:")
print(f"  Numbers    : {counter.numbers}")
print(f"  Binary ops : {counter.binary_ops}")
print(f"  Unary ops  : {counter.unary_ops}")
print(f"  Total      : {counter.total}")

print("\nNone of the node classes changed — each visitor is fully self-contained.")
