# Singleton

Ensures a class has only one instance and provides a global access point to it.
The demo shows a thread-safe Logger that accumulates entries across all callers —
and proves that every `Logger()` call returns the exact same object.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: application configuration manager
```

No dependencies — pure Python stdlib.

## What to Expect

```
Logger() is Logger()  →  True

Logging from main thread:
  [LOG] App initialised

Logging from two threads:
  [LOG] Thread-1 started
  ...
All entries seen through 'b' (same instance as 'a')
```

---

## Pattern Background

### The problem

Some resources should exist exactly once: a config store, a connection pool, a logger.
Without Singleton, every `Logger()` call creates a new object — you get multiple logs,
inconsistent state, and wasted memory.

### How it works

```
first call        subsequent calls
──────────        ────────────────
__new__()    →    __new__()
  _instance is None?           _instance already set?
  YES → create, assign            NO → skip creation
  return _instance              return _instance (same object)
```

The `_lock` (a `threading.Lock`) ensures two threads can't race through the
`if _instance is None` check simultaneously — without it, both could create
an instance and one would be silently discarded.

### The two-step creation

`__new__` creates the raw object; `__init__` initialises it. Singleton overrides
`__new__` to intercept construction. The lock wraps both the check and the
assignment as one atomic block.

### When to use

- Global configuration stores
- Connection pools (database, Redis)
- Loggers / audit trails
- Hardware device managers

### When to avoid

- When you need different instances per test (Singleton fights isolation)
- When the "one instance" rule is really just a convention — use a module-level
  variable instead; Python modules are singletons by default

### Production notes

- In Python, a **module-level object** (`logger = Logger()` at the top of `logging.py`)
  is often cleaner than a Singleton class — modules are imported once.
- For **dependency injection** contexts (FastAPI, Django), a scoped singleton
  (`Depends(get_logger)`) is more testable than a class-level instance.
- The lock adds overhead on every `Logger()` call. Cache the instance in a local
  variable if you call it in a tight loop.
