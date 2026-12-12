# Command

Encapsulates a request as an object, letting you parameterise clients, queue
operations, log history, and support undoable operations.
The demo is a text editor where every edit (Insert, Delete, Replace) is a Command
object on a history stack — undo and redo work without any switch/case logic.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: database migration runner
```

No dependencies — pure Python stdlib.

## What to Expect

```
  [initial] «Hello world»

  do   : Insert(',' at 5)
  «Hello, world»
  do   : Replace('world' → 'Python')
  «Hello, Python»
  do   : Insert('!' at 13)
  «Hello, Python!»
  do   : Delete(6 chars at 0)
  « Python!»

── Undo ×3 ──
  undo : Delete(6 chars at 0)
  «Hello, Python!»
  undo : Insert('!' at 13)
  «Hello, Python»
  undo : Replace('world' → 'Python')
  «Hello, world»

── Redo ×2 ──
  redo : Replace('world' → 'Python')
  «Hello, Python»
  redo : Insert('!' at 13)
  «Hello, Python!»
```

---

## Pattern Background

### The problem

Without Command, undo requires a chain of `if action == "insert": reverse_insert()`.
Adding a new action type forces edits to the undo logic. The history stack becomes
a type-switch nightmare.

### Structure

```
Command (abstract)
  .execute()
  .undo()
  .description()
     │
  InsertCommand   DeleteCommand   ReplaceCommand
  (stores enough state to reverse itself)

Editor (Invoker)
  ._history: list[Command]      push on execute
  ._redo_stack: list[Command]   push on undo, clear on new execute
  .execute(cmd)
  .undo()
  .redo()

TextDocument (Receiver)
  the thing being modified
```

Each Command stores whatever it needs to reverse itself: `DeleteCommand` captures
the deleted text in `_deleted` during `execute()` so `undo()` can reinsert it.

### Undo/Redo invariant

`_redo_stack.clear()` on each new `execute()` — branching history is discarded,
just like most text editors.

### When to use

- Text editors, drawing apps, spreadsheets (undo/redo)
- Transaction systems (execute a batch; roll back on failure)
- Task queues (serialise commands, execute asynchronously)
- Macro recording (log commands, replay them)

### Command vs Memento for undo

| | Command | Memento |
|--|--|--|
| Undo mechanism | Inverts the operation | Restores a saved snapshot |
| Memory cost | Low (stores delta) | High (stores full state) |
| Complexity | Higher (must implement undo logic) | Lower (just deepcopy) |
| Best for | Fine-grained edits | Complex, hard-to-invert state |

### Production notes

- Event sourcing stores every state change as a Command — replay from the beginning
  to reconstruct any past state.
- `celery` tasks and `dramatiq` actors are Command objects serialised to a queue.
- GUI frameworks (Qt, wx) model user actions as Command objects to support undo.
