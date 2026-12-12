# Flyweight

Uses sharing to support large numbers of fine-grained objects efficiently.
The demo places 500,000 characters in a text editor, each referencing one of
only 4 shared Font objects. The memory savings are computed and printed.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: game particle system
```

No dependencies — pure Python stdlib.

## What to Expect

```
[FontFactory] created new Font: Arial 12pt
[FontFactory] created new Font: Arial 18pt bold
[FontFactory] created new Font: Courier 11pt
[FontFactory] created new Font: Arial 12pt italic

Font pool size after setup: 4 objects

Creating 500,000 Character objects...
Font pool size (unchanged): 4 objects

Estimated memory for 500,000 characters:
  Without Flyweight : ~53.4 MB  (500,000 Font copies)
  With    Flyweight : ~30.5 MB  (4 Font objects shared)
  Saving            : ~22.9 MB
```

---

## Pattern Background

### The problem

Rendering 500,000 characters — one per cell in a spreadsheet, one per glyph in a
document — where each character holds its own copy of a Font object:

```
Without Flyweight:  500,000 × (character data + Font copy) ≈ 53 MB
With    Flyweight:  500,000 × (character data + pointer)   ≈ 30 MB
                             + 4 Font objects              ≈ negligible
```

### Intrinsic vs extrinsic state

```
Intrinsic (shared via Flyweight)       Extrinsic (unique per character)
───────────────────────────────        ────────────────────────────────
Font family, size, bold, italic        x, y position in the document
                                       the character itself ('A', 'b', etc.)
```

Flyweight stores intrinsic state. Extrinsic state is passed in by the caller
or stored on the Context object.

### Factory/pool

`FontFactory.get()` is the cache — it returns an existing Font if one with
the same intrinsic state already exists, creating a new one only on cache miss.
This is the canonical implementation: a dict keyed by the intrinsic-state tuple.

### When to use

- Very large numbers of similar objects where memory is a constraint
- Objects that can be described by a small amount of shared intrinsic state
- Classic examples: glyphs in a document, particles in a game, tiles in a map

### Production notes

- Python's `sys.intern()` is a Flyweight for strings — string literals with the
  same content share a single object.
- `functools.lru_cache` / `@cache` on a constructor-equivalent function is a
  Flyweight factory for arbitrary objects.
- `frozen=True` dataclasses are naturally flyweight-friendly because they're
  hashable and can be used as dict keys without copying.
- Flyweight trades memory for lookup time — the factory dict lookup is O(1) but
  adds a constant overhead per access. Profile before applying.
