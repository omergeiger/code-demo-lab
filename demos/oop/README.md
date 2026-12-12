# OOP Design Patterns — Demo Suite

This section contains **23 self-contained Python demos**, one for each Gang of Four (GoF)
design pattern. Each demo directory holds two runnable scripts and a README:

| File | Purpose |
|------|---------|
| `demo.py` | Minimal, playful learning demo — focuses on the structural mechanics |
| `real_world_demo.py` | Professional scenario — shows the pattern solving a realistic engineering problem |
| `README.md` | Pattern background, when to use, production notes |

No demo has external dependencies beyond the Python stdlib.

---

## How to Run Any Demo

```bash
python demos/oop/<NN>_<pattern>/demo.py
python demos/oop/<NN>_<pattern>/real_world_demo.py
```

**Study aids:** [PATTERNS_CHEATSHEET.md](PATTERNS_CHEATSHEET.md) (one page, all 23), [quiz.html](quiz.html) (30 questions, open in a browser), and infographics per category, generated with Google Gemini: [creational 1-5](1-5-Gemini-creational.png), [structural 6-10](6-10-Gemini-structural.png), [structural 11-12](11-12-Gemini-structural.png), [behavioral 13-17](13-17-Gemini-behavioral.png), [behavioral 18-23](18-23-Gemini-behavioral.png).

---

## Pattern Catalogue

Patterns are grouped by the standard GoF categories. The **Real-world scenario** column
describes the `real_world_demo.py` script for that demo.

### Creational Patterns
*Control how objects are created.*

