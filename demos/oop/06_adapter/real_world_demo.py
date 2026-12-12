#!/usr/bin/env python3
"""
Adapter — make an incompatible interface compatible without changing either side.

Real-world scenario: a product's analytics layer codes against a standard
Analytics interface (identify_user, track_event, page_view). The company
integrates Mixpanel and Amplitude, whose SDKs have different method names and
argument shapes. Adapters translate calls without touching the vendor SDKs or
the product code.
"""


# ── Target interface ──────────────────────────────────────────────────────────

class Analytics:
    """What all product code calls — no vendor SDK imported past this point."""

    def identify_user(self, user_id: str, traits: dict) -> None:
        raise NotImplementedError

    def track_event(self, user_id: str, event: str, properties: dict) -> None:
        raise NotImplementedError

    def page_view(self, user_id: str, page: str) -> None:
        raise NotImplementedError


# ── Mixpanel SDK (third-party — cannot be modified) ───────────────────────────

class MixpanelSDK:
    def people_set(self, distinct_id: str, **props) -> None:
        print(f"  [Mixpanel] people_set({distinct_id!r})  props={props}")

    def track(self, event: str, distinct_id: str, **props) -> None:
        print(f"  [Mixpanel] track({event!r}, {distinct_id!r})  props={props}")


# ── Amplitude SDK (third-party — cannot be modified) ─────────────────────────

class AmplitudeSDK:
    def set_user_properties(self, user_id: str, properties: dict) -> None:
        print(f"  [Amplitude] set_user_properties({user_id!r})  {properties}")

    def log_event(self, user_id: str, event_type: str, event_properties: dict) -> None:
        print(f"  [Amplitude] log_event({user_id!r}, {event_type!r})  {event_properties}")


# ── Adapters ──────────────────────────────────────────────────────────────────

class MixpanelAdapter(Analytics):
    def __init__(self, sdk: MixpanelSDK) -> None:
        self._sdk = sdk

    def identify_user(self, user_id: str, traits: dict) -> None:
        self._sdk.people_set(user_id, **traits)

    def track_event(self, user_id: str, event: str, properties: dict) -> None:
        self._sdk.track(event, distinct_id=user_id, **properties)

    def page_view(self, user_id: str, page: str) -> None:
        self._sdk.track("Page Viewed", distinct_id=user_id, page=page)


class AmplitudeAdapter(Analytics):
    def __init__(self, sdk: AmplitudeSDK) -> None:
        self._sdk = sdk

    def identify_user(self, user_id: str, traits: dict) -> None:
        self._sdk.set_user_properties(user_id, traits)

    def track_event(self, user_id: str, event: str, properties: dict) -> None:
        self._sdk.log_event(user_id, event, properties)

    def page_view(self, user_id: str, page: str) -> None:
        self._sdk.log_event(user_id, "Page Viewed", {"page": page})


# ── Product code — knows only Analytics ──────────────────────────────────────

def on_user_signup(analytics: Analytics, user_id: str, plan: str) -> None:
    analytics.identify_user(user_id, {"plan": plan, "signup_source": "web"})
    analytics.track_event(user_id, "User Signed Up", {"plan": plan})
    analytics.page_view(user_id, "/welcome")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Adapter: Analytics Provider Adapter ===\n")

print("── Signup flow via Mixpanel ──")
on_user_signup(MixpanelAdapter(MixpanelSDK()), "usr_001", "pro")

print("\n── Same signup flow via Amplitude ──")
on_user_signup(AmplitudeAdapter(AmplitudeSDK()), "usr_001", "pro")

print("\nProduct code only calls .identify_user(), .track_event(), .page_view().")
print("Switching providers means swapping one adapter — no product code changes.")
