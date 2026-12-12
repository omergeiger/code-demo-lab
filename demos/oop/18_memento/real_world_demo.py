#!/usr/bin/env python3
"""
Memento — capture and externalise an object's internal state so it can be restored
later, without violating encapsulation.

Real-world scenario: a game checkpoint system. When a player reaches a save
point, the game snapshots their full state (level, position, health, inventory,
quests). On death or quit-and-reload the state is restored exactly — the
SaveManager never inspects the snapshot's contents.
"""
from __future__ import annotations
from dataclasses import dataclass


# ── Memento (opaque snapshot) ─────────────────────────────────────────────────

@dataclass(frozen=True)
class GameSnapshot:
    level:      str
    position:   tuple[float, float]
    health:     int
    inventory:  tuple[str, ...]
    quests:     tuple[str, ...]
    checkpoint: str = ""

    def __str__(self) -> str:
        return (f"[{self.checkpoint or 'auto'}]  "
                f"level={self.level}  pos={self.position}  hp={self.health}  "
                f"items={list(self.inventory)}")


# ── Originator ────────────────────────────────────────────────────────────────

class Player:
    def __init__(self, name: str) -> None:
        self.name      = name
        self.level     = "dungeon_01"
        self.position  = (0.0, 0.0)
        self.health    = 100
        self.inventory: list[str] = []
        self.quests:    list[str] = []

    def save(self, checkpoint: str = "") -> GameSnapshot:
        return GameSnapshot(
            level      = self.level,
            position   = self.position,
            health     = self.health,
            inventory  = tuple(self.inventory),
            quests     = tuple(self.quests),
            checkpoint = checkpoint,
        )

    def restore(self, snapshot: GameSnapshot) -> None:
        self.level     = snapshot.level
        self.position  = snapshot.position
        self.health    = snapshot.health
        self.inventory = list(snapshot.inventory)
        self.quests    = list(snapshot.quests)

    def show(self) -> None:
        print(f"  {self.name}  level={self.level}  pos={self.position}  "
              f"hp={self.health}  items={self.inventory}  quests={self.quests}")


# ── Caretaker ─────────────────────────────────────────────────────────────────

class SaveManager:
    def __init__(self) -> None:
        self._slots: dict[str, GameSnapshot] = {}
        self._auto:  list[GameSnapshot]      = []

    def manual_save(self, player: Player, slot: str) -> None:
        snap = player.save(checkpoint=slot)
        self._slots[slot] = snap
        print(f"  [Save] manual → '{slot}'  {snap}")

    def auto_save(self, player: Player) -> None:
        snap = player.save(checkpoint="autosave")
        self._auto.append(snap)
        print(f"  [Save] autosave #{len(self._auto)}  {snap}")

    def load(self, player: Player, slot: str) -> None:
        snap = self._slots.get(slot)
        if snap is None:
            print(f"  [Save] slot '{slot}' not found")
            return
        player.restore(snap)
        print(f"  [Save] loaded '{slot}'")

    def load_latest_auto(self, player: Player) -> None:
        if not self._auto:
            print("  [Save] no autosaves available")
            return
        snap = self._auto[-1]
        player.restore(snap)
        print(f"  [Save] loaded latest autosave  {snap}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Memento: Game Checkpoint System ===\n")

player = Player("Hero")
saves  = SaveManager()

print("── Starting area ──")
player.show()
saves.manual_save(player, "checkpoint_A")

print("\n── Player collects items and advances ──")
player.position  = (42.5, 18.0)
player.inventory = ["sword", "shield", "health_potion"]
player.quests    = ["defeat_dragon", "rescue_villager"]
player.health    = 85
player.show()
saves.auto_save(player)

print("\n── Reaches boss room — manual save ──")
player.position = (99.0, 99.0)
saves.manual_save(player, "checkpoint_B")

print("\n── Player dies ──")
player.health = 0
player.inventory.clear()
print("  ** Player died! Reloading last autosave... **")

saves.load_latest_auto(player)
player.show()

print("\n── Load checkpoint_A (back to the beginning) ──")
saves.load(player, "checkpoint_A")
player.show()

print("\nSaveManager stores and returns opaque snapshots — it never reads their fields.")
