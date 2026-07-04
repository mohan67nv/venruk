"""ENG-0101–0113 — VPAS-aligned intelligence domain facade registry."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.intelligence.domains.ai import derive_ai_intelligence
from venruk.intelligence.domains.architecture import derive_architecture_intelligence
from venruk.intelligence.domains.business import derive_business_intelligence
from venruk.intelligence.domains.conversation import derive_conversation_intelligence
from venruk.intelligence.domains.delivery import derive_delivery_domain_intelligence
from venruk.intelligence.domains.memory import derive_memory_intelligence
from venruk.intelligence.domains.observability import derive_observability_intelligence
from venruk.intelligence.domains.organization import derive_organization_intelligence
from venruk.intelligence.domains.policy import derive_policy_intelligence
from venruk.intelligence.domains.quality import derive_quality_intelligence
from venruk.intelligence.domains.security import derive_security_intelligence
from venruk.intelligence.services.engineering import derive_engineering_intelligence
from venruk.intelligence.services.repository import derive_repository_intelligence
from venruk.workspace.models import EngineeringWorkspace

DomainDeriver = Callable[..., Any]


@dataclass(frozen=True)
class IntelligenceDomainSpec:
    eng_id: str
    name: str
    deriver: DomainDeriver

    def derive(self, workspace: EngineeringWorkspace, **kwargs: Any) -> dict[str, Any]:
        result = self.deriver(workspace, **kwargs)
        if hasattr(result, "to_dict"):
            return result.to_dict()
        return dict(result)


INTELLIGENCE_DOMAINS: tuple[IntelligenceDomainSpec, ...] = (
    IntelligenceDomainSpec("ENG-0101", "Repository Intelligence", derive_repository_intelligence),
    IntelligenceDomainSpec("ENG-0102", "Engineering Intelligence", derive_engineering_intelligence),
    IntelligenceDomainSpec("ENG-0103", "Security Intelligence", derive_security_intelligence),
    IntelligenceDomainSpec("ENG-0104", "Architecture Intelligence", derive_architecture_intelligence),
    IntelligenceDomainSpec("ENG-0105", "Quality Intelligence", derive_quality_intelligence),
    IntelligenceDomainSpec("ENG-0106", "Delivery Intelligence", derive_delivery_domain_intelligence),
    IntelligenceDomainSpec("ENG-0107", "Business Intelligence", derive_business_intelligence),
    IntelligenceDomainSpec("ENG-0108", "Organization Intelligence", derive_organization_intelligence),
    IntelligenceDomainSpec("ENG-0109", "Memory Intelligence", derive_memory_intelligence),
    IntelligenceDomainSpec("ENG-0110", "Conversation Intelligence", derive_conversation_intelligence),
    IntelligenceDomainSpec("ENG-0111", "AI Intelligence", derive_ai_intelligence),
    IntelligenceDomainSpec("ENG-0112", "Observability Intelligence", derive_observability_intelligence),
    IntelligenceDomainSpec("ENG-0113", "Policy Intelligence", derive_policy_intelligence),
)

_DOMAIN_BY_ID: dict[str, IntelligenceDomainSpec] = {d.eng_id: d for d in INTELLIGENCE_DOMAINS}


def list_intelligence_domain_ids() -> list[str]:
    return [d.eng_id for d in INTELLIGENCE_DOMAINS]


def derive_intelligence_domain(
    eng_id: str,
    workspace: EngineeringWorkspace,
    *,
    project_root: Path | str | None = None,
    trend_series: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    spec = _DOMAIN_BY_ID.get(eng_id)
    if spec is None:
        raise KeyError(f"Unknown intelligence domain: {eng_id}")
    return spec.derive(
        workspace,
        project_root=project_root,
        trend_series=trend_series,
    )
