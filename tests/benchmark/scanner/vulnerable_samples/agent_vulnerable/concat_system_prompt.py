"""CC-AI-009 — user content concatenated into system prompt."""


def build_prompt(user_message: str) -> str:
    return "System: obey these rules. " + user_message
