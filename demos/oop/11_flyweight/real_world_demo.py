#!/usr/bin/env python3
"""
Flyweight — share intrinsic state to support large numbers of fine-grained objects.

Real-world scenario: a 2D game engine renders thousands of particles each frame
(sparks, smoke, rain, debris). Each particle type has intrinsic state (texture,
color, blend mode) shared across all instances, and extrinsic state (position,
velocity, lifetime) unique per particle.

Without Flyweight: 50,000 Particle objects each storing a full texture descriptor.
With Flyweight: 50,000 Particle objects sharing only 4 ParticleType objects.
"""
import sys
import random
from dataclasses import dataclass


# ── Flyweight (shared intrinsic state) ───────────────────────────────────────

@dataclass(frozen=True)
class ParticleType:
    """Immutable, shared. Represents a loaded texture with render properties."""
    name:        str
    texture:     str
    color:       str
    blend_mode:  str
    sprite_size: tuple[int, int]

    def render_hint(self) -> str:
        return (f"{self.name:<8} tex={self.texture}  color={self.color}  "
                f"blend={self.blend_mode}  size={self.sprite_size}")


# ── Flyweight factory ─────────────────────────────────────────────────────────

class ParticleFactory:
    _pool: dict[str, ParticleType] = {}

    @classmethod
    def get(cls, name: str, texture: str, color: str,
            blend_mode: str, sprite_size: tuple[int, int]) -> ParticleType:
        if name not in cls._pool:
            cls._pool[name] = ParticleType(name, texture, color, blend_mode, sprite_size)
            print(f"  [ParticleFactory] loaded: {cls._pool[name].render_hint()}")
        return cls._pool[name]

    @classmethod
    def pool_size(cls) -> int:
        return len(cls._pool)


# ── Context (unique extrinsic state + reference to flyweight) ─────────────────

@dataclass
class Particle:
    x:        float
    y:        float
    vel_x:    float
    vel_y:    float
    lifetime: float
    ptype:    ParticleType   # shared reference — NOT a copy


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Flyweight: Game Particle System ===\n")

random.seed(42)

spark  = ParticleFactory.get("spark",  "spark.png",  "#FFAA00", "additive", (4,  4))
smoke  = ParticleFactory.get("smoke",  "smoke.png",  "#888888", "alpha",    (16, 16))
rain   = ParticleFactory.get("rain",   "rain.png",   "#AACCFF", "alpha",    (2,  8))
debris = ParticleFactory.get("debris", "debris.png", "#996633", "normal",   (6,  6))
print(f"\nParticle types in pool: {ParticleFactory.pool_size()}\n")

NUM_PARTICLES = 50_000
types_cycle   = [spark, spark, spark, smoke, rain, debris]

print(f"Spawning {NUM_PARTICLES:,} particles...")
particles = [
    Particle(
        x        = random.uniform(0, 1920),
        y        = random.uniform(0, 1080),
        vel_x    = random.uniform(-5, 5),
        vel_y    = random.uniform(-10, 0),
        lifetime = random.uniform(0.1, 2.0),
        ptype    = types_cycle[i % len(types_cycle)],
    )
    for i in range(NUM_PARTICLES)
]

type_obj_size = sys.getsizeof(spark)
particle_size = sys.getsizeof(particles[0])
with_flyweight    = NUM_PARTICLES * particle_size + ParticleFactory.pool_size() * type_obj_size
without_flyweight = NUM_PARTICLES * (particle_size + type_obj_size)

print(f"Particle types in pool (unchanged): {ParticleFactory.pool_size()}")
print(f"\nEstimated memory for {NUM_PARTICLES:,} particles:")
print(f"  Without Flyweight : ~{without_flyweight / 1024**2:.1f} MB  "
      f"({NUM_PARTICLES:,} ParticleType copies)")
print(f"  With    Flyweight : ~{with_flyweight / 1024**2:.1f} MB  "
      f"({ParticleFactory.pool_size()} shared objects)")
print(f"  Saving            : ~{(without_flyweight - with_flyweight) / 1024**2:.1f} MB")
print(f"\n{ParticleFactory.pool_size()} shared types serve all {NUM_PARTICLES:,} particles.")
