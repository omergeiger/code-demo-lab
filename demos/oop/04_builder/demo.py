#!/usr/bin/env python3
"""
Builder — construct complex objects step by step with a fluent interface.

A Pizza builder that assembles an object with many optional parts.
Compare: constructor with 8 optional args (a mess) vs. a fluent builder chain.
"""

from __future__ import annotations
from dataclasses import dataclass, field


# ── Product ───────────────────────────────────────────────────────────────────

@dataclass
class Pizza:
    size: str = "medium"
    crust: str = "thin"
    sauce: str = "tomato"
    cheese: str = "mozzarella"
    toppings: list[str] = field(default_factory=list)
    extra_cheese: bool = False
    gluten_free: bool = False

    def __str__(self) -> str:
        toppings = ", ".join(self.toppings) if self.toppings else "none"
        extras = []
        if self.extra_cheese:
            extras.append("extra cheese")
        if self.gluten_free:
            extras.append("gluten-free")
        extras_str = f"  extras   : {', '.join(extras)}\n" if extras else ""
        return (
            f"  size     : {self.size}\n"
            f"  crust    : {self.crust}\n"
            f"  sauce    : {self.sauce}\n"
            f"  cheese   : {self.cheese}\n"
            f"  toppings : {toppings}\n"
            f"{extras_str}"
        )


# ── Builder ───────────────────────────────────────────────────────────────────

class PizzaBuilder:
    def __init__(self) -> None:
        self._pizza = Pizza()

    def size(self, size: str) -> PizzaBuilder:
        self._pizza.size = size
        return self

    def crust(self, crust: str) -> PizzaBuilder:
        self._pizza.crust = crust
        return self

    def sauce(self, sauce: str) -> PizzaBuilder:
        self._pizza.sauce = sauce
        return self

    def cheese(self, cheese: str) -> PizzaBuilder:
        self._pizza.cheese = cheese
        return self

    def topping(self, *items: str) -> PizzaBuilder:
        self._pizza.toppings.extend(items)
        return self

    def extra_cheese(self) -> PizzaBuilder:
        self._pizza.extra_cheese = True
        return self

    def gluten_free(self) -> PizzaBuilder:
        self._pizza.gluten_free = True
        return self

    def build(self) -> Pizza:
        pizza = self._pizza
        self._pizza = Pizza()   # reset for next use
        return pizza


# ── Optional: Director encapsulates common recipes ────────────────────────────

class PizzaDirector:
    def __init__(self, builder: PizzaBuilder) -> None:
        self._builder = builder

    def margherita(self) -> Pizza:
        return (self._builder
                .size("medium").crust("thin").sauce("tomato")
                .cheese("mozzarella").build())

    def bbq_chicken(self) -> Pizza:
        return (self._builder
                .size("large").crust("stuffed").sauce("bbq")
                .cheese("cheddar").topping("chicken", "red onion", "jalapeño")
                .extra_cheese().build())


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Builder: Pizza Order System ===\n")

builder = PizzaBuilder()
director = PizzaDirector(builder)

print("── Margherita (via Director) ──")
print(director.margherita())

print("── BBQ Chicken (via Director) ──")
print(director.bbq_chicken())

print("── Custom order (via fluent Builder) ──")
custom = (builder
          .size("small")
          .crust("whole wheat")
          .sauce("pesto")
          .cheese("goat")
          .topping("spinach", "sun-dried tomato", "olives")
          .gluten_free()
          .build())
print(custom)

print("Each call returns 'self', so steps chain. The Director captures named recipes.")
