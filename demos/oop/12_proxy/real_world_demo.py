#!/usr/bin/env python3
"""
Proxy — provide a substitute that controls access to another object.

Real-world scenario: a database read cache proxy. Every SELECT is served from
an in-memory cache on cache hit; on miss it is forwarded to the real DB and
the result cached. INSERT/UPDATE/DELETE bypass the cache and invalidate any
cached entries for the affected table.
"""
import time
from abc import ABC, abstractmethod


# ── Subject interface ─────────────────────────────────────────────────────────

class Database(ABC):
    @abstractmethod
    def query(self, sql: str) -> list[dict]: ...

    @abstractmethod
    def execute(self, sql: str) -> int: ...    # returns rows affected


# ── Real subject ──────────────────────────────────────────────────────────────

class PostgreSQLConnection(Database):
    _FAKE_DATA = {
        "users":    [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}],
        "orders":   [{"id": 101, "user_id": 1, "total": 49.99},
                     {"id": 102, "user_id": 2, "total": 19.99}],
        "products": [{"id": 1, "name": "Widget", "price": 9.99}],
    }

    def query(self, sql: str) -> list[dict]:
        time.sleep(0.1)    # simulate network + disk I/O
        for table, rows in self._FAKE_DATA.items():
            if table in sql.lower():
                print(f"  [DB] query  sql={sql!r}  rows={len(rows)}")
                return list(rows)
        return []

    def execute(self, sql: str) -> int:
        time.sleep(0.05)
        print(f"  [DB] execute  sql={sql!r}  rows_affected=1")
        return 1


# ── Proxy ─────────────────────────────────────────────────────────────────────

class CachingQueryProxy(Database):
    def __init__(self, real_db: PostgreSQLConnection) -> None:
        self._db     = real_db
        self._cache: dict[str, list[dict]] = {}
        self._hits   = 0
        self._misses = 0

    def _table_from_sql(self, sql: str) -> str | None:
        lower = sql.lower()
        for kw in ("from ", "into ", "update ", "table "):
            idx = lower.find(kw)
            if idx != -1:
                return lower[idx + len(kw):].split()[0].strip(";,()")
        return None

    def query(self, sql: str) -> list[dict]:
        key = sql.strip().lower()
        if key in self._cache:
            self._hits += 1
            print(f"  [Proxy] CACHE HIT   {sql!r}  (hits={self._hits})")
            return list(self._cache[key])
        self._misses += 1
        print(f"  [Proxy] CACHE MISS  {sql!r}  (misses={self._misses})")
        result = self._db.query(sql)
        self._cache[key] = result
        return list(result)

    def execute(self, sql: str) -> int:
        table = self._table_from_sql(sql)
        if table:
            invalidated = [k for k in self._cache if table in k]
            for k in invalidated:
                del self._cache[k]
            if invalidated:
                print(f"  [Proxy] Invalidated {len(invalidated)} cache entries for '{table}'")
        return self._db.execute(sql)

    def stats(self) -> None:
        total = self._hits + self._misses
        pct   = self._hits / total * 100 if total else 0
        print(f"  [Proxy] {self._hits} hits / {self._misses} misses  "
              f"({pct:.0f}% hit rate)  cached entries={len(self._cache)}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Proxy: Database Read Cache ===\n")

proxy = CachingQueryProxy(PostgreSQLConnection())

print("── First queries (cold cache → forwarded to DB) ──")
t0 = time.perf_counter()
proxy.query("SELECT * FROM users")
proxy.query("SELECT * FROM orders")
print(f"  Elapsed: {(time.perf_counter()-t0)*1000:.0f} ms\n")

print("── Same queries again (warm cache) ──")
t0 = time.perf_counter()
proxy.query("SELECT * FROM users")
proxy.query("SELECT * FROM orders")
print(f"  Elapsed: {(time.perf_counter()-t0)*1000:.0f} ms\n")

print("── Write to users table — cache entry invalidated ──")
proxy.execute("UPDATE users SET name='Alice B' WHERE id=1")
print()

print("── Re-query users after invalidation (cache miss) ──")
proxy.query("SELECT * FROM users")
print()

print("── orders cache is still valid ──")
proxy.query("SELECT * FROM orders")
print()

proxy.stats()
print("\nClient code calls .query() and .execute() — never knows about the cache.")
