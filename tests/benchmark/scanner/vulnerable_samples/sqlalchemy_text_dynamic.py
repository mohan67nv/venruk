"""CC-INJ-001 — SQLAlchemy text() with dynamic SQL."""
from sqlalchemy import text


def run_query(session, user_filter):
    session.execute(text(f"SELECT * FROM users WHERE name = '{user_filter}'"))
