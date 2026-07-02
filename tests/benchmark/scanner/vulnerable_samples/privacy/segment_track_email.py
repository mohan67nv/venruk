"""CC-PRV-007 — analytics track with email."""
import analytics


def signup(user_email: str):
    analytics.track("signup", {"email": user_email})
