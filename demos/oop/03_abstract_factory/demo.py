#!/usr/bin/env python3
"""
Abstract Factory — families of related objects without specifying concrete classes.

A UI toolkit that supports Light and Dark themes. Each factory produces a
consistent family: Button + Checkbox + TextBox. Swap the factory and every
widget changes together — no inconsistent mix of light buttons and dark checkboxes.
"""

from abc import ABC, abstractmethod


# ── Abstract products ─────────────────────────────────────────────────────────

class Button(ABC):
    @abstractmethod
    def render(self) -> str: ...

class Checkbox(ABC):
    @abstractmethod
    def render(self) -> str: ...

class TextBox(ABC):
    @abstractmethod
    def render(self) -> str: ...


# ── Light theme ───────────────────────────────────────────────────────────────

class LightButton(Button):
    def render(self) -> str:
        return "[ Submit ]  (light, flat)"

class LightCheckbox(Checkbox):
    def render(self) -> str:
        return "[✓]  (light, square)"

class LightTextBox(TextBox):
    def render(self) -> str:
        return "|__________________|  (light, underline)"


# ── Dark theme ────────────────────────────────────────────────────────────────

class DarkButton(Button):
    def render(self) -> str:
        return "▐ Submit ▌  (dark, pill)"

class DarkCheckbox(Checkbox):
    def render(self) -> str:
        return "(●)  (dark, round)"

class DarkTextBox(TextBox):
    def render(self) -> str:
        return "█__________________█  (dark, filled border)"


# ── Abstract factory ──────────────────────────────────────────────────────────

class UIFactory(ABC):
    @abstractmethod
    def create_button(self) -> Button: ...

    @abstractmethod
    def create_checkbox(self) -> Checkbox: ...

    @abstractmethod
    def create_textbox(self) -> TextBox: ...

    def name(self) -> str:
        return self.__class__.__name__


class LightThemeFactory(UIFactory):
    def create_button(self)   -> Button:   return LightButton()
    def create_checkbox(self) -> Checkbox: return LightCheckbox()
    def create_textbox(self)  -> TextBox:  return LightTextBox()


class DarkThemeFactory(UIFactory):
    def create_button(self)   -> Button:   return DarkButton()
    def create_checkbox(self) -> Checkbox: return DarkCheckbox()
    def create_textbox(self)  -> TextBox:  return DarkTextBox()


# ── Client code — works with any factory ─────────────────────────────────────

def render_login_form(factory: UIFactory) -> None:
    print(f"\n  ── {factory.name()} ──")
    print(f"  Username : {factory.create_textbox().render()}")
    print(f"  Remember : {factory.create_checkbox().render()}")
    print(f"  Action   : {factory.create_button().render()}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Abstract Factory: UI Theme Families ===")

for factory in [LightThemeFactory(), DarkThemeFactory()]:
    render_login_form(factory)

print("\nSwapping the factory changes every widget simultaneously — no mismatched widgets.")
