# Prototype

Creates new objects by cloning an existing instance instead of constructing
from scratch. The demo builds an expensive `DocumentTemplate` once, then clones
it cheaply — and explicitly shows why deep copy is usually required.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: mL experiment config
```

No dependencies — pure Python stdlib.

## What to Expect

```
Building the original template (slow):
  [Building template 'Annual Report' — slow initialisation...]

Cloning (fast — no re-initialisation):
  clone created in 0.1 ms

Clone (modified):  ← independent of original
Original (unchanged by deep clone): ← untouched

Shallow clone — nested objects ARE shared:
  original.sections : ['Introduction', 'Body', 'Conclusion', 'SHALLOW APPENDED']
```

---

## Pattern Background

### The problem

Construction is sometimes expensive: loading config files, fetching remote schemas,
running migrations. Prototype avoids re-running that work — clone the ready object
and mutate the clone.

### Deep vs shallow copy

```
Shallow copy (copy.copy)
  clone.styles ──→ [same dict as original.styles]
  Mutation to clone.styles also mutates original.styles  ← bug

Deep copy (copy.deepcopy)
  clone.styles ──→ [independent copy of styles]
  Mutation to clone.styles has no effect on original     ← safe
```

The demo demonstrates both to make the difference observable.

### Structure

```
Prototype (base)
  .clone()         → copy.deepcopy(self)
  .shallow_clone() → copy.copy(self)

DocumentTemplate (Originator)
  inherits Prototype
  expensive __init__
  all other methods normal
```

### When to use

- Construction is expensive and the new object differs from the template only slightly
- The class hierarchy is complex and you don't want to replicate construction logic
- A "default configuration" object is cloned and customised per-user or per-request

### Python notes

Python's `copy.deepcopy` *is* the Prototype pattern — the formalism of a `clone()`
method is mostly useful for uniformity across an object hierarchy or when you need
to control which fields are copied.

Override `__copy__` and `__deepcopy__` on a class to customise copy behaviour
(e.g. skip re-connecting a socket, but copy all data fields).

### Production notes

- Prototype is less common in Python than in compiled languages because object
  creation is cheap and `dataclasses.replace()` covers many use cases cleanly.
- Where it shines: configuration templates, ML model config objects, document/report
  templates in CMS systems.
- `pickle` + `unpickle` is another way to clone arbitrary objects, and is sometimes
  faster than `deepcopy` for large nested structures.
