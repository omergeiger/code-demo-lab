#!/usr/bin/env python3
"""
Decorator — add responsibilities to objects dynamically, without subclassing.

A coffee shop order system. Each add-on (Milk, Sugar, WhippedCream, Syrup)
wraps the previous beverage and adjusts cost and description. Stacking is
unlimited and composable at runtime.
"""

from abc import ABC, abstractmethod


# ── Component interface ───────────────────────────────────────────────────────

class Beverage(ABC):
    @abstractmethod
    def description(self) -> str: ...

    @abstractmethod
    def cost(self) -> float: ...

    def __str__(self) -> str:
        return f"{self.description():45s}  ${self.cost():.2f}"


# ── Concrete components (base beverages) ──────────────────────────────────────

class Espresso(Beverage):
    def description(self) -> str: return "Espresso"
    def cost(self) -> float:      return 1.99

class HouseBlend(Beverage):
    def description(self) -> str: return "House Blend"
    def cost(self) -> float:      return 0.89

class DarkRoast(Beverage):
    def description(self) -> str: return "Dark Roast"
    def cost(self) -> float:      return 0.99


# ── Decorator base ────────────────────────────────────────────────────────────

class CondimentDecorator(Beverage, ABC):
    def __init__(self, beverage: Beverage) -> None:
        self._beverage = beverage


# ── Concrete decorators ───────────────────────────────────────────────────────

class Milk(CondimentDecorator):
    def description(self) -> str: return self._beverage.description() + ", Milk"
    def cost(self) -> float:      return self._beverage.cost() + 0.25

class Sugar(CondimentDecorator):
    def description(self) -> str: return self._beverage.description() + ", Sugar"
    def cost(self) -> float:      return self._beverage.cost() + 0.10

class WhippedCream(CondimentDecorator):
    def description(self) -> str: return self._beverage.description() + ", Whipped Cream"
    def cost(self) -> float:      return self._beverage.cost() + 0.40

class VanillaSyrup(CondimentDecorator):
    def description(self) -> str: return self._beverage.description() + ", Vanilla Syrup"
    def cost(self) -> float:      return self._beverage.cost() + 0.35

class ExtraShot(CondimentDecorator):
    def description(self) -> str: return self._beverage.description() + ", Extra Shot"
    def cost(self) -> float:      return self._beverage.cost() + 0.80


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Decorator: Coffee Order System ===\n")
print(f"  {'Order':45s}  Cost")
print("  " + "-" * 55)

# Simple orders
print(f"  {Espresso()}")
print(f"  {HouseBlend()}")

# Stacked decorators
order1 = WhippedCream(Milk(Espresso()))
print(f"  {order1}")

order2 = Sugar(Sugar(VanillaSyrup(Milk(DarkRoast()))))
print(f"  {order2}")

order3 = ExtraShot(ExtraShot(WhippedCream(VanillaSyrup(Milk(Espresso())))))
print(f"  {order3}")

print("\nEach decorator wraps the previous object — stacking is open-ended.")
print("No subclass explosion: 5 add-ons as decorators vs 2^5 = 32 subclasses.")
