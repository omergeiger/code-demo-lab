#!/usr/bin/env python3
"""
Factory Method — each subclass decides which object to create.

ShapeFactory defines *when* to create a Shape; Circle/SquareFactory
decide *what* to create. The caller works only with the base class.
"""

import math
from abc import ABC, abstractmethod


# ── Product hierarchy ─────────────────────────────────────────────────────────

class Shape(ABC):
    @abstractmethod
    def area(self) -> float: ...

    @abstractmethod
    def perimeter(self) -> float: ...

    def describe(self) -> str:
        return (f"{self.__class__.__name__:10}  "
                f"area={self.area():7.2f}  perimeter={self.perimeter():.2f}")


class Circle(Shape):
    def __init__(self, radius: float):
        self.radius = radius

    def area(self) -> float:
        return math.pi * self.radius ** 2

    def perimeter(self) -> float:
        return 2 * math.pi * self.radius


class Square(Shape):
    def __init__(self, side: float):
        self.side = side

    def area(self) -> float:
        return self.side ** 2

    def perimeter(self) -> float:
        return 4 * self.side


class Triangle(Shape):
    def __init__(self, a: float, b: float, c: float):
        self.a, self.b, self.c = a, b, c

    def area(self) -> float:
        s = (self.a + self.b + self.c) / 2
        return math.sqrt(s * (s - self.a) * (s - self.b) * (s - self.c))

    def perimeter(self) -> float:
        return self.a + self.b + self.c


# ── Creator hierarchy ─────────────────────────────────────────────────────────

class ShapeFactory(ABC):
    @abstractmethod
    def create_shape(self) -> Shape: ...

    def render(self) -> None:
        shape = self.create_shape()   # the factory method
        print(f"  {shape.describe()}")


class CircleFactory(ShapeFactory):
    def __init__(self, radius: float):
        self.radius = radius

    def create_shape(self) -> Shape:
        return Circle(self.radius)


class SquareFactory(ShapeFactory):
    def __init__(self, side: float):
        self.side = side

    def create_shape(self) -> Shape:
        return Square(self.side)


class TriangleFactory(ShapeFactory):
    def __init__(self, a: float, b: float, c: float):
        self.a, self.b, self.c = a, b, c

    def create_shape(self) -> Shape:
        return Triangle(self.a, self.b, self.c)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Factory Method: Shape Renderer ===\n")

factories: list[ShapeFactory] = [
    CircleFactory(5),
    SquareFactory(4),
    TriangleFactory(3, 4, 5),
    CircleFactory(1),
    SquareFactory(10),
]

print(f"  {'Shape':10}  {'area':>11}  perimeter")
print("  " + "-" * 40)
for factory in factories:
    factory.render()

print("\nThe caller only knows ShapeFactory — it never imports Circle, Square, or Triangle.")
