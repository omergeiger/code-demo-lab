# Observer

Defines a one-to-many dependency between objects so that when one object changes state,
all its dependents are notified and updated automatically.
The demo is a stock ticker that pushes price changes to three independent subscribers:
a live feed display, a min/max tracker, and an alert on large moves.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: cI/CD build pipeline
```

No dependencies — pure Python stdlib.

## What to Expect

```
── tick: $102.50 ──
  [LiveFeed]  ACME  $ 102.50  ▲ +2.50
  [MinMax]    ACME  low=$102.50  high=$102.50  ticks=1
  ...
── Unsubscribing MinMaxTracker ──

  [LiveFeed]  ACME  $ 110.00  ▲ +7.00
  [ALERT] ⚠️  ACME spiked 6.8% (from $103.00 to $110.00)
```

---

## Pattern Background

### The problem

Without Observer, the ticker calls each display directly:

```python
def set_price(self, price):
    self._price = price
    live_feed.update(price)
    tracker.update(price)
    alert.update(price)
```

Adding a fourth display means editing `StockTicker`. Removing one requires
editing it again. The ticker is tightly coupled to its consumers.

### Structure

```
StockTicker (Subject)
  ._observers: list[PriceObserver]
  .subscribe(observer)
  .unsubscribe(observer)
  .set_price(price) → _notify()
  ._notify() → calls observer.on_price_change() for each

PriceObserver (abstract)
  .on_price_change(ticker, price, change)
     │
  LiveFeedDisplay   MinMaxTracker   PriceAlert
```

### Push vs Pull

This demo uses **push**: the Subject sends the new value to each observer.
In the **pull** model the Subject sends only a notification; observers call back
to fetch whatever state they need. Push is simpler; pull is more flexible when
observers need different data.

### When to use

- Event systems and callbacks (UI frameworks, game engines)
- Data binding (a model change updates all views — MVC/MVP/MVVM)
- Reactive programming pipelines
- Domain events in DDD ("OrderPlaced" triggers EmailService, InventoryService, etc.)

### Python notes

- Python's `signal` module uses the Observer pattern for OS signals.
- Django's `post_save` / `pre_delete` signals are Observers.
- `asyncio` event loops, `rx` (RxPY), and `watchdog` file system monitors all use this pattern.
- For async contexts, `asyncio.Event` and `Queue` are observer-like primitives.

### Production notes

- Keep observers decoupled: the Subject should not care what observers do.
- Handle observer errors: one crashing observer shouldn't prevent others from receiving.
- For high-throughput systems, push to a message queue (Kafka, RabbitMQ) instead of
  calling observers inline — this decouples latency and enables backpressure.
- Weak references (`weakref.WeakSet`) prevent observers from keeping the Subject
  alive if they go out of scope.
