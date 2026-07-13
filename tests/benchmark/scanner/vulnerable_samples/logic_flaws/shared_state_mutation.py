"""CC-LOGIC-005 — shared state mutation."""
state = {}


def update_session(session_id, value):
    state[session_id] = value
