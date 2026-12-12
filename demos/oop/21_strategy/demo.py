#!/usr/bin/env python3
"""
Strategy — define a family of algorithms, encapsulate each one, and make them interchangeable.

A data compressor that can swap between zlib, gzip and no-compression algorithms at
runtime. The Compressor class knows nothing about the specific algorithm — it only
calls compress() and decompress() on whatever strategy is injected.
"""

from __future__ import annotations
import zlib
import gzip
import io
import time
from abc import ABC, abstractmethod


# ── Strategy interface ────────────────────────────────────────────────────────

class CompressionStrategy(ABC):
    @abstractmethod
    def compress(self, data: bytes) -> bytes: ...

    @abstractmethod
    def decompress(self, data: bytes) -> bytes: ...

    @abstractmethod
    def name(self) -> str: ...


# ── Concrete strategies ───────────────────────────────────────────────────────

class ZlibStrategy(CompressionStrategy):
    def __init__(self, level: int = 6) -> None:
        self._level = level

    def compress(self, data: bytes) -> bytes:
        return zlib.compress(data, self._level)

    def decompress(self, data: bytes) -> bytes:
        return zlib.decompress(data)

    def name(self) -> str:
        return f"ZLIB (level={self._level})"


class GzipStrategy(CompressionStrategy):
    def __init__(self, level: int = 9) -> None:
        self._level = level

    def compress(self, data: bytes) -> bytes:
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=self._level) as f:
            f.write(data)
        return buf.getvalue()

    def decompress(self, data: bytes) -> bytes:
        return gzip.decompress(data)

    def name(self) -> str:
        return f"GZIP (level={self._level})"


class NoCompressionStrategy(CompressionStrategy):
    """Baseline: no compression (useful for benchmarking or small payloads)."""

    def compress(self, data: bytes) -> bytes:
        return data

    def decompress(self, data: bytes) -> bytes:
        return data

    def name(self) -> str:
        return "None (passthrough)"


# ── Context ───────────────────────────────────────────────────────────────────

class DataCompressor:
    def __init__(self, strategy: CompressionStrategy) -> None:
        self._strategy = strategy

    def set_strategy(self, strategy: CompressionStrategy) -> None:
        self._strategy = strategy

    def compress(self, data: bytes) -> tuple[bytes, float]:
        t0 = time.perf_counter()
        result = self._strategy.compress(data)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return result, elapsed_ms

    def decompress(self, data: bytes) -> bytes:
        return self._strategy.decompress(data)

    def benchmark(self, data: bytes) -> None:
        compressed, ms = self.compress(data)
        ratio = len(data) / len(compressed)
        print(f"  {self._strategy.name():30s}  "
              f"original={len(data):,} B  "
              f"compressed={len(compressed):,} B  "
              f"ratio={ratio:.2f}×  "
              f"time={ms:.2f} ms")
        # Verify round-trip
        assert self.decompress(compressed) == data, "Round-trip failed!"


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Strategy: Compression Algorithm Picker ===\n")

# Generate test data — repetitive text compresses well
sample = (b"The quick brown fox jumps over the lazy dog. " * 200
          + b"abcdefghijklmnopqrstuvwxyz0123456789" * 100)

print(f"Test payload: {len(sample):,} bytes\n")
print(f"  {'Strategy':30s}  original       compressed     ratio    time")
print("  " + "-" * 80)

compressor = DataCompressor(NoCompressionStrategy())

strategies: list[CompressionStrategy] = [
    NoCompressionStrategy(),
    ZlibStrategy(level=1),
    ZlibStrategy(level=6),
    ZlibStrategy(level=9),
    GzipStrategy(level=1),
    GzipStrategy(level=9),
]

for strategy in strategies:
    compressor.set_strategy(strategy)
    compressor.benchmark(sample)

print("\nSwapping the strategy requires one line — no changes to DataCompressor.")
print("Pick fast compression for streaming, maximum compression for archiving.")
