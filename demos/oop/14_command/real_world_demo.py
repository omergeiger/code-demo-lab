#!/usr/bin/env python3
"""
Command — encapsulate a request as an object, enabling undo, queuing, and logging.

Real-world scenario: a database migration runner. Each migration is a Command
with up() (apply) and down() (rollback). The runner tracks applied migrations
and can roll them back in reverse order — no switch statements, full audit trail.
"""
from __future__ import annotations
from abc import ABC, abstractmethod


# ── Simulated schema state ────────────────────────────────────────────────────

class SchemaState:
    def __init__(self) -> None:
        self.tables:  dict[str, list[str]] = {}
        self.indexes: list[str]            = []

    def show(self) -> None:
        if not self.tables:
            print("  (schema is empty)")
            return
        for table, cols in self.tables.items():
            print(f"  table {table}: {cols}")
        if self.indexes:
            print(f"  indexes: {self.indexes}")


db = SchemaState()


# ── Migration command interface ───────────────────────────────────────────────

class Migration(ABC):
    @abstractmethod
    def up(self) -> None:   ...

    @abstractmethod
    def down(self) -> None: ...

    @abstractmethod
    def name(self) -> str:  ...


# ── Concrete migrations ───────────────────────────────────────────────────────

class CreateUsersTable(Migration):
    def name(self) -> str: return "0001_create_users_table"

    def up(self) -> None:
        db.tables["users"] = ["id", "email", "created_at"]
        print("  [up]   CREATE TABLE users (id, email, created_at)")

    def down(self) -> None:
        del db.tables["users"]
        print("  [down] DROP TABLE users")


class AddPhoneColumn(Migration):
    def name(self) -> str: return "0002_add_phone_to_users"

    def up(self) -> None:
        db.tables["users"].append("phone")
        print("  [up]   ALTER TABLE users ADD COLUMN phone VARCHAR(20)")

    def down(self) -> None:
        db.tables["users"].remove("phone")
        print("  [down] ALTER TABLE users DROP COLUMN phone")


class CreateOrdersTable(Migration):
    def name(self) -> str: return "0003_create_orders_table"

    def up(self) -> None:
        db.tables["orders"] = ["id", "user_id", "total", "status", "created_at"]
        print("  [up]   CREATE TABLE orders (id, user_id, total, status, created_at)")

    def down(self) -> None:
        del db.tables["orders"]
        print("  [down] DROP TABLE orders")


class AddOrderIndex(Migration):
    def name(self) -> str: return "0004_index_orders_user_id"

    def up(self) -> None:
        db.indexes.append("idx_orders_user_id")
        print("  [up]   CREATE INDEX idx_orders_user_id ON orders(user_id)")

    def down(self) -> None:
        db.indexes.remove("idx_orders_user_id")
        print("  [down] DROP INDEX idx_orders_user_id")


# ── Migration runner (Invoker) ────────────────────────────────────────────────

class MigrationRunner:
    def __init__(self) -> None:
        self._applied: list[Migration] = []

    def migrate(self, migrations: list[Migration]) -> None:
        for m in migrations:
            print(f"  Applying {m.name()}...")
            m.up()
            self._applied.append(m)

    def rollback(self, steps: int = 1) -> None:
        for _ in range(min(steps, len(self._applied))):
            m = self._applied.pop()
            print(f"  Rolling back {m.name()}...")
            m.down()

    def applied(self) -> list[str]:
        return [m.name() for m in self._applied]


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Command: Database Migration Runner ===\n")

runner = MigrationRunner()

print("── Run all migrations ──")
runner.migrate([
    CreateUsersTable(),
    AddPhoneColumn(),
    CreateOrdersTable(),
    AddOrderIndex(),
])
print("\nSchema after migrations:")
db.show()

print("\n── Rollback last 2 migrations ──")
runner.rollback(steps=2)
print("\nSchema after rollback:")
db.show()

print(f"\nApplied migrations remaining: {runner.applied()}")
print("\nEach migration is a self-contained command — the runner never inspects SQL.")
