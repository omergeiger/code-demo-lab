#!/usr/bin/env python3
"""
Builder — construct a complex object step by step with a fluent interface.

Real-world scenario: an internal API client library needs to build HTTP requests
with many optional parts — headers, auth, query params, JSON body, timeout, and
retry policy. A constructor with 10+ keyword arguments is error-prone; a fluent
builder makes intent explicit and keeps invalid states unrepresentable.
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    backoff_seconds: float = 1.0
    retry_on: tuple[int, ...] = (429, 500, 502, 503, 504)


@dataclass
class HttpRequest:
    method: str = "GET"
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    query_params: dict[str, str] = field(default_factory=dict)
    body: dict | None = None
    timeout_seconds: float = 30.0
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    verify_ssl: bool = True

    def __str__(self) -> str:
        qs = ("?" + "&".join(f"{k}={v}" for k, v in self.query_params.items())
              if self.query_params else "")
        body_line = f"\n  body         : {json.dumps(self.body)}" if self.body else ""
        r = self.retry
        return (
            f"  {self.method} {self.url}{qs}\n"
            f"  headers      : {self.headers}\n"
            f"  timeout      : {self.timeout_seconds}s  ssl={self.verify_ssl}"
            f"{body_line}\n"
            f"  retry        : max={r.max_attempts}  backoff={r.backoff_seconds}s"
            f"  on={r.retry_on}"
        )


class HttpRequestBuilder:
    def __init__(self) -> None:
        self._reset()

    def _reset(self) -> None:
        self._req = HttpRequest()

    def method(self, method: str) -> HttpRequestBuilder:
        self._req.method = method.upper()
        return self

    def url(self, url: str) -> HttpRequestBuilder:
        self._req.url = url
        return self

    def header(self, key: str, value: str) -> HttpRequestBuilder:
        self._req.headers[key] = value
        return self

    def bearer_token(self, token: str) -> HttpRequestBuilder:
        return self.header("Authorization", f"Bearer {token}")

    def param(self, key: str, value: str) -> HttpRequestBuilder:
        self._req.query_params[key] = value
        return self

    def json_body(self, payload: dict) -> HttpRequestBuilder:
        self._req.body = payload
        return self.header("Content-Type", "application/json")

    def timeout(self, seconds: float) -> HttpRequestBuilder:
        self._req.timeout_seconds = seconds
        return self

    def retry(self, max_attempts: int = 3, backoff: float = 1.0) -> HttpRequestBuilder:
        self._req.retry = RetryPolicy(max_attempts=max_attempts, backoff_seconds=backoff)
        return self

    def no_ssl_verify(self) -> HttpRequestBuilder:
        self._req.verify_ssl = False
        return self

    def build(self) -> HttpRequest:
        req = self._req
        self._reset()
        return req


class ApiClientDirector:
    """Encapsulates common request patterns for the team's REST API client."""

    def __init__(self, builder: HttpRequestBuilder, base_url: str, token: str) -> None:
        self._b = builder
        self._base = base_url
        self._token = token

    def get_resource(self, path: str, **params: str) -> HttpRequest:
        b = (self._b
             .method("GET")
             .url(f"{self._base}{path}")
             .bearer_token(self._token)
             .timeout(10)
             .retry(3))
        for k, v in params.items():
            b.param(k, v)
        return b.build()

    def create_resource(self, path: str, payload: dict) -> HttpRequest:
        return (self._b
                .method("POST")
                .url(f"{self._base}{path}")
                .bearer_token(self._token)
                .json_body(payload)
                .timeout(15)
                .retry(2, backoff=2.0)
                .build())


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Builder: HTTP API Request Builder ===\n")

builder = HttpRequestBuilder()

print("── GET with auth and query params ──")
req1 = (builder
        .method("GET")
        .url("https://api.example.com/v2/orders")
        .bearer_token("eyJhbGci...xyz")
        .param("status", "pending")
        .param("page", "1")
        .timeout(10)
        .retry(max_attempts=3)
        .build())
print(req1)

print("\n── POST with JSON body and idempotency key ──")
req2 = (builder
        .method("POST")
        .url("https://api.example.com/v2/orders")
        .bearer_token("eyJhbGci...xyz")
        .header("X-Idempotency-Key", "order-abc-001")
        .json_body({"product_id": "SKU-99", "quantity": 2, "customer_id": "cust-42"})
        .timeout(20)
        .retry(max_attempts=2, backoff=2.0)
        .build())
print(req2)

print("\n── Director: named pattern (GET /users) ──")
director = ApiClientDirector(builder, "https://api.example.com/v2", "eyJhbGci...xyz")
req3 = director.get_resource("/users", role="admin", active="true")
print(req3)

print("\nEach step is explicit. The Director captures common patterns so callers")
print("don't have to re-specify auth, timeout, and retry policy every time.")
