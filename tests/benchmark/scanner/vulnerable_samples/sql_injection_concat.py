def run_query(user_id: str) -> None:
    import sqlite3

    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM accounts WHERE id = {user_id}")
