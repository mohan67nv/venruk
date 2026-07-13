"""CC-LOGIC-001 — TOCTOU exists then open."""
import os


def write_pid(path, data):
    if os.path.exists(path):
        with open(path, "w") as handle:
            handle.write(data)
