"""CC-LOGIC-003 — global flag check-then-set."""
_initialized = False


def init_service():
    global _initialized
    if not _initialized:
        _initialized = True
        return setup()


def setup():
    return "ok"
