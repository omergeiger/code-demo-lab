# Factory Method

Defines an interface for creating an object, but lets subclasses decide which class
to instantiate. The demo uses shape factories — each factory subclass overrides one
`create_shape()` method and the caller works entirely through the `ShapeFactory` base.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: sales report exporter
```

No dependencies — pure Python stdlib.

## What to Expect

```
  Shape       area          perimeter
  ----------------------------------------
  Circle      78.54  perimeter=31.42
  Square      16.00  perimeter=16.00
  Triangle    6.00   perimeter=12.00
  ...
```

---

## Pattern Background

### The problem

A library needs to create objects but shouldn't be coupled to their concrete classes.
Without Factory Method, the creation logic leaks into client code: `if type == "circle": Circle(...)`.
Every new shape requires editing the caller.

### Structure

```
ShapeFactory (abstract)          Shape (abstract)
  └─ create_shape() [abstract]     └─ area(), perimeter()
  └─ render()       [concrete]
       │
       calls create_shape() ← overridden by subclasses

CircleFactory → create_shape() → Circle
SquareFactory → create_shape() → Square
```

`render()` is the "template method" here: it calls `create_shape()`, which is the
factory method. The base class defines *when* to create; subclasses decide *what*.

### Open/Closed Principle

Adding a `HexagonFactory` requires zero changes to existing code — just a new class.
The client loop `for f in factories: f.render()` is unchanged.

### Factory Method vs Abstract Factory

| | Factory Method | Abstract Factory |
|--|--|--|
| Scope | One product type | A *family* of related products |
| Extension | Add a subclass | Add a factory class |
| Typical use | One hierarchy, subclass decides | Multiple hierarchies, must stay consistent |

### When to use

- Framework code that must create objects whose concrete type is determined by the user
- Plugin systems where each plugin registers its own factory
- Testing: a `MockShapeFactory` returns test doubles without touching real code

### Production notes

- In Python, a simple function (`def make_shape(kind): ...`) often replaces the
  full subclass hierarchy for straightforward cases.
- The `@classmethod` pattern (`Shape.from_dict(data)`) is a lightweight factory
  method that lives on the class itself.
- For registry-based factories, use a dict: `_registry = {}` + `@register` decorator
  — each subclass self-registers, the factory does a lookup.
