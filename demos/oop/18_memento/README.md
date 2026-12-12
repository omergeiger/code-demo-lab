# Memento

Without violating encapsulation, capture and externalise an object's internal state
so the object can be restored to that state later.
The demo is a text editor that saves full snapshots (content + cursor + selection)
and restores them on undo — no operation-inversion logic needed.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: game checkpoint system
```

No dependencies — pure Python stdlib.

## What to Expect

```
── Editing session ──
  💾 saved: empty
  «Hello, world|»
  💾 saved: typed Hello, world
  ...
  «Hello, Python|!»
  💾 saved: typed Python

── Undo history ──
  ↩  restored: typed Python
  «Hello, Python|!»
  ↩  restored: deleted 'world'
  «Hello, |!»
  ↩  restored: added !
  «Hello, world!|»
  ↩  restored: typed Hello, world
  «Hello, world|»

History depth remaining: 1
```

---

## Pattern Background

### The problem

Restoring an object's previous state by inverting operations is complex when
operations are hard to reverse (e.g. a merge, a filter). Memento sidesteps this
by storing the raw state — restore is always a simple assignment.

### Structure

```
TextEditor (Originator)
  .save()    → EditorMemento       captures internal state
  .restore() ← EditorMemento       restores from snapshot

EditorMemento (frozen dataclass)
  .content, .cursor, .selection    opaque to the Caretaker
  .label                           human-readable tag

History (Caretaker)
  ._stack: list[EditorMemento]
  .push(memento)
  .pop() → EditorMemento | None
```

The Caretaker (History) stores and returns Mementos but never inspects their
contents — that would violate encapsulation. Only the Originator reads/writes
its own Memento fields.

### Memento vs Command for undo

| | Memento | Command |
|--|--|--|
| Undo mechanism | Restore snapshot | Invert operation |
| Memory cost | O(state × snapshots) | O(delta × operations) |
| Implementation | Simpler | Requires inverse logic per operation |
| Best for | Complex, hard-to-invert state | Fine-grained, invertible edits |

### When to use

- Undo/redo in editors (especially when operations are hard to invert)
- Game checkpointing and save states
- Transaction rollback
- Wizard forms where users can go "back"

### Production notes

- `copy.deepcopy(obj)` is the simplest Python Memento — stores a full snapshot.
- For large objects, consider selective snapshots: only copy the fields that change.
- `pickle` can serialise Mementos to disk for persistent undo across sessions.
- In databases: `SAVEPOINT` / `ROLLBACK TO SAVEPOINT` is a Memento at the
  storage layer — the DB engine stores state and restores it on demand.
