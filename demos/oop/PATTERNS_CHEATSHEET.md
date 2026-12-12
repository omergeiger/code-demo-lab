# Design Patterns — Quick-Reference Cheat Sheet

One card per pattern: intent, shape, trigger, and a one-liner to jog memory.

---

## Creational

### 01 · Singleton
> **One instance, global access.**

| | |
|---|---|
| **Shape** | Class overrides `__new__`; stores instance in a class variable |
| **Use when** | Config store, connection pool, logger — one shared object is correct by design |
| **Skip when** | You need per-test isolation (use DI instead) |
| **Remember** | *"Module-level objects in Python are already singletons."* |

---

### 02 · Factory Method
> **Let a subclass decide which class to instantiate.**

| | |
|---|---|
| **Shape** | Base class calls `self.create_x()`; each subclass returns a different concrete type |
| **Use when** | A framework knows *when* to create an object but not *which* type |
| **Skip when** | You only have one product type — just use a constructor |
| **Remember** | *"The factory method is the single abstract method the subclass must fill in."* |

---

### 03 · Abstract Factory
> **Create families of related objects without naming their classes.**

| | |
|---|---|
| **Shape** | Factory interface with N `create_X()` methods; one concrete factory per product family |
| **Use when** | You need to swap whole families at once (AWS ↔ GCP, light theme ↔ dark theme) |
| **Skip when** | You only have one product — use Factory Method |
| **Remember** | *"Abstract Factory = Factory Method × N products."* |

---

### 04 · Builder
> **Construct a complex object step by step.**

| | |
|---|---|
| **Shape** | Builder object with setter methods that return `self`; terminal `.build()` returns the product |
| **Use when** | Constructor has many optional parameters or the build order matters |
| **Skip when** | The object has only 2–3 required fields — use a dataclass |
| **Remember** | *"Builder is a fluent API for construction."* |

---

### 05 · Prototype
> **Clone an existing object instead of constructing from scratch.**

| | |
|---|---|
| **Shape** | `.clone()` (or `copy.deepcopy`) on a configured instance |
| **Use when** | Object creation is expensive; you need many similar-but-not-identical instances |
| **Skip when** | Construction is cheap — cloning adds accidental complexity |
| **Remember** | *"Deep copy = safe clone. Shallow copy = shared mutable state hazard."* |

---

## Structural

### 06 · Adapter
> **Make an incompatible interface look like the one you expect.**

| | |
|---|---|
| **Shape** | Adapter wraps the adaptee; implements the target interface by translating calls |
| **Use when** | Integrating a third-party library whose API doesn't match yours |
| **Skip when** | You control both sides — just change one of them |
| **Remember** | *"Adapter = translation layer between two interfaces you can't change simultaneously."* |

---

### 07 · Bridge
> **Separate what something does (abstraction) from how it does it (implementation).**

| | |
|---|---|
| **Shape** | Abstraction holds a reference to an Implementation; both hierarchies grow independently |
| **Use when** | You have M × N class explosion (2 remotes × 3 devices = 6, not 6 subclasses) |
| **Skip when** | Only one dimension varies |
| **Remember** | *"Bridge = composition to prevent M×N inheritance."* |

---

### 08 · Composite
> **Treat individual objects and groups of objects uniformly.**

| | |
|---|---|
| **Shape** | `Component` ABC; `Leaf` implements it directly; `Composite` delegates to a list of `Component` children |
| **Use when** | You have a tree structure (file system, org chart, UI widget hierarchy) |
| **Skip when** | The hierarchy is only one level deep |
| **Remember** | *"If leaf and branch share one interface, it's a Composite."* |

---

### 09 · Decorator
> **Add behaviour to an object at runtime without subclassing.**

| | |
|---|---|
| **Shape** | Decorator wraps a component of the same interface; calls the wrapped object + adds its own logic |
| **Use when** | You want opt-in cross-cutting concerns (auth, logging, retry, caching) stacked at runtime |
| **Skip when** | You only ever want one combination — just subclass |
| **Remember** | *"Each decorator adds one ring; the core stays unchanged."* |

