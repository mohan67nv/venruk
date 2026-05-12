"""Deprecated — extended dashboards moved to ProjectionBuilder."""
from __future__ import annotations

import warnings
from typing import Any


def build_extended_dashboards(**kwargs: Any) -> tuple[Any, ...]:
    warnings.warn(
        "build_extended_dashboards() moved to projections.ProjectionBuilder.build_all()",
        DeprecationWarning,
        stacklevel=2,
    )
    return ()


def build_trends_dashboard(**kwargs: Any) -> Any:
    warnings.warn("build_trends_dashboard() moved to projections", DeprecationWarning, stacklevel=2)
    return None
