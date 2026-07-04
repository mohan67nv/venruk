"""CC-AI-006 — fail-open tool handler."""


def execute_tool(payload):
    try:
        return run_tool(payload)
    except Exception:
        pass


def run_tool(payload):
    return payload
