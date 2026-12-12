#!/usr/bin/env python3
"""
Decorator — add responsibilities to objects dynamically without subclassing.

Real-world scenario: an HTTP API client in a microservice. A bare RealHttpClient
makes requests. Wrapping it with decorators adds cross-cutting concerns —
auth token injection, retry on transient failures, and structured logging —
without modifying the client or tangling the concerns together.
"""
import time
from abc import ABC, abstractmethod


# ── Component interface ───────────────────────────────────────────────────────

class HttpClient(ABC):
    @abstractmethod
    def get(self, url: str, headers: dict) -> dict: ...

    @abstractmethod
    def post(self, url: str, headers: dict, body: dict) -> dict: ...


# ── Concrete component ────────────────────────────────────────────────────────

class RealHttpClient(HttpClient):
    _call_count = 0

    def _fake_call(self, method: str, url: str) -> dict:
        RealHttpClient._call_count += 1
        if RealHttpClient._call_count == 2:   # simulate one transient 503
            return {"status": 503, "body": "Service Unavailable"}
        return {"status": 200, "body": f"{method} {url} → OK"}

    def get(self, url: str, headers: dict) -> dict:
        return self._fake_call("GET", url)

    def post(self, url: str, headers: dict, body: dict) -> dict:
        return self._fake_call("POST", url)


# ── Decorator base ────────────────────────────────────────────────────────────

class ClientDecorator(HttpClient, ABC):
    def __init__(self, wrapped: HttpClient) -> None:
        self._wrapped = wrapped


# ── Concrete decorators ───────────────────────────────────────────────────────

class AuthDecorator(ClientDecorator):
    def __init__(self, wrapped: HttpClient, token: str) -> None:
        super().__init__(wrapped)
        self._token = token

    def _inject(self, headers: dict) -> dict:
        return {**headers, "Authorization": f"Bearer {self._token}"}

    def get(self, url: str, headers: dict) -> dict:
        return self._wrapped.get(url, self._inject(headers))

    def post(self, url: str, headers: dict, body: dict) -> dict:
        return self._wrapped.post(url, self._inject(headers), body)


class RetryDecorator(ClientDecorator):
    def __init__(self, wrapped: HttpClient, max_retries: int = 3) -> None:
        super().__init__(wrapped)
        self._max = max_retries

    def _call_with_retry(self, fn, *args) -> dict:
        for attempt in range(1, self._max + 1):
            result = fn(*args)
            if result["status"] != 503:
                return result
            print(f"  [Retry] attempt {attempt}/{self._max} → 503, retrying...")
            time.sleep(0.02 * attempt)
        return result

    def get(self, url: str, headers: dict) -> dict:
        return self._call_with_retry(self._wrapped.get, url, headers)

    def post(self, url: str, headers: dict, body: dict) -> dict:
        return self._call_with_retry(self._wrapped.post, url, headers, body)


class LoggingDecorator(ClientDecorator):
    def get(self, url: str, headers: dict) -> dict:
        print(f"  [Log] GET  {url}  auth={'Authorization' in headers}")
        result = self._wrapped.get(url, headers)
        print(f"  [Log] ← {result['status']}")
        return result

    def post(self, url: str, headers: dict, body: dict) -> dict:
        print(f"  [Log] POST {url}  body_keys={list(body.keys())}")
        result = self._wrapped.post(url, headers, body)
        print(f"  [Log] ← {result['status']}")
        return result


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Decorator: HTTP Client Middleware Stack ===\n")

client = LoggingDecorator(
    RetryDecorator(
        AuthDecorator(RealHttpClient(), token="eyJhbGci...xyz"),
        max_retries=3,
    )
)

print("── GET /api/users ──")
r = client.get("https://api.example.com/api/users", {})
print(f"  result: {r}\n")

print("── POST /api/orders (triggers 503 on first attempt → retried) ──")
r = client.post("https://api.example.com/api/orders", {}, {"product_id": "SKU-9"})
print(f"  result: {r}\n")

print("Each concern (auth, retry, logging) is a separate class.")
print("Stacking order is decided at construction — not hard-coded in any component.")
