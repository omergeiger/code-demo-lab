#!/usr/bin/env python3
"""
Factory Method — each subclass decides which type of object to create.

Real-world scenario: a data analytics platform generates reports in multiple
output formats. ReportExporter defines the export workflow (query → format →
write) while CSVExporter, JSONExporter, and HTMLExporter each create the right
formatter. The caller triggers an export without importing any concrete class.
"""

import io
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SalesRecord:
    region: str
    product: str
    revenue: float
    units: int


# ── Abstract product ──────────────────────────────────────────────────────────

class ReportFormatter(ABC):
    @abstractmethod
    def format(self, title: str, records: list[SalesRecord]) -> str: ...

    @abstractmethod
    def extension(self) -> str: ...


# ── Concrete formatters ───────────────────────────────────────────────────────

class CSVFormatter(ReportFormatter):
    def extension(self) -> str: return "csv"

    def format(self, title: str, records: list[SalesRecord]) -> str:
        buf = io.StringIO()
        buf.write("region,product,revenue,units\n")
        for r in records:
            buf.write(f"{r.region},{r.product},{r.revenue:.2f},{r.units}\n")
        return buf.getvalue()


class JSONFormatter(ReportFormatter):
    def extension(self) -> str: return "json"

    def format(self, title: str, records: list[SalesRecord]) -> str:
        payload = {
            "title": title,
            "rows": [
                {"region": r.region, "product": r.product,
                 "revenue": r.revenue, "units": r.units}
                for r in records
            ],
        }
        return json.dumps(payload, indent=2)


class HTMLFormatter(ReportFormatter):
    def extension(self) -> str: return "html"

    def format(self, title: str, records: list[SalesRecord]) -> str:
        rows = "\n".join(
            f"  <tr><td>{r.region}</td><td>{r.product}</td>"
            f"<td>${r.revenue:,.2f}</td><td>{r.units}</td></tr>"
            for r in records
        )
        return (
            f"<html><body>\n<h1>{title}</h1>\n"
            f"<table border='1'>\n"
            f"  <tr><th>Region</th><th>Product</th><th>Revenue</th><th>Units</th></tr>\n"
            f"{rows}\n</table>\n</body></html>"
        )


# ── Creator hierarchy ─────────────────────────────────────────────────────────

class ReportExporter(ABC):
    @abstractmethod
    def create_formatter(self) -> ReportFormatter: ...   # the factory method

    def export(self, title: str, records: list[SalesRecord]) -> None:
        formatter = self.create_formatter()
        content = formatter.format(title, records)
        filename = f"{title.lower().replace(' ', '_')}.{formatter.extension()}"
        print(f"  Writing {filename}  ({len(content)} chars)")
        preview = "\n    ".join(content.splitlines()[:4])
        print(f"    {preview}\n    ...\n")


class CSVExporter(ReportExporter):
    def create_formatter(self) -> ReportFormatter: return CSVFormatter()

class JSONExporter(ReportExporter):
    def create_formatter(self) -> ReportFormatter: return JSONFormatter()

class HTMLExporter(ReportExporter):
    def create_formatter(self) -> ReportFormatter: return HTMLFormatter()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Factory Method: Sales Report Exporter ===\n")

DATA = [
    SalesRecord("North", "Widget A", 48_250.00, 193),
    SalesRecord("South", "Widget B", 31_100.50,  88),
    SalesRecord("East",  "Widget A", 22_780.00,  91),
    SalesRecord("West",  "Widget C", 67_430.75, 270),
]

for exporter in [CSVExporter(), JSONExporter(), HTMLExporter()]:
    exporter.export("Q1 Sales Report", DATA)

print("Caller only uses ReportExporter — it never imports CSVFormatter or HTMLFormatter.")
