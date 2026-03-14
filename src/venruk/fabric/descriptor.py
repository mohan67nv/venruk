"""GA-8A RepositoryDescriptor — canonical repository identity.

Every repository in the Engineering Intelligence Fabric is represented
by exactly one RepositoryDescriptor. No raw repo_id strings propagate
beyond the registry.

Federation principle: RepositoryDescriptor owns identity metadata.
RepositoryMemory owns intelligence. They never mix.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from venruk.platform import PlatformResult, PlatformScope, generate_id


class RepositoryStatus(str, Enum):
    """Repository lifecycle states."""
    ACTIVE = "active"
    STALE = "stale"
    ARCHIVED = "archived"
    REMOVED = "removed"


@dataclass(frozen=True)
class RepositoryDescriptor(PlatformResult):
    """
    Canonical identity and metadata for a repository.

    This is the ONLY object representing a repository throughout
    Generation 2. It carries identity, ownership, lifecycle, and
    trust metadata. It does NOT carry repository intelligence —
    that belongs to RepositoryMemory.

    Fields
    ------
    repo_id:         unique repository identifier within the organization
    display_name:    human-readable name
    repo_path:       local filesystem path (optional)
    remote_url:      remote URL (GitHub, GitLab, etc.)
    default_branch:  default branch name
    owner:           individual or team owner name
    team:            engineering team
    domain:          business domain (e.g., "payments", "auth")
    languages:       detected programming languages
    frameworks:      detected frameworks
    criticality:     "critical" | "high" | "medium" | "low"
    visibility:      "private" | "internal" | "public"
    tags:            arbitrary classification tags
    status:          lifecycle status (RepositoryStatus enum value)
    scan_count:      number of times this repo has been analyzed
    platform_versions: engine versions from most recent scan
    """
    # Identity
    repo_id: str = ""
    display_name: str = ""
    repo_path: str = ""
    remote_url: str = ""
    default_branch: str = "main"

    # Ownership
    owner: str = ""
    team: str = ""
    domain: str = ""

    # Characteristics
    languages: tuple[str, ...] = ()
    frameworks: tuple[str, ...] = ()
    criticality: str = "medium"  # "critical" | "high" | "medium" | "low"
    visibility: str = "private"  # "private" | "internal" | "public"
    tags: tuple[str, ...] = ()

    # Lifecycle
    status: str = RepositoryStatus.ACTIVE.value
    created_at: datetime | None = None
    registered_at: datetime | None = None
    last_scan: datetime | None = None
    last_sync: datetime | None = None
    scan_count: int = 0

    # Platform
    platform_versions: dict[str, str] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        repo_id: str,
        display_name: str,
        repo_path: str = "",
        remote_url: str = "",
        owner: str = "",
        domain: str = "",
        team: str = "",
        languages: tuple[str, ...] = (),
        frameworks: tuple[str, ...] = (),
        criticality: str = "medium",
        visibility: str = "private",
        tags: tuple[str, ...] = (),
    ) -> "RepositoryDescriptor":
        import datetime as dt
        return cls(
            identity=generate_id("repo", repo_id, scope=PlatformScope.ORGANIZATION),
            repo_id=repo_id,
            display_name=display_name,
            repo_path=repo_path,
            remote_url=remote_url,
            owner=owner,
            domain=domain,
            team=team,
            languages=languages,
            frameworks=frameworks,
            criticality=criticality,
            visibility=visibility,
            tags=tags,
            registered_at=dt.datetime.now(dt.UTC),
            status=RepositoryStatus.ACTIVE.value,
        )

    @property
    def fingerprint(self) -> str:
        """Deterministic fingerprint based on repo_id + path + remote_url.

        Changes when any of these change, signaling a structural change
        to the repository identity. Uses SHA-256 for determinism.
        """
        content = f"{self.repo_id}::{self.repo_path}::{self.remote_url}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    @property
    def is_active(self) -> bool:
        return self.status == RepositoryStatus.ACTIVE.value

    @property
    def is_stale(self) -> bool:
        return self.status == RepositoryStatus.STALE.value