# Proxy

Provides a surrogate or placeholder for another object to control access to it.
The demo implements a caching image proxy: the first `display()` call lazy-loads
a slow high-resolution image; subsequent calls return instantly from cache.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: database read-cache proxy
```

No dependencies — pure Python stdlib.

## What to Expect

```
Proxy created. Image loaded yet? False

First display call:
  [Proxy] cache MISS for 'vacation_4k.jpg' — loading real image
  [HighResImage] loading 'vacation_4k.jpg' from disk...
  [HighResImage] loaded (4000×3000)
  → took 401 ms

Second display call:
  [Proxy] cache HIT for 'vacation_4k.jpg'
  → took 0 ms (cache hit)
```

---

## Pattern Background

### The problem

Loading a full-resolution image is slow. A gallery might display 50 thumbnails —
loading all 50 eagerly would freeze the UI. The proxy defers loading until the
user actually views an image.

### Structure

```
Image (interface)
  .display()
  .dimensions()
     │
  ┌──┴──────────────────┐
HighResImage          CachingImageProxy
(real subject)          ._real_image: HighResImage | None
  loads on __init__      lazy-loads on first access
                         caches for subsequent calls
                         logs every access
```

Both `HighResImage` and `CachingImageProxy` implement `Image` — the client
never changes, only the object it holds changes.

### Proxy types

| Type | What it adds |
|------|-------------|
| Virtual | Lazy initialisation (this demo) |
| Caching | Memoises expensive results |
| Remote | Represents an object in another process/machine (gRPC stub, XML-RPC) |
| Protection | Checks caller permissions before forwarding |
| Logging | Records access, latency, arguments |

### When to use

- Lazy initialisation of heavy resources
- Caching remote or expensive computations
- Access control (wrap before exposing to untrusted callers)
- Logging and monitoring without touching the real subject

### Production notes

- Python's `__getattr__` makes writing transparent proxies easy: any attribute
  not found on the proxy is forwarded to `self._wrapped`.
- `functools.cached_property` is a built-in caching proxy for individual methods.
- HTTP caches (Varnish, nginx), CDN edge nodes, and ORM lazy-loading (`LazyRel` in
  Django) are all Proxy implementations.
- When adding auth or rate-limiting, keep the proxy stateless so it can be
  instantiated per-request without carrying stale context.
