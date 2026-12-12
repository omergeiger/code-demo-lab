# Abstract Factory

Provides an interface for creating *families* of related objects without specifying
their concrete classes. The demo builds a UI toolkit where swapping a single factory
(`LightThemeFactory` ↔ `DarkThemeFactory`) changes every widget simultaneously —
Button, Checkbox, and TextBox — with no mixed-theme output possible.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: cloud infrastructure provisioner
```

No dependencies — pure Python stdlib.

## What to Expect

```
── LightThemeFactory ──
  Username : |__________________|  (light, underline)
  Remember : [✓]  (light, square)
  Action   : [ Submit ]  (light, flat)

── DarkThemeFactory ──
  Username : █__________________█  (dark, filled border)
  ...
```

---

## Pattern Background

### The problem

A UI toolkit must produce consistent widget families. Without Abstract Factory you
might accidentally combine a light Button with a dark Checkbox — the compiler won't
catch it. Abstract Factory enforces the constraint at the type level.

### Structure

```
UIFactory (abstract)
  create_button()   → Button (abstract)
  create_checkbox() → Checkbox (abstract)
  create_textbox()  → TextBox (abstract)
     │
     ├─ LightThemeFactory → LightButton, LightCheckbox, LightTextBox
     └─ DarkThemeFactory  → DarkButton,  DarkCheckbox,  DarkTextBox
```

The client (`render_login_form`) only calls `factory.create_*()` — it never names
a concrete class. Swapping the factory is a one-line change.

### Abstract Factory vs Factory Method

Abstract Factory creates *multiple related products* in a coordinated way.
Factory Method creates *one product* per subclass.
Abstract Factory is often implemented *as* a set of Factory Methods.

### When to use

- UI toolkits with multiple themes or platforms (macOS, Windows, Web)
- Database drivers: one factory per backend (SQLite / Postgres / MySQL)
- Cloud provider SDKs: one factory per provider (AWS / GCP / Azure)
- Test doubles: `MockUIFactory` returns lightweight stubs for every widget

### Production notes

- Python's duck typing means you can skip the abstract base classes entirely
  and rely on convention — but explicit ABCs catch missing methods at import time.
- Factories are often singletons or module-level instances; there's no need to
  instantiate them repeatedly.
- Consider pairing with a config-driven lookup: `FACTORIES = {"light": LightThemeFactory}`;
  the factory is selected once at startup and injected everywhere via DI.
