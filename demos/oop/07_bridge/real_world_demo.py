#!/usr/bin/env python3
"""
Bridge — decouple an abstraction from its implementation so both vary independently.

Real-world scenario: a notification system has two independent axes:
  • Abstraction  — delivery policy (Immediate vs. Digest)
  • Implementation — channel (Email, Slack, SMS)

Without Bridge you'd need ImmediateEmail, ImmediateSlack, ImmediateSMS,
DigestEmail, DigestSlack, DigestSMS — 6 classes for 2×3.
With Bridge: 2 + 3 = 5 classes. Adding PagerDuty or a Scheduled policy
costs exactly one new class each.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from collections import defaultdict


# ── Implementation interface ──────────────────────────────────────────────────

class NotificationChannel(ABC):
    @abstractmethod
    def send(self, recipient: str, subject: str, body: str) -> None: ...

    @abstractmethod
    def channel_name(self) -> str: ...


# ── Concrete channels ─────────────────────────────────────────────────────────

class EmailChannel(NotificationChannel):
    def channel_name(self) -> str: return "Email"

    def send(self, recipient: str, subject: str, body: str) -> None:
        print(f"  [Email → {recipient}]  Subject: {subject!r}")
        print(f"    {body[:80]}")


class SlackChannel(NotificationChannel):
    def channel_name(self) -> str: return "Slack"

    def send(self, recipient: str, subject: str, body: str) -> None:
        print(f"  [Slack → #{recipient}]  *{subject}*  {body[:60]}")


class SMSChannel(NotificationChannel):
    def channel_name(self) -> str: return "SMS"

    def send(self, recipient: str, subject: str, body: str) -> None:
        msg = f"{subject}: {body}"[:160]   # carrier limit
        print(f"  [SMS → {recipient}]  {msg!r}")


# ── Abstraction ───────────────────────────────────────────────────────────────

class NotificationSender(ABC):
    def __init__(self, channel: NotificationChannel) -> None:
        self._channel = channel

    @abstractmethod
    def notify(self, recipient: str, subject: str, body: str) -> None: ...


class ImmediateSender(NotificationSender):
    """Delivers the moment notify() is called."""

    def notify(self, recipient: str, subject: str, body: str) -> None:
        print(f"  [Immediate via {self._channel.channel_name()}]")
        self._channel.send(recipient, subject, body)


class DigestSender(NotificationSender):
    """Queues messages; flush() batches them into one delivery per recipient."""

    def __init__(self, channel: NotificationChannel) -> None:
        super().__init__(channel)
        self._queue: defaultdict[str, list[tuple[str, str]]] = defaultdict(list)

    def notify(self, recipient: str, subject: str, body: str) -> None:
        self._queue[recipient].append((subject, body))
        print(f"  [Digest queued for {recipient}]  {subject!r}")

    def flush(self) -> None:
        print(f"\n  [DigestSender.flush() via {self._channel.channel_name()}]")
        for recipient, messages in self._queue.items():
            combined = "\n".join(f"• {s}: {b[:50]}" for s, b in messages)
            self._channel.send(
                recipient,
                f"Your daily digest ({len(messages)} updates)",
                combined,
            )
        self._queue.clear()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Bridge: Notification Delivery System ===\n")

print("── Immediate / Email ──")
ImmediateSender(EmailChannel()).notify(
    "alice@example.com",
    "Order Shipped",
    "Your order #4471 has shipped and will arrive by Thursday.",
)

print("\n── Immediate / Slack ──")
ImmediateSender(SlackChannel()).notify(
    "ops-alerts",
    "High CPU Alert",
    "prod-web-03 is at 94% CPU for 10 consecutive minutes.",
)

print("\n── Digest / Email — queue three alerts, then flush ──")
digest = DigestSender(EmailChannel())
digest.notify("bob@example.com", "Comment on PR #88", "Alice left a review.")
digest.notify("bob@example.com", "CI passed on main",  "Build #512 green.")
digest.notify("bob@example.com", "New issue assigned",  "Issue #204 assigned to you.")
digest.flush()

print("\n── Immediate / SMS (new channel — one class, no other changes) ──")
ImmediateSender(SMSChannel()).notify(
    "+14155550199",
    "Payment Failed",
    "Charge of $149.00 to card ending 4242 was declined.",
)

print("\nPolicy and channel vary independently — no class-count explosion.")
