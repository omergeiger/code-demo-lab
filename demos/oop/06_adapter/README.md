# Adapter

Converts the interface of a class into another interface that clients expect.
The demo wraps a `LegacyStripeSDK` (old method names, different argument shapes)
so it satisfies the modern `PaymentProcessor` interface — neither side is modified.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: analytics provider adapter
```

No dependencies — pure Python stdlib.

## What to Expect

```
Charging customer:
  [Legacy SDK] charged $49.99 → txn_12345
  → charge result: {'status': 'ok', 'transaction_id': 'txn_12345', 'currency': 'USD'}

Issuing partial refund:
  [Legacy SDK] refunded $10.00 for txn_12345
  → refund result: {'status': 'ok', ...}
```

---

## Pattern Background

### The problem

You have existing code that expects a `PaymentProcessor` with `.charge(amount_cents, currency, token)`.
You also have a third-party SDK with `.make_payment(token, amount_usd)`. You cannot
modify either side. The Adapter bridges them.

### Structure

```
Client code
  ↓ calls
PaymentProcessor (target interface)
  ↑ implemented by
StripeAdapter (adapter)
  ↓ delegates to
LegacyStripeSDK (adaptee)
```

The adapter translates:
- `amount_cents` → `amount_usd` (divide by 100)
- `make_payment()` return value (string) → structured dict
- `reverse_payment()` → `refund()` shape

### Object Adapter vs Class Adapter

This demo uses **object composition** (holds a reference to the adaptee) — the
standard in Python. A **class adapter** uses multiple inheritance
(`class StripeAdapter(PaymentProcessor, LegacyStripeSDK)`), which works in Python
but is harder to test.

### When to use

- Integrating third-party libraries whose interfaces don't match yours
- Wrapping legacy code to fit a new architectural layer
- Supporting multiple backend providers behind one interface

### Production notes

- The Adapter is one of the most practical patterns in real codebases — nearly every
  third-party integration is an adapter.
- Keep adapters thin: translation only. Business logic belongs in the client or the
  domain layer, not the adapter.
- Write unit tests against the target interface using a mock adaptee — the adapter
  itself is tested by pointing it at the real SDK in an integration test.
- If the adaptee changes its API, only the adapter changes — the rest of the codebase
  is insulated.
