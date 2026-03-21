"""GA-9 Snapshot Policy — enterprise compliance, retention, GDPR, archival."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import PlatformArtifact, PlatformScope, generate_id, platform_version_for

POLICY_VERSION: str = "snapshot-policy/1.0"


@dataclass(frozen=True)
class RetentionPolicy(PlatformArtifact):
    """Controls how long snapshots are retained before archival or deletion."""
    active_days: int = 90          # days before moving to archive
    archive_days: int = 730        # days in archive (2 years)
    cold_storage_days: int = 3650  # days in cold storage (10 years)
    keep_checkpoints_forever: bool = True

    @classmethod
    def default(cls) -> "RetentionPolicy":
        return cls(identity=generate_id("pol", "retention", scope=PlatformScope.ORGANIZATION))


@dataclass(frozen=True)
class CompressionPolicy(PlatformArtifact):
    """Controls snapshot compression strategy."""
    enabled: bool = True
    algorithm: str = "incremental"  # incremental | full | none
    min_snapshots_for_delta: int = 5


@dataclass(frozen=True)
class EncryptionPolicy(PlatformArtifact):
    """Controls encryption at rest for snapshots."""
    enabled: bool = False  # disabled by default for air-gapped
    algorithm: str = "AES-256-GCM"
    key_provider: str = "local"  # local | kms | vault


@dataclass(frozen=True)
class ArchivePolicy(PlatformArtifact):
    """Controls how snapshots are archived."""
    archive_enabled: bool = True
    archive_after_days: int = 90
    archive_location: str = "cold_storage"
    keep_summary_only: bool = True  # only keep summary, not full content


@dataclass(frozen=True)
class CleanupPolicy(PlatformArtifact):
    """Controls cleanup of expired snapshots."""
    cleanup_enabled: bool = True
    cleanup_after_days: int = 3650
    require_legal_hold_check: bool = True


@dataclass(frozen=True)
class StoragePolicy(PlatformArtifact):
    """Controls storage backend selection."""
    backend: str = "filesystem"  # filesystem | s3 | gcs | azure | inmemory
    path: str = ""
    max_size_gb: float = 100.0
    partition_by: str = "year"  # year | month | subject


@dataclass(frozen=True)
class LegalHoldPolicy(PlatformArtifact):
    """Prevents deletion of snapshots under legal hold."""
    enabled: bool = False
    hold_reason: str = ""
    applied_until: str = ""  # ISO date or "indefinite"


@dataclass(frozen=True)
class GDPRPolicy(PlatformArtifact):
    """GDPR compliance policy for snapshots."""
    enable_right_to_erasure: bool = True
    erasure_tombstone_retention_days: int = 2555  # 7 years
    personal_data_fields: tuple[str, ...] = ()   # fields that may contain PII
    allow_anonymization: bool = True


@dataclass(frozen=True)
class SnapshotPolicy(PlatformArtifact):
    """Complete snapshot policy combining all policy dimensions.

    Enterprise usage: configure once, applied to all snapshots.
    Supports: Enterprise SaaS, On-prem, Air-gapped, Compliance.
    """
    organization_id: str = ""
    retention: RetentionPolicy = field(default_factory=RetentionPolicy.default)
    compression: CompressionPolicy = field(default_factory=CompressionPolicy)
    encryption: EncryptionPolicy = field(default_factory=EncryptionPolicy)
    archive: ArchivePolicy = field(default_factory=ArchivePolicy)
    cleanup: CleanupPolicy = field(default_factory=CleanupPolicy)
    storage: StoragePolicy = field(default_factory=StoragePolicy)
    legal_hold: LegalHoldPolicy = field(default_factory=LegalHoldPolicy)
    gdpr: GDPRPolicy = field(default_factory=GDPRPolicy)

    @classmethod
    def default(cls, organization_id: str = "") -> "SnapshotPolicy":
        """Default policy suitable for most deployments."""
        return cls(
            identity=generate_id("policy", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id,
        )

    @classmethod
    def enterprise_saas(cls, organization_id: str = "") -> "SnapshotPolicy":
        """Policy for enterprise SaaS deployments."""
        return cls(
            identity=generate_id("policy-saas", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id,
            encryption=EncryptionPolicy(enabled=True),
            gdpr=GDPRPolicy(enable_right_to_erasure=True),
            legal_hold=LegalHoldPolicy(enabled=True),
        )

    @classmethod
    def air_gapped(cls, organization_id: str = "") -> "SnapshotPolicy":
        """Policy for air-gapped / on-prem deployments."""
        return cls(
            identity=generate_id("policy-airgapped", organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=organization_id,
            encryption=EncryptionPolicy(enabled=False),
            storage=StoragePolicy(backend="filesystem"),
        )