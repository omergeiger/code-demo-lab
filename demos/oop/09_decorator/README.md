# Decorator

Attaches additional responsibilities to an object dynamically. Decorators provide
a flexible alternative to subclassing for extending functionality.
The demo stacks coffee add-ons (Milk, Sugar, WhippedCream, ExtraShot) at runtime —
each decorator wraps the previous beverage and adjusts description and cost.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: hTTP client middleware stack
```

No dependencies — pure Python stdlib.

## What to Expect

```
  Order                                          Cost
  -------------------------------------------------------
  Espresso                                       $1.99
  House Blend                                    $0.89
  Espresso, Milk, Whipped Cream                  $2.64
  Dark Roast, Milk, Vanilla Syrup, Sugar, Sugar  $1.79
  Espresso, Milk, Vanilla Syrup, Whipped Cream, Extra Shot, Extra Shot  $4.59
```

---

## Pattern Background

### The problem

Five add-ons for three beverages = 2^5 × 3 = 96 subclasses to cover all combinations.
Adding a sixth add-on doubles the count. Subclassing is the wrong tool here.

### Structure

```
Beverage (component)
  .description()
  .cost()
     │
  ┌──┴──────────────────────────────────┐
Espresso    CondimentDecorator (abstract)
HouseBlend    ._beverage: Beverage
DarkRoast     .description() → wraps ._beverage.description()
              .cost()        → wraps ._beverage.cost()
                   │
             Milk  Sugar  WhippedCream  VanillaSyrup  ExtraShot
```

Each decorator holds a reference to the wrapped beverage and adds its own
increment to `description()` and `cost()`. Stacking is unlimited.

### Wrapping chain

```python
WhippedCream(Milk(Espresso()))
  .cost()
    → Milk(Espresso()).cost() + 0.40
      → Espresso().cost() + 0.25
        → 1.99
      = 2.24
    = 2.64
```

### OOP Decorator vs Python `@decorator`

Python's `@decorator` syntax is a function-wrapping mechanism — related in spirit
but different in structure. The OOP Decorator pattern wraps objects, not functions,
and both sides implement the same interface so they're interchangeable.

### When to use

- Adding behaviour to individual objects without affecting others of the same class
- When subclassing would produce too many combinations
- Cross-cutting concerns applied selectively (logging, caching, auth) to specific instances

### Production notes

- Python's `functools.wraps`, `lru_cache`, and middleware stacks (WSGI, ASGI) all use
  this pattern at the function level.
- Django REST framework's `@permission_classes`, FastAPI's `Depends`, and Flask's
  `@login_required` are OOP-style decorators applied to request handlers.
- The key invariant: decorators and components must be interchangeable. If client code
  must know which layer it's calling, the pattern is broken.
