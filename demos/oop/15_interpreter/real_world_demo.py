#!/usr/bin/env python3
"""
Interpreter — define a grammar and an interpreter for a simple language.

Real-world scenario: a data API that accepts filter query strings to narrow
results — e.g. `price < 50 AND (category == "electronics" OR rating > 4)`.
Each grammar rule maps to a class that evaluates itself against a record dict.
No re-parsing needed per record; the tree is built once and evaluated many times.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


# ── Abstract Expression ───────────────────────────────────────────────────────

class FilterExpr(ABC):
    @abstractmethod
    def evaluate(self, record: dict) -> bool: ...

    @abstractmethod
    def __str__(self) -> str: ...


# ── Terminal: field comparison ────────────────────────────────────────────────

@dataclass
class Comparison(FilterExpr):
    field: str
    op:    str
    value: str | float | bool

    def evaluate(self, record: dict) -> bool:
        actual = record.get(self.field)
        if actual is None:
            return False
        if isinstance(self.value, float):
            try:
                actual = float(actual)
            except (TypeError, ValueError):
                return False
        ops = {
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
            "<":  lambda a, b: a < b,
            "<=": lambda a, b: a <= b,
            ">":  lambda a, b: a > b,
            ">=": lambda a, b: a >= b,
        }
        return ops[self.op](actual, self.value)

    def __str__(self) -> str:
        v = f'"{self.value}"' if isinstance(self.value, str) else self.value
        return f"{self.field} {self.op} {v}"


# ── Non-terminal: AND / OR / NOT ──────────────────────────────────────────────

@dataclass
class AndExpr(FilterExpr):
    left:  FilterExpr
    right: FilterExpr

    def evaluate(self, record: dict) -> bool:
        return self.left.evaluate(record) and self.right.evaluate(record)

    def __str__(self) -> str:
        return f"({self.left} AND {self.right})"


@dataclass
class OrExpr(FilterExpr):
    left:  FilterExpr
    right: FilterExpr

    def evaluate(self, record: dict) -> bool:
        return self.left.evaluate(record) or self.right.evaluate(record)

    def __str__(self) -> str:
        return f"({self.left} OR {self.right})"


@dataclass
class NotExpr(FilterExpr):
    operand: FilterExpr

    def evaluate(self, record: dict) -> bool:
        return not self.operand.evaluate(record)

    def __str__(self) -> str:
        return f"NOT({self.operand})"


# ── Helpers ───────────────────────────────────────────────────────────────────

def cmp(field, op, value): return Comparison(field, op, value)
def and_(l, r):            return AndExpr(l, r)
def or_(l, r):             return OrExpr(l, r)
def not_(e):               return NotExpr(e)

def apply_filter(records: list[dict], expr: FilterExpr) -> list[dict]:
    return [r for r in records if expr.evaluate(r)]


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Interpreter: Product Filter DSL ===\n")

CATALOG = [
    {"id": 1, "name": "USB-C Hub",          "category": "electronics", "price": 39.99, "rating": 4.5, "in_stock": True},
    {"id": 2, "name": "Desk Lamp",           "category": "furniture",   "price": 24.99, "rating": 3.8, "in_stock": True},
    {"id": 3, "name": "Wireless Mouse",      "category": "electronics", "price": 49.99, "rating": 4.7, "in_stock": False},
    {"id": 4, "name": "Coffee Mug",          "category": "kitchen",     "price":  9.99, "rating": 4.9, "in_stock": True},
    {"id": 5, "name": "Laptop Stand",        "category": "electronics", "price": 29.99, "rating": 4.2, "in_stock": True},
    {"id": 6, "name": "Mechanical Keyboard", "category": "electronics", "price": 89.99, "rating": 4.8, "in_stock": True},
    {"id": 7, "name": "Phone Charger",       "category": "electronics", "price": 19.99, "rating": 3.5, "in_stock": True},
]

filters = [
    # All electronics under $50
    and_(cmp("category", "==", "electronics"), cmp("price", "<", 50.0)),
    # Highly rated OR cheap
    or_(cmp("rating", ">=", 4.7), cmp("price", "<", 15.0)),
    # In-stock electronics rated above 4.0
    and_(
        and_(cmp("category", "==", "electronics"), cmp("in_stock", "==", True)),
        cmp("rating", ">", 4.0),
    ),
    # Not kitchen, priced $20–$50
    and_(
        not_(cmp("category", "==", "kitchen")),
        and_(cmp("price", ">=", 20.0), cmp("price", "<=", 50.0)),
    ),
]

for expr in filters:
    results = apply_filter(CATALOG, expr)
    names   = [r["name"] for r in results]
    print(f"  Filter : {expr}")
    print(f"  Matches: {names}\n")

print("Each grammar node evaluates itself against a record dict.")
print("The tree is built once and can be evaluated against millions of records.")
