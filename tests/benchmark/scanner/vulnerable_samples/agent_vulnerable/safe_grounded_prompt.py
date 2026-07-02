"""FP panel — grounded static system prompt."""
def build_safe_prompt(user_message: str) -> list[dict]:
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": user_message},
    ]
