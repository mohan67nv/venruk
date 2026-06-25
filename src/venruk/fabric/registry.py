"""GA-8A RepositoryRegistry — repository lifecycle management.

Owns RepositoryDescriptor instances. Does NOT own RepositoryMemory.
Provides CRUD, search, and statistics for the repository fleet.

Federation principle: Registry owns identity. Memory owns intelligence.
"""
from __future__ import annotations

from venruk.fabric.descriptor import RepositoryDescriptor, RepositoryStatus


class RepositoryRegistry:
    """Canonical registry of all repositories in an organization.

    Owns RepositoryDescriptor only. Never accesses RepositoryMemory.
    All lookups are O(1) on repo_id and O(N) on other attributes.
    """

    def __init__(self) -> None:
        self._repos: dict[str, RepositoryDescriptor] = {}

    def register(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor:
        """Register or re-register a repository descriptor."""
        self._repos[descriptor.repo_id] = descriptor
        return descriptor

    def update(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor | None:
        """Replace a repository descriptor with a new version.

        Returns None if the repo_id was not previously registered.
        """
        if descriptor.repo_id not in self._repos:
            return None
        self._repos[descriptor.repo_id] = descriptor
        return descriptor

    def update_fields(self, repo_id: str, **updates: object) -> RepositoryDescriptor | None:
        """Update individual fields on an existing descriptor."""
        current = self._repos.get(repo_id)
        if current is None:
            return None
        import dataclasses
        new = dataclasses.replace(current, **updates)
        self._repos[repo_id] = new
        return new

    def remove(self, repo_id: str) -> None:
        """Remove a repository from the registry permanently."""
        self._repos.pop(repo_id, None)

    # ── Query: O(1) ─────────────────────────────────────────────────────────

    def lookup(self, repo_id: str) -> RepositoryDescriptor | None:
        """O(1) lookup by repository ID."""
        return self._repos.get(repo_id)

    # ── Query: O(N) ─────────────────────────────────────────────────────────

    def all_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        """All registered repositories."""
        return tuple(self._repos.values())

    def list_all(self) -> tuple[RepositoryDescriptor, ...]:
        """Alias for all_repositories() — backward compatible."""
        return self.all_repositories()

    def find_by_name(self, name: str) -> tuple[RepositoryDescriptor, ...]:
        n = name.lower()
        return tuple(d for d in self._repos.values() if n in d.display_name.lower())

    def find_by_owner(self, owner: str) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if d.owner == owner)

    def find_by_domain(self, domain: str) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if d.domain == domain)

    def find_by_team(self, team: str) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if d.team == team)

    def find_by_language(self, language: str) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if language in d.languages)

    def find_by_framework(self, framework: str) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if framework in d.frameworks)

    def lookup_by_tag(self, tag: str) -> tuple[RepositoryDescriptor, ...]:
        """Find all repositories with a given tag."""
        return tuple(d for d in self._repos.values() if tag in d.tags)

    # ── Lifecycle queries ────────────────────────────────────────────────────

    def active_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if d.is_active)

    def stale_repositories(self) -> tuple[RepositoryDescriptor, ...]:
        return tuple(d for d in self._repos.values() if d.is_stale)

    # ── Statistics ───────────────────────────────────────────────────────────

    def statistics(self) -> dict[str, int | list]:
        """Registry statistics — count by lifecycle status and dimensions."""
        repos = list(self._repos.values())
        total = len(repos)
        active = sum(1 for d in repos if d.status == RepositoryStatus.ACTIVE.value)
        stale = sum(1 for d in repos if d.status == RepositoryStatus.STALE.value)
        archived = sum(1 for d in repos if d.status == RepositoryStatus.ARCHIVED.value)
        removed = sum(1 for d in repos if d.status == RepositoryStatus.REMOVED.value)
        domains = sorted(set(d.domain for d in repos if d.domain))
        languages = sorted(set(l for d in repos for l in d.languages))
        return {
            "total_repos": total,
            "total": total,  # backward compat alias
            "active": active,
            "stale": stale,
            "archived": archived,
            "removed": removed,
            "domains": len(domains),
            "domain_list": domains,
            "unique_languages": len(languages),
            "language_list": languages,
        }

    def stats(self) -> dict[str, int | list]:
        """Alias for statistics() — backward compatible."""
        return self.statistics()

    def health_summary(self) -> dict[str, object]:
        """Alias for backward compatibility."""
        return self.statistics()

    @property
    def is_empty(self) -> bool:
        return len(self._repos) == 0