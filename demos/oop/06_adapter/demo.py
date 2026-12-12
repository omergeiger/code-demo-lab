#!/usr/bin/env python3
"""
Adapter — make an incompatible interface compatible without changing either side.

Scenario: new code expects a PaymentProcessor interface (charge / refund).
A legacy Stripe-style SDK uses completely different method names and argument shapes.
The Adapter wraps the legacy SDK and translates calls — neither side is modified.
"""


# ── Target interface (what new code expects) ──────────────────────────────────

class PaymentProcessor:
    """Interface the rest of the application codes against."""

    def charge(self, amount_cents: int, currency: str, token: str) -> dict:
        raise NotImplementedError

    def refund(self, transaction_id: str, amount_cents: int) -> dict:
        raise NotImplementedError


# ── Legacy SDK (incompatible — can't be changed) ──────────────────────────────

class LegacyStripeSDK:
    """Simulates an old SDK with different method names and argument format."""

    def make_payment(self, token: str, amount_usd: float) -> str:
        txn_id = f"txn_{hash(token) % 100000:05d}"
        print(f"  [Legacy SDK] charged ${amount_usd:.2f} → {txn_id}")
        return txn_id

    def reverse_payment(self, txn_id: str, partial_usd: float | None = None) -> bool:
        label = f"${partial_usd:.2f}" if partial_usd else "full"
        print(f"  [Legacy SDK] refunded {label} for {txn_id}")
        return True


# ── Adapter ───────────────────────────────────────────────────────────────────

class StripeAdapter(PaymentProcessor):
    """Translates PaymentProcessor calls → LegacyStripeSDK calls."""

    def __init__(self, sdk: LegacyStripeSDK) -> None:
        self._sdk = sdk

    def charge(self, amount_cents: int, currency: str, token: str) -> dict:
        amount_usd = amount_cents / 100
        txn_id = self._sdk.make_payment(token, amount_usd)
        return {"status": "ok", "transaction_id": txn_id, "currency": currency}

    def refund(self, transaction_id: str, amount_cents: int) -> dict:
        success = self._sdk.reverse_payment(transaction_id, amount_cents / 100)
        return {"status": "ok" if success else "failed", "transaction_id": transaction_id}


# ── Client code — knows only PaymentProcessor ─────────────────────────────────

def checkout(processor: PaymentProcessor, amount_cents: int, token: str) -> str:
    result = processor.charge(amount_cents, "USD", token)
    print(f"  → charge result: {result}")
    return result["transaction_id"]


def issue_refund(processor: PaymentProcessor, txn_id: str, amount_cents: int) -> None:
    result = processor.refund(txn_id, amount_cents)
    print(f"  → refund result: {result}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Adapter: Legacy Payment SDK ===\n")

legacy_sdk = LegacyStripeSDK()
processor: PaymentProcessor = StripeAdapter(legacy_sdk)

print("Charging customer:")
txn_id = checkout(processor, 4999, "tok_abc123")

print("\nIssuing partial refund:")
issue_refund(processor, txn_id, 1000)

print("\nClient code only calls .charge() and .refund() — it never sees LegacyStripeSDK.")
