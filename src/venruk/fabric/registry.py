"""GA-8A.1 RepositoryRegistry — stabilized canonical registry.

Owns RepositoryDescriptor instances. Does NOT own RepositoryMemory.
All primary lookups are O(1) using pre-built indexes.
Designed to scale to 5000+ repositories without scan-time overhead.

Canonical API (single name per operation — no duplicates):
  register()             → add or replace a descriptor
  update()               → replace with new descriptor (immutable swap)
  update_fields()        → field-level update via dataclasses.replace()
  remove()               → remove a repository
  lookup()               → O(1) by repo_id
  all_repositories()     → all descriptors
  statistics()           → counts + breakdowns
  find_by_*()            → O(N) secondary lookups
  repositories_by_status() → O(1) from status index
  archived_repositories()  → O(1) from status index
"""
from __future__ import annotations

from venruk.fabric.descriptor import RepositoryDescriptor, RepositoryStatus


class RepositoryRegistry:
    """Canonical registry of all repositories in an organization.

    Owns RepositoryDescriptor only. Never accesses RepositoryMemory.

    Index strategy for 5000 repos
    ------------------------------
    - Primary: dict[repo_id → descriptor]  O(1)
    - Status:  dict[status → set[repo_id]]  O(1) for status queries
    - Owner:   dict[owner → set[repo_id]]   O(1) for owner queries
    - Domain:  dict[domain → set[repo_id]]  O(1) for domain queries
    - Team:    dict[team → set[repo_id]]    O(1) for team queries
    - Tags:    dict[tag → set[repo_id]]     O(1) for tag queries
    - Criticality: dict[criticality → set[repo_id]]  O(1)

    All indexes are maintained on write. Query reads are index-only.
    """

    def __init__(self) -> None:
        # Primary store
        self._repos: dict[str, RepositoryDescriptor] = {}
        # Indexes — all maintained on write operations
        self._by_status: dict[str, set[str]] = {}
        self._by_owner: dict[str, set[str]] = {}
        self._by_domain: dict[str, set[str]] = {}
        self._by_team: dict[str, set[str]] = {}
        self._by_tag: dict[str, set[str]] = {}
        self._by_language: dict[str, set[str]] = {}
        self._by_framework: dict[str, set[str]] = {}
        self._by_criticality: dict[str, set[str]] = {}

    # ── Index maintenance ────────────────────────────────────────────────────

    def _index_add(self, d: RepositoryDescriptor) -> None:
        repo_id = d.repo_id
        self._by_status.setdefault(d.status, set()).add(repo_id)
        if d.owner:
            self._by_owner.setdefault(d.owner, set()).add(repo_id)
        if d.domain:
            self._by_domain.setdefault(d.domain, set()).add(repo_id)
        if d.team:
            self._by_team.setdefault(d.team, set()).add(repo_id)
        if d.criticality:
            self._by_criticality.setdefault(d.criticality, set()).add(repo_id)
        for tag in d.tags:
            self._by_tag.setdefault(tag, set()).add(repo_id)
        for lang in d.languages:
            self._by_language.setdefault(lang, set()).add(repo_id)
        for fw in d.frameworks:
            self._by_framework.setdefault(fw, set()).add(repo_id)

    def _index_remove(self, d: RepositoryDescriptor) -> None:
        repo_id = d.repo_id
        self._by_status.get(d.status, set()).discard(repo_id)
        self._by_owner.get(d.owner, set()).discard(repo_id)
        self._by_domain.get(d.domain, set()).discard(repo_id)
        self._by_team.get(d.team, set()).discard(repo_id)
        self._by_criticality.get(d.criticality, set()).discard(repo_id)
        for tag in d.tags:
            self._by_tag.get(tag, set()).discard(repo_id)
        for lang in d.languages:
            self._by_language.get(lang, set()).discard(repo_id)
        for fw in d.frameworks:
            self._by_framework.get(fw, set()).discard(repo_id)

    def _resolve(self, repo_ids: set[str]) -> tuple[RepositoryDescriptor, ...]:
        return tuple(self._repos[rid] for rid in repo_ids if rid in self._repos)

    # ── Write API ─────────────────────────────────────────────────────────────

    def register(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor:
        """Register or replace a repository descriptor. Updates all indexes."""
        old = self._repos.get(descriptor.repo_id)
        if old is not None:
            self._index_remove(old)
        self._repos[descriptor.repo_id] = descriptor
        self._index_add(descriptor)
        return descriptor

    def update(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor | None:
        """Replace descriptor with a new version. Returns None if not registered."""
        if descriptor.repo_id not in self._repos:
            return None
        return self.register(descriptor)

    def update_fields(self, repo_id: str, **updates: object) -> RepositoryDescriptor | None:
        """Update individual fields via dataclasses.replace. Maintains indexes."""
        current = self._repos.get(repo_id)
        if current is None:
            return None
        import dataclasses
        new = dataclasses.replace(current, **updates)
        return self.register(new)

    def remove(self, repo_id: str) -> None:
        """Remove a repository from the registry. Updates all indexes."""
        old = self._repos.pop(repo_id, None)
        if old is not None:
            self._index_remove(old)

    # ── Primary lookup (O(1)) ─────────────────────────────────────────────────

    def lookup(self, repo_id: str) -> RepositoryDescriptor | None:
        """O(1) lookup by repository ID."""
        return self._repos.get(repo_id)

    # ── Bulk queries ──────────────────────────────────────────────────────────

    def all_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        """All registered repositories."""
        return tuple(self._repos.values())

    # ── Status queries (O(1) index) ───────────────────────────────────────────

    def repositories_by_status(self, status: str) -> tuple[RepositoryDescriptor, ...]:
        """O(1) index lookup by lifecycle status."""
        return self._resolve(self._by_status.get(status, set()))

    def active_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return self.repositories_by_status(RepositoryStatus.ACTIVE.value)

    def stale_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return self.repositories_by_status(RepositoryStatus.STALE.value)

    def archived_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return self.repositories_by_status(RepositoryStatus.ARCHIVED.value)

    def failed_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return self.repositories_by_status(RepositoryStatus.FAILED.value)

    # ── Attribute queries (O(1) index) ────────────────────────────────────────

    def find_by_owner(self, owner: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_owner.get(owner, set()))

    def find_by_domain(self, domain: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_domain.get(domain, set()))

    def find_by_team(self, team: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_team.get(team, set()))

    def lookup_by_tag(self, tag: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_tag.get(tag, set()))

    def find_by_language(self, language: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_language.get(language, set()))

    def find_by_framework(self, framework: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_framework.get(framework, set()))

    def find_by_criticality(self, criticality: str) -> tuple[RepositoryDescriptor, ...]:
        return self._resolve(self._by_criticality.get(criticality, set()))

    # ── Name search (O(N), only when necessary) ──────────────────────────────

    def find_by_name(self, name: str) -> tuple[RepositoryDescriptor, ...]:
        """O(N) name substring search. Use sparingly at scale."""
        n = name.lower()
        return tuple(d for d in self._repos.values() if n in d.display_name.lower())

    # ── Statistics ────────────────────────────────────────────────────────────

    def statistics(self) -> dict[str, object]:
        """Registry statistics — all derived from indexes, O(1) per status."""
        total = len(self._repos)
        return {
            "total_repos": total,
            "active": len(self._by_status.get(RepositoryStatus.ACTIVE.value, set())),
            "stale": len(self._by_status.get(RepositoryStatus.STALE.value, set())),
            "archived": len(self._by_status.get(RepositoryStatus.ARCHIVED.value, set())),
            "failed": len(self._by_status.get(RepositoryStatus.FAILED.value, set())),
            "registering": len(self._by_status.get(RepositoryStatus.REGISTERING.value, set())),
            "removed": len(self._by_status.get(RepositoryStatus.REMOVED.value, set())),
            "domains": len(self._by_domain),
            "unique_languages": len(self._by_language),
            "domain_list": sorted(self._by_domain.keys()),
            "language_list": sorted(self._by_language.keys()),
        }

    def health_summary(self) -> dict[str, object]:
        """Repository health summary across the fleet.

        Includes activity breakdown, domain coverage, and technology distribution.
        """
        stats = self.statistics()
        repos = list(self._repos.values())
        active = [r for r in repos if r.is_active]
        critical = [r for r in active if r.criticality == "critical"]
        return {
            **stats,
            "critical_repos": len(critical),
            "stale_count": stats["stale"],
            "health": "healthy" if stats["active"] > 0 and stats["stale"] == 0 else "needs_attention",
        }

    @property
    def is_empty(self) -> bool:
        return len(self._repos) == 0

    # ── Backward compatibility ─────────────────────────────────────────────────

    def list_all(self) -> tuple[RepositoryDescriptor, ...]:
        """Deprecated: use all_repositories(). Kept for backward compatibility."""
        return self.all_repositories()

    def stats(self) -> dict[str, object]:
        """Deprecated: use statistics(). Kept for backward compatibility."""
        s = self.statistics()
        return {"total": s["total_repos"], "active": s["active"],
                "stale": s["stale"], "archived": s["archived"]}