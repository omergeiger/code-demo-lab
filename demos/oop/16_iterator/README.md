# Iterator

Provides a way to sequentially access elements of a collection without exposing its
underlying representation. The demo implements a binary search tree with three
pluggable traversal strategies via Python's iterator protocol.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: paginated REST API
```

No dependencies — pure Python stdlib.

## What to Expect

```
Inserted: [5, 3, 7, 1, 4, 6, 8, 2]

  PRE  -order : [5, 3, 1, 2, 4, 7, 6, 8]
  IN   -order : [1, 2, 3, 4, 5, 6, 7, 8]   ← always sorted for a BST
  POST -order : [2, 1, 4, 3, 6, 8, 7, 5]

Default iteration (for x in bst) uses in-order → always sorted:
  [1, 2, 3, 4, 5, 6, 7, 8]
```

---

## Pattern Background

### The problem

A tree can be traversed in multiple orders. Without Iterator, the traversal
logic leaks into the client (`if order == PRE: do_preorder(...)`) or the tree
class grows with multiple `list_preorder()`, `list_inorder()` methods.

### Structure

```
BinarySearchTree
  .insert(value)
  .__iter__()     → in-order generator (default for `for x in bst`)
  .iterate(order) → specific-order generator
       │
  _preorder(node)   generator — yields root, left, right
  _inorder(node)    generator — yields left, root, right
  _postorder(node)  generator — yields left, right, root
```

### Python iterator protocol

A generator function (using `yield` / `yield from`) automatically implements
`__iter__` and `__next__` — no explicit iterator class needed.

```python
def _inorder(self, node):
    if node:
        yield from self._inorder(node.left)
        yield node.value
        yield from self._inorder(node.right)
```

This is lazy — elements are produced on demand, not all at once.

### Traversal orders

| Order | Sequence | Use case |
|-------|----------|----------|
| In-order | left → root → right | Sorted output from a BST |
| Pre-order | root → left → right | Tree serialisation, copying |
| Post-order | left → right → root | Tree deletion, expression evaluation |

### When to use

- Custom collections that need traversal (trees, graphs, linked lists)
- Lazy pipelines — only compute elements as they're consumed
- Providing multiple traversal strategies without coupling to the collection

### Python notes

- Python's iterator protocol is everywhere: `list`, `dict`, `set`, generators,
  file objects, `zip`, `enumerate` — all iterators.
- `itertools` provides composable iterator primitives: `chain`, `islice`,
  `takewhile`, `groupby`.
- For graphs, `bfs` and `dfs` iterators follow the same pattern — a queue/stack
  drives the traversal order.
