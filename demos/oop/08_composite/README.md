# Composite

Compose objects into tree structures to represent part-whole hierarchies.
Composite lets clients treat individual objects and compositions uniformly.
The demo builds a file system tree where `File` (leaf) and `Directory` (branch)
both expose `size()` and `display()` — no `isinstance` checks anywhere.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: organisation chart
```

No dependencies — pure Python stdlib.

## What to Expect

```
📁 project/                         76,100 B
  📁 src/                             44,300 B
    📄 main.py                          12,400 B
    📄 utils.py                          3,200 B
    📄 models.py                        28,700 B
  📁 tests/                           16,600 B
  ...
Total project size : 76,100 B
```

---

## Pattern Background

### The problem

Without Composite, client code must distinguish between files and directories:

```python
if isinstance(node, Directory):
    total += node.total_size()
else:
    total += node.size_bytes
```

This breaks whenever a new node type is added and scatters the type-check
throughout the codebase.

### Structure

```
FileSystemNode (component)
  .size()
  .display()
       │
  ┌────┴────┐
File      Directory
(leaf)    (composite)
           ._children: list[FileSystemNode]
           .add(node) → self
           .size() → sum(child.size() for child in ._children)
```

`Directory.size()` recurses into children, which may themselves be Directories.
The call propagates down the tree automatically — the client calls `root.size()`
and gets the total.

### Uniformity

Client code:

```python
node: FileSystemNode = ...   # could be File or Directory
print(node.size())           # works for both — no branching
```

### When to use

- File systems
- GUI widget trees (container holds child widgets)
- Org charts (Employee / Manager hierarchy)
- Expression trees (leaf = literal, branch = operator)
- Menu systems (MenuItem / SubMenu)

### Production notes

- The `.add()` method returning `self` enables fluent tree building, but in
  production you'd often pass children to the constructor or use a separate builder.
- Consider a `parent` back-reference if you need upward traversal (e.g. "find root").
- For very large trees, avoid recursive `size()` — use an iterative stack-based
  traversal to prevent hitting Python's recursion limit on deep trees.
- The composite pattern underpins most UI frameworks: React's component tree,
  Django's template inheritance, and XML/HTML DOM are all Composites.
