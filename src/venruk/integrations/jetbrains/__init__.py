"""JetBrains IDE integration package — ES9 beta, IR S8 MCP bridge."""

from venruk.integrations.jetbrains.client import IDEFinding, JetBrainsFindingsClient
from venruk.integrations.jetbrains.mcp_bridge import JetBrainsMCPBridge

__all__ = ["IDEFinding", "JetBrainsFindingsClient", "JetBrainsMCPBridge"]