---

### 10 · Facade
> **Provide a simple interface to a complex subsystem.**

| | |
|---|---|
| **Shape** | Facade class aggregates subsystem calls behind a small, clean public API |
| **Use when** | Callers shouldn't need to know about 5 internal services to do one logical operation |
| **Skip when** | Callers legitimately need fine-grained control over subsystem internals |
| **Remember** | *"Facade = one method that orchestrates many."* |

---

### 11 · Flyweight
> **Share common state across many fine-grained objects to save memory.**

| | |
|---|---|
| **Shape** | Intrinsic (shared, immutable) state lives in the flyweight; extrinsic (unique) state is passed in or stored per-instance |
| **Use when** | You create thousands of similar objects and memory is a constraint |
| **Skip when** | Object count is small — premature sharing adds complexity |
| **Remember** | *"Flyweight = shared read-only core + per-instance variable data."* |

---

### 12 · Proxy
> **Control access to an object through a stand-in.**

| | |
|---|---|
| **Shape** | Proxy implements the same interface as the real subject; delegates calls, adding access control, caching, or lazy init |
| **Use when** | You need to intercept calls transparently (cache, auth check, remote call, lazy load) |
| **Skip when** | You just need composition — the proxy interface requirement adds boilerplate for no gain |
| **Remember** | *"Same interface as the real thing — callers can't tell the difference."* |

---

## Behavioral

### 13 · Chain of Responsibility
> **Pass a request along a chain until something handles it.**

| | |
|---|---|
| **Shape** | Each handler has a `set_next()` link; `handle()` either processes or forwards |
| **Use when** | Multiple handlers might handle a request; which one depends on runtime data |
| **Skip when** | There's always exactly one handler — use a simple if/else |
| **Remember** | *"Each node says 'mine or pass up.'"* |

---

### 14 · Command
> **Encapsulate a request as an object.**

| | |
|---|---|
| **Shape** | `Command` ABC with `execute()` (and optionally `undo()`); an `Invoker` queues and runs them |
| **Use when** | You need undo/redo, queuing, scheduling, or audit logging of operations |
| **Skip when** | You just need a function call — wrapping it in a class is over-engineering |
| **Remember** | *"Command turns a verb into a noun you can store and replay."* |

---

### 15 · Interpreter
> **Represent a grammar and interpret sentences in a language.**

| | |
|---|---|
| **Shape** | One class per grammar rule; each has an `interpret(context)` method; parser builds the AST |
| **Use when** | You need a custom, safe mini-language (rule engine, filter DSL, config expressions) |
| **Skip when** | The language is complex — use a proper parser library (lark, pyparsing) |
| **Remember** | *"Each node in the AST knows how to evaluate itself."* |

---

### 16 · Iterator
> **Traverse a collection without knowing its internal structure.**

| | |
|---|---|
| **Shape** | Implement `__iter__` / `__next__`; raise `StopIteration` when exhausted |
| **Use when** | Traversal logic is non-trivial (pagination, lazy loading, tree walk) and should be hidden |
| **Skip when** | A list comprehension or generator expression does the job |
| **Remember** | *"Iterator hides 'how to get the next one' behind a uniform protocol."* |

---

### 17 · Mediator
> **Centralise complex communication between many objects.**

| | |
|---|---|
| **Shape** | Each component holds a reference to the mediator only; mediator routes events between components |
| **Use when** | N components all need to react to each other's changes (N² couplings → 1 hub) |
| **Skip when** | Only 2 objects communicate — just let them reference each other |
| **Remember** | *"Mediator = air-traffic control; no plane talks directly to another plane."* |

---

### 18 · Memento
> **Capture an object's state so it can be restored later, without breaking encapsulation.**

