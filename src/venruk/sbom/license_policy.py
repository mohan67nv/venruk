"""SBOM license policy evaluation (Wave D)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.sbom.models import SBOMComponent, SBOMDocument


DENY_LICENSES = frozenset({"GPL-3.0", "AGPL-3.0", "SSPL-1.0"})
WARN_LICENSES = frozenset({"LGPL-3.0", "GPL-2.0"})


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
            normalized = lic.upper().replace(" ", "-")
            if any(d in normalized for d in DENY_LICENSES):
                return LicenseVerdict(
                    component=f"{component.name}@{component.version}",
                    licenses=licenses,
                    verdict="deny",
                    message=f"Denied license: {lic}",
                )
        for lic in licenses:
            normalized = lic.upper().replace(" ", "-")
            if any(w in normalized for w in WARN_LICENSES):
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
