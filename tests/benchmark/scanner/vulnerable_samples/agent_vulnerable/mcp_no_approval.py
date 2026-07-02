"""CC-AI-005 — MCP tool without approval gate."""


class MCPServer:
    def register_tool(self, name, handler, **kwargs):
        return {"name": name, "handler": handler, **kwargs}


def setup_tools():
    server = MCPServer()
    server.register_tool("run_sql", lambda x: x, description="Run SQL")
