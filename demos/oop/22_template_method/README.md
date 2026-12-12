# Template Method

Defines the skeleton of an algorithm in a base class, deferring some steps to subclasses.
Subclasses can redefine certain steps without changing the algorithm's structure.
The demo generates the same sales report in three formats (CSV, JSON, HTML) — all share
the same pipeline skeleton, only the data-fetching, processing, and formatting differ.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: eTL pipeline
```

No dependencies — pure Python stdlib (`csv`, `json`).

## What to Expect

```
Generating CSVReport: 2024 Sales Summary
  # 2024 Sales Summary
  name,dept,sales,year
  Dave,Sales,87000,...

Generating HTMLReport: 2024 Sales Summary
  <html><head>...
  [hook] Email sent: '2024 Sales Summary' HTML report is ready
```

---

## Pattern Background

### The problem

Three report generators share the same pipeline:
1. Fetch data → 2. Process → 3. Format → 4. Write → 5. Notify

Without Template Method, this pipeline is copy-pasted into each class — any change
to the write step (e.g. add timing) must be made in three places.

### Structure

```
ReportGenerator (abstract base)
  generate(title)          ← template method (final algorithm)
    fetch_data()           ← abstract — subclass implements
    process_data(raw)      ← abstract — subclass implements
    format_output(...)     ← abstract — subclass implements
    write_report(output)   ← concrete — same for all (writes to stdout)
    send_notification()    ← hook — no-op default, HTMLReport overrides

CSVReport   JSONReport   HTMLReport
  implement the three abstract steps
  HTMLReport also overrides send_notification() (hook)
```

### Hooks

`send_notification()` has a default no-op implementation. Subclasses may override
it but don't have to. This gives flexibility without forcing all subclasses to
implement every extension point.

### Template Method vs Strategy

| | Template Method | Strategy |
|--|--|--|
| Mechanism | Inheritance | Composition |
| Fixed part | In the base class | In the Context |
| Variable part | Overridden methods | Injected Strategy object |
| Switching | Compile time | Runtime |

Template Method is simpler when the algorithm skeleton and the variants are
always used together. Strategy is more flexible when you need runtime swapping.

### When to use

- Algorithms with a fixed skeleton and variable steps (parsers, report generators)
- Frameworks where the framework controls the outer loop; user code fills in the steps
- When you want to prevent subclasses from reordering algorithm steps

### Production notes

- Python abstract base classes (`abc.ABC`, `@abstractmethod`) enforce that subclasses
  implement all required steps — compile-time safety.
- Django's class-based views (CBV) use Template Method extensively: `View.dispatch()`
  calls `self.get()`, `self.post()` etc. — subclasses override those, not `dispatch`.
- `unittest.TestCase.setUp()` / `tearDown()` are Template Method hooks.
- Be cautious of deep inheritance hierarchies — prefer Strategy if the variants are
  likely to be mixed and matched independently.
