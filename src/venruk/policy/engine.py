"""Deprecated — use ``venruk.governance.ci_policy`` (ADR-009)."""
from __future__ import annotations

import warnings

warnings.warn(
    "venruk.policy.engine is deprecated; import from venruk.governance.ci_policy instead (ADR-009)",
    DeprecationWarning,
    stacklevel=2,
)

from venruk.governance.ci_policy import (  # noqa: E402
    CIPolicyEngine,
    CIPolicyEvaluation,
    CIPolicyRule,
    CIPolicyVerdict,
    PolicyEngine,
    PolicyEvaluation,
    PolicyRule,
    PolicyVerdict,
)

__all__ = [
    "CIPolicyEngine",
    "CIPolicyEvaluation",
    "CIPolicyRule",
    "CIPolicyVerdict",
    "PolicyEngine",
    "PolicyEvaluation",
    "PolicyRule",
    "PolicyVerdict",
]
