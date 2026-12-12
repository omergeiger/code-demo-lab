#!/usr/bin/env python3
"""
Flyweight — share intrinsic state to support large numbers of fine-grained objects.

A text editor places millions of character glyphs. Each glyph has intrinsic
state (font, size, bold, italic — shared across all instances of that style)
and extrinsic state (position on screen — unique to each character).

Without Flyweight: 1 million Character objects, each holding a full Font copy.
With Flyweight: 1 million Character objects, but only a handful of shared Font objects.
"""

import sys
from dataclasses import dataclass


# ── Flyweight (shared intrinsic state) ───────────────────────────────────────

@dataclass(frozen=True)
class Font:
    """Intrinsic state — shared. Frozen so it can be safely reused."""
    family: str
    size:   int
    bold:   bool
    italic: bool

    def render_hint(self) -> str:
        style = ("bold " if self.bold else "") + ("italic " if self.italic else "")
        return f"{self.family} {self.size}pt {style}".strip()


# ── Flyweight factory (pool / cache) ─────────────────────────────────────────

class FontFactory:
    _pool: dict[tuple, Font] = {}

    @classmethod
    def get(cls, family: str, size: int, bold: bool = False, italic: bool = False) -> Font:
        key = (family, size, bold, italic)
        if key not in cls._pool:
            cls._pool[key] = Font(family, size, bold, italic)
            print(f"  [FontFactory] created new Font: {cls._pool[key].render_hint()}")
        return cls._pool[key]

    @classmethod
    def pool_size(cls) -> int:
        return len(cls._pool)


# ── Context (unique extrinsic state + reference to flyweight) ─────────────────

@dataclass
class Character:
    char:   str
    x:      int
    y:      int
    font:   Font     # shared reference — NOT a copy

    def memory_note(self) -> int:
        """Rough size of this object alone (not counting the shared Font)."""
        return sys.getsizeof(self.char) + sys.getsizeof(self.x) + sys.getsizeof(self.y)


# ── Simulation ────────────────────────────────────────────────────────────────

print("=== Flyweight: Text Editor Glyphs ===\n")

# Only 4 distinct fonts appear in a document, regardless of how many characters
body   = FontFactory.get("Arial",   12)
header = FontFactory.get("Arial",   18, bold=True)
code   = FontFactory.get("Courier", 11)
em     = FontFactory.get("Arial",   12, italic=True)

print(f"\nFont pool size after setup: {FontFactory.pool_size()} objects\n")

# Place 500_000 characters (simulated document)
NUM_CHARS = 500_000
fonts_cycle = [body, body, body, body, body, body, body, header, code, em]

print(f"Creating {NUM_CHARS:,} Character objects...")
chars = [
    Character(char="A", x=i % 80, y=i // 80, font=fonts_cycle[i % len(fonts_cycle)])
    for i in range(NUM_CHARS)
]

# Memory comparison
font_obj_size = sys.getsizeof(Font("Arial", 12, False, False))
with_flyweight    = NUM_CHARS * 64 + FontFactory.pool_size() * font_obj_size
without_flyweight = NUM_CHARS * (64 + font_obj_size)

print(f"Font pool size (unchanged): {FontFactory.pool_size()} objects")
print(f"\nEstimated memory for {NUM_CHARS:,} characters:")
print(f"  Without Flyweight : ~{without_flyweight / 1024**2:.1f} MB  ({NUM_CHARS:,} Font copies)")
print(f"  With    Flyweight : ~{with_flyweight    / 1024**2:.1f} MB  ({FontFactory.pool_size()} Font objects shared)")
print(f"  Saving            : ~{(without_flyweight - with_flyweight) / 1024**2:.1f} MB")
print(f"\nSame {FontFactory.pool_size()} Font objects serve all {NUM_CHARS:,} characters.")
