"""CC-AI-003 — OpenAI-style response to raw SQL."""
def save_report(db, ai_response: str):
    db.execute(ai_response)