| # | Pattern | Real-World Scenario |
|---|---------|-------------------|
| 01 | [Singleton](#01-singleton) | Application configuration manager — one shared config object reads env vars once and is accessed by every module |
| 02 | [Factory Method](#02-factory-method) | Sales report exporter — a factory method per subclass produces the right formatter (CSV, JSON, HTML) without the caller knowing the type |
| 03 | [Abstract Factory](#03-abstract-factory) | Cloud infrastructure provisioner — an AWS or GCP factory creates matching compute, storage, and database resources from one `provision_stack()` call |
| 04 | [Builder](#04-builder) | HTTP API request builder — a fluent builder assembles requests with auth headers, retry policies, query params, and JSON bodies step by step |
| 05 | [Prototype](#05-prototype) | ML experiment config — deep-clone a trained baseline config in milliseconds instead of re-running expensive `__post_init__` setup |

### Structural Patterns
*Compose objects and classes into larger structures.*

| # | Pattern | Real-World Scenario |
|---|---------|-------------------|
| 06 | [Adapter](#06-adapter) | Analytics provider adapter — a unified `Analytics` interface wraps incompatible Mixpanel and Amplitude SDKs; product code never sees vendor APIs |
| 07 | [Bridge](#07-bridge) | Notification delivery system — `ImmediateSender` / `DigestSender` (abstraction) × `EmailChannel` / `SlackChannel` / `SMSChannel` (implementation) vary independently |
| 08 | [Composite](#08-composite) | Organisation chart — `Employee` leaves and `OrgUnit` composites share one `OrgNode` interface; headcount and budget roll up the tree identically |
| 09 | [Decorator](#09-decorator) | HTTP client middleware stack — `AuthDecorator`, `RetryDecorator`, and `LoggingDecorator` wrap a real HTTP client; each adds one concern without touching the others |
| 10 | [Facade](#10-facade) | E-commerce checkout — a single `CheckoutFacade.place_order()` call coordinates inventory, payment gateway, shipping calculator, order repository, and notifications |
| 11 | [Flyweight](#11-flyweight) | Game particle system — 50,000 particles share 4 `ParticleType` objects (texture, colour, blend mode); only per-particle position and velocity are stored per instance |
| 12 | [Proxy](#12-proxy) | Database read-cache proxy — `CachingQueryProxy` sits in front of a slow `PostgreSQLConnection`, caches SELECT results, and invalidates on writes |

### Behavioral Patterns
*Manage communication and responsibility between objects.*

| # | Pattern | Real-World Scenario |
|---|---------|-------------------|
| 13 | [Chain of Responsibility](#13-chain-of-responsibility) | Corporate expense approval — a `TeamLead → Manager → Director → CFO` chain; each handler approves or passes up based on the request amount |
| 14 | [Command](#14-command) | Database migration runner — each migration is a `Command` with `up()` / `down()`; the runner applies migrations in order and rolls back N steps on demand |
| 15 | [Interpreter](#15-interpreter) | Product filter DSL — `Comparison`, `AndExpr`, `OrExpr`, `NotExpr` nodes compose into a tree that filters a product catalogue without `eval()` |
| 16 | [Iterator](#16-iterator) | Paginated REST API — `PaginatedUserIterator` hides cursor management; callers use a plain `for user in iterator` loop regardless of how many pages exist |
| 17 | [Mediator](#17-mediator) | Smart home automation hub — `MotionSensor`, `Thermostat`, `SmartLights`, and `SecurityPanel` emit events to a central hub; no device holds a reference to another |
| 18 | [Memento](#18-memento) | Game checkpoint system — `Player.save()` produces immutable `GameSnapshot` mementos; `SaveManager` stores named slots and auto-saves; restore rewinds state exactly |
| 19 | [Observer](#19-observer) | CI/CD build pipeline — when a build transitions state (running / passed / failed), `SlackNotifier`, `DeploymentTrigger`, `MetricsRecorder`, and `EmailAlerter` all react independently |
| 20 | [State](#20-state) | E-commerce order lifecycle — `Draft → Confirmed → Shipped → Delivered` with `Cancelled` and `Returned` branches; each state class enforces its own legal transitions |
| 21 | [Strategy](#21-strategy) | Shipping cost calculator — `StandardPost`, `ExpressCarrier`, `OvernightDelivery`, `FreeShipping` are swappable strategies; the checkout engine calls `.calculate()` without knowing the formula |
| 22 | [Template Method](#22-template-method) | ETL pipeline — `ETLJob.run()` is the fixed skeleton (`connect → extract → validate → transform → load → disconnect`); `CsvFileETL` and `ApiETL` only override the source-specific steps |
| 23 | [Visitor](#23-visitor) | Invoice document processor — `TotalCalculator`, `TaxBreakdown`, and `AuditLogger` operate on the same `Invoice` node tree without modifying any node class |

---

## Pattern Details

### 01 Singleton

**Intent:** Guarantee a class has exactly one instance and provide a global access point.

The learning demo (`demo.py`) shows a thread-safe `Logger` shared across threads.
The real-world demo (`real_world_demo.py`) shows an `AppConfig` singleton that reads
environment variables once at startup and is imported by multiple modules — database,
cache, and checkout — all of which receive the same object.

Key mechanics: `__new__` override + `threading.Lock` to prevent a race between two
threads both seeing `_instance is None`.

---

### 02 Factory Method

**Intent:** Define an interface for creating an object; let subclasses decide which class to instantiate.

The learning demo shows shape factories. The real-world demo models a `ReportExporter`
hierarchy: `CSVExporter`, `JSONExporter`, `HTMLExporter` each implement `create_formatter()`
and return the right `ReportFormatter` subclass. Calling code works only with the
abstract `ReportFormatter` interface.

---

### 03 Abstract Factory

**Intent:** Provide an interface for creating families of related objects without specifying their concrete classes.

The learning demo builds Light and Dark UI themes (button, checkbox, text box). The real-world demo provisions a full cloud
stack: `AWSFactory` creates `EC2Instance + S3Bucket + RDSDatabase`; `GCPFactory` creates
the GCP equivalents. `provision_stack(factory, app_name)` never names a cloud provider.

---

### 04 Builder

**Intent:** Separate the construction of a complex object from its representation.

The learning demo builds pizzas with a fluent builder and a Director. The real-world demo builds HTTP requests through a
fluent `HttpRequestBuilder` — method, URL, headers, auth token, query params, JSON body,
timeout, retry policy, TLS settings — assembled step by step, then `.build()` produces
an immutable `HttpRequest`. An `ApiClientDirector` provides named presets.

---

### 05 Prototype

**Intent:** Specify the kinds of objects to create using a prototypical instance, and create new objects by copying it.

The learning demo clones an expensive-to-build `DocumentTemplate`. The real-world demo clones ML `TrainingConfig` objects.
The baseline config takes 200 ms to initialise (simulated hyperparameter search); deep
clones of it are instant. The demo also shows the shallow-clone hazard: mutating a
mutable field (the augmentations list) in the copy corrupts the original.

---

### 06 Adapter

**Intent:** Convert the interface of a class into another interface that clients expect.

The learning demo adapts a legacy Stripe-style payment SDK to a `PaymentProcessor` interface. The real-world demo wraps two incompatible
analytics vendor SDKs behind a unified `Analytics` ABC with `identify_user()`,
`track_event()`, and `page_view()`. `MixpanelAdapter` and `AmplitudeAdapter` translate
calls; `on_user_signup()` only ever calls the abstract interface.

---

### 07 Bridge

**Intent:** Decouple an abstraction from its implementation so that the two can vary independently.

The learning demo bridges remote controls and devices. The real-world demo separates
notification *timing* (abstraction: `ImmediateSender`, `DigestSender`) from notification
*channel* (implementation: `EmailChannel`, `SlackChannel`, `SMSChannel`). Adding a new
channel or a new sending strategy is one new class in one dimension only.

---

### 08 Composite

**Intent:** Compose objects into tree structures to represent part-whole hierarchies; let clients treat individual objects and compositions uniformly.

The learning demo builds a file system. The real-world demo models an organisation chart
for Acme Corp: `Employee` leaves and `OrgUnit` composites both implement `headcount()`,
`annual_budget()`, and `display()`. Metrics roll up from individual employees to
divisions to the whole company through the same interface.

---

### 09 Decorator

**Intent:** Attach additional responsibilities to an object dynamically; decorators provide a flexible alternative to subclassing.

The learning demo wraps a coffee order. The real-world demo stacks three HTTP client
decorators: `AuthDecorator` injects a Bearer token, `RetryDecorator` retries on 503 with
exponential back-off, `LoggingDecorator` records timing and status. Each adds exactly one
concern; the stack is assembled at runtime.

---

### 10 Facade

**Intent:** Provide a simplified interface to a complex subsystem.

The learning demo simplifies a home theater. The real-world demo hides five checkout
subsystems — `InventoryService`, `PaymentGateway`, `ShippingCalculator`,
`OrderRepository`, `NotificationService` — behind `CheckoutFacade.place_order()`, which
returns a simple `OrderResult(success, order_id, message)`.

---

### 11 Flyweight

**Intent:** Use sharing to support a large number of fine-grained objects efficiently.

The learning demo pools character glyphs. The real-world demo runs a game particle
system with 50,000 particles. Each particle shares one of 4 `ParticleType` flyweight
objects (texture path, colour, blend mode, sprite size) and only stores its own
position, velocity, and lifetime. Memory savings are reported via `sys.getsizeof`.

---

### 12 Proxy

**Intent:** Provide a surrogate or placeholder for another object to control access to it.

The learning demo proxies image loading. The real-world demo adds a caching layer in
front of `PostgreSQLConnection`. `CachingQueryProxy` caches SELECT results keyed by
query string, reports hit/miss statistics, and invalidates cache entries for a table
when an INSERT/UPDATE/DELETE targets that table.

---

### 13 Chain of Responsibility

**Intent:** Pass a request along a chain of handlers; each handler decides to process it or pass it on.

The learning demo passes an HTTP request through Auth, RateLimit, Sanitize and Route handlers. The real-world demo models corporate expense
approval. Each `Approver` (TeamLead, Manager, Director, CFO) has a spending limit;
requests within limit are approved immediately, others are forwarded up the chain.
Requests that exceed the CFO's limit are escalated to the board.

---

### 14 Command

**Intent:** Encapsulate a request as an object, allowing parameterisation, queuing, logging, and undoable operations.

The learning demo runs text-editor commands with undo and redo. The real-world demo runs database
migrations: each `Migration` has `up()` and `down()` methods. `MigrationRunner.migrate()`
applies a list of migrations in order; `.rollback(n)` reverses the last *n* by calling
`down()` in reverse order.

---

### 15 Interpreter

**Intent:** Define a grammar for a language and an interpreter that uses the representation to interpret sentences in that language.

The learning demo evaluates arithmetic expressions. The real-world demo implements a
product-filter DSL: `Comparison`, `AndExpr`, `OrExpr`, `NotExpr` nodes build filter
trees. Helper functions `cmp()`, `and_()`, `or_()`, `not_()` let callers write readable
filter expressions that run against a list of product dicts.

---

### 16 Iterator

**Intent:** Provide a way to access elements of a collection sequentially without exposing its underlying structure.

The learning demo walks a binary search tree in pre-, in- and post-order. The real-world demo abstracts a paginated
REST API. `PaginatedUserIterator` implements `__iter__` / `__next__` and manages the
cursor internally. The caller uses a plain `for user in iterator` loop and never sees
page boundaries, cursor tokens, or retry logic.

---

### 17 Mediator

**Intent:** Define an object that encapsulates how a set of objects interact, promoting loose coupling.

The learning demo mediates an air-traffic controller. The real-world demo implements a
smart home hub. `MotionSensor`, `Thermostat`, `SmartLights`, and `SecurityPanel` all
hold a reference to the `HomeAutomationHub` only; the hub routes `motion_detected` and
`no_motion` events to the right devices. No device knows about any other device.

---

### 18 Memento

**Intent:** Without violating encapsulation, capture and externalise an object's internal state so it can be restored later.

The learning demo checkpoints a text editor. The real-world demo implements a game save
system. `Player.save()` produces a frozen `GameSnapshot` (immutable dataclass with tuple
fields). `SaveManager` stores named manual slots and rolling auto-saves. Restoring a
snapshot rewinds health, position, inventory, and active quests atomically.

---

### 19 Observer

**Intent:** Define a one-to-many dependency so that when one object changes state, all dependents are notified automatically.

The learning demo notifies stock price watchers. The real-world demo drives a CI/CD
pipeline. `Build` emits `RUNNING / PASSED / FAILED` events; `SlackNotifier` posts to
a channel, `DeploymentTrigger` gates or triggers deploys by branch, `MetricsRecorder`
accumulates stats, `EmailAlerter` pages the team on failure. `Build` imports none of them.

---

### 20 State

**Intent:** Allow an object to alter its behaviour when its internal state changes; the object will appear to change its class.

The learning demo models a vending machine. The real-world demo models an e-commerce
order lifecycle. States `Draft → Confirmed → Shipped → Delivered` (with `Cancelled` and
`Returned` branches) are classes, not enum values. Each state class implements all five
actions and calls `_illegal()` for transitions that are not permitted in that state.

---

### 21 Strategy

**Intent:** Define a family of algorithms, encapsulate each one, and make them interchangeable.

The learning demo swaps compression algorithms (zlib, gzip, none). The real-world demo calculates
shipping costs. `StandardPost`, `ExpressCarrier`, `OvernightDelivery`, and
`FreeShipping` each implement `calculate()` and `estimated_days()`. The checkout engine
holds a `ShippingCalculator` context and swaps strategies at runtime; adding a new
carrier is one new class.

---

### 22 Template Method

**Intent:** Define the skeleton of an algorithm in a base class; let subclasses fill in the variable steps without changing the structure.

The learning demo generates the same report as CSV, JSON and HTML. The real-world demo runs ETL
pipelines. `ETLJob.run()` calls `_connect → _extract → _validate → _transform → _load
→ _disconnect` in a fixed order. `CsvFileETL` and `ApiETL` override only the
source-specific steps; `_validate`, `_load`, and `_disconnect` are shared.

---

### 23 Visitor

**Intent:** Add new operations to an object structure without modifying the classes of the elements on which it operates.

The learning demo visits an arithmetic expression tree to evaluate, pretty-print and count nodes. The real-world demo processes
invoices. Three visitors — `TotalCalculator`, `TaxBreakdown`, `AuditLogger` — each
traverse the same `Invoice` node tree (`LineItem`, `Discount`, `TaxCharge`) via the
double-dispatch `accept()` mechanism. No `InvoiceNode` class is modified to add a new
operation.

---

## Design Pattern Map

```
Creational          Structural          Behavioral
──────────          ──────────          ──────────
01 Singleton        06 Adapter          13 Chain of Responsibility
02 Factory Method   07 Bridge           14 Command
03 Abstract Factory 08 Composite        15 Interpreter
04 Builder          09 Decorator        16 Iterator
05 Prototype        10 Facade           17 Mediator
                    11 Flyweight        18 Memento
                    12 Proxy            19 Observer
                                        20 State
                                        21 Strategy
                                        22 Template Method
                                        23 Visitor
```
