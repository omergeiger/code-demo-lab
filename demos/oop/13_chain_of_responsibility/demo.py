#!/usr/bin/env python3
"""
Chain of Responsibility — pass a request along a chain of handlers;
each handler decides to process it or forward it.

An HTTP request validation pipeline:
  AuthHandler → RateLimitHandler → SanitizeHandler → RouteHandler

Each handler either rejects the request with an error or passes it to the next.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from abc import ABC, abstractmethod


# ── Request / Response ────────────────────────────────────────────────────────

@dataclass
class Request:
    path:     str
    method:   str
    token:    str | None
    body:     str
    ip:       str
    headers:  dict = field(default_factory=dict)


@dataclass
class Response:
    status:  int
    body:    str

    def __str__(self) -> str:
        return f"HTTP {self.status}  {self.body}"


# ── Handler base ──────────────────────────────────────────────────────────────

class Handler(ABC):
    def __init__(self) -> None:
        self._next: Handler | None = None

    def set_next(self, handler: Handler) -> Handler:
        self._next = handler
        return handler   # allows chaining: a.set_next(b).set_next(c)

    @abstractmethod
    def _try_handle(self, request: Request) -> Response | None: ...

    def handle(self, request: Request) -> Response:
        result = self._try_handle(request)
        if result:
            return result
        if self._next:
            return self._next.handle(request)
        return Response(200, "OK — request fully processed")


# ── Concrete handlers ─────────────────────────────────────────────────────────

VALID_TOKENS = {"tok-admin-001", "tok-user-042", "tok-user-099"}

class AuthHandler(Handler):
    def _try_handle(self, request: Request) -> Response | None:
        print(f"  [Auth]      token={request.token!r}")
        if request.token not in VALID_TOKENS:
            return Response(401, "Unauthorized — invalid or missing token")
        return None


RATE_LIMIT: dict[str, int] = {}
MAX_REQUESTS = 3

class RateLimitHandler(Handler):
    def _try_handle(self, request: Request) -> Response | None:
        count = RATE_LIMIT.get(request.ip, 0) + 1
        RATE_LIMIT[request.ip] = count
        print(f"  [RateLimit] ip={request.ip}  requests={count}/{MAX_REQUESTS}")
        if count > MAX_REQUESTS:
            return Response(429, "Too Many Requests — slow down")
        return None


class SanitizeHandler(Handler):
    _DANGEROUS = ["<script", "DROP TABLE", "--"]

    def _try_handle(self, request: Request) -> Response | None:
        print(f"  [Sanitize]  body={request.body!r}")
        for pattern in self._DANGEROUS:
            if pattern.lower() in request.body.lower():
                return Response(400, f"Bad Request — dangerous input detected")
        return None


class RouteHandler(Handler):
    _ROUTES = {"/api/data", "/api/health", "/api/user"}

    def _try_handle(self, request: Request) -> Response | None:
        print(f"  [Route]     path={request.path}")
        if request.path not in self._ROUTES:
            return Response(404, f"Not Found — no route for {request.path}")
        return None


# ── Build the chain ───────────────────────────────────────────────────────────

def build_pipeline() -> Handler:
    auth      = AuthHandler()
    rate      = RateLimitHandler()
    sanitize  = SanitizeHandler()
    route     = RouteHandler()
    auth.set_next(rate).set_next(sanitize).set_next(route)
    return auth


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Chain of Responsibility: HTTP Request Pipeline ===\n")

pipeline = build_pipeline()

requests = [
    ("Good request",       Request("/api/data",    "GET",  "tok-user-042", "hello",           "1.2.3.4")),
    ("Bad token",          Request("/api/data",    "GET",  "tok-INVALID",  "hello",           "1.2.3.5")),
    ("XSS injection",      Request("/api/data",    "POST", "tok-admin-001","<script>alert(1)","1.2.3.6")),
    ("Unknown route",      Request("/api/missing", "GET",  "tok-user-099", "hello",           "1.2.3.7")),
    ("Rate limit: call 1", Request("/api/health",  "GET",  "tok-user-042", "ping",            "1.2.3.4")),
    ("Rate limit: call 2", Request("/api/health",  "GET",  "tok-user-042", "ping",            "1.2.3.4")),
    ("Rate limit: call 3", Request("/api/health",  "GET",  "tok-user-042", "ping",            "1.2.3.4")),
    ("Rate limit: call 4", Request("/api/health",  "GET",  "tok-user-042", "ping",            "1.2.3.4")),
]

for label, req in requests:
    print(f"── {label} ──")
    resp = pipeline.handle(req)
    print(f"  → {resp}\n")
