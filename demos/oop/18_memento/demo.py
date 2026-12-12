#!/usr/bin/env python3
"""
Memento — capture and externalise an object's internal state so it can be restored later,
without violating encapsulation.

A text editor that saves full state snapshots (content + cursor + selection)
into a Caretaker history. Unlike the Command pattern (which replays inverse
operations), Memento stores the raw state — simpler for complex state, costlier
in memory.
"""

from __future__ import annotations
from dataclasses import dataclass


# ── Memento (opaque snapshot) ─────────────────────────────────────────────────

@dataclass(frozen=True)
class EditorMemento:
    """Carries the snapshot. Originator creates and reads it; Caretaker stores it."""
    content:   str
    cursor:    int
    selection: tuple[int, int] | None
    label:     str = ""

    def __str__(self) -> str:
        sel = f"  sel={self.selection}" if self.selection else ""
        lbl = f"  [{self.label}]" if self.label else ""
        return f"«{self.content}»  cur={self.cursor}{sel}{lbl}"


# ── Originator ────────────────────────────────────────────────────────────────

class TextEditor:
    def __init__(self) -> None:
        self._content   = ""
        self._cursor    = 0
        self._selection: tuple[int, int] | None = None

    # ── Editing operations ────────────────────────────────────────────────────

    def type(self, text: str) -> None:
        self._content = (self._content[:self._cursor]
                         + text
                         + self._content[self._cursor:])
        self._cursor += len(text)
        self._selection = None

    def select(self, start: int, end: int) -> None:
        self._selection = (start, end)

    def delete_selection(self) -> None:
        if not self._selection:
            return
        s, e = self._selection
        self._content  = self._content[:s] + self._content[e:]
        self._cursor   = s
        self._selection = None

    def move_cursor(self, pos: int) -> None:
        self._cursor = max(0, min(pos, len(self._content)))

    # ── Memento interface ─────────────────────────────────────────────────────

    def save(self, label: str = "") -> EditorMemento:
        return EditorMemento(self._content, self._cursor, self._selection, label)

    def restore(self, memento: EditorMemento) -> None:
        self._content   = memento.content
        self._cursor    = memento.cursor
        self._selection = memento.selection

    def show(self) -> None:
        cur = self._cursor
        content_with_cursor = self._content[:cur] + "|" + self._content[cur:]
        print(f"  «{content_with_cursor}»", end="")
        if self._selection:
            print(f"  sel={self._selection}", end="")
        print()


# ── Caretaker ─────────────────────────────────────────────────────────────────

class History:
    def __init__(self) -> None:
        self._stack: list[EditorMemento] = []

    def push(self, memento: EditorMemento) -> None:
        self._stack.append(memento)

    def pop(self) -> EditorMemento | None:
        return self._stack.pop() if self._stack else None

    def __len__(self) -> int:
        return len(self._stack)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Memento: Text Editor State Snapshots ===\n")

editor  = TextEditor()
history = History()

def checkpoint(label: str) -> None:
    history.push(editor.save(label))
    print(f"  💾 saved: {label}")

def undo() -> None:
    m = history.pop()
    if m:
        editor.restore(m)
        print(f"  ↩  restored: {m.label}")
    else:
        print("  ↩  nothing to undo")

print("── Editing session ──")
checkpoint("empty")

editor.type("Hello, world")
editor.show()
checkpoint("typed Hello, world")

editor.type("!")
editor.show()
checkpoint("added !")

editor.select(7, 12)
editor.show()

editor.delete_selection()
editor.show()
checkpoint("deleted 'world'")

editor.move_cursor(7)
editor.type("Python")
editor.show()
checkpoint("typed Python")

print()
print("── Undo history ──")
undo(); editor.show()
undo(); editor.show()
undo(); editor.show()
undo(); editor.show()

print()
print(f"History depth remaining: {len(history)}")
print("State is stored as snapshots — no need to invert operations.")
