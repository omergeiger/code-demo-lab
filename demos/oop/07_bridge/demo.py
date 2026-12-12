#!/usr/bin/env python3
"""
Bridge — decouple an abstraction from its implementation so both can vary independently.

Abstraction: RemoteControl (Basic / Advanced)
Implementation: Device (TV / Radio)

Without Bridge you'd need BasicTVRemote, BasicRadioRemote, AdvancedTVRemote,
AdvancedRadioRemote — 4 classes for 2×2. With Bridge: 2 + 2 = 4 classes,
but adding a new device or remote doesn't multiply the class count.
"""

from abc import ABC, abstractmethod


# ── Implementation interface ──────────────────────────────────────────────────

class Device(ABC):
    @abstractmethod
    def is_enabled(self) -> bool: ...

    @abstractmethod
    def enable(self) -> None: ...

    @abstractmethod
    def disable(self) -> None: ...

    @abstractmethod
    def get_volume(self) -> int: ...

    @abstractmethod
    def set_volume(self, volume: int) -> None: ...

    @abstractmethod
    def get_channel(self) -> int: ...

    @abstractmethod
    def set_channel(self, channel: int) -> None: ...

    @abstractmethod
    def name(self) -> str: ...


# ── Concrete implementations ──────────────────────────────────────────────────

class TV(Device):
    def __init__(self) -> None:
        self._on = False
        self._volume = 30
        self._channel = 1

    def name(self) -> str:        return "TV"
    def is_enabled(self) -> bool: return self._on
    def enable(self) -> None:     self._on = True;  print("    TV: power ON")
    def disable(self) -> None:    self._on = False; print("    TV: power OFF")
    def get_volume(self) -> int:  return self._volume
    def set_volume(self, v: int) -> None:
        self._volume = max(0, min(100, v))
        print(f"    TV: volume → {self._volume}")
    def get_channel(self) -> int: return self._channel
    def set_channel(self, c: int) -> None:
        self._channel = c
        print(f"    TV: channel → {self._channel}")


class Radio(Device):
    def __init__(self) -> None:
        self._on = False
        self._volume = 50
        self._channel = 88   # FM frequency × 10

    def name(self) -> str:        return "Radio"
    def is_enabled(self) -> bool: return self._on
    def enable(self) -> None:     self._on = True;  print("    Radio: power ON")
    def disable(self) -> None:    self._on = False; print("    Radio: power OFF")
    def get_volume(self) -> int:  return self._volume
    def set_volume(self, v: int) -> None:
        self._volume = max(0, min(100, v))
        print(f"    Radio: volume → {self._volume}")
    def get_channel(self) -> int: return self._channel
    def set_channel(self, c: int) -> None:
        self._channel = c
        print(f"    Radio: {c / 10:.1f} MHz")


# ── Abstraction ───────────────────────────────────────────────────────────────

class RemoteControl:
    def __init__(self, device: Device) -> None:
        self._device = device

    def toggle_power(self) -> None:
        if self._device.is_enabled():
            self._device.disable()
        else:
            self._device.enable()

    def volume_up(self) -> None:
        self._device.set_volume(self._device.get_volume() + 10)

    def volume_down(self) -> None:
        self._device.set_volume(self._device.get_volume() - 10)

    def channel_up(self) -> None:
        self._device.set_channel(self._device.get_channel() + 1)


class AdvancedRemote(RemoteControl):
    """Extends the abstraction — mute and direct channel set."""

    def mute(self) -> None:
        self._device.set_volume(0)

    def set_channel(self, channel: int) -> None:
        self._device.set_channel(channel)


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Bridge: Remote Controls × Devices ===\n")

print("── BasicRemote + TV ──")
tv = TV()
remote = RemoteControl(tv)
remote.toggle_power()
remote.volume_up()
remote.channel_up()
remote.channel_up()

print("\n── AdvancedRemote + Radio ──")
radio = Radio()
adv = AdvancedRemote(radio)
adv.toggle_power()
adv.set_channel(1011)   # 101.1 MHz
adv.volume_up()
adv.mute()

print("\nAdding a Projector device or a SmartRemote abstraction")
print("requires one new class each — not a 3×3 matrix of combinations.")
