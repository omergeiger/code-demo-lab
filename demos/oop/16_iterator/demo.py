#!/usr/bin/env python3
"""
Iterator — provide sequential access to elements without exposing internal structure.

A binary search tree (BST) with three iterator strategies — pre-order, in-order,
and post-order — all plugged in via Python's iterator protocol (__iter__ / __next__).
Client code uses a plain `for` loop regardless of traversal order.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Iterator


# ── BST node ──────────────────────────────────────────────────────────────────

@dataclass
class Node:
    value: int
    left:  Node | None = field(default=None, repr=False)
    right: Node | None = field(default=None, repr=False)


# ── BST with pluggable iterators ──────────────────────────────────────────────

class Order(Enum):
    PRE  = auto()   # root → left → right
    IN   = auto()   # left → root → right   (sorted for BST)
    POST = auto()   # left → right → root


class BinarySearchTree:
    def __init__(self) -> None:
        self._root: Node | None = None

    def insert(self, value: int) -> None:
        def _ins(node: Node | None, v: int) -> Node:
            if node is None:
                return Node(v)
            if v < node.value:
                node.left  = _ins(node.left,  v)
            elif v > node.value:
                node.right = _ins(node.right, v)
            return node
        self._root = _ins(self._root, value)

    def __iter__(self) -> Iterator[int]:
        return self._inorder(self._root)

    def iterate(self, order: Order) -> Iterator[int]:
        if order == Order.PRE:
            return self._preorder(self._root)
        if order == Order.IN:
            return self._inorder(self._root)
        return self._postorder(self._root)

    # ── Iterators (generators satisfy the iterator protocol) ─────────────────

    def _preorder(self, node: Node | None) -> Iterator[int]:
        if node:
            yield node.value
            yield from self._preorder(node.left)
            yield from self._preorder(node.right)

    def _inorder(self, node: Node | None) -> Iterator[int]:
        if node:
            yield from self._inorder(node.left)
            yield node.value
            yield from self._inorder(node.right)

    def _postorder(self, node: Node | None) -> Iterator[int]:
        if node:
            yield from self._postorder(node.left)
            yield from self._postorder(node.right)
            yield node.value


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Iterator: Binary Search Tree Traversals ===\n")

bst = BinarySearchTree()
values = [5, 3, 7, 1, 4, 6, 8, 2]
for v in values:
    bst.insert(v)

print(f"Inserted: {values}")
print(f"Tree root = 5\n")

for order in Order:
    result = list(bst.iterate(order))
    print(f"  {order.name:5}-order : {result}")

print()
print("Default iteration (for x in bst) uses in-order → always sorted:")
print(" ", list(bst))

print()
print("Each traversal is a generator — elements are produced lazily on demand.")
