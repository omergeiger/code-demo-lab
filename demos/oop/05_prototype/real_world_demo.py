#!/usr/bin/env python3
"""
Prototype — create new objects by cloning an existing one.

Real-world scenario: an ML experimentation framework uses a base training
configuration (architecture, optimiser settings, data pipeline). Rather than
rebuilding from scratch for each experiment run, researchers clone the baseline
and adjust a single hyperparameter. The demo shows why deep copy matters when
the config contains mutable structures (layer sizes, augmentation pipeline).
"""

import copy
import time
from dataclasses import dataclass, field


class Prototype:
    def clone(self):
        return copy.deepcopy(self)

    def shallow_clone(self):
        return copy.copy(self)


@dataclass
class TrainingConfig(Prototype):
    experiment_name: str = "baseline"
    model_arch: str = "resnet50"
    learning_rate: float = 1e-3
    batch_size: int = 64
    epochs: int = 30
    optimizer: str = "adam"
    layer_sizes: list[int] = field(default_factory=lambda: [512, 256, 128])
    augmentations: list[str] = field(default_factory=lambda: ["flip", "crop"])
    metadata: dict = field(default_factory=lambda: {"author": "team-ml", "version": 1})

    def __post_init__(self) -> None:
        print(f"  [TrainingConfig] Building '{self.experiment_name}'"
              " — loading defaults, validating schema...")
        time.sleep(0.2)   # simulate remote schema validation

    def summary(self) -> str:
        augs = ", ".join(self.augmentations)
        return (
            f"  experiment   : {self.experiment_name}\n"
            f"  arch         : {self.model_arch}\n"
            f"  lr / batch   : {self.learning_rate}  /  {self.batch_size}\n"
            f"  epochs       : {self.epochs}\n"
            f"  optimizer    : {self.optimizer}\n"
            f"  layer_sizes  : {self.layer_sizes}\n"
            f"  augmentations: {augs}\n"
            f"  metadata     : {self.metadata}"
        )


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Prototype: ML Experiment Config ===\n")

print("Building baseline config (slow — schema validation):")
baseline = TrainingConfig()
print(f"\nBaseline:\n{baseline.summary()}\n")

# ── Deep clone: experiment 1 — tune learning rate ────────────────────────────

print("Cloning for lr_sweep experiment (fast):")
t0 = time.perf_counter()
exp1 = baseline.clone()
print(f"  cloned in {(time.perf_counter() - t0)*1000:.1f} ms")

exp1.experiment_name = "lr_sweep_1e-4"
exp1.learning_rate = 1e-4
exp1.layer_sizes.append(64)       # extend head architecture
exp1.metadata["version"] = 2

print(f"\nExperiment 1 (modified):\n{exp1.summary()}\n")
print(f"Baseline (unchanged by deep clone):\n{baseline.summary()}\n")

# ── Shallow clone hazard ──────────────────────────────────────────────────────

print("─" * 55)
print("Shallow clone hazard — mutable fields are shared:\n")
shallow = baseline.shallow_clone()
shallow.augmentations.append("rotation")

print(f"  baseline.augmentations : {baseline.augmentations}")
print(f"  shallow.augmentations  : {shallow.augmentations}")
print("\n  'rotation' leaked into baseline — always use deep clone for experiment configs.")
