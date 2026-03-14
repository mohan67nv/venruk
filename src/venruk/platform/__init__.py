"""GA-7.2A Platform Core — canonical contracts and shared infrastructure.

This package provides the Platform Core: the common architectural contracts
that every Venruk engine builds upon. It does NOT contain repository intelligence.
It contains the reusable infrastructure that unifies metrics, diagnostics,
version tracking, provenance, identity, and lifecycle management across all engines.

Architecture
------------
  PlatformArtifact          ←─ base for ALL platform objects
    ├── PlatformMetrics     ←─ every engine's metrics inherits from this
    ├── PlatformDiagnostics ←─ every engine's diagnostics inherits from this
    └── PlatformResult      ←─ every engine's result object inherits from this
    ├── PlatformVersion     ←─ canonical version carrier
    ├── PlatformProvenance  ←─ provenance metadata
    └── PlatformConfidence  ←─ normalized confidence scoring

  Shared utilities:
    - generate_id()         ←─ deterministic, restart-safe ID generation
    - Clock                 ←─ injectable clock for deterministic replay

  Error hierarchy:
    - PlatformError
    ├── EngineFailureError
    ├── ConfigurationError
    └── DataIntegrityError

Design goals
------------
  - Immutable contracts (all dataclasses frozen)
  - Minimal allocations (default objects on common classes)
  - Inheritable (subclass, don't copy-paste)
  - No dependency on any intelligence engine
  - No repository traversal
  - Zero filesystem I/O
  - Zero network I/O

Ten-Year Assessment
-------------------
By providing common contracts, the Platform Core ensures that every future
engine starts from the same foundation. Adding a new engine in 2030 should
feel identical to adding one today — import PlatformResult, inherit, done.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from enum import Enum
from typing import Any, ClassVar


# ══════════════════════════════════════════════════════════════════════════════
# Shared utilities
# ══════════════════════════════════════════════════════════════════════════════

PLATFORM_CORE_VERSION: str = "platform-core/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# PlatformScope — canonical scope for identity namespacing
# ══════════════════════════════════════════════════════════════════════════════

class PlatformScope(str, Enum):
    """
    Canonical scope for identity namespacing across organization scales.

    Every entity, result, and artifact in the platform exists within a scope.
    Within a single scope, IDs must be unique. Across scopes, the same entity
    name may produce different IDs because the scope is part of the identity.

    Generation 1 operates at REPOSITORY scope (default for backward compat).
    Generation 2 introduces WORKSPACE and ORGANIZATION scopes for fleet-level
    intelligence.

    Values
    ------
    REPOSITORY:    per-repository identity (default, backward compatible)
    WORKSPACE:     cross-repository workspace (e.g., monorepo subset)
    ORGANIZATION:  entire engineering organization
    ENTERPRISE:    multi-tenant enterprise deployment
    GLOBAL:        world-unique identity (no scope boundary)
    """
    REPOSITORY = "repository"
    WORKSPACE = "workspace"
    ORGANIZATION = "organization"
    ENTERPRISE = "enterprise"
    GLOBAL = "global"


def generate_id(prefix: str, *parts: str, scope: str = "") -> str:
    """Generate a deterministic, restart-safe ID.

    Uses SHA-256 hashing, NOT Python's built-in ``hash()`` which is
    randomized by ``PYTHONHASHSEED``.

    Parameters
    ----------
    prefix: identifier prefix (e.g., "ent", "dec", "cor", "ini")
    parts:  zero or more strings that uniquely identify this entity.
            Joined with ``::`` as separator before hashing.
    scope:  optional scope identifier for cross-repo uniqueness.
            When empty (default), produces Generation 1 compatible IDs.
            When set (e.g., "repo-37"), the scope is prepended to the
            hash input, producing scope-unique IDs.

            Prefer passing a PlatformScope member:
                generate_id("ent", "AuthService", scope=PlatformScope.REPOSITORY)

    Returns
    -------
    ``f"{prefix}.{sha256_hex[:16]}"``

    Examples
    --------
    >>> generate_id("ent", "module", "AuthService")
    'ent.a1b2c3d4e5f6a7b8'
    >>> generate_id("ent", "module", "AuthService", scope="repo-37")
    'ent.9a8b7c6d5e4f3a2b'
    >>> # Backward compatible: existing calls without scope produce same IDs
    >>> old_id = generate_id("ent", "module", "AuthService")
    >>> new_id = generate_id("ent", "module", "AuthService", scope="")
    >>> old_id == new_id  # True — backward compatible
    """
    if scope:
        content = f"{scope}::{':'.join(parts)}"
    else:
        content = "::".join(parts)
    digest = hashlib.sha256(content.encode()).hexdigest()[:16]
    return f"{prefix}.{digest}"


class Clock:
    """Injectable clock for deterministic replay.

    Production code uses ``Clock()`` for real UTC time.
    Tests and audit replays use ``Clock(frozen=...)`` for deterministic timestamps.

    Usage
    -----
    >>> clock = Clock()
    >>> clock.now()  # real UTC now
    >>> frozen = Clock(frozen=datetime(2024, 1, 1, tzinfo=UTC))
    >>> frozen.now()  # always the same
    """

    def __init__(
        self,
        frozen: datetime | None = None,
        offset: timedelta = timedelta(0),
    ) -> None:
        self._frozen = frozen
        self._offset = offset

    def now(self) -> datetime:
        if self._frozen is not None:
            return self._frozen
        return datetime.now(UTC) + self._offset


# ══════════════════════════════════════════════════════════════════════════════
# Error hierarchy
# ══════════════════════════════════════════════════════════════════════════════

class PlatformError(Exception):
    """Base exception for all platform-level errors."""
    pass


class EngineFailureError(PlatformError):
    """An engine failed during execution.

    Carries the engine name for downstream consumers to identify which
    sub-system produced the error without inspecting tracebacks.
    """

    def __init__(self, message: str, engine_name: str = "unknown") -> None:
        self.engine_name = engine_name
        super().__init__(f"[{engine_name}] {message}")


class ConfigurationError(PlatformError):
    """Invalid or missing configuration."""
    pass


class DataIntegrityError(PlatformError):
    """Persisted data is corrupt, missing, or from an incompatible version."""
    pass


# ══════════════════════════════════════════════════════════════════════════════
# Version
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformVersion:
    """
    Canonical version information for a platform artifact.

    Carries ALL known engine versions so that consumers can determine
    exactly which versions of which engines produced this result.

    This replaces the 37 separate *_VERSION constants scattered across
    the codebase with a single structured object.

    Fields
    ------
    platform_api_version: version of the platform API (GA-7D).
    engine_version:       version of the engine that produced this artifact.
    knowledge_version:    version of GA-5D knowledge layer consumed.
    memory_version:       version of GA-7B memory layer consumed.
    reasoning_version:    version of GA-6A reasoning consumed.
    correlation_version:  version of GA-6B correlation consumed.
    evolution_version:    version of GA-6C evolution consumed.
    capability_version:   version of GA-7C capabilities consumed.
    config_hash:          hash of the configuration used.
    policy_version:       version of active trust/security policies.
    """
    # Two required fields — every artifact must declare its source
    platform_api_version: str
    engine_version: str

    # Optional downstream dependency versions
    knowledge_version: str = ""
    memory_version: str = ""
    reasoning_version: str = ""
    correlation_version: str = ""
    evolution_version: str = ""
    capability_version: str = ""
    config_hash: str = ""
    policy_version: str = ""

    def to_dict(self) -> dict[str, str]:
        """Serialize to a JSON-compatible dict."""
        return {
            "platform_api_version": self.platform_api_version,
            "engine_version": self.engine_version,
            "knowledge_version": self.knowledge_version,
            "memory_version": self.memory_version,
            "reasoning_version": self.reasoning_version,
            "correlation_version": self.correlation_version,
            "evolution_version": self.evolution_version,
            "capability_version": self.capability_version,
            "config_hash": self.config_hash,
            "policy_version": self.policy_version,
        }

    @classmethod
    def from_dict(cls, d: dict[str, str]) -> "PlatformVersion":
        """Deserialize from a dict."""
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


# ══════════════════════════════════════════════════════════════════════════════
# Confidence
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformConfidence:
    """
    Normalized confidence score with source attribution.

    Replaces ad-hoc confidence fields on individual result objects.
    Ensures every engine reports confidence uniformly.

    Fields
    ------
    score:           0.0–1.0 normalized confidence.
    source:          which engine/mechanism produced this score.
    explanation:     human-readable justification.
    """
    score: float = 0.0
    source: str = ""
    explanation: str = ""

    @property
    def is_high(self) -> bool:
        return self.score >= 0.8

    @property
    def is_low(self) -> bool:
        return self.score < 0.3


# ══════════════════════════════════════════════════════════════════════════════
# Lifecycle
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformLifecycle:
    """
    Lifecycle metadata for a platform artifact.

    Tracks when this artifact was produced and by which version of
    the platform core.

    Fields
    ------
    produced_at:      UTC timestamp of creation.
    core_version:     version of the Platform Core that produced this.
    """
    produced_at: datetime | None = None
    core_version: str = PLATFORM_CORE_VERSION


# ══════════════════════════════════════════════════════════════════════════════
# Provenance
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformProvenance:
    """
    Unified provenance carrier for all platform artifacts.

    Replaces the ad-hoc version fields scattered across result objects.
    Carries both the engine that produced this artifact AND the versions
    of downstream engines it consumed.

    Fields
    ------
    engine_name:        which engine produced this artifact.
    engine_version:     version of the producing engine.
    consumed_versions:  versions of downstream engines consumed.
                        Keys: "knowledge", "memory", "reasoning",
                        "correlation", "evolution", "capabilities".
    produced_at:        UTC timestamp.
    """
    engine_name: str
    engine_version: str
    consumed_versions: dict[str, str] = field(default_factory=dict)
    produced_at: datetime | None = None


# ══════════════════════════════════════════════════════════════════════════════
# PlatformArtifact — the root of the hierarchy
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformArtifact:
    """
    Root base class for every platform object.

    Every metrics, diagnostics, result, and model object in the platform
    must inherit from this class. It provides the common contract:
    version info, provenance, lifecycle, and identity.

    Fields
    ------
    identity:      unique identifier for this artifact.
    version:       version information (schema + engine).
    provenance:    provenance metadata.
    lifecycle:     lifecycle metadata.
    confidence:    normalized confidence score.
    tenant_id:     multi-tenant isolation identifier.
    """
    identity: str = ""
    version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version=PLATFORM_CORE_VERSION,
            engine_version=PLATFORM_CORE_VERSION,
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="platform-core",
            engine_version=PLATFORM_CORE_VERSION,
        )
    )
    lifecycle: PlatformLifecycle = field(
        default_factory=lambda: PlatformLifecycle(
            produced_at=None,
            core_version=PLATFORM_CORE_VERSION,
        )
    )
    confidence: PlatformConfidence = field(default_factory=PlatformConfidence)
    tenant_id: str = ""


# ══════════════════════════════════════════════════════════════════════════════
# Engine Metrics
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformMetrics(PlatformArtifact):
    """
    Base metrics contract for every engine.

    Every engine's *Metrics class must inherit from this.
    This replaces the 8 independent metrics classes with a common base.

    Fields
    ------
    total_time_ms:         total wall-clock time for this engine's analysis.
    compilation_time_ms:   time spent compiling/processing input.
    lookup_time_ms:        time spent in index/graph lookups.
    object_allocations:    number of new objects created.
    peak_memory_bytes:     peak memory usage in bytes.
    cache_hits:            number of cache lookups that hit.
    cache_misses:          number of cache lookups that missed.
    """
    total_time_ms: float = 0.0
    compilation_time_ms: float = 0.0
    lookup_time_ms: float = 0.0
    object_allocations: int = 0
    peak_memory_bytes: int = 0
    cache_hits: int = 0
    cache_misses: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# Engine Diagnostics
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformDiagnostics(PlatformArtifact):
    """
    Base diagnostics contract for every engine.

    Every engine's *Diagnostics class must inherit from this.
    Carries errors, warnings, and health status.

    Fields
    ------
    warnings:            human-readable warnings encountered during execution.
    errors:              human-readable errors encountered during execution.
    engine_failures:     list of engine names that failed.

    Properties
    ----------
    is_healthy:          True if no errors.
    has_warnings:        True if any warnings present.
    """
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    engine_failures: tuple[str, ...] = ()

    @property
    def is_healthy(self) -> bool:
        return len(self.errors) == 0 and len(self.engine_failures) == 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0


# ══════════════════════════════════════════════════════════════════════════════
# Engine Result
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PlatformResult(PlatformArtifact):
    """
    Base result contract for every engine.

    Every engine's top-level *Result class must inherit from this.
    Carries scan info, diagnostics, metrics, and an optional typed payload.

    Fields
    ------
    scan_id:         unique identifier of the scan this result was produced for.
    repo_id:         repository identifier.
    produced_at:     UTC timestamp.
    diagnostics:     diagnostics from this engine's execution.
    metrics:         metrics from this engine's execution.
    payload:         optional typed payload for engine-specific data.
                     Engines should override this via a subclass with
                     a concrete type annotation.

    Properties
    ----------
    is_empty:        True if no payload data.
    """
    scan_id: str = ""
    repo_id: str = ""
    produced_at: datetime | None = None
    diagnostics: PlatformDiagnostics = field(default_factory=PlatformDiagnostics)
    metrics: PlatformMetrics = field(default_factory=PlatformMetrics)
    payload: Any | None = None

    @property
    def is_empty(self) -> bool:
        return self.payload is None


# ══════════════════════════════════════════════════════════════════════════════
# Runtime services — discovered during GA-7.2B migration of 2 engines
# ══════════════════════════════════════════════════════════════════════════════

# ── Execution timer ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class PlatformTimer:
    """
    Simple execution timer backed by time.monotonic().

    Every engine manually does ``t0 = monotonic(); ... ; elapsed = monotonic() - t0``.
    This timer standardizes that pattern.

    Usage
    -----
    >>> timer = PlatformTimer.start()
    >>> # ... engine work ...
    >>> elapsed_ms = timer.elapsed_ms
    >>> elapsed_ms = timer.stop()  # also freezes the timer

    Once stopped, further calls return the frozen value.
    """
    _start: float
    _end: float | None = None

    @classmethod
    def start(cls) -> "PlatformTimer":
        """Start a new timer."""
        from time import monotonic
        return cls(_start=monotonic())

    def stop(self) -> float:
        """Stop the timer and return elapsed milliseconds."""
        from time import monotonic
        if self._end is not None:
            return self.elapsed_ms
        object.__setattr__(self, "_end", monotonic())
        return self.elapsed_ms

    @property
    def elapsed_ms(self) -> float:
        """Elapsed time in milliseconds."""
        from time import monotonic
        end = self._end if self._end is not None else monotonic()
        return round((end - self._start) * 1000, 2)


# ── Version helper ────────────────────────────────────────────────────────

_ENVIRONMENT_ENGINE_VERSIONS: dict[str, str] = {
    "knowledge": "knowledge/1.0",
    "reasoning": "reasoning/1.0",
    "correlation": "correlation/1.0",
    "evolution": "evolution/1.0",
    "memory": "memory/1.0",
    "capabilities": "capability/1.0",
    "platform": "platform-api/1.0",
}


def platform_version_for(engine_name: str, engine_version: str) -> PlatformVersion:
    """
    Build a PlatformVersion with known environment engine versions pre-filled.

    Parameters
    ----------
    engine_name:       canonical engine name (e.g., "knowledge", "reasoning")
    engine_version:    version of this engine

    Returns
    -------
    PlatformVersion with all known downstream engine versions populated.
    """
    return PlatformVersion(
        platform_api_version=_ENVIRONMENT_ENGINE_VERSIONS.get("platform", ""),
        engine_version=engine_version,
        knowledge_version=_ENVIRONMENT_ENGINE_VERSIONS.get("knowledge", ""),
        memory_version=_ENVIRONMENT_ENGINE_VERSIONS.get("memory", ""),
        reasoning_version=_ENVIRONMENT_ENGINE_VERSIONS.get("reasoning", ""),
        correlation_version=_ENVIRONMENT_ENGINE_VERSIONS.get("correlation", ""),
        evolution_version=_ENVIRONMENT_ENGINE_VERSIONS.get("evolution", ""),
        capability_version=_ENVIRONMENT_ENGINE_VERSIONS.get("capabilities", ""),
    )