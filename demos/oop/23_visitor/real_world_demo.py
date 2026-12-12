#!/usr/bin/env python3
"""
Visitor — add new operations to an object structure without modifying the classes.

Real-world scenario: a billing system represents invoices as a tree of nodes —
line items, discounts, and tax charges. Three visitors operate on the same tree
without touching any node class:
  1. TotalCalculator — compute the total amount owed
  2. TaxBreakdown    — summarise tax collected by category
  3. AuditLogger     — produce a full audit trail of every charge
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# ── Node hierarchy (Element) ──────────────────────────────────────────────────

class InvoiceNode(ABC):
    @abstractmethod
    def accept(self, visitor: "InvoiceVisitor"): ...


@dataclass
class LineItem(InvoiceNode):
    description: str
    quantity:    float
    unit_price:  float

    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price, 2)

    def accept(self, visitor: "InvoiceVisitor"):
        return visitor.visit_line_item(self)


@dataclass
class Discount(InvoiceNode):
    description: str
    amount:      float

    def accept(self, visitor: "InvoiceVisitor"):
        return visitor.visit_discount(self)


@dataclass
class TaxCharge(InvoiceNode):
    category: str
    rate:     float
    base:     float

    def amount(self) -> float:
        return round(self.base * self.rate, 2)

    def accept(self, visitor: "InvoiceVisitor"):
        return visitor.visit_tax_charge(self)


@dataclass
class Invoice(InvoiceNode):
    number: str
    client: str
    items:  list[InvoiceNode] = field(default_factory=list)

    def accept(self, visitor: "InvoiceVisitor"):
        return visitor.visit_invoice(self)


# ── Visitor interface ─────────────────────────────────────────────────────────

class InvoiceVisitor(ABC):
    @abstractmethod
    def visit_invoice(self, node: Invoice): ...

    @abstractmethod
    def visit_line_item(self, node: LineItem): ...

    @abstractmethod
    def visit_discount(self, node: Discount): ...

    @abstractmethod
    def visit_tax_charge(self, node: TaxCharge): ...


# ── Concrete visitors ─────────────────────────────────────────────────────────

class TotalCalculator(InvoiceVisitor):
    def __init__(self) -> None:
        self.total = 0.0

    def visit_invoice(self, node: Invoice):
        for item in node.items:
            item.accept(self)

    def visit_line_item(self, node: LineItem) -> None:
        self.total += node.subtotal()

    def visit_discount(self, node: Discount) -> None:
        self.total -= node.amount

    def visit_tax_charge(self, node: TaxCharge) -> None:
        self.total += node.amount()


class TaxBreakdown(InvoiceVisitor):
    def __init__(self) -> None:
        self._by_category: dict[str, float] = {}

    def visit_invoice(self, node: Invoice):
        for item in node.items:
            item.accept(self)

    def visit_line_item(self, node: LineItem) -> None: pass
    def visit_discount(self, node: Discount)  -> None: pass

    def visit_tax_charge(self, node: TaxCharge) -> None:
        self._by_category[node.category] = (
            self._by_category.get(node.category, 0.0) + node.amount()
        )

    def report(self) -> dict[str, float]:
        return dict(self._by_category)


class AuditLogger(InvoiceVisitor):
    def __init__(self) -> None:
        self._log: list[str] = []

    def visit_invoice(self, node: Invoice):
        self._log.append(f"Invoice {node.number}  client={node.client!r}")
        for item in node.items:
            item.accept(self)

    def visit_line_item(self, node: LineItem) -> None:
        self._log.append(
            f"  LINE  {node.description:<30} "
            f"{node.quantity}× ${node.unit_price:.2f} = ${node.subtotal():.2f}"
        )

    def visit_discount(self, node: Discount) -> None:
        self._log.append(f"  DISC  {node.description:<30} -${node.amount:.2f}")

    def visit_tax_charge(self, node: TaxCharge) -> None:
        self._log.append(
            f"  TAX   {node.category} {node.rate*100:.0f}%"
            f" on ${node.base:.2f} = ${node.amount():.2f}"
        )

    def print_log(self) -> None:
        for line in self._log:
            print(f"  {line}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Visitor: Invoice Document Processor ===\n")

items_subtotal = 3 * 299.99 + 2 * 49.99 + 1 * 19.99
taxable_base   = round(items_subtotal * 0.90, 2)   # after 10% volume discount

invoice = Invoice(
    number="INV-2026-0042",
    client="Acme Corp",
    items=[
        LineItem("Enterprise License",  3, 299.99),
        LineItem("Support Package",     2,  49.99),
        LineItem("Onboarding Session",  1,  19.99),
        Discount("Volume discount (10%)", round(items_subtotal * 0.10, 2)),
        TaxCharge("VAT",       0.20, taxable_base),
        TaxCharge("State Tax", 0.06, taxable_base),
    ],
)

print("── TotalCalculator ──")
calc = TotalCalculator()
invoice.accept(calc)
print(f"  Amount due: ${calc.total:.2f}\n")

print("── TaxBreakdown ──")
breakdown = TaxBreakdown()
invoice.accept(breakdown)
for category, amount in breakdown.report().items():
    print(f"  {category:<12} ${amount:.2f}")

print("\n── AuditLogger ──")
logger = AuditLogger()
invoice.accept(logger)
logger.print_log()

print("\nThree operations on the same invoice tree — no InvoiceNode class was modified.")
