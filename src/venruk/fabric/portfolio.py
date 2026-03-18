"""GA-8D — Engineering Portfolio Engine.

Portfolio view across all repositories: by domain, team, technology, capability.
Derived entirely from RepositoryRegistry + KnowledgeFederation. No new intelligence.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformProvenance,
    platform_version_for, generate_id,
)

PORTFOLIO_VERSION = "portfolio/1.0"


@dataclass(frozen=True)
class TechnologyProfile(PlatformResult):
    """Languages and frameworks across repositories."""
    languages: tuple[str, ...] = ()
    frameworks: tuple[str, ...] = ()
    repo_count: int = 0


@dataclass(frozen=True)
class DomainSummary(PlatformResult):
    """A business domain summary."""
    domain: str = ""
    repo_count: int = 0
    team_count: int = 0
    repo_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class PortfolioSummary(PlatformResult):
    """Top-level portfolio view for the organization."""
    organization_id: str = ""
    total_repos: int = 0
    active_repos: int = 0
    domains: tuple[DomainSummary, ...] = ()
    technology: TechnologyProfile = field(default_factory=TechnologyProfile)
    total_entities: int = 0
    shared_entities: int = 0
    unique_teams: int = 0
    unique_owners: int = 0

    @classmethod
    def build(
        cls,
        organization_id: str,
        registry: Any,
        federation_result: Any,
    ) -> "PortfolioSummary":
        repos = list(registry.all_repositories())
        stats = registry.statistics()

        # Domain summaries
        domain_map: dict[str, list] = {}
        for r in repos:
            domain_map.setdefault(r.domain or "unknown", []).append(r)
        domains = tuple(
            DomainSummary(
                identity=generate_id("domain", d, scope=PlatformScope.ORGANIZATION),
                domain=d,
                repo_count=len(rs),
                team_count=len({r.team for r in rs if r.team}),
                repo_ids=tuple(r.repo_id for r in rs),
            )
            for d, rs in sorted(domain_map.items())
        )

        # Technology
        all_langs = sorted(set(l for r in repos for l in r.languages))
        all_fw = sorted(set(f for r in repos for f in r.frameworks))
        tech = TechnologyProfile(
            identity=generate_id("tech", organization_id, scope=PlatformScope.ORGANIZATION),
            languages=tuple(all_langs), frameworks=tuple(all_fw), repo_count=len(repos),
        )

        vers = platform_version_for("fabric", PORTFOLIO_VERSION)
        prov = PlatformProvenance(engine_name="portfolio", engine_version=PORTFOLIO_VERSION)
        return cls(
            identity=generate_id("portfolio", organization_id, scope=PlatformScope.ORGANIZATION),
            version=vers, provenance=prov,
            organization_id=organization_id,
            total_repos=stats["total_repos"],
            active_repos=stats["active"],
            domains=domains,
            technology=tech,
            total_entities=getattr(federation_result, "entities_found", 0),
            shared_entities=len(getattr(federation_result, "shared_entities", ())),
            unique_teams=len(set(r.team for r in repos if r.team)),
            unique_owners=len(set(r.owner for r in repos if r.owner)),
        )


class EngineeringPortfolioEngine:
    def compute(self, registry: Any, federation_result: Any, organization_id: str = "") -> PortfolioSummary:
        return PortfolioSummary.build(organization_id, registry, federation_result)