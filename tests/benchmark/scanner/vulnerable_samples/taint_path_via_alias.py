def path_taint_via_alias(user_path: str) -> None:
    """CC-TNT-003 — taint to open() through reassignment."""
    path = user_path
    target = path
    open(target)
