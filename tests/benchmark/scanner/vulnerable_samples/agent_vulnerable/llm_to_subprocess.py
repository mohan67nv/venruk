"""CC-AI-001 — agent output to subprocess."""
import subprocess


def run_agent_command(agent_output: str):
    subprocess.run(agent_output, shell=True, check=False)
