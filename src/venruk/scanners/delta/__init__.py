"""PR delta scanners — compare changed API surface between revisions."""

from .api_surface import (
    DeltaAuthViolation,
    compare_api_surface,
    delta_rule_ids,
    scan_delta_auth,
)

__all__ = [
    "DeltaAuthViolation",
    "compare_api_surface",
    "delta_rule_ids",
    "scan_delta_auth",
]
