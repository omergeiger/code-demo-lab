# State

Allows an object to alter its behaviour when its internal state changes — the object
appears to change its class. The demo is a vending machine with four states
(Idle, HasMoney, Dispensing, OutOfStock), each implemented as its own class.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: e-commerce order lifecycle
```

No dependencies — pure Python stdlib.

## What to Expect

```
── Normal purchase ──
  [Machine] IdleState → HasMoneyState
  HasMoney: selected 'Cola' ($1.50). Dispensing...
  [Machine] HasMoneyState → DispensingState
  ✅ Dispensing 'Cola'!
  [Machine] DispensingState → IdleState

── Cancel transaction ──
  [Machine] IdleState → HasMoneyState
  Cancelled. Refunding $2.00.
  [Machine] HasMoneyState → IdleState
```

---

## Pattern Background

### The problem

Without State, `VendingMachine.insert_coin()` looks like:

```python
def insert_coin(self, amount):
    if self._state == "idle":
        ...
    elif self._state == "has_money":
        ...
    elif self._state == "dispensing":
        ...
```

Every method duplicates the `if/elif` chain. Adding a new state (e.g. `Maintenance`)
requires editing every method. The class becomes a tangle of conditionals.

### Structure

```
VendingState (abstract)
  .insert_coin(amount)
  .select_item(item)
  .dispense()
  .cancel()
     │
  IdleState  HasMoneyState  DispensingState  OutOfStockState

VendingMachine (Context)
  .state: VendingState      ← current state
  .transition(new_state)    ← changes current state
  .insert_coin() → self.state.insert_coin()   ← delegates all actions
```

Each state class handles all four actions. Invalid actions in a given state
print a message and do nothing — no exceptions needed.

### State transitions

```
                 insert_coin
Idle ──────────────────────────→ HasMoney
 ↑                                  │  │
 │ ← cancel (refund)                │  │ select valid item
 │                                  │  ↓
 └───────────── Idle ←── Dispensing ←──┘
                 ↑
                 │ (if stock remains)
                 └── OutOfStock (if empty)
```

### State vs Strategy

| | State | Strategy |
|--|--|--|
| Who changes it | The object itself (transitions) | The client (injects strategy) |
| Awareness | States may know each other | Strategies are independent |
| Purpose | Model lifecycle/workflow | Select an algorithm |

### When to use

- Finite state machines (traffic lights, vending machines, order workflows)
- Connection lifecycle (Connecting → Connected → Disconnecting → Closed)
- Document workflows (Draft → Review → Published → Archived)
- Game characters (Idle → Walking → Running → Attacking)

### Production notes

- For simple FSMs, a `dict` of `{state: {event: next_state}}` is often enough.
- Libraries like `transitions` (Python) or XState (JS) handle complex FSMs with
  guards, actions, and hierarchical states.
- State pattern is preferred over the dict approach when states have complex
  behaviour beyond just transitioning.
