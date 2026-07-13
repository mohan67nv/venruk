"""CC-LOGIC-004 — singleton without lock."""
_instance = None


def get_instance():
    global _instance
    if not _instance:
        _instance = Service()
    return _instance


class Service:
    pass
