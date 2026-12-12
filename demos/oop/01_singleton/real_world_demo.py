#!/usr/bin/env python3
"""
Singleton — application configuration loaded once, shared everywhere.

Real-world scenario: a microservice reads its config (database URL, feature
flags, API keys) from environment variables at startup. Every module that needs
config calls AppConfig() and gets the same already-loaded object — no redundant
reads, no risk of two modules seeing different flag values mid-request.
"""

import os
import threading


class AppConfig:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                instance = super().__new__(cls)
                instance._load()
                cls._instance = instance
        return cls._instance

    def _load(self) -> None:
        print("  [AppConfig] Loading configuration from environment...")
        self.db_url: str = os.getenv("DATABASE_URL", "postgresql://localhost/myapp")
        self.redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"
        self.api_key: str = os.getenv("API_KEY", "dev-key-not-for-production")
        self.feature_flags: dict[str, bool] = {
            "new_checkout_flow": True,
            "dark_mode":         False,
            "beta_search":       True,
        }
        print("  [AppConfig] Configuration ready.\n")

    def flag(self, name: str) -> bool:
        return self.feature_flags.get(name, False)


# ── Simulate three independent modules each fetching config ───────────────────

def database_module() -> None:
    cfg = AppConfig()
    print(f"  [DB module]      connecting to {cfg.db_url}")

def cache_module() -> None:
    cfg = AppConfig()
    print(f"  [Cache module]   connecting to {cfg.redis_url}")

def checkout_module() -> None:
    cfg = AppConfig()
    print(f"  [Checkout]       new_checkout_flow={cfg.flag('new_checkout_flow')}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Singleton: Application Configuration Manager ===\n")

a = AppConfig()
b = AppConfig()
print(f"AppConfig() is AppConfig()  →  {a is b}  (same object, config loaded once)\n")

print("Three modules each call AppConfig() independently:")
database_module()
cache_module()
checkout_module()

print(f"\nFeature flags (via any reference):")
for name, enabled in b.feature_flags.items():
    print(f"  {name:<25} {'ON' if enabled else 'OFF'}")

print("\nConfig is loaded exactly once regardless of how many modules request it.")
