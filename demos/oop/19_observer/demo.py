#!/usr/bin/env python3
"""
Observer — define a one-to-many dependency so that when one object changes state,
all dependents are notified automatically.

A stock ticker (Subject) that pushes price updates to multiple display widgets
(Observers): a live price feed, a min/max tracker, and a price alert.
Observers can be added or removed at runtime without touching the ticker.
"""

from __future__ import annotations
from abc import ABC, abstractmethod


# ── Observer interface ────────────────────────────────────────────────────────

class PriceObserver(ABC):
    @abstractmethod
    def on_price_change(self, ticker: str, price: float, change: float) -> None: ...


# ── Subject (Observable) ──────────────────────────────────────────────────────

class StockTicker:
    def __init__(self, ticker: str, initial_price: float) -> None:
        self.ticker       = ticker
        self._price       = initial_price
        self._observers: list[PriceObserver] = []

    def subscribe(self, observer: PriceObserver) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: PriceObserver) -> None:
        self._observers.remove(observer)

    def set_price(self, price: float) -> None:
        change      = price - self._price
        self._price = price
        self._notify(change)

    def _notify(self, change: float) -> None:
        for obs in self._observers:
            obs.on_price_change(self.ticker, self._price, change)


# ── Concrete observers ────────────────────────────────────────────────────────

class LiveFeedDisplay(PriceObserver):
    def on_price_change(self, ticker: str, price: float, change: float) -> None:
        arrow = "▲" if change >= 0 else "▼"
        sign  = "+" if change >= 0 else ""
        print(f"  [LiveFeed]  {ticker}  ${price:8.2f}  {arrow} {sign}{change:.2f}")


class MinMaxTracker(PriceObserver):
    def __init__(self) -> None:
        self._min: float | None = None
        self._max: float | None = None
        self._count = 0

    def on_price_change(self, ticker: str, price: float, change: float) -> None:
        self._count += 1
        self._min = price if self._min is None else min(self._min, price)
        self._max = price if self._max is None else max(self._max, price)
        print(f"  [MinMax]    {ticker}  low=${self._min:.2f}  high=${self._max:.2f}  ticks={self._count}")


class PriceAlert(PriceObserver):
    def __init__(self, threshold_pct: float) -> None:
        self._threshold = threshold_pct
        self._last: float | None = None

    def on_price_change(self, ticker: str, price: float, change: float) -> None:
        if self._last is None:
            self._last = price
            return
        pct_change = abs(change / self._last) * 100
        if pct_change >= self._threshold:
            direction = "spiked" if change > 0 else "dropped"
            print(f"  [ALERT] ⚠️  {ticker} {direction} {pct_change:.1f}% "
                  f"(from ${self._last:.2f} to ${price:.2f})")
        self._last = price


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Observer: Stock Price Ticker ===\n")

ticker = StockTicker("ACME", 100.00)

feed    = LiveFeedDisplay()
tracker = MinMaxTracker()
alert   = PriceAlert(threshold_pct=3.0)

ticker.subscribe(feed)
ticker.subscribe(tracker)
ticker.subscribe(alert)

prices = [102.50, 101.00, 105.80, 104.20, 98.10, 97.50, 103.00]

for p in prices:
    print(f"\n  ── tick: ${p:.2f} ──")
    ticker.set_price(p)

print("\n── Unsubscribing MinMaxTracker ──")
ticker.unsubscribe(tracker)

print()
ticker.set_price(110.00)   # only feed and alert receive this

print("\nRemoving an observer requires no change to StockTicker.")
