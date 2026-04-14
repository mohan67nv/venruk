"""Rule pack data models — Phase 5 Layer 1."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Callable

from venruk.core.models import Finding, ScanContext
from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)

RULEPACK_API_VERSION = "rulepack/1.0"


class RuleCategory(str, Enum):
    INJECTION = "injection"
    CRYPTO = "crypto"
    SECRETS = "secrets"
    IAC = "iac"
    SUPPLY_CHAIN = "supply_chain"
    CONFIG = "config"
    QUALITY = "quality"
    WEB = "web"


class RuleSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


RuleExecutor = Callable[[ScanContext, str, str], list[Finding]]


@dataclass(frozen=True)
class RuleTrustMetadata:
    """Trust envelope attached to every rule definition."""

    rule_id: str
    pack_id: str
    pack_version: str
    platform_version: PlatformVersion
    provenance: PlatformProvenance
    confidence: PlatformConfidence
    lifecycle: PlatformLifecycle
    scope: PlatformScope
    content_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "pack_id": self.pack_id,
            "pack_version": self.pack_version,
            "platform_version": self.platform_version.to_dict(),
            "provenance": {
                "engine_name": self.provenance.engine_name,
                "engine_version": self.provenance.engine_version,
            },
            "confidence": {
                "score": self.confidence.score,
                "source": self.confidence.source,
                "explanation": self.confidence.explanation,
            },
            "lifecycle": {
                "produced_at": (
                    self.lifecycle.produced_at.isoformat()
                    if self.lifecycle.produced_at
                    else None
                ),
                "core_version": self.lifecycle.core_version,
            },
            "scope": self.scope.value,
            "content_hash": self.content_hash,
        }


@dataclass(frozen=True)
class RuleMetadata:
    rule_id: str
    title: str
    description: str
    category: RuleCategory
    severity: RuleSeverity
    tags: tuple[str, ...] = ()
    languages: tuple[str, ...] = ()
    cwe_ids: tuple[str, ...] = ()
    owasp: tuple[str, ...] = ()
    version: str = "1.0.0"
    enabled: bool = True
    trust: RuleTrustMetadata | None = None

    def normalized_severity(self) -> str:
        return self.severity.value


@dataclass
class RuleDefinition:
    """A single rule with metadata and executor."""

    metadata: RuleMetadata
    execute: RuleExecutor

    @property
    def rule_id(self) -> str:
        return self.metadata.rule_id


@dataclass(frozen=True)
class RulePackManifest:
    pack_id: str
    name: str
    version: str
    description: str
    languages: tuple[str, ...]
    rule_count: int
    tags: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "languages": list(self.languages),
            "rule_count": self.rule_count,
            "tags": list(self.tags),
            "created_at": self.created_at.isoformat(),
        }


def build_rule_trust(
    *,
    rule_id: str,
    pack_id: str,
    pack_version: str,
    content: str,
) -> RuleTrustMetadata:
    """Attach platform trust metadata to a rule."""
    content_hash = generate_id("rule", rule_id, content)
    return RuleTrustMetadata(
        rule_id=rule_id,
        pack_id=pack_id,
        pack_version=pack_version,
        platform_version=PlatformVersion(
            platform_api_version=RULEPACK_API_VERSION,
            engine_version=f"rulepack/{pack_version}",
        ),
        provenance=PlatformProvenance(
            engine_name="rulepack",
            engine_version=pack_version,
        ),
        confidence=PlatformConfidence(
            score=0.85,
            source="rulepack-static-analysis",
            explanation="Deterministic pattern rule",
        ),
        lifecycle=PlatformLifecycle(produced_at=datetime.now(UTC)),
        scope=PlatformScope.REPOSITORY,
        content_hash=content_hash,
    )
