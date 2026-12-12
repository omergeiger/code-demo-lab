#!/usr/bin/env python3
"""
Facade — provide a simple interface over a complex subsystem.

A home theater with 5 independent subsystems (Projector, Amplifier, Lights,
BluRayPlayer, StreamingDevice). Without a Facade the client must coordinate
all 5 in the right order. With it: one call.
"""

import time


# ── Subsystems (complex, independent) ────────────────────────────────────────

class Projector:
    def on(self)            -> None: print("  Projector: ON, HDMI input selected")
    def off(self)           -> None: print("  Projector: OFF")
    def widescreen(self)    -> None: print("  Projector: mode → widescreen 16:9")


class Amplifier:
    def on(self)            -> None: print("  Amplifier: ON")
    def off(self)           -> None: print("  Amplifier: OFF")
    def set_volume(self, v) -> None: print(f"  Amplifier: volume → {v}")
    def surround_sound(self)-> None: print("  Amplifier: Dolby Atmos enabled")


class Lights:
    def dim(self, pct)      -> None: print(f"  Lights: dimmed to {pct}%")
    def on(self)            -> None: print("  Lights: full brightness")


class BluRayPlayer:
    def on(self)            -> None: print("  BluRay: ON")
    def off(self)           -> None: print("  BluRay: OFF")
    def play(self, movie)   -> None: print(f"  BluRay: playing '{movie}'")
    def eject(self)         -> None: print("  BluRay: disc ejected")


class StreamingDevice:
    def on(self)            -> None: print("  Streaming: ON, network ready")
    def off(self)           -> None: print("  Streaming: OFF")
    def open_app(self, app) -> None: print(f"  Streaming: opened {app}")


# ── Facade ────────────────────────────────────────────────────────────────────

class HomeTheaterFacade:
    def __init__(self) -> None:
        self._projector = Projector()
        self._amp       = Amplifier()
        self._lights    = Lights()
        self._bluray    = BluRayPlayer()
        self._streaming = StreamingDevice()

    def watch_movie(self, movie: str) -> None:
        print(f"\n[Facade] watch_movie('{movie}')")
        self._lights.dim(10)
        self._projector.on()
        self._projector.widescreen()
        self._amp.on()
        self._amp.surround_sound()
        self._amp.set_volume(7)
        self._bluray.on()
        self._bluray.play(movie)

    def end_movie(self) -> None:
        print("\n[Facade] end_movie()")
        self._bluray.eject()
        self._bluray.off()
        self._amp.off()
        self._projector.off()
        self._lights.on()

    def watch_netflix(self, show: str) -> None:
        print(f"\n[Facade] watch_netflix('{show}')")
        self._lights.dim(20)
        self._projector.on()
        self._projector.widescreen()
        self._amp.on()
        self._amp.set_volume(5)
        self._streaming.on()
        self._streaming.open_app("Netflix")
        print(f"  Streaming: playing '{show}'")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Facade: Home Theater System ===")

theater = HomeTheaterFacade()

theater.watch_movie("Interstellar")
time.sleep(0.1)
theater.end_movie()

theater.watch_netflix("Severance S2")

print("\nWithout Facade: the client calls 10+ subsystem methods in the right order.")
print("With Facade: one method call, subsystems stay independently usable.")
