"""
Repository DNA models — GA-5C.

RepositoryDNA is the canonical repository profile produced by the
RepositoryDNACapability.  It encapsulates the identity of a repository
at a point in time — its languages, architectural style, maturity scores,
ownership patterns, and health — in a deterministic, explainable,
reproducible form.

Model hierarchy
---------------
DNAEvidence
    A single piece of observed evidence for a DNA characteristic.
    Links abstract conclusions to concrete repository signals.

DNAConfidence
    Confidence assessment for one DNA dimension.
    Captures how much evidence was available and its reliability.

DNACharacteristic
    One measured dimension of repository identity.
    Always backed by DNAEvidence.  No black-box scoring.

RepositorySizeProfile
    Objective size measurements derived from scan data.

OwnershipShare
    Fraction of findings owned by one owner.

MaturityScore
    Score (0.0-1.0) for testing/security/documentation maturity
    backed by explainable evidence.

ArchitecturalStyleCandidate
    A detected architectural style with confidence and evidence.

RepositoryDNA
    The complete, immutable canonical repository profile.

Design contracts
----------------
- All models are frozen.
- No model contains source code.
- All scores are 0.0-1.0 (normalized) or explicitly documented otherwise.
- repository_health_score is 0.0-10.0 (CVSS-aligned scale for familiarity).
- All characteristics are traceable to evidence.
- No black-box scoring.

Trust Review (TF-1)
-------------------
Auditable:     DNAEvidence links every score to observable signals.
Explainable:   Each characteristic includes why + how it was computed.
Versioned:     dna_version field; RepositoryKnowledgeSnapshot.dna_version.
Reproducible:  Deterministic — same scan_id + engine -> same DNA.
Privacy-aware: No PII; no source code; file paths only where necessary.
Tenant-neutral: No tenant-specific logic; DNA is repository-scoped.

Performance Review
------------------
All models are plain frozen dataclasses.
Construction: O(1) per model, O(D) for RepositoryDNA where D = dimensions.
Memory: no cyclic references; tuples not lists.
Serialization: not built in — delegated to store layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


# ── Evidence and confidence ────────────────────────────────────────────────────

@dataclass(frozen=True)
class DNAEvidence:
    """
    A single piece of evidence for a DNA characteristic.

    Fields
    ------
    evidence_type:
        How the evidence was gathered.
        Examples: "file_extension", "path_pattern", "rule_category",
                  "finding_density", "owner_distribution".
        This is the discriminator for future semantic/embedding upgrades.
    value:
        The observed signal (e.g. ".py", "tests/", "security").
    count:
        How many times this signal was observed.
    confidence:
        0.0-1.0. For deterministic structural evidence this is 1.0.
    examples:
        Up to 5 representative file paths or values (no source code).
    """
    evidence_type: str
    value: str
    count: int = 1
    confidence: float = 1.0
    examples: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")
        if self.count < 0:
            raise ValueError("count must be >= 0")


@dataclass(frozen=True)
class DNAConfidence:
    """
    Confidence assessment for one DNA dimension.

    Fields
    ------
    score:
        0.0-1.0. Reflects how much evidence was available.
        0.0 = no evidence / pure speculation.
        1.0 = multiple independent corroborating signals.
    level:
        Human-readable level derived from score:
        "high" >= 0.7, "medium" >= 0.4, "low" >= 0.1, "insufficient_data" < 0.1.
    evidence_count:
        Number of evidence items that contributed to this score.
    notes:
        Optional explanation of confidence limitations.
    """
    score: float
    level: str
    evidence_count: int = 0
    notes: str = ""

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0.0-1.0, got {self.score}")

    @classmethod
    def from_score(cls, score: float, evidence_count: int = 0, notes: str = "") -> "DNAConfidence":
        if score >= 0.7:
            level = "high"
        elif score >= 0.4:
            level = "medium"
        elif score >= 0.1:
            level = "low"
        else:
            level = "insufficient_data"
        return cls(score=score, level=level, evidence_count=evidence_count, notes=notes)


@dataclass(frozen=True)
class DNACharacteristic:
    """
    One measured dimension of repository identity.

    Every conclusion about the repository is a DNACharacteristic.
    No black-box scoring: every characteristic is backed by evidence.

    Fields
    ------
    characteristic_id:
        Deterministic ID: hash(scan_id + dimension).
    dimension:
        The DNA dimension this characteristic measures.
        Examples: "detected_languages", "testing_maturity",
                  "architectural_style", "ai_usage".
    name:
        Human-readable name (e.g. "Testing Maturity").
    value:
        The detected value. Type varies by dimension:
        - languages: tuple of language names
        - maturity: 0.0-1.0 score
        - style: architectural style name
        - boolean indicators: True/False
    confidence:
        DNAConfidence for this measurement.
    evidence:
        All evidence items that contributed to this characteristic.
    metadata:
        Dimension-specific extra context.
    """
    characteristic_id: str
    dimension: str
    name: str
    value: Any
    confidence: DNAConfidence
    evidence: tuple[DNAEvidence, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


# ── Size profile ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositorySizeProfile:
    """Objective size measurements derived from scan data."""
    total_findings: int = 0
    distinct_files: int = 0
    distinct_rules: int = 0
    distinct_owners: int = 0
    top_level_modules: int = 0

    @property
    def is_large(self) -> bool:
        return self.distinct_files > 200

    @property
    def is_small(self) -> bool:
        return self.distinct_files < 20


# ── Ownership ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class OwnershipShare:
    """Fraction of findings owned by one owner."""
    owner: str
    finding_count: int
    fraction: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.fraction <= 1.0:
            raise ValueError(f"fraction must be 0.0-1.0, got {self.fraction}")


# ── Maturity score ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class MaturityScore:
    """
    Maturity score for one dimension (testing/security/documentation).

    Score 0.0-1.0:
      0.0 = no signal of this dimension
      0.3 = minimal presence
      0.6 = moderate presence
      1.0 = strong presence with multiple signals
    """
    score: float = 0.0
    level: str = "none"   # "none", "minimal", "moderate", "strong"
    evidence_count: int = 0
    confidence: float = 1.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0.0-1.0, got {self.score}")

    @classmethod
    def from_fraction(cls, fraction: float, evidence_count: int = 0) -> "MaturityScore":
        if fraction >= 0.15:
            level = "strong"
            score = min(1.0, fraction * 4.0)
        elif fraction >= 0.05:
            level = "moderate"
            score = fraction * 6.0
        elif fraction > 0.0:
            level = "minimal"
            score = fraction * 10.0
        else:
            level = "none"
            score = 0.0
        return cls(score=min(1.0, score), level=level, evidence_count=evidence_count)

    @property
    def is_present(self) -> bool:
        return self.score > 0.0


# ── Architectural style ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ArchitecturalStyleCandidate:
    """A detected architectural style with confidence and evidence paths."""
    style: str          # "mvc", "layered", "hexagonal", "microservices", "monolith"
    confidence: float   # 0.0-1.0
    evidence_paths: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")


# ── Repository DNA ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryDNA:
    """
    The canonical, immutable repository profile.

    RepositoryDNA encapsulates the identity and characteristics of a
    repository at a point in time.  It is:

    - Deterministic: same scan_id + engine version -> same DNA.
    - Explainable: every dimension is backed by DNACharacteristic + evidence.
    - Versioned: dna_version tracks the computation schema.
    - Reproducible: scan_id + dna_version + engine_version enable replay.
    - Privacy-aware: no source code; file paths only for evidence.
    - Tenant-neutral: repository-scoped, no tenant logic.

    Dimensions
    ----------
    detected_languages:
        Languages detected from file extensions in finding paths.
    framework_indicators:
        Framework/library hints from path patterns.
    size:
        RepositorySizeProfile (findings, files, rules, owners, modules).
    module_count:
        Number of distinct top-level directories.
    ownership_distribution:
        OwnershipShare per owner, sorted by fraction descending.
    architectural_style_candidates:
        Detected architectural styles with confidence scores.
    testing_maturity:
        MaturityScore derived from test file fraction.
    security_maturity:
        MaturityScore derived from security finding fraction.
    documentation_maturity:
        MaturityScore derived from doc/README path fraction.
    ai_usage_indicators:
        Path patterns suggesting AI/LLM tooling usage.
    dependency_characteristics:
        Detected dependency management patterns.
    repository_health_score:
        0.0-10.0 composite health score (CVSS-aligned scale).
        Weighted from: testing 20%, security 30%, docs 10%,
        owner diversity 20%, finding density 20%.
    characteristics:
        All DNACharacteristic instances backing every dimension above.
    dna_version:
        Schema version. Bump when computation logic changes.
    produced_at:
        UTC timestamp of DNA generation.
    """
    scan_id: str
    detected_languages: tuple[str, ...] = ()
    framework_indicators: tuple[str, ...] = ()
    size: RepositorySizeProfile = field(default_factory=RepositorySizeProfile)
    module_count: int = 0
    ownership_distribution: tuple[OwnershipShare, ...] = ()
    architectural_style_candidates: tuple[ArchitecturalStyleCandidate, ...] = ()
    testing_maturity: MaturityScore = field(default_factory=MaturityScore)
    security_maturity: MaturityScore = field(default_factory=MaturityScore)
    documentation_maturity: MaturityScore = field(default_factory=MaturityScore)
    ai_usage_indicators: tuple[str, ...] = ()
    dependency_characteristics: tuple[str, ...] = ()
    repository_health_score: float = 0.0
    characteristics: tuple[DNACharacteristic, ...] = ()
    dna_version: str = "dna/1.0"
    produced_at: datetime | None = None

    def __post_init__(self) -> None:
        if not 0.0 <= self.repository_health_score <= 10.0:
            raise ValueError(
                f"repository_health_score must be 0.0-10.0, got {self.repository_health_score}"
            )

    @property
    def primary_language(self) -> str | None:
        return self.detected_languages[0] if self.detected_languages else None

    @property
    def dominant_owner(self) -> str | None:
        return self.ownership_distribution[0].owner if self.ownership_distribution else None

    @property
    def primary_architectural_style(self) -> str | None:
        if not self.architectural_style_candidates:
            return None
        return max(self.architectural_style_candidates, key=lambda c: c.confidence).style

    def health_grade(self) -> str:
        s = self.repository_health_score
        if s >= 8.0:
            return "A"
        if s >= 6.0:
            return "B"
        if s >= 4.0:
            return "C"
        if s >= 2.0:
            return "D"
        return "F"
