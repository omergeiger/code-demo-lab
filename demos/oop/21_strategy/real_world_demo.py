#!/usr/bin/env python3
"""
Strategy — define a family of algorithms, encapsulate each one, make them interchangeable.

Real-world scenario: an e-commerce platform offers multiple shipping options.
The checkout engine calls strategy.calculate(shipment) without knowing the
pricing formula. Adding a new carrier is a new class — the checkout code is
never touched.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Shipment:
    weight_kg:   float
    distance_km: float


# ── Strategy interface ────────────────────────────────────────────────────────

class ShippingStrategy(ABC):
    @abstractmethod
    def calculate(self, shipment: Shipment) -> float: ...

    @abstractmethod
    def estimated_days(self, shipment: Shipment) -> str: ...

    @abstractmethod
    def name(self) -> str: ...


# ── Concrete strategies ───────────────────────────────────────────────────────

class StandardPost(ShippingStrategy):
    def name(self) -> str: return "Standard Post"

    def calculate(self, s: Shipment) -> float:
        return round(2.99 + max(0, s.weight_kg - 1) * 1.20 + s.distance_km / 500 * 0.50, 2)

    def estimated_days(self, s: Shipment) -> str:
        return "5–7 business days"


class ExpressCarrier(ShippingStrategy):
    def name(self) -> str: return "Express Carrier"

    def calculate(self, s: Shipment) -> float:
        return round(9.99 + s.weight_kg * 2.50 + s.distance_km / 200 * 1.00, 2)

    def estimated_days(self, s: Shipment) -> str:
        return "1–2 business days"


class OvernightDelivery(ShippingStrategy):
    def name(self) -> str: return "Overnight Delivery"

    def calculate(self, s: Shipment) -> float:
        return round(24.99 + s.weight_kg * 4.00 + s.distance_km / 100 * 1.50, 2)

    def estimated_days(self, s: Shipment) -> str:
        return "Next business day by 10:30 AM"


class FreeShipping(ShippingStrategy):
    """Applied when the order total exceeds the free-shipping threshold."""

    def name(self) -> str: return "Free Shipping"

    def calculate(self, s: Shipment) -> float:
        return 0.00

    def estimated_days(self, s: Shipment) -> str:
        return "7–10 business days"


# ── Context ───────────────────────────────────────────────────────────────────

class ShippingCalculator:
    def __init__(self, strategy: ShippingStrategy) -> None:
        self._strategy = strategy

    def set_strategy(self, strategy: ShippingStrategy) -> None:
        self._strategy = strategy

    def quote(self, shipment: Shipment) -> None:
        cost = self._strategy.calculate(shipment)
        eta  = self._strategy.estimated_days(shipment)
        print(f"  {self._strategy.name():<25}  ${cost:>7.2f}  {eta}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Strategy: Shipping Cost Calculator ===\n")

light_parcel = Shipment(weight_kg=2.5,  distance_km=350)
heavy_parcel = Shipment(weight_kg=15.0, distance_km=800)

calc = ShippingCalculator(StandardPost())

print("── Light parcel (2.5 kg, 350 km) ──")
print(f"  {'Strategy':<25}  {'Cost':>7}  ETA")
print("  " + "─" * 58)
for strategy in [StandardPost(), ExpressCarrier(), OvernightDelivery(), FreeShipping()]:
    calc.set_strategy(strategy)
    calc.quote(light_parcel)

print("\n── Heavy parcel (15 kg, 800 km) ──")
print(f"  {'Strategy':<25}  {'Cost':>7}  ETA")
print("  " + "─" * 58)
for strategy in [StandardPost(), ExpressCarrier(), OvernightDelivery()]:
    calc.set_strategy(strategy)
    calc.quote(heavy_parcel)

print("\nCheckout engine only calls .calculate() — new carrier = one new class.")
