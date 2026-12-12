#!/usr/bin/env python3
"""
Prototype — create new objects by cloning an existing one.

A DocumentTemplate that is expensive to build (slow data load, style sheets,
etc.). Clone it cheaply instead of rebuilding from scratch. Demonstrates
shallow vs deep copy and why it matters.
"""

import copy
import time


# ── Prototype base ────────────────────────────────────────────────────────────

class Prototype:
    def clone(self):
        return copy.deepcopy(self)

    def shallow_clone(self):
        return copy.copy(self)


# ── Expensive-to-create product ───────────────────────────────────────────────

class DocumentTemplate(Prototype):
    def __init__(self, title: str) -> None:
        print(f"  [Building template '{title}' — slow initialisation...]")
        time.sleep(0.3)   # simulate expensive setup
        self.title = title
        self.styles = {"font": "Arial", "size": 12, "color": "#000"}
        self.sections: list[str] = ["Introduction", "Body", "Conclusion"]
        self.metadata: dict = {"author": "unknown", "version": 1}

    def __str__(self) -> str:
        return (f"  title    : {self.title}\n"
                f"  styles   : {self.styles}\n"
                f"  sections : {self.sections}\n"
                f"  metadata : {self.metadata}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Prototype: Document Template Cloning ===\n")

print("Building the original template (slow):")
original = DocumentTemplate("Annual Report")
print(f"\nOriginal:\n{original}\n")

# ── Deep clone ────────────────────────────────────────────────────────────────

print("Cloning (fast — no re-initialisation):")
t0 = time.perf_counter()
clone = original.clone()
elapsed = (time.perf_counter() - t0) * 1000
print(f"  clone created in {elapsed:.1f} ms\n")

clone.title = "Q1 Summary"
clone.sections.append("Appendix")
clone.metadata["author"] = "Alice"
clone.styles["color"] = "#336699"

print(f"Clone (modified):\n{clone}\n")
print(f"Original (unchanged by deep clone):\n{original}\n")

# ── Shallow clone ─────────────────────────────────────────────────────────────

print("─" * 50)
print("Shallow clone — nested objects ARE shared:\n")
shallow = original.shallow_clone()
shallow.sections.append("SHALLOW APPENDED")

print(f"  original.sections : {original.sections}")
print(f"  shallow.sections  : {shallow.sections}")
print("\n  Mutation of 'sections' leaked into the original — deep clone avoids this.")
