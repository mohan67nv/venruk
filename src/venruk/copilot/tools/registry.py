"""ToolRegistry — MCP bridge."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class ToolDescriptor:
    tool_id: str
    description: str
    handler: Callable[[dict[str, Any]], dict[str, Any]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDescriptor] = {}

    def register(self, descriptor: ToolDescriptor) -> None:
        self._tools[descriptor.tool_id] = descriptor

    def invoke(self, tool_id: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        if tool_id not in self._tools:
            return {"error": f"Unknown tool: {tool_id}"}
        return self._tools[tool_id].handler(arguments or {})

    @classmethod
    def with_mcp_defaults(cls) -> "ToolRegistry":
        from venruk.integrations.mcp_server import invoke_tool

        reg = cls()

        def _wrap(name: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
            return lambda args: invoke_tool(name, args)

        for name in ("venruk_health", "venruk_latest_scan", "venruk_fleet_health", "venruk_policy_evaluate"):
            reg.register(ToolDescriptor(name, f"MCP tool {name}", _wrap(name)))
        return reg
