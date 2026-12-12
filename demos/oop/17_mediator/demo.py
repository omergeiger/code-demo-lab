#!/usr/bin/env python3
"""
Mediator — centralise complex communications between objects so they don't refer to each other.

An air traffic control system. Planes don't talk to each other — they
radio the ATC tower (Mediator). The tower tracks runway state and grants
or denies clearance. Adding a new plane or changing ATC logic doesn't
touch the Plane class at all.
"""

from __future__ import annotations
from abc import ABC, abstractmethod


# ── Mediator interface ────────────────────────────────────────────────────────

class ATCMediator(ABC):
    @abstractmethod
    def request_landing(self, plane: "Plane") -> bool: ...

    @abstractmethod
    def request_takeoff(self, plane: "Plane") -> bool: ...

    @abstractmethod
    def report_landed(self, plane: "Plane") -> None: ...

    @abstractmethod
    def report_airborne(self, plane: "Plane") -> None: ...


# ── Colleague ─────────────────────────────────────────────────────────────────

class Plane:
    def __init__(self, callsign: str, atc: ATCMediator) -> None:
        self.callsign = callsign
        self._atc     = atc
        self._airborne = True

    def land(self) -> None:
        print(f"  {self.callsign}: requesting landing clearance")
        if self._atc.request_landing(self):
            print(f"  {self.callsign}: cleared — touching down")
            self._airborne = False
            self._atc.report_landed(self)
        else:
            print(f"  {self.callsign}: holding pattern — runway busy")

    def take_off(self) -> None:
        print(f"  {self.callsign}: requesting takeoff clearance")
        if self._atc.request_takeoff(self):
            print(f"  {self.callsign}: cleared — climbing out")
            self._airborne = True
            self._atc.report_airborne(self)
        else:
            print(f"  {self.callsign}: hold position — runway blocked")

    @property
    def is_airborne(self) -> bool:
        return self._airborne


# ── Concrete mediator ─────────────────────────────────────────────────────────

class ControlTower(ATCMediator):
    def __init__(self, runways: int = 1) -> None:
        self._total_runways = runways
        self._occupied       = 0
        self._log: list[str] = []

    def _note(self, msg: str) -> None:
        self._log.append(msg)
        print(f"  [ATC] {msg}")

    def request_landing(self, plane: Plane) -> bool:
        if self._occupied < self._total_runways:
            self._occupied += 1
            self._note(f"landing clearance granted to {plane.callsign}  "
                       f"(runways used: {self._occupied}/{self._total_runways})")
            return True
        self._note(f"landing denied for {plane.callsign} — all runways occupied")
        return False

    def request_takeoff(self, plane: Plane) -> bool:
        if self._occupied < self._total_runways:
            self._occupied += 1
            self._note(f"takeoff clearance granted to {plane.callsign}  "
                       f"(runways used: {self._occupied}/{self._total_runways})")
            return True
        self._note(f"takeoff denied for {plane.callsign} — all runways occupied")
        return False

    def report_landed(self, plane: Plane) -> None:
        self._occupied -= 1
        self._note(f"{plane.callsign} vacated runway  "
                   f"(runways used: {self._occupied}/{self._total_runways})")

    def report_airborne(self, plane: Plane) -> None:
        self._occupied -= 1
        self._note(f"{plane.callsign} airborne, runway clear  "
                   f"(runways used: {self._occupied}/{self._total_runways})")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Mediator: Air Traffic Control ===\n")
print("── Single runway airport ──\n")

atc = ControlTower(runways=1)
ba1  = Plane("BA001", atc)
ua2  = Plane("UA202", atc)
dl3  = Plane("DL303", atc)

ba1.land()
print()
ua2.land()     # should be denied — runway busy until BA001 vacates
print()
ba1.take_off() # BA1 was on ground
print()
ua2.land()     # now clear
print()
dl3.take_off() # DL3 starts airborne
print()

print("Planes never know each other's state — they only talk to the tower.")
