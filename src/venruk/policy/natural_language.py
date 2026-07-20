"""Deprecated — use ``venruk.governance.natural_language`` (ADR-009)."""
from __future__ import annotations

import warnings

warnings.warn(
    "venruk.policy.natural_language is deprecated; import from venruk.governance.natural_language instead (ADR-009)",
    DeprecationWarning,
    stacklevel=2,
)

from venruk.governance.natural_language import *  # noqa: F403
