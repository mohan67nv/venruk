"""GA-8A.1 RepositoryDescriptor — canonical repository identity (stabilized).

Every repository in the Engineering Intelligence Fabric is represented
by exactly one RepositoryDescriptor. No raw repo_id strings propagate
beyond the registry.

Federation principle: RepositoryDescriptor owns identity metadata.
RepositoryMemory owns intelligence. They never mix.

Stabilization changes (GA-8A.1):
  - Extended RepositoryStatus with REGISTERING, FAILED, UNKNOWN states
  - Added maturity, compliance_profile, deployment_env, repo_type fields
  - These fields were justified as durable metadata (10+ year lifespan)
  - Fields NOT added: health_snapshot (belongs to RepositoryMemory),
    trust_level (belongs to policy engine, GA-9)
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from venruk.platform import (
    PlatformResult,
    PlatformScope,
    PlatformVersion,
    PlatformProvenance,
    generate_id,
    platform_version_for,
)


class RepositoryStatus(str, Enum):
    """Complete lifecycle states for a repository in the fabric.

    Lifecycle flow:
      REGISTERING → ACTIVE → STALE → ARCHIVED → REMOVED
                  ↘ FAILED (any time a scan fails consistently)
                  ↘ UNKNOWN (status cannot be determined)

    States
    ------
    REGISTERING:  Repository being added to the fabric. Not yet scanned.
    ACTIVE:       Repository is actively scanned and intelligence is current.
    STALE:        Repository has not been scanned within the staleness window.
    ARCHIVED:     Repository is retained in memory but excluded from queries.
    FAILED:       Repository scans have failed persistently.
    REMOVED:      Repository has been purged (audit trail retained).
    UNKNOWN:      Status cannot be determined (e.g., connectivity issue).
    """
    REGISTERING = "registering"
    ACTIVE = "active"
    STALE = "stale"
    ARCHIVED = "archived"
    FAILED = "failed"
    REMOVED = "removed"
    UNKNOWN = "unknown"


class RepositoryMaturity(str, Enum):
    """Repository engineering maturity level.

    Informs cross-repository recommendations and risk scoring.
    """
    PROTOTYPE = "prototype"    # experimental, low stability expectations
    DEVELOPING = "developing"  # in active development, not production
    STABLE = "stable"          # production-stable, established practices
    MATURE = "mature"          # long-lived, strong practices, low churn
    LEGACY = "legacy"          # maintained but not actively developed
    DEPRECATED = "deprecated"  # scheduled for removal


class RepositoryType(str, Enum):
    """Repository type classification.

    Informs architecture discovery and fleet-wide pattern analysis.
    """
    SERVICE = "service"           # backend service or API
    LIBRARY = "library"           # shared library or SDK
    FRONTEND = "frontend"         # UI or web frontend
    INFRASTRUCTURE = "infrastructure"  # IaC, platform, config
    TOOL = "tool"                 # developer tool or CLI
    DATA = "data"                 # data pipeline or analytics
    MOBILE = "mobile"             # mobile application
    DOCUMENTATION = "documentation"  # docs only
    MONOREPO = "monorepo"         # multiple services in one repo
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RepositoryDescriptor(PlatformResult):
    """
    Canonical identity and metadata for a repository.

    This is the ONLY object representing a repository throughout
    Generation 2. It carries identity, ownership, lifecycle, and
    trust metadata. It does NOT carry repository intelligence —
    that belongs to RepositoryMemory.

    Field design principle
    ----------------------
    Every field must remain useful for 10+ years.
    Fields that change frequently belong to RepositoryMemory (runtime intelligence).
    Fields that describe identity and classification belong here.

    NOT included (and why)
    ----------------------
    - health_snapshot: belongs to RepositoryMemory (runtime intelligence)
    - trust_level: belongs to policy engine (GA-9, not GA-8)
    - scan_results: belongs to IntelligenceStore
    - capability_catalog: belongs to CapabilityEngine
    """
    # ── Core identity ────────────────────────────────────────────────────────
    repo_id: str = ""
    display_name: str = ""
    repo_path: str = ""          # local filesystem path (optional, air-gapped)
    remote_url: str = ""         # GitHub, GitLab, Bitbucket URL
    default_branch: str = "main"

    # ── Ownership ────────────────────────────────────────────────────────────
    owner: str = ""              # individual owner or team identifier
    team: str = ""               # engineering team responsible
    domain: str = ""             # business domain (e.g., "payments", "auth")

    # ── Classification (durable, identity-level metadata) ───────────────────
    repo_type: str = RepositoryType.UNKNOWN.value      # service, library, etc.
    maturity: str = RepositoryMaturity.DEVELOPING.value  # maturity level
    criticality: str = "medium"  # "critical" | "high" | "medium" | "low"
    visibility: str = "private"  # "private" | "internal" | "public"
    compliance_profile: str = ""  # e.g., "pci", "hipaa", "sox", "none"
    deployment_env: str = ""     # e.g., "production", "staging", "internal"

    # ── Technical characteristics ────────────────────────────────────────────
    languages: tuple[str, ...] = ()
    frameworks: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()

    # ── Lifecycle ────────────────────────────────────────────────────────────
    status: str = RepositoryStatus.REGISTERING.value
    created_at: datetime | None = None
    registered_at: datetime | None = None
    last_scan: datetime | None = None
    last_sync: datetime | None = None
    scan_count: int = 0

    # ── Platform integration ─────────────────────────────────────────────────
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
        repo_type: str = RepositoryType.UNKNOWN.value,
        maturity: str = RepositoryMaturity.DEVELOPING.value,
        languages: tuple[str, ...] = (),
        frameworks: tuple[str, ...] = (),
        criticality: str = "medium",
        visibility: str = "private",
        compliance_profile: str = "",
        deployment_env: str = "",
        tags: tuple[str, ...] = (),
        status: str = RepositoryStatus.REGISTERING.value,
    ) -> "RepositoryDescriptor":
        """Build a RepositoryDescriptor with trust metadata auto-populated."""
        import datetime as dt
        vers = platform_version_for("fabric", "fabric/1.0")
        prov = PlatformProvenance(
            engine_name="fabric",
            engine_version="fabric/1.0",
        )
        return cls(
            identity=generate_id("repo", repo_id, scope=PlatformScope.ORGANIZATION),
            version=vers,
            provenance=prov,
            repo_id=repo_id,
            display_name=display_name,
            repo_path=repo_path,
            remote_url=remote_url,
            owner=owner,
            domain=domain,
            team=team,
            repo_type=repo_type,
            maturity=maturity,
            languages=languages,
            frameworks=frameworks,
            criticality=criticality,
            visibility=visibility,
            compliance_profile=compliance_profile,
            deployment_env=deployment_env,
            tags=tags,
            status=status,
            registered_at=dt.datetime.now(dt.UTC),
        )

    def activate(self) -> "RepositoryDescriptor":
        """Return a new descriptor with ACTIVE status."""
        import dataclasses
        return dataclasses.replace(self, status=RepositoryStatus.ACTIVE.value)

    def mark_stale(self) -> "RepositoryDescriptor":
        """Return a new descriptor with STALE status."""
        import dataclasses
        return dataclasses.replace(self, status=RepositoryStatus.STALE.value)

    @property
    def fingerprint(self) -> str:
        """Deterministic fingerprint based on repo_id + path + remote_url.

        Changes when structural identity changes. Uses SHA-256.
        """
        content = f"{self.repo_id}::{self.repo_path}::{self.remote_url}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    @property
    def is_active(self) -> bool:
        return self.status == RepositoryStatus.ACTIVE.value

    @property
    def is_stale(self) -> bool:
        return self.status == RepositoryStatus.STALE.value

    @property
    def is_archived(self) -> bool:
        return self.status == RepositoryStatus.ARCHIVED.value

    @property
    def is_queryable(self) -> bool:
        """Whether this repository should participate in federation queries."""
        return self.status in (RepositoryStatus.ACTIVE.value,)