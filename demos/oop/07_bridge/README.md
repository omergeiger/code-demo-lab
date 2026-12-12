# Bridge

Decouples an abstraction from its implementation so that both can vary independently.
The demo separates RemoteControl (abstraction) from Device (implementation) — TV and
Radio. Without Bridge, 2 remotes × 2 devices = 4 classes; with Bridge it's 2 + 2 = 4
but adding a third device or remote is one new class, not multiplying.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: notification delivery system
```

No dependencies — pure Python stdlib.

## What to Expect

```
── BasicRemote + TV ──
  TV: power ON
  TV: volume → 40
  TV: channel → 2

── AdvancedRemote + Radio ──
  Radio: power ON
  Radio: 101.1 MHz
  Radio: volume → 60
  Radio: volume → 0
```

---

## Pattern Background

### The problem

Without Bridge, adding a `SmartRemote` for both `TV` and `Radio` requires
`SmartTVRemote` and `SmartRadioRemote`. Every new device multiplies the remote
count; every new remote multiplies the device count.

### Class explosion without Bridge

```
          TV        Radio     Projector
Basic     BasicTV   BasicRadio BasicProjector
Advanced  AdvTV     AdvRadio   AdvProjector
Smart     SmartTV   SmartRadio SmartProjector
```
3 × 3 = 9 classes. Add one row or column → 3 new classes every time.

### Structure with Bridge

```
RemoteControl (abstraction)     Device (implementation)
  ._device ─────────────────→   .enable()
  .toggle_power()               .disable()
  .volume_up()                  .set_volume()
  .channel_up()                 .set_channel()
       │                             │
AdvancedRemote              TV    Radio    Projector
  .mute()
  .set_channel()
```

3 remotes + 3 devices = 6 classes. Any combination works at runtime.

### Composition over inheritance

The bridge is the `_device` reference held by the abstraction — a simple
object composition. `RemoteControl.__init__` accepts any `Device`, so the
connection is made at runtime, not compile time.

### When to use

- Multiple orthogonal dimensions that must vary independently
- Switching implementations at runtime (e.g. swap a real device for a mock)
- Platform-specific implementations behind a platform-neutral abstraction

### Production notes

- In Python, the Bridge is often implicit: any class that takes an interface as a
  constructor argument and delegates to it is using Bridge.
- Dependency injection frameworks wire up Bridge automatically — the abstraction
  declares what it needs; the container provides the implementation.
- Good example in the stdlib: `logging.Handler` (abstraction) + various backends
  (StreamHandler, FileHandler, SocketHandler) — the Logger bridges to its handlers.
