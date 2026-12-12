# Strategy

Defines a family of algorithms, encapsulates each one, and makes them interchangeable.
Strategy lets the algorithm vary independently from clients that use it.
The demo benchmarks ZLIB and GZIP compression at multiple levels — the same
`DataCompressor` runs all strategies without modification.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: shipping cost calculator
```

No dependencies — pure Python stdlib (`zlib`, `gzip`).

## What to Expect

```
Test payload: 12,600 bytes

  Strategy                        original       compressed     ratio    time
  --------------------------------------------------------------------------------
  None (passthrough)              original=12,600 B  compressed=12,600 B  ratio=1.00×  time=0.00 ms
  ZLIB (level=1)                  original=12,600 B  compressed=186 B  ratio=67.74×  time=0.04 ms
  ZLIB (level=6)                  original=12,600 B  compressed=140 B  ratio=90.00×  time=0.03 ms
  ZLIB (level=9)                  original=12,600 B  compressed=140 B  ratio=90.00×  time=0.03 ms
  GZIP (level=1)                  original=12,600 B  compressed=198 B  ratio=63.64×  time=0.06 ms
  GZIP (level=9)                  original=12,600 B  compressed=152 B  ratio=82.89×  time=0.05 ms
```

Timings vary by machine; the sizes and ratios are deterministic.

---

## Pattern Background

### The problem

Without Strategy:

```python
def compress(self, data, algorithm):
    if algorithm == "zlib":   return zlib.compress(data)
    elif algorithm == "gzip": return gzip.compress(data)
    elif algorithm == "none": return data
```

Every new algorithm extends this switch. Testing requires setting up
the whole context. Swapping at runtime requires passing string flags.

### Structure

```
CompressionStrategy (abstract)
  .compress(data: bytes) → bytes
  .decompress(data: bytes) → bytes
  .name() → str
     │
  ZlibStrategy  GzipStrategy  NoCompressionStrategy

DataCompressor (Context)
  ._strategy: CompressionStrategy
  .set_strategy(strategy)   ← runtime swap
  .compress(data) → (bytes, ms)
  .benchmark(data)
```

`DataCompressor.compress()` delegates entirely to `._strategy.compress()`.
It never contains algorithm logic.

### Selecting a strategy

```python
compressor.set_strategy(ZlibStrategy(level=1))   # fast, less compression
compressor.set_strategy(GzipStrategy(level=9))   # slow, max compression
```

The selection can be driven by config, request headers, data size, or user preference.

### Strategy vs Template Method

| | Strategy | Template Method |
|--|--|--|
| Mechanism | Object composition | Inheritance |
| Switching | Runtime (inject new strategy) | Compile time (choose subclass) |
| Relationship | "has-a" strategy | "is-a" specialisation |

### When to use

- Sorting algorithms (TimSort vs QuickSort vs HeapSort depending on data)
- Payment methods (Credit Card vs PayPal vs Crypto)
- Routing algorithms (Dijkstra vs A* vs BFS)
- Compression, encryption, serialisation format selection

### Python notes

Python's first-class functions make Strategy even lighter:

```python
def compress(data, algorithm=zlib.compress):
    return algorithm(data)
```

The OOP Strategy class adds value when the algorithm has configuration state
(like `level=9`) or multiple related methods (`compress` + `decompress`).

### Production notes

- `scikit-learn` uses Strategy extensively: `Pipeline` accepts any estimator
  implementing `.fit()` / `.predict()` — all interchangeable strategies.
- Django's authentication backends are Strategies.
- Sort key functions (`list.sort(key=...)`) are lightweight function strategies.
