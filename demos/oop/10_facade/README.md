# Facade

Provides a unified, simplified interface to a set of interfaces in a subsystem.
The demo builds a home theater with 5 independent subsystems. Without Facade the
caller must coordinate 10+ method calls in the right sequence. With it: one call.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: e-commerce checkout
```

No dependencies — pure Python stdlib.

## What to Expect

```
[Facade] watch_movie('Interstellar')
  Lights: dimmed to 10%
  Projector: ON, HDMI input selected
  Amplifier: Dolby Atmos enabled
  Amplifier: volume → 7
  BluRay: playing 'Interstellar'
```

---

## Pattern Background

### The problem

Initialising a home theater requires coordinating Projector, Amplifier, Lights,
BluRayPlayer, and StreamingDevice in a specific order. Without Facade, every caller
must know this sequence — fragile, repetitive, and impossible to update in one place.

### Structure

```
Client
  ↓ calls
HomeTheaterFacade
  .watch_movie()
  .end_movie()
  .watch_netflix()
     │ delegates to
  Projector  Amplifier  Lights  BluRayPlayer  StreamingDevice
```

The subsystems remain independently accessible — the Facade doesn't own them
exclusively. Advanced users can still call `amplifier.set_volume(11)` directly.

### Facade vs Adapter

| | Facade | Adapter |
|--|--|--|
| Purpose | Simplify a complex subsystem | Make incompatible interfaces compatible |
| Interface | New, simpler | Must match an existing target |
| Subsystem changed | No | No |

### When to use

- Complex library initialisation sequences (media players, ML pipelines, cloud SDKs)
- Simplifying a legacy subsystem for new callers
- Providing a "quick start" API alongside the full-featured API
- Layered architectures: Facade = the service layer over the domain layer

### Production notes

- The Facade pattern is pervasive. Every high-level SDK is a facade over lower-level
  primitives: `boto3.client("s3").upload_file()` vs raw HTTP + auth + chunking.
- Don't let the Facade become a god object. If it grows beyond coordination into
  containing business logic, split it.
- A Facade is a natural seam for integration testing — mock the subsystems, test
  the coordination logic in the Facade.
- In web frameworks: Django's ORM is a facade over SQL; `request.user` is a facade
  over session + auth subsystems.
