"""PQP-1 large-repo seeded vulnerabilities (Wave A / MRP-01).

Intentionally vulnerable patterns for qualification regression.
Must be detected by SAST hardcoded-credential and injection rules.
"""

# CC-CRY-001 — hardcoded credential
api_key = "pqp-large-fixture-seed-key-001"
password = "hardcoded-not-from-env"

# CC-CRY-002 — keyword argument credential
def connect(**kwargs):
    pass


connect(client_secret="embedded-client-secret-value")


def sql_injection_demo(user_id: str) -> None:
    """CC-INJ-001 pattern — f-string into execute."""
    import sqlite3

    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")


def command_injection_demo(cmd: str) -> None:
    """CC-INJ-004 pattern — dynamic os.system."""
    import os

    os.system(cmd)
