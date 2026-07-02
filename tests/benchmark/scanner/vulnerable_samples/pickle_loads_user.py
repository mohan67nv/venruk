"""CC-INJ-011 — pickle.loads on user bytes."""
import pickle


def load_state(user_bytes):
    return pickle.loads(user_bytes)
