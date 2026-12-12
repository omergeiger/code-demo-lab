#!/usr/bin/env python3
"""
State — allow an object to alter its behaviour when its internal state changes.
The object will appear to change its class.

A vending machine with four states:
  Idle → HasMoney → Dispensing → (back to Idle or OutOfStock)

Instead of a giant if/elif chain inside VendingMachine, each state is its own
class that knows how to respond to each action. Adding a new state means adding
a new class, not modifying existing ones.
"""

from __future__ import annotations
from abc import ABC, abstractmethod


# ── State interface ───────────────────────────────────────────────────────────

class VendingState(ABC):
    def __init__(self, machine: "VendingMachine") -> None:
        self._machine = machine

    @abstractmethod
    def insert_coin(self, amount: float) -> None: ...

    @abstractmethod
    def select_item(self, item: str) -> None: ...

    @abstractmethod
    def dispense(self) -> None: ...

    @abstractmethod
    def cancel(self) -> None: ...

    def name(self) -> str:
        return self.__class__.__name__


# ── Concrete states ───────────────────────────────────────────────────────────

class IdleState(VendingState):
    def insert_coin(self, amount: float) -> None:
        self._machine.balance += amount
        print(f"  Coin inserted: ${amount:.2f}  (balance: ${self._machine.balance:.2f})")
        self._machine.transition(self._machine.has_money)

    def select_item(self, item: str) -> None:
        print("  Please insert coins first.")

    def dispense(self) -> None:
        print("  Nothing to dispense.")

    def cancel(self) -> None:
        print("  No transaction in progress.")


class HasMoneyState(VendingState):
    def insert_coin(self, amount: float) -> None:
        self._machine.balance += amount
        print(f"  Coin added: ${amount:.2f}  (balance: ${self._machine.balance:.2f})")

    def select_item(self, item: str) -> None:
        price = self._machine.items.get(item)
        if price is None:
            print(f"  Item '{item}' not available.")
            return
        if self._machine.balance < price:
            print(f"  Insufficient funds: need ${price:.2f}, have ${self._machine.balance:.2f}")
            return
        self._machine.selected_item = item
        self._machine.balance      -= price
        print(f"  '{item}' selected (${price:.2f}). Dispensing...")
        self._machine.transition(self._machine.dispensing)
        self._machine.state.dispense()

    def dispense(self) -> None:
        print("  Please select an item first.")

    def cancel(self) -> None:
        refund = self._machine.balance
        self._machine.balance = 0.0
        print(f"  Cancelled. Refunding ${refund:.2f}.")
        self._machine.transition(self._machine.idle)


class DispensingState(VendingState):
    def insert_coin(self, amount: float) -> None:
        print("  Please wait — dispensing in progress.")

    def select_item(self, item: str) -> None:
        print("  Please wait — dispensing in progress.")

    def dispense(self) -> None:
        item = self._machine.selected_item
        self._machine.items[item] -= 0   # quantity tracking would go here
        change = self._machine.balance
        self._machine.balance = 0.0
        print(f"  ✅ Dispensing '{item}'!")
        if change > 0:
            print(f"  💰 Change: ${change:.2f}")
        self._machine.selected_item = None

        # Check stock
        if all(qty == 0 for qty in self._machine.stock.values()):
            self._machine.transition(self._machine.out_of_stock)
        else:
            self._machine.transition(self._machine.idle)

    def cancel(self) -> None:
        print("  Cannot cancel — dispensing already started.")


class OutOfStockState(VendingState):
    def insert_coin(self, amount: float) -> None:
        print(f"  Out of stock! Returning ${amount:.2f}.")

    def select_item(self, item: str) -> None:
        print("  Out of stock. Please contact support.")

    def dispense(self) -> None:
        print("  Machine is empty.")

    def cancel(self) -> None:
        print("  Nothing to cancel.")


# ── Context (the machine itself) ──────────────────────────────────────────────

class VendingMachine:
    def __init__(self, items: dict[str, float], stock: dict[str, int] | None = None) -> None:
        self.items: dict[str, float]    = items
        self.stock: dict[str, int]      = stock or {k: 5 for k in items}
        self.balance: float             = 0.0
        self.selected_item: str | None  = None

        self.idle          = IdleState(self)
        self.has_money     = HasMoneyState(self)
        self.dispensing    = DispensingState(self)
        self.out_of_stock  = OutOfStockState(self)

        self.state: VendingState = self.idle

    def transition(self, new_state: VendingState) -> None:
        print(f"  [Machine] {self.state.name()} → {new_state.name()}")
        self.state = new_state

    # ── Public API (delegates to current state) ───────────────────────────────

    def insert_coin(self, amount: float) -> None: self.state.insert_coin(amount)
    def select_item(self, item: str)    -> None:  self.state.select_item(item)
    def cancel(self)                    -> None:  self.state.cancel()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== State: Vending Machine ===\n")

machine = VendingMachine(
    items={"Cola": 1.50, "Chips": 1.00, "Water": 0.75},
)

print("── Normal purchase ──")
machine.insert_coin(1.00)
machine.insert_coin(0.75)
machine.select_item("Cola")

print("\n── Insufficient funds ──")
machine.insert_coin(0.50)
machine.select_item("Cola")   # need $1.50, only have $0.50
machine.insert_coin(1.00)
machine.select_item("Cola")   # now $1.50 → exact change

print("\n── Cancel transaction ──")
machine.insert_coin(2.00)
machine.cancel()

print("\n── Unknown item ──")
machine.insert_coin(1.00)
machine.select_item("Pizza")
machine.cancel()

print("\nEach state class handles all four actions — no if/elif chain in VendingMachine.")
