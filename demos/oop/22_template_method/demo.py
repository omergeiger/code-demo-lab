#!/usr/bin/env python3
"""
Template Method — define the skeleton of an algorithm in a base class;
let subclasses fill in specific steps without changing the overall structure.

A report generator with a fixed pipeline:
  1. fetch_data()      ← subclass implements
  2. process_data()    ← subclass implements
  3. format_output()   ← subclass implements
  4. write_report()    ← base class handles (writes to stdout here)
  5. send_notification() ← hook with default no-op; subclass may override

All three concrete reports (CSV, JSON, HTML) run the same pipeline.
"""

from __future__ import annotations
import json
import csv
import io
from abc import ABC, abstractmethod
from datetime import date


# ── Template (base class) ─────────────────────────────────────────────────────

class ReportGenerator(ABC):
    def generate(self, title: str) -> None:
        """Template method — defines the fixed algorithm skeleton."""
        print(f"\n{'─' * 50}")
        print(f"  Generating {self.__class__.__name__}: {title}")
        raw          = self.fetch_data()
        processed    = self.process_data(raw)
        output       = self.format_output(title, processed)
        self.write_report(output)
        self.send_notification(title)   # hook

    # ── Abstract steps (subclasses must implement) ────────────────────────────

    @abstractmethod
    def fetch_data(self) -> list[dict]: ...

    @abstractmethod
    def process_data(self, data: list[dict]) -> list[dict]: ...

    @abstractmethod
    def format_output(self, title: str, data: list[dict]) -> str: ...

    # ── Concrete step (same for everyone) ─────────────────────────────────────

    def write_report(self, output: str) -> None:
        lines = output.splitlines()
        for line in lines[:15]:   # cap preview for demo
            print(f"  {line}")
        if len(lines) > 15:
            print(f"  ... ({len(lines) - 15} more lines)")

    # ── Hook (optional override) ───────────────────────────────────────────────

    def send_notification(self, title: str) -> None:
        pass   # default: do nothing


# ── Shared fake data source ───────────────────────────────────────────────────

SAMPLE_DATA = [
    {"name": "Alice",   "dept": "Engineering", "sales": 52_000, "year": 2024},
    {"name": "Bob",     "dept": "Marketing",   "sales": 34_500, "year": 2024},
    {"name": "Carol",   "dept": "Engineering", "sales": 61_200, "year": 2024},
    {"name": "Dave",    "dept": "Sales",       "sales": 87_000, "year": 2024},
    {"name": "Eve",     "dept": "Marketing",   "sales": 41_100, "year": 2024},
    {"name": "Frank",   "dept": "Sales",       "sales": 72_300, "year": 2024},
]


# ── Concrete report generators ────────────────────────────────────────────────

class CSVReport(ReportGenerator):
    def fetch_data(self) -> list[dict]:
        return list(SAMPLE_DATA)

    def process_data(self, data: list[dict]) -> list[dict]:
        return sorted(data, key=lambda r: r["sales"], reverse=True)

    def format_output(self, title: str, data: list[dict]) -> str:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["name", "dept", "sales", "year"])
        writer.writeheader()
        writer.writerows(data)
        return f"# {title}\n" + buf.getvalue()


class JSONReport(ReportGenerator):
    def fetch_data(self) -> list[dict]:
        return list(SAMPLE_DATA)

    def process_data(self, data: list[dict]) -> list[dict]:
        dept_totals: dict[str, float] = {}
        for row in data:
            dept_totals[row["dept"]] = dept_totals.get(row["dept"], 0) + row["sales"]
        return [{"department": k, "total_sales": v}
                for k, v in sorted(dept_totals.items(), key=lambda x: -x[1])]

    def format_output(self, title: str, data: list[dict]) -> str:
        payload = {"title": title, "generated": str(date.today()), "data": data}
        return json.dumps(payload, indent=2)


class HTMLReport(ReportGenerator):
    def fetch_data(self) -> list[dict]:
        return list(SAMPLE_DATA)

    def process_data(self, data: list[dict]) -> list[dict]:
        total = sum(r["sales"] for r in data)
        result = [dict(r, pct=r["sales"] / total * 100) for r in data]
        return sorted(result, key=lambda r: r["sales"], reverse=True)

    def format_output(self, title: str, data: list[dict]) -> str:
        rows = "\n".join(
            f"    <tr><td>{r['name']}</td><td>{r['dept']}</td>"
            f"<td>${r['sales']:,}</td><td>{r['pct']:.1f}%</td></tr>"
            for r in data
        )
        return (f"<html><head><title>{title}</title></head><body>\n"
                f"<h1>{title}</h1>\n"
                f"<table>\n  <tr><th>Name</th><th>Dept</th><th>Sales</th><th>Share</th></tr>\n"
                f"{rows}\n</table>\n</body></html>")

    def send_notification(self, title: str) -> None:
        print(f"  [hook] Email sent: '{title}' HTML report is ready")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Template Method: Report Generator ===")

for generator in [CSVReport(), JSONReport(), HTMLReport()]:
    generator.generate("2024 Sales Summary")

print("\nAll three run the same generate() skeleton — only the abstract steps differ.")
