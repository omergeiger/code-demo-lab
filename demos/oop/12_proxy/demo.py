#!/usr/bin/env python3
"""
Proxy — provide a substitute that controls access to another object.

An image viewer where loading a full-resolution image from disk is slow.
A CachingProxy sits in front:
  1. Lazy-loads the real image only when first displayed.
  2. Caches the result so subsequent calls are instant.
  3. Logs every access (could enforce auth, rate-limits, etc.).
"""

import time
from abc import ABC, abstractmethod


# ── Subject interface ─────────────────────────────────────────────────────────

class Image(ABC):
    @abstractmethod
    def display(self) -> None: ...

    @abstractmethod
    def dimensions(self) -> tuple[int, int]: ...


# ── Real subject ──────────────────────────────────────────────────────────────

class HighResImage(Image):
    def __init__(self, filename: str) -> None:
        self._filename = filename
        print(f"  [HighResImage] loading '{filename}' from disk...")
        time.sleep(0.4)     # simulate slow I/O
        self._width  = 4000
        self._height = 3000
        print(f"  [HighResImage] loaded ({self._width}×{self._height})")

    def display(self) -> None:
        print(f"  [HighResImage] displaying '{self._filename}'")

    def dimensions(self) -> tuple[int, int]:
        return self._width, self._height


# ── Proxy ─────────────────────────────────────────────────────────────────────

class CachingImageProxy(Image):
    def __init__(self, filename: str) -> None:
        self._filename   = filename
        self._real_image: HighResImage | None = None
        self._access_count = 0

    def _load(self) -> HighResImage:
        if self._real_image is None:
            print(f"  [Proxy] cache MISS for '{self._filename}' — loading real image")
            self._real_image = HighResImage(self._filename)
        else:
            print(f"  [Proxy] cache HIT for '{self._filename}'")
        return self._real_image

    def display(self) -> None:
        self._access_count += 1
        print(f"  [Proxy] display() call #{self._access_count}")
        self._load().display()

    def dimensions(self) -> tuple[int, int]:
        return self._load().dimensions()

    @property
    def is_loaded(self) -> bool:
        return self._real_image is not None


# ── Client code — works with the Image interface ───────────────────────────────

def show_gallery(images: list[Image]) -> None:
    for img in images:
        img.display()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Proxy: Lazy-Loading Image Cache ===\n")

proxy = CachingImageProxy("vacation_4k.jpg")

print(f"Proxy created. Image loaded yet? {proxy.is_loaded}\n")

print("First display call:")
t0 = time.perf_counter()
proxy.display()
print(f"  → took {(time.perf_counter()-t0)*1000:.0f} ms\n")

print("Second display call:")
t0 = time.perf_counter()
proxy.display()
print(f"  → took {(time.perf_counter()-t0)*1000:.0f} ms (cache hit)\n")

print("Third display call:")
proxy.display()

print(f"\nDimensions (uses cached image): {proxy.dimensions()}")
print("\nClient code only uses the Image interface — it never knows it's talking to a Proxy.")
