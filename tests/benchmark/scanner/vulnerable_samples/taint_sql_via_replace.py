def sql_taint_via_replace(user_id: str) -> None:
    """CC-TNT-001 — taint through str.replace into execute (pattern rules miss)."""
    import sqlite3

    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE id = ?"
    final = query.replace("?", user_id)
    cursor.execute(final)
