"""Infrastructure scanners — CC-INFRA unified namespace."""

from .cc_infra import INFRA_RULE_IDS, LEGACY_MAP, infra_finding, infra_rule_ids

__all__ = [
    "INFRA_RULE_IDS",
    "LEGACY_MAP",
    "infra_finding",
    "infra_rule_ids",
]
