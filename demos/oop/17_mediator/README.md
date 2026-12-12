# Mediator

Defines an object that encapsulates how a set of objects interact. Mediator promotes
loose coupling by keeping objects from referring to each other explicitly.
The demo is an air traffic control system: planes radio the tower, the tower decides
who gets runway clearance — planes never communicate with each other.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: smart home automation hub
```

No dependencies — pure Python stdlib.

## What to Expect

```
── Single runway airport ──

  BA001: requesting landing clearance
  [ATC] landing clearance granted to BA001  (runways used: 1/1)
  BA001: cleared — touching down
  [ATC] BA001 vacated runway  (runways used: 0/1)

  UA202: requesting landing clearance
  [ATC] landing clearance granted to UA202  (runways used: 1/1)
  UA202: cleared — touching down
  [ATC] UA202 vacated runway  (runways used: 0/1)
  ...
```

---

## Pattern Background

### The problem

Without Mediator, planes coordinate directly. Plane A asks Plane B "are you on the
runway?" — tight coupling. Adding a third plane means every plane must know about it.
N planes → N² relationships.

### With Mediator

```
Without Mediator:         With Mediator:
  A ←→ B                   A → ATC ← B
  A ←→ C                   A → ATC ← C
  B ←→ C                   B → ATC ← C
  3 planes = 3 edges        3 planes = 3 edges to ATC only
```

The tower centralises communication. Adding a new plane means one new connection
to the tower — not connections to every existing plane.

### Structure

```
ATCMediator (abstract)
  .request_landing(plane)
  .request_takeoff(plane)
  .report_landed(plane)
  .report_airborne(plane)

Plane (colleague)
  ._atc: ATCMediator   ← only reference needed
  .land()   → calls _atc.request_landing()
  .take_off()

ControlTower (concrete mediator)
  ._occupied: int
  tracks runway state, grants or denies clearance
```

### Mediator vs Observer

| | Mediator | Observer |
|--|--|--|
| Communication | Bidirectional hub | One-to-many push |
| Coupling | Colleagues know the Mediator | Subjects don't know observers |
| Complexity | Higher (hub logic) | Lower |
| Use case | Complex N-to-N interactions | Event broadcasting |

### When to use

- Chat room: users → server → users (each user is a colleague)
- Form validation: field changes → mediator validates and updates others
- Air traffic control, hospital resource allocation
- GUI dialogs with interdependent controls

### Production notes

- Message brokers (RabbitMQ, Kafka, Redis Pub/Sub) are Mediators at the
  infrastructure level — services publish without knowing who subscribes.
- Django's `signals` system is a lightweight Mediator: senders fire `post_save`,
  receivers handle it without knowing each other.
- The risk with Mediator: the hub becomes a god object. Keep it focused on
  coordination, not business logic.
