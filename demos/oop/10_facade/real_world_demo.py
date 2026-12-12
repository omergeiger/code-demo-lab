#!/usr/bin/env python3
"""
Facade — provide a simple interface over a complex subsystem.

Real-world scenario: an e-commerce checkout flow. Without a Facade the
controller must coordinate InventoryService, PaymentGateway, ShippingCalculator,
OrderRepository, and NotificationService in strict order. With it: one call
to CheckoutFacade.place_order() handles everything.
"""
from dataclasses import dataclass
from typing import Optional


# ── Subsystems (complex, independent) ────────────────────────────────────────

class InventoryService:
    _stock = {"SKU-001": 12, "SKU-002": 0, "SKU-003": 5}

    def check_and_reserve(self, sku: str, qty: int) -> bool:
        available = self._stock.get(sku, 0)
        if available >= qty:
            self._stock[sku] -= qty
            print(f"  [Inventory] Reserved {qty}× {sku}  (remaining: {self._stock[sku]})")
            return True
        print(f"  [Inventory] Insufficient stock for {sku}: have {available}, need {qty}")
        return False

    def release(self, sku: str, qty: int) -> None:
        self._stock[sku] = self._stock.get(sku, 0) + qty
        print(f"  [Inventory] Released {qty}× {sku}")


class PaymentGateway:
    def charge(self, token: str, amount_cents: int) -> Optional[str]:
        if token == "tok_declined":
            print(f"  [Payment] Charge declined for token {token!r}")
            return None
        txn_id = f"txn_{hash(token) % 100000:05d}"
        print(f"  [Payment] Charged ${amount_cents / 100:.2f}  → {txn_id}")
        return txn_id

    def refund(self, txn_id: str) -> None:
        print(f"  [Payment] Refunded {txn_id}")


class ShippingCalculator:
    def estimate(self, sku: str, qty: int, address: str) -> tuple[float, str]:
        cost = round(4.99 + qty * 0.50, 2)
        eta  = "2–3 business days"
        print(f"  [Shipping] {qty}× {sku} to {address!r}  → ${cost:.2f}  ETA: {eta}")
        return cost, eta


class OrderRepository:
    _next_id = 1001

    def create(self, sku: str, qty: int, txn_id: str) -> str:
        order_id = f"ORD-{self._next_id}"
        self._next_id += 1
        print(f"  [OrderDB] Created {order_id}  sku={sku} qty={qty} txn={txn_id}")
        return order_id


class NotificationService:
    def send_confirmation(self, email: str, order_id: str, eta: str) -> None:
        print(f"  [Notify] Confirmation email → {email}  order={order_id}  ETA={eta}")


# ── Facade ─────────────────────────────────────────────────────────────────────

@dataclass
class OrderResult:
    success:  bool
    order_id: str = ""
    message:  str = ""


class CheckoutFacade:
    def __init__(self) -> None:
        self._inventory = InventoryService()
        self._payment   = PaymentGateway()
        self._shipping  = ShippingCalculator()
        self._orders    = OrderRepository()
        self._notify    = NotificationService()

    def place_order(self, sku: str, qty: int, payment_token: str,
                    address: str, email: str) -> OrderResult:
        if not self._inventory.check_and_reserve(sku, qty):
            return OrderResult(False, message="Out of stock")

        shipping_cost, eta = self._shipping.estimate(sku, qty, address)

        total_cents = int((29.99 * qty + shipping_cost) * 100)
        txn_id = self._payment.charge(payment_token, total_cents)
        if txn_id is None:
            self._inventory.release(sku, qty)
            return OrderResult(False, message="Payment declined")

        order_id = self._orders.create(sku, qty, txn_id)
        self._notify.send_confirmation(email, order_id, eta)
        return OrderResult(True, order_id=order_id)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Facade: E-commerce Checkout ===\n")

checkout = CheckoutFacade()

print("── Successful order ──")
result = checkout.place_order("SKU-001", 2, "tok_visa_4242",
                              "123 Main St, Springfield", "alice@example.com")
print(f"  → {result}\n")

print("── Payment declined ──")
result = checkout.place_order("SKU-003", 1, "tok_declined",
                              "456 Oak Ave, Shelbyville", "bob@example.com")
print(f"  → {result}\n")

print("── Out of stock ──")
result = checkout.place_order("SKU-002", 1, "tok_visa_9999",
                              "789 Pine Rd, Capital City", "carol@example.com")
print(f"  → {result}\n")

print("Controller calls one method. Five subsystems stay independently testable.")
