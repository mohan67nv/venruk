"""
Application services layer.

ScanService is the user-facing application service that CLI commands,
CI adapters, and future API servers should call.  It owns the full
scan workflow and hides all orchestration details from callers.

Phase 1 exports:
  ScanService   Full scan workflow (discovery → scanning → graph/enrichment/scoring)
"""

from codecto.app.scan_service import ScanService

__all__ = ["ScanService"]
