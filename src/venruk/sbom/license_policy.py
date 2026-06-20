"""SBOM license policy evaluation (Wave D)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from venruk.sbom.models import SBOMComponent, SBOMDocument


# SPDX canonical IDs — covers short forms, -only, and -or-later variants
_DENY_BASE = frozenset({"GPL-3.0", "AGPL-3.0", "SSPL-1.0"})
_WARN_BASE = frozenset({"LGPL-3.0", "GPL-2.0"})

# Expanded sets: strip -only/-or-later suffixes and + deprecation
def _base_ids(base_set: frozenset[str]) -> frozenset[str]:
    expanded: set[str] = set()
    for bid in base_set:
        expanded.add(bid)
        expanded.add(f"{bid}-only")
        expanded.add(f"{bid}-or-later")
        expanded.add(f"{bid}+")
    return frozenset(expanded)

DENY_LICENSES = _base_ids(_DENY_BASE)
WARN_LICENSES = _base_ids(_WARN_BASE)

# Pattern to extract individual license IDs from compound SPDX expressions
_SPDX_LIC_RE = re.compile(
    r"(?:LicenseRef-[\w.-]+|[A-Za-z0-9_.-]+(?:\+|-only|-or-later)?)"
)


@dataclass(frozen=True)
class LicenseVerdict:
    component: str
    licenses: tuple[str, ...]
    verdict: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": self.component,
            "licenses": list(self.licenses),
            "verdict": self.verdict,
            "message": self.message,
        }


class SBOMLicensePolicyEngine:
    """Evaluate SBOM components against license policy."""

    def evaluate_document(self, document: SBOMDocument) -> list[LicenseVerdict]:
        return [self.evaluate_component(c) for c in document.components]

    def evaluate_component(self, component: SBOMComponent) -> LicenseVerdict:
        licenses = component.licenses or ("UNKNOWN",)
        for lic in licenses:
            normalized = lic.strip().upper()
            # Split compound expressions (OR, AND, WITH) and check each ID
            for token in _SPDX_LIC_RE.findall(normalized):
                if token.upper() in DENY_LICENSES:
                    return LicenseVerdict(
                        component=f"{component.name}@{component.version}",
                        licenses=licenses,
                        verdict="deny",
                        message=f"Denied license: {lic}",
                    )
        for lic in licenses:
            normalized = lic.strip().upper()
            for token in _SPDX_LIC_RE.findall(normalized):
                if token.upper() in WARN_LICENSES:
                    return LicenseVerdict(
                        component=f"{component.name}@{component.version}",
                        licenses=licenses,
                        verdict="warn",
                        message=f"Review required for license: {lic}",
                    )
        return LicenseVerdict(
            component=f"{component.name}@{component.version}",
            licenses=licenses,
            verdict="allow",
            message="License permitted",
        )

    def summary(self, document: SBOMDocument) -> dict[str, Any]:
        verdicts = self.evaluate_document(document)
        return {
            "component_count": len(verdicts),
            "deny_count": sum(1 for v in verdicts if v.verdict == "deny"),
            "warn_count": sum(1 for v in verdicts if v.verdict == "warn"),
            "allow_count": sum(1 for v in verdicts if v.verdict == "allow"),
            "verdicts": [v.to_dict() for v in verdicts],
        }
