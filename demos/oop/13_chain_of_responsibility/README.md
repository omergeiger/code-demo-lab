# Chain of Responsibility

Avoids coupling the sender of a request to its receiver by giving multiple objects
a chance to handle the request. The demo is an HTTP validation pipeline:
Auth → RateLimit → Sanitize → Route. Each handler either rejects with an error
or passes to the next.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: corporate expense approval
```

No dependencies — pure Python stdlib.

## What to Expect

```
── Good request ──
  [Auth]      token='tok-user-042'
  [RateLimit] ip=1.2.3.4  requests=1/3
  [Sanitize]  body='hello'
  [Route]     path=/api/data
  → HTTP 200  OK — request fully processed

── Bad token ──
  [Auth]      token='tok-INVALID'
  → HTTP 401  Unauthorized
```

---

## Pattern Background

### The problem

A naive approach embeds all validation logic in one handler:

```python
def handle(request):
    if not is_authenticated(request): return 401
    if is_rate_limited(request):      return 429
    if has_bad_input(request):        return 400
    if route_not_found(request):      return 404
    return 200
```

This function grows without bound, mixes concerns, and can't be reused in
different combinations.

### Structure

```
Handler (abstract)
  ._next: Handler | None
  .set_next(handler) → handler   (enables chaining)
  .handle(request)   → Response
  ._try_handle()     ← abstract, returns None to pass through

AuthHandler → RateLimitHandler → SanitizeHandler → RouteHandler
```

Each handler calls `_try_handle()`. If it returns `None`, the request
is forwarded to `self._next`. If `_next` is `None`, the request has
been fully processed.

### Chaining syntax

```python
auth.set_next(rate).set_next(sanitize).set_next(route)
```

`set_next` returns the argument, so the chain reads left to right.

### When to use

- Middleware stacks (WSGI, ASGI, Express.js)
- Event bubbling in UI frameworks
- Logging handlers with severity levels
- Approval workflows (manager → director → VP)

### Production notes

- Python's WSGI middleware is exactly this pattern — each middleware wraps the
  next application: `app = Auth(RateLimit(SanitizeMiddleware(app)))`.
- Django's middleware list in `settings.py` is processed as a chain.
- FastAPI's `Depends` injection chain behaves similarly.
- Be careful with stateful handlers in concurrent environments — the `RATE_LIMIT`
  dict in the demo is not thread-safe; use `threading.Lock` or an atomic backend
  (Redis, Memcached) in production.
