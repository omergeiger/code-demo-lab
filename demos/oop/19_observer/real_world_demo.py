#!/usr/bin/env python3
"""
Observer — define a one-to-many dependency so that when one object changes state,
all dependents are notified automatically.

Real-world scenario: a CI/CD pipeline. When a build transitions state (queued,
running, passed, failed), multiple systems react independently — Slack notifier,
deployment trigger, metrics recorder, email alerter. The Build never imports any
of them; observers are wired up at runtime.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum, auto


class BuildStatus(Enum):
    QUEUED  = auto()
    RUNNING = auto()
    PASSED  = auto()
    FAILED  = auto()


# ── Observer interface ────────────────────────────────────────────────────────

class BuildObserver(ABC):
    @abstractmethod
    def on_build_event(self, build_id: str, branch: str,
                       status: BuildStatus, metadata: dict) -> None: ...


# ── Subject ───────────────────────────────────────────────────────────────────

class Build:
    def __init__(self, build_id: str, branch: str, commit: str) -> None:
        self.build_id = build_id
        self.branch   = branch
        self.commit   = commit
        self.status   = BuildStatus.QUEUED
        self._observers: list[BuildObserver] = []

    def subscribe(self, observer: BuildObserver) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: BuildObserver) -> None:
        self._observers.remove(observer)

    def _set_status(self, status: BuildStatus, **metadata) -> None:
        self.status = status
        for obs in self._observers:
            obs.on_build_event(self.build_id, self.branch, status, metadata)

    def start(self)                  -> None: self._set_status(BuildStatus.RUNNING)
    def pass_(self, duration_s: int) -> None: self._set_status(BuildStatus.PASSED, duration=duration_s)
    def fail(self, reason: str)      -> None: self._set_status(BuildStatus.FAILED, reason=reason)


# ── Concrete observers ────────────────────────────────────────────────────────

class SlackNotifier(BuildObserver):
    def __init__(self, channel: str) -> None:
        self._channel = channel

    def on_build_event(self, build_id, branch, status, metadata) -> None:
        icons = {BuildStatus.RUNNING: "🔄", BuildStatus.PASSED: "✅", BuildStatus.FAILED: "❌"}
        icon  = icons.get(status, "⏳")
        print(f"  [Slack #{self._channel}] {icon} {build_id} on `{branch}` → {status.name}")


class DeploymentTrigger(BuildObserver):
    def on_build_event(self, build_id, branch, status, metadata) -> None:
        if status == BuildStatus.PASSED and branch in ("main", "release"):
            print(f"  [Deploy] Triggering deployment for {build_id} (branch={branch!r})")
        elif status == BuildStatus.FAILED and branch == "main":
            print(f"  [Deploy] main branch failed — deployment gated")


class MetricsRecorder(BuildObserver):
    def __init__(self) -> None:
        self._counts: dict[str, int] = {}

    def on_build_event(self, build_id, branch, status, metadata) -> None:
        self._counts[status.name] = self._counts.get(status.name, 0) + 1
        if status == BuildStatus.PASSED:
            print(f"  [Metrics] duration={metadata.get('duration', '?')}s  "
                  f"cumulative_passed={self._counts['PASSED']}")
        elif status == BuildStatus.FAILED:
            print(f"  [Metrics] failure: {metadata.get('reason', '?')!r}  "
                  f"cumulative_failed={self._counts['FAILED']}")

    def summary(self) -> None:
        print(f"  [Metrics] totals: {self._counts}")


class EmailAlerter(BuildObserver):
    def on_build_event(self, build_id, branch, status, metadata) -> None:
        if status == BuildStatus.FAILED:
            print(f"  [Email] Failure report for {build_id} → team-eng@example.com")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Observer: CI/CD Build Pipeline Events ===\n")

slack   = SlackNotifier("builds")
deploy  = DeploymentTrigger()
metrics = MetricsRecorder()
email   = EmailAlerter()

print("── Feature branch build (passes — no deploy triggered) ──")
b1 = Build("build-001", "feature/login-v2", "abc1234")
b1.subscribe(slack)
b1.subscribe(metrics)
b1.start()
b1.pass_(duration_s=142)

print("\n── main branch build (passes → deploy triggered) ──")
b2 = Build("build-002", "main", "def5678")
for obs in [slack, deploy, metrics, email]:
    b2.subscribe(obs)
b2.start()
b2.pass_(duration_s=98)

print("\n── main branch build (fails → deploy gated, email sent) ──")
b3 = Build("build-003", "main", "bad9999")
for obs in [slack, deploy, metrics, email]:
    b3.subscribe(obs)
b3.start()
b3.fail(reason="test_auth_module: AssertionError at line 42")

print()
metrics.summary()
print("\nBuild never imports Slack, deploy logic, metrics, or email — zero coupling.")
