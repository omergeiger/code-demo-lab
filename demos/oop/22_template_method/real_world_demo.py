#!/usr/bin/env python3
"""
Template Method — define the skeleton of an algorithm; let subclasses fill in steps.

Real-world scenario: an ETL (Extract–Transform–Load) framework. The pipeline
skeleton is fixed: connect → extract → validate → transform → load → disconnect.
Subclasses provide source-specific steps (CSV file, REST API) without touching
the orchestration logic.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
import csv
import io


# ── Template ──────────────────────────────────────────────────────────────────

class ETLJob(ABC):
    def run(self, destination: str) -> int:
        """Template method — the fixed pipeline skeleton."""
        print(f"\n{'─'*52}")
        print(f"  {self.__class__.__name__}: starting → {destination}")
        self._connect()
        raw     = self._extract()
        valid   = self._validate(raw)
        records = self._transform(valid)
        count   = self._load(records, destination)
        self._disconnect()
        print(f"  Done: {count} records written to {destination!r}")
        return count

    # ── Abstract steps (subclasses must implement) ────────────────────────────

    @abstractmethod
    def _connect(self) -> None: ...

    @abstractmethod
    def _extract(self) -> list[dict]: ...

    @abstractmethod
    def _transform(self, data: list[dict]) -> list[dict]: ...

    # ── Shared steps (same for every subclass) ────────────────────────────────

    def _validate(self, data: list[dict]) -> list[dict]:
        valid   = [r for r in data if all(v not in ("", None) for v in r.values())]
        dropped = len(data) - len(valid)
        if dropped:
            print(f"  Validate: dropped {dropped} rows with empty fields")
        else:
            print(f"  Validate: all {len(valid)} rows passed")
        return valid

    def _load(self, records: list[dict], destination: str) -> int:
        print(f"  Load: writing {len(records)} records to {destination!r}")
        return len(records)

    def _disconnect(self) -> None:
        print("  Disconnect: connection closed")


# ── Concrete ETL jobs ─────────────────────────────────────────────────────────

class CsvFileETL(ETLJob):
    def __init__(self, csv_content: str) -> None:
        self._csv = csv_content

    def _connect(self) -> None:
        print("  Connect: opening CSV file")

    def _extract(self) -> list[dict]:
        records = list(csv.DictReader(io.StringIO(self._csv)))
        print(f"  Extract: {len(records)} rows from CSV")
        return records

    def _transform(self, data: list[dict]) -> list[dict]:
        result = [
            {
                "user_id":   int(row["id"]),
                "full_name": row["first"] + " " + row["last"],
                "email":     row["email"].lower().strip(),
                "age":       int(row["age"]),
            }
            for row in data
        ]
        print(f"  Transform: merged name columns, normalised emails")
        return result


class ApiETL(ETLJob):
    def __init__(self, api_response: list[dict]) -> None:
        self._response = api_response

    def _connect(self) -> None:
        print("  Connect: authenticating with REST API")

    def _extract(self) -> list[dict]:
        print(f"  Extract: {len(self._response)} records from API")
        return self._response

    def _transform(self, data: list[dict]) -> list[dict]:
        result = [
            {
                "product_id": item["id"],
                "name":       item["title"].title(),
                "price_usd":  round(float(item["price"]), 2),
                "in_stock":   item.get("stock", 0) > 0,
            }
            for item in data
        ]
        print(f"  Transform: normalised titles, computed in_stock flag")
        return result

    def _disconnect(self) -> None:
        print("  Disconnect: API token revoked")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Template Method: ETL Pipeline ===")

CSV_DATA = """id,first,last,email,age
1,Alice,Smith,Alice.Smith@Example.com,34
2,Bob,Jones,bob.jones@example.com,28
3,,,,
4,Carol,Williams,carol@example.com,41"""

API_RESPONSE = [
    {"id": 101, "title": "wireless mouse",    "price": "29.99", "stock": 15},
    {"id": 102, "title": "mechanical keyboard","price": "89.99", "stock": 0},
    {"id": 103, "title": "usb-c hub",          "price": "39.99", "stock": 7},
]

CsvFileETL(CSV_DATA).run("users_warehouse")
ApiETL(API_RESPONSE).run("products_warehouse")

print("\nBoth jobs run the same run() skeleton — only _connect, _extract, _transform differ.")