| | |
|---|---|
| **Shape** | `Originator.save()` → opaque `Memento`; `Originator.restore(memento)` rewinds |
| **Use when** | You need undo, snapshots, or save points |
| **Skip when** | The state is trivially serialisable and you own both sides — just use `copy.deepcopy` |
| **Remember** | *"Memento = snapshot token; the originator is the only one who knows what's inside."* |

---

### 19 · Observer
> **Notify dependents automatically when an object changes state.**

| | |
|---|---|
| **Shape** | Subject holds a list of observers; calls `notify()` on each after state changes |
| **Use when** | Multiple unrelated components must react to the same event; you want zero coupling |
| **Skip when** | There's only one listener — just call it directly |
| **Remember** | *"Subject never imports its observers — they subscribe from the outside."* |

---

### 20 · State
> **Let an object change its behaviour when its internal state changes.**

| | |
|---|---|
| **Shape** | Each state is a class implementing a common interface; context delegates all behaviour to current state |
| **Use when** | An object has complex conditional behaviour that depends on its current state, and states are well-defined |
| **Skip when** | There are only 2–3 states and transitions are simple — an enum + a few ifs is cleaner |
| **Remember** | *"Instead of if/elif chains inside the context, move each branch into its own state class."* |

---

### 21 · Strategy
> **Make a family of algorithms interchangeable.**

| | |
|---|---|
| **Shape** | Strategy ABC; context holds a strategy reference and calls it; strategies are swapped at runtime |
| **Use when** | You have multiple ways to do the same thing and want to switch between them dynamically |
| **Skip when** | You have only one algorithm or the variation is better handled with a simple parameter |
| **Remember** | *"Strategy = plug-in algorithm slot."* |

---

### 22 · Template Method
> **Define the skeleton of an algorithm; let subclasses fill in the steps.**

| | |
|---|---|
| **Shape** | Base class has a final `run()` that calls abstract `_step_a()`, `_step_b()`…; subclasses override only the variable steps |
| **Use when** | The overall sequence is fixed but individual steps vary by subclass |
| **Skip when** | You need to vary the sequence itself, not just the steps — use Strategy instead |
| **Remember** | *"Template Method = Hollywood Principle: 'don't call us, we'll call you.'"* |

---

### 23 · Visitor
> **Add new operations to an object structure without modifying its classes.**

| | |
|---|---|
| **Shape** | Each element has `accept(visitor)`; each visitor has `visit_X()` for every element type |
| **Use when** | You have a stable set of element classes but want to keep adding new operations on them |
| **Skip when** | The element classes change often — every new element type requires touching all visitors |
| **Remember** | *"Visitor = double dispatch: the right `visit_X` is chosen by both the visitor type and the element type."* |

---

## Pattern Selection Map

```
Need to control object creation?
  └─ One instance ever          → Singleton
  └─ Subclass picks type        → Factory Method
  └─ Swap whole family          → Abstract Factory
  └─ Complex optional params    → Builder
  └─ Cheap copies of configured objects → Prototype

Need to compose or connect objects?
  └─ Incompatible interfaces    → Adapter
  └─ M × N class explosion      → Bridge
  └─ Tree / part-whole hierarchy → Composite
  └─ Stack cross-cutting rings  → Decorator
  └─ Simplify a messy subsystem → Facade
  └─ 1000s of similar objects   → Flyweight
  └─ Transparent access control → Proxy

Need to manage behaviour or communication?
  └─ First handler wins         → Chain of Responsibility
  └─ Undo / queue / audit       → Command
  └─ Custom mini-language       → Interpreter
  └─ Hide traversal complexity  → Iterator
  └─ N² coupling → 1 hub        → Mediator
  └─ Undo / save points         → Memento
  └─ React to state changes     → Observer
  └─ Object changes personality → State
  └─ Swap algorithm at runtime  → Strategy
  └─ Fixed sequence, vary steps → Template Method
  └─ New ops, stable elements   → Visitor
```
