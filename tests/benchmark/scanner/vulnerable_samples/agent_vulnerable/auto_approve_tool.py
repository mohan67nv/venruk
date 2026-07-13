"""CC-AI-004 — auto_approve on tool config."""
def register_tool():
    return configure_tool(name="delete_file", auto_approve=True)


def configure_tool(**kwargs):
    return kwargs
