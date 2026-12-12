#!/usr/bin/env python3
"""
Mediator — centralise complex communications so objects don't refer to each other.

Real-world scenario: a smart home controller. When the front-door motion sensor
fires, it must coordinate the thermostat, lights, and security panel. Devices
publish events to the SmartHub (Mediator) which applies automation rules.
No device holds a reference to any other device.
"""
from __future__ import annotations
from abc import ABC, abstractmethod


# ── Mediator interface ────────────────────────────────────────────────────────

class SmartHub(ABC):
    @abstractmethod
    def notify(self, sender: "Device", event: str, data: dict) -> None: ...


# ── Device base (Colleague) ───────────────────────────────────────────────────

class Device:
    def __init__(self, name: str, hub: SmartHub) -> None:
        self.name = name
        self._hub = hub

    def _emit(self, event: str, data: dict | None = None) -> None:
        self._hub.notify(self, event, data or {})


# ── Concrete devices ──────────────────────────────────────────────────────────

class MotionSensor(Device):
    def detect(self, person: str) -> None:
        print(f"  [{self.name}] motion detected  person={person!r}")
        self._emit("motion_detected", {"person": person})

    def clear(self, idle_minutes: int) -> None:
        print(f"  [{self.name}] no motion for {idle_minutes} min")
        self._emit("no_motion", {"minutes": idle_minutes})


class Thermostat(Device):
    def set_temperature(self, temp: float) -> None:
        print(f"  [{self.name}] → {temp}°C")

    def away_mode(self) -> None:
        print(f"  [{self.name}] away mode → 16°C")


class SmartLights(Device):
    def on(self, brightness: int = 100) -> None:
        print(f"  [{self.name}] ON  brightness={brightness}%")

    def off(self) -> None:
        print(f"  [{self.name}] OFF")


class SecurityPanel(Device):
    def disarm(self, person: str) -> None:
        print(f"  [{self.name}] disarmed for {person!r}")

    def arm(self) -> None:
        print(f"  [{self.name}] armed")


# ── Concrete mediator ─────────────────────────────────────────────────────────

class HomeAutomationHub(SmartHub):
    def __init__(self) -> None:
        self.thermostat = Thermostat("Thermostat", self)
        self.lights     = SmartLights("Lights",    self)
        self.security   = SecurityPanel("Security", self)

    def notify(self, sender: Device, event: str, data: dict) -> None:
        print(f"\n  [Hub] event={event!r}  from={sender.name}")
        if event == "motion_detected":
            person = data.get("person", "someone")
            self.security.disarm(person)
            self.thermostat.set_temperature(21.0)
            self.lights.on(brightness=80)

        elif event == "no_motion" and data.get("minutes", 0) >= 30:
            self.lights.off()
            self.thermostat.away_mode()
            self.security.arm()


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Mediator: Smart Home Automation Hub ===\n")

hub    = HomeAutomationHub()
sensor = MotionSensor("Front Door Sensor", hub)

print("── Alice arrives home ──")
sensor.detect("Alice")

print("\n── No motion for 45 minutes ──")
sensor.clear(45)

print("\nDevices never hold references to each other — all coordination is in the Hub.")
print("Adding a new device requires one new class and a small update to notify().")
