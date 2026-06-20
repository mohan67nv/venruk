"""Deprecated policy namespace — use ``venruk.governance`` (ADR-009)."""
from __future__ import annotations

import warnings

warnings.warn(
    "venruk.policy is deprecated; import from venruk.governance instead (ADR-009)",
    DeprecationWarning,
    stacklevel=2,
)

from venruk.policy.engine import (
    PolicyEngine,
    PolicyEvaluation,
    PolicyRule,
    PolicyVerdict,
)

__all__ = [
    "PolicyEngine",
    "PolicyEvaluation",
    "PolicyRule",
    "PolicyVerdict",
]
