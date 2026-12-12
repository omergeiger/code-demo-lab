#!/usr/bin/env python3
"""
Command — encapsulate a request as an object, enabling undo/redo, queuing, and logging.

A text editor where every edit operation (Insert, Delete, Bold, Replace)
is an object. The editor's history stack makes undo/redo trivial — no
switch statements needed.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# ── Receiver (the thing being edited) ────────────────────────────────────────

class TextDocument:
    def __init__(self, content: str = "") -> None:
        self._content = content

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str) -> None:
        self._content = value

    def show(self, label: str = "") -> None:
        prefix = f"[{label}] " if label else ""
        print(f"  {prefix}«{self._content}»")


# ── Command interface ─────────────────────────────────────────────────────────

class Command(ABC):
    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...

    @abstractmethod
    def description(self) -> str: ...


# ── Concrete commands ─────────────────────────────────────────────────────────

@dataclass
class InsertCommand(Command):
    doc:      TextDocument
    position: int
    text:     str

    def execute(self) -> None:
        c = self.doc.content
        self.doc.content = c[:self.position] + self.text + c[self.position:]

    def undo(self) -> None:
        c = self.doc.content
        self.doc.content = c[:self.position] + c[self.position + len(self.text):]

    def description(self) -> str:
        return f"Insert({self.text!r} at {self.position})"


@dataclass
class DeleteCommand(Command):
    doc:      TextDocument
    position: int
    length:   int
    _deleted: str = field(default="", init=False, repr=False)

    def execute(self) -> None:
        c = self.doc.content
        self._deleted = c[self.position:self.position + self.length]
        self.doc.content = c[:self.position] + c[self.position + self.length:]

    def undo(self) -> None:
        c = self.doc.content
        self.doc.content = c[:self.position] + self._deleted + c[self.position:]

    def description(self) -> str:
        return f"Delete({self.length} chars at {self.position})"


@dataclass
class ReplaceCommand(Command):
    doc:     TextDocument
    old:     str
    new:     str

    def execute(self) -> None:
        self.doc.content = self.doc.content.replace(self.old, self.new, 1)

    def undo(self) -> None:
        self.doc.content = self.doc.content.replace(self.new, self.old, 1)

    def description(self) -> str:
        return f"Replace({self.old!r} → {self.new!r})"


# ── Invoker (editor with history) ────────────────────────────────────────────

class Editor:
    def __init__(self, doc: TextDocument) -> None:
        self._doc     = doc
        self._history: list[Command] = []
        self._redo_stack: list[Command] = []

    def execute(self, command: Command) -> None:
        command.execute()
        self._history.append(command)
        self._redo_stack.clear()
        print(f"  do   : {command.description()}")
        self._doc.show()

    def undo(self) -> None:
        if not self._history:
            print("  undo : nothing to undo")
            return
        command = self._history.pop()
        command.undo()
        self._redo_stack.append(command)
        print(f"  undo : {command.description()}")
        self._doc.show()

    def redo(self) -> None:
        if not self._redo_stack:
            print("  redo : nothing to redo")
            return
        command = self._redo_stack.pop()
        command.execute()
        self._history.append(command)
        print(f"  redo : {command.description()}")
        self._doc.show()

    def history(self) -> list[str]:
        return [c.description() for c in self._history]


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Command: Text Editor with Undo/Redo ===\n")

doc    = TextDocument("Hello world")
editor = Editor(doc)
doc.show("initial")
print()

editor.execute(InsertCommand(doc, 5, ","))
editor.execute(ReplaceCommand(doc, "world", "Python"))
editor.execute(InsertCommand(doc, len(doc.content), "!"))
editor.execute(DeleteCommand(doc, 0, 6))

print()
print("── Undo ×3 ──")
editor.undo()
editor.undo()
editor.undo()

print()
print("── Redo ×2 ──")
editor.redo()
editor.redo()

print()
print("Final history:", editor.history())
