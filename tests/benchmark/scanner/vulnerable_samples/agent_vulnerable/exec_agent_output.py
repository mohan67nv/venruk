"""CC-AI-002 — exec on agent output."""
def run_generated(agent_output: str):
    exec(agent_output)
