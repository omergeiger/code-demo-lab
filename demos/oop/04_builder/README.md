# Builder

Separates the construction of a complex object from its representation,
so the same construction process can produce different results.
The demo builds pizzas with a fluent API and shows an optional Director
that encodes named recipes.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: hTTP API request builder
```

No dependencies — pure Python stdlib.

## What to Expect

```
── Margherita (via Director) ──
  size     : medium
  crust    : thin
  sauce    : tomato
  cheese   : mozzarella
  toppings : none

── Custom order (via fluent Builder) ──
  size     : small
  crust    : whole wheat
  ...
```

---

## Pattern Background

### The problem

A `Pizza` constructor with 8 optional arguments is hard to read and hard to call:

```python
Pizza("medium", "thin", "tomato", "mozzarella", [], False, False)  # what is False?
```

Builder solves this with named, chainable steps — only the parts you need.

### Structure

```
PizzaBuilder              Pizza (product)
  .size()   → self          .size
  .crust()  → self          .crust
  .topping()→ self          .toppings
  .build()  → Pizza         ...

PizzaDirector (optional)
  .margherita()  → calls builder steps in a preset order → Pizza
  .bbq_chicken() → ...
```

Each setter returns `self`, enabling chaining: `builder.size("large").crust("thin").build()`.
`build()` returns the finished product and resets the builder for the next order.

### Director role

The Director is optional — it captures *named configurations* (recipes) without
exposing the builder internals. The client can use the Director for common cases
and the raw builder for custom ones.

### When to use

- Objects with many optional parts (SQL query builders, HTTP request builders)
- Step-by-step construction where order matters
- Producing different representations of the same construction process

### Builder vs Constructor overloading

Python has no overloading. Named kwargs partially solve the problem, but Builder
wins when: (a) construction is multi-step, (b) validation happens between steps,
or (c) you need multiple representations from one process.

### Production notes

- Python's `dataclass` with `field(default=...)` covers simple optional-field cases.
- Libraries like `attrs` or Pydantic model builders are widely used patterns.
- For SQL: SQLAlchemy's `select()` / `.where()` / `.order_by()` chain *is* the Builder.
- Fluent builders work best when `build()` validates the final state and raises early
  rather than letting a half-built object escape into the system.
