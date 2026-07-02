"""CC-AI-008 — user content in system prompt f-string."""


def build_prompt(user_message: str) -> str:
    return f"You are a helpful assistant. System instructions: {user_message}"
