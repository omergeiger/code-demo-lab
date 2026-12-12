# Visitor

Lets you add further operations to objects without modifying them. You separate the
algorithm from the object structure it operates on.
The demo has an arithmetic expression AST (Number, BinaryOp, UnaryOp). Three visitors
— EvalVisitor, PrettyPrinter, NodeCounter — operate on the same tree without touching
any node class.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: invoice document processor
```

No dependencies — pure Python stdlib.

## What to Expect

```
  Expression                           Value
  -----------------------------------------------
  ((3 + 5) * 2)                           16
  (-(( 4 - 10)) / 2)                       3
  (abs(((3 - 7) * 5)) + 1)               21
  ((( 10 / 2) + (3 * 4)) - abs((-6)))    11

Last expression node counts:
  Numbers    : 5
  Binary ops : 4
  Unary ops  : 2
  Total      : 11
```

---

## Pattern Background

### The problem

You have a stable class hierarchy (Number, BinaryOp, UnaryOp) and you need to add
new operations over it (evaluate, pretty-print, count nodes, type-check, compile to
bytecode). Without Visitor, each new operation requires editing every class in the
hierarchy. With Visitor, adding an operation is a new class.

### Double dispatch

Python calls `tree.accept(visitor)` → node knows its own type → calls the right
`visitor.visit_X()` method. This is **double dispatch**: the method called depends
on both the visitor type and the node type.

```
node.accept(visitor)
  → NumberNode.accept(visitor)
    → visitor.visit_number(self)
      → EvalVisitor.visit_number(node)   ← correct combination selected
```

Without double dispatch, you'd need `isinstance` checks inside the visitor.

### Structure

```
ASTNode (abstract)
  .accept(visitor) → calls visitor.visit_X(self)
     │
  NumberNode  BinaryOpNode  UnaryOpNode

Visitor (abstract)
  .visit_number(node)
  .visit_binary_op(node)
  .visit_unary_op(node)
     │
  EvalVisitor   PrettyPrinter   NodeCounter
```

### Adding a new operation

1. Create a new `Visitor` subclass.
2. Implement `visit_number`, `visit_binary_op`, `visit_unary_op`.
3. Done — no existing class changes.

### Adding a new node type

This is the downside: every existing visitor must add a `visit_new_type` method.
Visitor favours **stable class hierarchies with frequently added operations**.

### When to use

- Compilers and interpreters (evaluate, pretty-print, compile, type-check, optimise)
- Document models (Word docs, PDF: render, export, search, spell-check)
- Game object systems (render, update, serialise, pathfind)
- Any scenario where the set of operations grows but the object hierarchy is stable

### Visitor vs open/closed on the node

If you frequently add new node types, put the methods on the nodes (polymorphism).
If you frequently add new operations, use Visitor.

### Production notes

- Python's `ast` module uses Visitor: `ast.NodeVisitor` with `visit_*` methods for
  each AST node type — the exact same pattern.
- `mypy` and `pyright` use Visitor internally to traverse Python ASTs.
- For heterogeneous collection traversal, Python's `singledispatch` is a lightweight
  alternative to the full Visitor pattern — dispatch on the argument type without a
  class hierarchy.
