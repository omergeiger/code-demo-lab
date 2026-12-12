#!/usr/bin/env python3
"""
Iterator — provide sequential access to elements without exposing internal structure.

Real-world scenario: a REST API returns results in pages with cursor tokens.
Without an iterator every caller must manage cursors, loop conditions, and page
size. A PaginatedUserIterator hides pagination behind Python's iterator protocol
— callers just use a plain for loop.
"""
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Iterator


@dataclass
class User:
    id:    int
    name:  str
    email: str

    def __str__(self) -> str:
        return f"User(id={self.id}, name={self.name!r})"


# ── Simulated paginated API ───────────────────────────────────────────────────

class UserApiClient:
    _ALL_USERS = [User(i, f"User {i}", f"user{i}@example.com") for i in range(1, 23)]

    def list_users(self, cursor: int | None,
                   page_size: int) -> tuple[list[User], int | None]:
        """Returns (page, next_cursor). next_cursor is None on the last page."""
        start       = cursor or 0
        page        = self._ALL_USERS[start: start + page_size]
        next_cursor = (start + page_size
                       if start + page_size < len(self._ALL_USERS) else None)
        time.sleep(0.02)   # simulate network latency
        return page, next_cursor


# ── Iterator ──────────────────────────────────────────────────────────────────

class PaginatedUserIterator:
    def __init__(self, client: UserApiClient, page_size: int = 5) -> None:
        self._client      = client
        self._page_size   = page_size
        self._cursor: int | None = None
        self._buffer: list[User] = []
        self._exhausted   = False
        self._pages_fetched = 0

    def __iter__(self) -> Iterator[User]:
        return self

    def __next__(self) -> User:
        if not self._buffer:
            if self._exhausted:
                raise StopIteration
            self._fetch_page()
        if not self._buffer:
            raise StopIteration
        return self._buffer.pop(0)

    def _fetch_page(self) -> None:
        page, next_cursor = self._client.list_users(self._cursor, self._page_size)
        self._pages_fetched += 1
        print(f"  [API] page {self._pages_fetched}  "
              f"cursor {self._cursor} → {next_cursor}  "
              f"records={len(page)}")
        self._buffer  = page
        self._cursor  = next_cursor
        if next_cursor is None:
            self._exhausted = True


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Iterator: Paginated REST API ===\n")

client = UserApiClient()

print("── Collect all users (page_size=5) ──")
all_users = list(PaginatedUserIterator(client, page_size=5))
print(f"\nTotal users retrieved: {len(all_users)}")
print("First 5:")
for u in all_users[:5]:
    print(f"  {u}")

print("\n── Process users lazily with for loop (page_size=8) ──")
processed = 0
for user in PaginatedUserIterator(client, page_size=8):
    processed += 1   # would apply per-user business logic here

print(f"\nProcessed {processed} users — caller never touched a cursor token.")
print("Pagination logic is fully encapsulated inside the iterator.")
