"""CC-AI-006 — silent return after tool error."""


def invoke_agent_tool(data):
    try:
        return process_tool(data)
    except Exception:
        return


def process_tool(data):
    raise RuntimeError("tool failed")
