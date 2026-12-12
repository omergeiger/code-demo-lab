#!/usr/bin/env python3
"""
State — allow an object to alter its behaviour when its internal state changes.

Real-world scenario: an e-commerce order lifecycle. An order moves through
Draft → Confirmed → Shipped → Delivered, with branches to Cancelled or Returned.
Each state class defines which transitions are legal — no if/elif chain in Order.
"""
from __future__ import annotations
from abc import ABC, abstractmethod


# ── State interface ───────────────────────────────────────────────────────────

class OrderState(ABC):
    def __init__(self, order: "Order") -> None:
        self._order = order

    @abstractmethod
    def confirm(self)        -> None: ...
    @abstractmethod
    def ship(self)           -> None: ...
    @abstractmethod
    def deliver(self)        -> None: ...
    @abstractmethod
    def cancel(self)         -> None: ...
    @abstractmethod
    def request_return(self) -> None: ...

    def name(self) -> str:
        return self.__class__.__name__.replace("State", "")

    def _illegal(self, action: str) -> None:
        print(f"  [{self.name()}] '{action}' not allowed in this state")


# ── Concrete states ───────────────────────────────────────────────────────────

class DraftState(OrderState):
    def confirm(self) -> None:
        print("  [Draft] Payment captured — order confirmed")
        self._order.transition(self._order.confirmed)
    def ship(self)           -> None: self._illegal("ship")
    def deliver(self)        -> None: self._illegal("deliver")
    def cancel(self) -> None:
        print("  [Draft] Order cancelled — no charge applied")
        self._order.transition(self._order.cancelled)
    def request_return(self) -> None: self._illegal("return")


class ConfirmedState(OrderState):
    def confirm(self)        -> None: self._illegal("confirm again")
    def ship(self) -> None:
        print("  [Confirmed] Parcel handed to carrier — tracking active")
        self._order.transition(self._order.shipped)
    def deliver(self)        -> None: self._illegal("deliver before shipping")
    def cancel(self) -> None:
        print("  [Confirmed] Order cancelled — full refund issued")
        self._order.transition(self._order.cancelled)
    def request_return(self) -> None: self._illegal("return before delivery")


class ShippedState(OrderState):
    def confirm(self)        -> None: self._illegal("confirm")
    def ship(self)           -> None: self._illegal("ship again")
    def deliver(self) -> None:
        print("  [Shipped] Delivery confirmed")
        self._order.transition(self._order.delivered)
    def cancel(self)         -> None: self._illegal("cancel in transit")
    def request_return(self) -> None: self._illegal("return before delivery")


class DeliveredState(OrderState):
    def confirm(self)        -> None: self._illegal("confirm")
    def ship(self)           -> None: self._illegal("ship")
    def deliver(self)        -> None: self._illegal("deliver again")
    def cancel(self)         -> None: self._illegal("cancel after delivery")
    def request_return(self) -> None:
        print("  [Delivered] Return request accepted — label sent to customer")
        self._order.transition(self._order.returned)


class CancelledState(OrderState):
    def confirm(self)        -> None: self._illegal("confirm")
    def ship(self)           -> None: self._illegal("ship")
    def deliver(self)        -> None: self._illegal("deliver")
    def cancel(self)         -> None: self._illegal("cancel again")
    def request_return(self) -> None: self._illegal("return a cancelled order")


class ReturnedState(OrderState):
    def confirm(self)        -> None: self._illegal("confirm")
    def ship(self)           -> None: self._illegal("ship")
    def deliver(self)        -> None: self._illegal("deliver")
    def cancel(self)         -> None: self._illegal("cancel")
    def request_return(self) -> None: self._illegal("return again")


# ── Context ───────────────────────────────────────────────────────────────────

class Order:
    def __init__(self, order_id: str) -> None:
        self.order_id  = order_id
        self.confirmed = ConfirmedState(self)
        self.shipped   = ShippedState(self)
        self.delivered = DeliveredState(self)
        self.cancelled = CancelledState(self)
        self.returned  = ReturnedState(self)
        self.state: OrderState = DraftState(self)
        print(f"  [Order {self.order_id}] created → {self.state.name()}")

    def transition(self, new_state: OrderState) -> None:
        print(f"  [Order {self.order_id}] {self.state.name()} → {new_state.name()}")
        self.state = new_state

    def confirm(self)        -> None: self.state.confirm()
    def ship(self)           -> None: self.state.ship()
    def deliver(self)        -> None: self.state.deliver()
    def cancel(self)         -> None: self.state.cancel()
    def request_return(self) -> None: self.state.request_return()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== State: E-commerce Order Lifecycle ===\n")

print("── Happy path: Draft → Confirmed → Shipped → Delivered → Returned ──")
o1 = Order("ORD-1001")
o1.confirm()
o1.ship()
o1.deliver()
o1.request_return()

print("\n── Early cancellation ──")
o2 = Order("ORD-1002")
o2.confirm()
o2.cancel()

print("\n── Illegal transitions (each state guards its own rules) ──")
o3 = Order("ORD-1003")
o3.ship()        # Draft cannot ship
o3.confirm()
o3.deliver()     # Confirmed cannot deliver before shipping

print("\nOrder has no if/elif chain — each state class enforces its own transitions.")
