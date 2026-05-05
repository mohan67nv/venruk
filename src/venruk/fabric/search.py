"""GA-8D — Organization Search Engine.

Deterministic search across all org-level intelligence:
repositories, entities, recommendations, decisions, risks.
No ML. Pure index-based lookup with substring match for names.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformProvenance,
    platform_version_for, generate_id,
)

SEARCH_VERSION = "org-search/1.0"


@dataclass(frozen=True)
class SearchHit(PlatformResult):
    """A single search result item."""
    hit_type: str = ""     # "repository" | "entity" | "decision" | "recommendation"
    title: str = ""
    description: str = ""
    score: float = 1.0
    source_id: str = ""


@dataclass(frozen=True)
class OrganizationSearchResult(PlatformResult):
    """Result of an organization-wide search query."""
    query: str = ""
    hits: tuple[SearchHit, ...] = ()
    total_results: int = 0
    repos_searched: int = 0
    filters_applied: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        query: str,
        hits: tuple[SearchHit, ...],
        repos_searched: int = 0,
        filters_applied: tuple[str, ...] = (),
    ) -> "OrganizationSearchResult":
        vers = platform_version_for("fabric", SEARCH_VERSION)
        prov = PlatformProvenance(engine_name="org-search", engine_version=SEARCH_VERSION)
        return cls(
            identity=generate_id("osearch", query, scope=PlatformScope.ORGANIZATION),
            version=vers, provenance=prov,
            query=query, hits=hits,
            total_results=len(hits),
            repos_searched=repos_searched,
            filters_applied=filters_applied,
        )

    @property
    def is_empty(self) -> bool:
        return len(self.hits) == 0


class OrganizationSearchEngine:
    """Federated search across org intelligence."""

    def search(
        self,
        query: str,
        registry: Any,
        federation_result: Any = None,
        reasoning_result: Any = None,
        filters: dict | None = None,
    ) -> OrganizationSearchResult:
        q = query.lower()
        hits: list[SearchHit] = []
        filters = filters or {}

        # Search repositories
        repos = list(registry.all_repositories())
        for r in repos:
            if filters.get("domain") and r.domain != filters["domain"]:
                continue
            if filters.get("team") and r.team != filters["team"]:
                continue
            if filters.get("language") and filters["language"] not in r.languages:
                continue
            if q in r.display_name.lower() or q in r.domain.lower() or q in r.team.lower():
                hits.append(SearchHit(
                    identity=generate_id("hit", "repo", r.repo_id, scope=PlatformScope.ORGANIZATION),
                    hit_type="repository",
                    title=r.display_name,
                    description=f"{r.domain} | {r.team} | {r.status}",
                    score=1.0 if q in r.display_name.lower() else 0.8,
                    source_id=r.repo_id,
                ))

        # Search org entities
        if federation_result:
            for entity in getattr(federation_result, "entities", ()):
                ename = getattr(entity, "entity_name", "")
                etype = getattr(entity, "entity_type", "")
                if q in ename.lower() or q in etype.lower():
                    hits.append(SearchHit(
                        identity=generate_id("hit", "entity", ename, scope=PlatformScope.ORGANIZATION),
                        hit_type="entity",
                        title=f"{ename} ({etype})",
                        description=f"Found in {getattr(entity, 'repository_count', 0)} repositories",
                        score=1.0 if q == ename.lower() else 0.85,
                        source_id=getattr(entity, "org_entity_id", ""),
                    ))

        # Search decisions
        if reasoning_result:
            for d in getattr(reasoning_result, "decisions", ()):
                if q in d.title.lower() or q in d.description.lower():
                    hits.append(SearchHit(
                        identity=generate_id("hit", "decision", d.identity, scope=PlatformScope.ORGANIZATION),
                        hit_type="decision",
                        title=d.title,
                        description=d.description[:120],
                        score=0.9,
                        source_id=d.identity,
                    ))

        # Sort by score descending
        hits.sort(key=lambda h: -h.score)
        applied = tuple(f"{k}={v}" for k, v in (filters or {}).items())
        return OrganizationSearchResult.build(query, tuple(hits), len(repos), applied)