#!/usr/bin/env python3
"""
Composite — compose objects into tree structures; treat leaves and branches uniformly.

Real-world scenario: an HR system models a company as a hierarchy of departments,
teams, and individual employees. Any node — a single engineer or an entire
division — answers headcount() and annual_budget() the same way. No isinstance
checks, no special cases for leaves vs. branches.
"""

from __future__ import annotations
from abc import ABC, abstractmethod


class OrgNode(ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def headcount(self) -> int: ...

    @abstractmethod
    def annual_budget(self) -> float: ...

    @abstractmethod
    def display(self, indent: int = 0) -> None: ...


# ── Leaf: individual employee ─────────────────────────────────────────────────

class Employee(OrgNode):
    def __init__(self, name: str, title: str, salary: float) -> None:
        super().__init__(name)
        self.title = title
        self.salary = salary

    def headcount(self) -> int:       return 1
    def annual_budget(self) -> float: return self.salary

    def display(self, indent: int = 0) -> None:
        pad = "  " * indent
        print(f"{pad}👤 {self.name:<22} {self.title:<30} ${self.salary:>10,.0f}")


# ── Composite: team or department ─────────────────────────────────────────────

class OrgUnit(OrgNode):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._members: list[OrgNode] = []

    def add(self, node: OrgNode) -> OrgUnit:
        self._members.append(node)
        return self

    def headcount(self) -> int:
        return sum(m.headcount() for m in self._members)

    def annual_budget(self) -> float:
        return sum(m.annual_budget() for m in self._members)

    def display(self, indent: int = 0) -> None:
        pad = "  " * indent
        print(f"{pad}🏢 {self.name:<22} "
              f"{'[' + str(self.headcount()) + ' people]':<15} "
              f"${self.annual_budget():>10,.0f}")
        for member in self._members:
            member.display(indent + 1)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Composite: Organization Chart ===\n")

backend = (OrgUnit("Backend Team")
           .add(Employee("Sara Chen",    "Staff Engineer",      195_000))
           .add(Employee("Luis Reyes",   "Senior Engineer",     165_000))
           .add(Employee("Priya Nair",   "Engineer II",         140_000)))

frontend = (OrgUnit("Frontend Team")
            .add(Employee("Jake Park",   "Senior Engineer",     162_000))
            .add(Employee("Mia Torres",  "Engineer II",         138_000)))

engineering = (OrgUnit("Engineering")
               .add(backend)
               .add(frontend)
               .add(Employee("David Kim", "VP of Engineering",  280_000)))

product = (OrgUnit("Product")
           .add(Employee("Rachel Osei",  "CPO",                 260_000))
           .add(Employee("Tom Walsh",    "Product Manager",     155_000))
           .add(Employee("Lena Brandt",  "UX Designer",         130_000)))

company = (OrgUnit("Acme Corp")
           .add(engineering)
           .add(product)
           .add(Employee("James Wu",     "CEO",                 380_000)))

print(f"{'Node':<24} {'Headcount':<15} {'Annual Budget':>14}")
print("─" * 57)
company.display()

print(f"\n  Company total     : {company.headcount()} people   ${company.annual_budget():,.0f}")
print(f"  Engineering only  : {engineering.headcount()} people   ${engineering.annual_budget():,.0f}")
print(f"  Backend team only : {backend.headcount()} people   ${backend.annual_budget():,.0f}")
print("\nheadcount() and annual_budget() work identically on Employee and OrgUnit.")
