#!/usr/bin/env python3
"""
Singleton pattern — one instance shared across all callers, thread-safe.

A Logger that accumulates messages. No matter how many times you call
Logger(), you always get the same object.
"""

import threading


class Logger:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._entries = []
        return cls._instance

    def log(self, message: str) -> None:
        self._entries.append(message)
        print(f"  [LOG] {message}")

    def history(self) -> list[str]:
        return list(self._entries)


# ── Demo ──────────────────────────────────────────────────────────────────────

def worker(name: str) -> None:
    logger = Logger()
    logger.log(f"{name} started")
    logger.log(f"{name} finished")


print("=== Singleton: Thread-safe Logger ===\n")

a = Logger()
b = Logger()
print(f"Logger() is Logger()  →  {a is b}\n")

print("Logging from main thread:")
a.log("App initialised")

print("\nLogging from two threads:")
t1 = threading.Thread(target=worker, args=("Thread-1",))
t2 = threading.Thread(target=worker, args=("Thread-2",))
t1.start(); t2.start()
t1.join();  t2.join()

print(f"\nAll entries seen through 'b' (same instance as 'a'):")
for entry in b.history():
    print(f"  • {entry}")
