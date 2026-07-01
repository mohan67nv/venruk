"""CC-INJ-004 — subprocess with shell=True and user input."""
import subprocess


def run_user_command(user_cmd):
    subprocess.call(user_cmd, shell=True)
