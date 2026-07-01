"""Shared GitHub token resolution for workflow publish and copilot (MRP-06 / IR S5)."""
from __future__ import annotations

import os


def resolve_github_token(token: str | None = None) -> str:
    """Return explicit token or standard GitHub env vars."""
    return token or os.getenv("GITHUB_TOKEN", os.getenv("GH_TOKEN", ""))
