#!/usr/bin/env python3
"""
Composite — compose objects into tree structures; treat leaves and branches uniformly.

A file system where File (leaf) and Directory (branch) both implement a
FileSystemNode interface. Client code calls .size() and .display() without
knowing whether it's talking to a single file or an entire directory tree.
"""

from __future__ import annotations
from abc import ABC, abstractmethod


# ── Component interface ───────────────────────────────────────────────────────

class FileSystemNode(ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def size(self) -> int: ...       # bytes

    @abstractmethod
    def display(self, indent: int = 0) -> None: ...


# ── Leaf ──────────────────────────────────────────────────────────────────────

class File(FileSystemNode):
    def __init__(self, name: str, size_bytes: int) -> None:
        super().__init__(name)
        self._size = size_bytes

    def size(self) -> int:
        return self._size

    def display(self, indent: int = 0) -> None:
        print(f"{'  ' * indent}📄 {self.name:30s} {self._size:>8,} B")


# ── Composite ─────────────────────────────────────────────────────────────────

class Directory(FileSystemNode):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._children: list[FileSystemNode] = []

    def add(self, node: FileSystemNode) -> Directory:
        self._children.append(node)
        return self   # fluent for demo convenience

    def size(self) -> int:
        return sum(child.size() for child in self._children)

    def display(self, indent: int = 0) -> None:
        print(f"{'  ' * indent}📁 {self.name:30s} {self.size():>8,} B")
        for child in self._children:
            child.display(indent + 1)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Composite: File System Tree ===\n")

# Build a small tree
root = Directory("project/")
src = Directory("src/")
tests = Directory("tests/")
docs = Directory("docs/")

src.add(File("main.py",         12_400))
src.add(File("utils.py",         3_200))
src.add(File("models.py",       28_700))

tests.add(File("test_main.py",   5_100))
tests.add(File("test_utils.py",  2_900))
tests.add(File("fixtures.json",  8_600))

docs.add(File("README.md",       4_500))
docs.add(File("architecture.md", 9_100))

root.add(src).add(tests).add(docs)
root.add(File("pyproject.toml",  1_200))
root.add(File(".gitignore",        400))

root.display()

print(f"\nTotal project size : {root.size():,} B")
print(f"src/ alone         : {src.size():,} B")
print(f"tests/ alone       : {tests.size():,} B")
print("\n.size() works identically on a File and a Directory — no isinstance checks.")
