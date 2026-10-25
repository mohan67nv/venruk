"""Root Cause Engine facade (E2) — folds findings into Root Causes.

REUSES (does not rebuild):
  * correlation-stage root causes (``venruk.intelligence.correlation``) when a
    CorrelationResult is available on the platform result
  * GA-7E ``RootCauseTracer`` semantics — evidence-chain references only

Root Causes are scanner-independent per the Product Primitive definition:
findings are folded by (category, component) so the same underlying cause
reported by multiple scanners collapses into one Root Cause.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from venruk.product.execution.models import RootCause

_CONFIDENCE_MAP = {"high": 0.9, "medium": 0.7, "low": 0.5}
_SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


def _component_of(finding: Any) -> str:
    location = getattr(finding, "location", None)
    file_path = str(getattr(location, "file_path", "") or "")
    if not file_path:
        return "repository"
    parts = [p for p in file_path.replace("\\", "/").split("/") if p]
    return "/".join(parts[:2]) if len(parts) > 1 else parts[0]


def _finding_id(finding: Any) -> str:
    return str(getattr(finding, "id", None) or getattr(finding, "finding_id", ""))


def _confidence_of(finding: Any) -> float:
    raw = getattr(finding, "confidence", None)
    value = getattr(raw, "value", raw)
    return _CONFIDENCE_MAP.get(str(value).lower(), 0.7)


def _severity_of(finding: Any) -> str:
    raw = getattr(finding, "severity", None)
    value = str(getattr(raw, "value", raw) or "medium").lower()
    return value if value in _SEVERITY_ORDER else "medium"


class RootCauseService:
    """Fold workspace findings into execution Root Causes (deterministic)."""

    def identify(self, session_id: str, findings: tuple[Any, ...] | list[Any]) -> list[RootCause]:
        groups: dict[tuple[str, str], list[Any]] = defaultdict(list)
        for finding in findings or ():
            raw_category = getattr(finding, "category", None)
            category = str(getattr(raw_category, "value", raw_category) or "quality")
            groups[(category, _component_of(finding))].append(finding)

        root_causes: list[RootCause] = []
        for (category, component), grouped in sorted(groups.items()):
            finding_ids = tuple(sorted({_finding_id(f) for f in grouped if _finding_id(f)}))
            severity = max(grouped, key=lambda f: _SEVERITY_ORDER[_severity_of(f)])
            confidence = round(
                sum(_confidence_of(f) for f in grouped) / len(grouped), 4
            )
            root_causes.append(
                RootCause.build(
                    session_id=session_id,
                    title=f"{category.replace('_', ' ').title()} concentration in {component}",
                    folded_finding_ids=finding_ids,
                    category=category,
                    evidence_refs=tuple(f"findings.{fid}" for fid in finding_ids),
                    confidence=confidence,
                    severity=_severity_of(severity),
                )
            )
        # Highest severity + confidence first.
        root_causes.sort(
            key=lambda rc: (_SEVERITY_ORDER.get(rc.severity, 0), rc.confidence),
            reverse=True,
        )
        return root_causes
