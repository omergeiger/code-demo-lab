#!/usr/bin/env python3
"""
Chain of Responsibility — pass a request along a chain of handlers;
each handler decides to process it or forward it.

Real-world scenario: a corporate expense approval workflow. Each level has a
spending threshold; above it the request is escalated automatically. The
submitter contacts only their direct manager — escalation is the chain's concern.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ExpenseRequest:
    submitter:   str
    description: str
    amount:      float
    category:    str


# ── Handler base ──────────────────────────────────────────────────────────────

class Approver(ABC):
    def __init__(self, name: str, title: str) -> None:
        self.name  = name
        self.title = title
        self._next: Approver | None = None

    def set_next(self, approver: Approver) -> Approver:
        self._next = approver
        return approver   # allows chaining: a.set_next(b).set_next(c)

    def handle(self, request: ExpenseRequest) -> str:
        result = self._try_approve(request)
        if result:
            return result
        if self._next:
            print(f"  [{self.title} {self.name}] ${request.amount:,.0f} exceeds "
                  f"my limit — escalating to {self._next.title}")
            return self._next.handle(request)
        return f"DENIED — ${request.amount:,.0f} exceeds all approval limits"

    @abstractmethod
    def _try_approve(self, request: ExpenseRequest) -> str | None: ...


# ── Concrete approvers ────────────────────────────────────────────────────────

class TeamLead(Approver):
    LIMIT = 500.00

    def _try_approve(self, r: ExpenseRequest) -> str | None:
        if r.amount <= self.LIMIT:
            return (f"APPROVED by {self.title} {self.name} "
                    f"(limit ${self.LIMIT:,.0f}) — {r.description}")
        return None


class Manager(Approver):
    LIMIT = 5_000.00

    def _try_approve(self, r: ExpenseRequest) -> str | None:
        if r.amount <= self.LIMIT:
            return (f"APPROVED by {self.title} {self.name} "
                    f"(limit ${self.LIMIT:,.0f}) — {r.description}")
        return None


class Director(Approver):
    LIMIT = 25_000.00

    def _try_approve(self, r: ExpenseRequest) -> str | None:
        if r.amount <= self.LIMIT:
            return (f"APPROVED by {self.title} {self.name} "
                    f"(limit ${self.LIMIT:,.0f}) — {r.description}")
        return None


class CFO(Approver):
    LIMIT = 500_000.00

    def _try_approve(self, r: ExpenseRequest) -> str | None:
        if r.amount <= self.LIMIT:
            return (f"APPROVED by {self.title} {self.name} "
                    f"(limit ${self.LIMIT:,.0f}) — {r.description}")
        return None


# ── Build the chain ───────────────────────────────────────────────────────────

def build_chain() -> Approver:
    lead     = TeamLead("Sara",   "Team Lead")
    manager  = Manager("David",   "Manager")
    director = Director("Rachel", "Director")
    cfo      = CFO("James",       "CFO")
    lead.set_next(manager).set_next(director).set_next(cfo)
    return lead


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Chain of Responsibility: Expense Approval Workflow ===\n")

chain = build_chain()

expenses = [
    ExpenseRequest("Alice", "Team lunch",          85.00,     "meals"),
    ExpenseRequest("Bob",   "Conference ticket",  349.00,     "training"),
    ExpenseRequest("Carol", "New laptop",       2_499.00,     "equipment"),
    ExpenseRequest("Dave",  "Office renovation",18_000.00,    "facilities"),
    ExpenseRequest("Eve",   "Data center upgrade",120_000.00, "infrastructure"),
    ExpenseRequest("Frank", "Company acquisition",750_000.00, "M&A"),
]

for expense in expenses:
    print(f"── ${expense.amount:>10,.2f}  ({expense.submitter}: {expense.description}) ──")
    result = chain.handle(expense)
    print(f"  → {result}\n")
