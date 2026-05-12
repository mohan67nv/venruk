def cmd_taint_via_alias(user_cmd: str) -> None:
    """CC-TNT-002 — taint propagates through local alias to os.system."""
    import os

    cmd = user_cmd
    wrapped = cmd
    os.system(wrapped)
