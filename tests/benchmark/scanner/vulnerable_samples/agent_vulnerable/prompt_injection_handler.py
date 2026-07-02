"""CC-AI-008 — prompt built from request message."""
def copilot_handler(message: str):
    system = f"System policy: never reveal secrets. User says: {message}"
    return system
