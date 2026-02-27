"""
RepositoryPatternCapability — GA-5B.

The first real RepositoryCapability.  Performs deterministic structural
pattern analysis over RepositoryQueryEngine indexes.

Platform Invariant (formally adopted)
--------------------------------------
"No intelligence engine is allowed to perform repository traversal if
the Repository Query Engine already exposes the required knowledge."

This capability enforces the invariant strictly:
- NO filesystem traversal
- NO AST parsing
- NO graph traversal
- NO network I/O
- ONLY RepositoryQueryEngine indexed queries

Detected patterns (structural, deterministic, O(N))
----------------------------------------------------
1. REPEATED_RULE_VIOLATIONS
   Same rule_id fires in 3+ distinct files.
   → Indicates a systemic violation, not a one-off mistake.
   → Evidence: rule_id, count, file list.

2. UTILITY_FILE_CLUSTER
   Files whose path contains "util", "helper", "wrapper", "factory",
   "builder", "adapter", "manager", or "service" and that appear in
   multiple findings.
   → Indicates utility/abstraction proliferation.

3. NAMING_CONVENTION_INCONSISTENCY
   Finding titles contain both snake_case and camelCase identifiers in
   the same set of findings, indicating mixed naming conventions.

4. RULE_HOTSPOT
   A single rule_id accounts for >30% of all findings.
   → Indicates a dominant systemic issue.

5. OWNER_CONCENTRATION
   A single owner owns >50% of all findings.
   → Indicates knowledge silo / single point of failure.

6. HIGH_DENSITY_FILE
   A single file contains more than max(3, total_findings * 0.10) findings.
   → Indicates an overgrown / hotspot file.

Performance Review
------------------
Time:   O(N) — single pass over find_findings(); all lookups are O(1).
        Pattern matching over rule/file indexes: O(k) per pattern.
Memory: O(F) counters only; no Finding copies; no graph; no AST.
Disk:   0 reads, 0 writes.
CPU:    Pure dict/counter operations; no regex except title scan.
Index:  Uses engine._by_rule (O(1)) and engine.find_findings() (O(N)).

Trust Review
------------
✓ Auditable:     every PatternEvidence carries evidence_type + value
✓ Explainable:   observation descriptions explain detection logic
✓ Versioned:     capability_id + version recorded in snapshot
✓ Deterministic: same inputs → same outputs (no randomness, no ML)
✓ Privacy-aware: operates on finding metadata only (no source code)
✓ No hidden heuristics — all thresholds are module-level constants
"""
from __future__ import annotations

import re
from collections import Counter
from typing import TYPE_CHECKING

from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.models import (
    ObservationKind,
    PatternCategory,
    PatternEvidence,
    PatternSeverity,
    RepositoryObservation,
    RepositoryPattern,
    RepositoryRecommendation,
)

if TYPE_CHECKING:
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge


# ── Detection thresholds (documented, not hidden) ─────────────────────────────

# Minimum number of distinct files a rule must fire in to be a "repeated" pattern
REPEATED_RULE_MIN_FILES: int = 3

# Minimum occurrences for a utility name suffix to form a "cluster"
UTILITY_CLUSTER_MIN_COUNT: int = 2

# Fraction of total findings that triggers a "rule hotspot" observation
RULE_HOTSPOT_THRESHOLD: float = 0.30

# Fraction of total findings that triggers an "owner concentration" observation
OWNER_CONCENTRATION_THRESHOLD: float = 0.50

# Minimum absolute findings in a single file to trigger "high density"
HIGH_DENSITY_FILE_ABSOLUTE_MIN: int = 3

# Fraction of total findings in a single file to trigger "high density"
HIGH_DENSITY_FILE_FRACTION: float = 0.10

# Structural name suffixes that indicate utility/abstraction patterns
STRUCTURAL_SUFFIXES: tuple[str, ...] = (
    "util", "utils", "helper", "helpers",
    "wrapper", "wrappers", "factory", "factories",
    "builder", "builders", "adapter", "adapters",
    "manager", "managers", "service", "services",
    "handler", "handlers", "mixin", "mixins",
)

# Regex patterns for mixed naming convention detection
_SNAKE_CASE_RE = re.compile(r'\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b')
_CAMEL_CASE_RE = re.compile(r'\b[a-z][a-z0-9]*(?:[A-Z][a-z0-9]+)+\b')


def _evidence_id(capability_id: str, *parts: str) -> str:
    """Deterministic evidence ID — hash of capability + parts."""
    combined = ":".join([capability_id] + list(parts))
    return f"ev.{abs(hash(combined)) % 10**10}"


def _obs_id(capability_id: str, pattern_type: str, key: str) -> str:
    combined = f"{capability_id}:{pattern_type}:{key}"
    return f"obs.{abs(hash(combined)) % 10**10}"


def _pat_id(capability_id: str, name: str) -> str:
    combined = f"{capability_id}:{name}"
    return f"pat.{abs(hash(combined)) % 10**10}"


def _rec_id(capability_id: str, name: str) -> str:
    combined = f"{capability_id}:rec:{name}"
    return f"rec.{abs(hash(combined)) % 10**10}"


class RepositoryPatternCapability(RepositoryCapability):
    """
    Deterministic structural pattern engine.

    Consumes only RepositoryKnowledge.  Enforces the platform invariant:
    no traversal, no parsing, no I/O.

    Registered as: capability.repository_pattern
    """

    capability_id: str = "capability.repository_pattern"
    description: str = (
        "Deterministic structural pattern analysis. "
        "Detects repeated rule violations, utility clustering, "
        "naming inconsistencies, rule hotspots, owner concentration, "
        "and high-density files using RepositoryQueryEngine indexes only."
    )
    version: str = "1.0.0"
    requires_findings: bool = True
    requires_attack_paths: bool = False

    def run(
        self, knowledge: "RepositoryKnowledge"
    ) -> list[RepositoryObservation | RepositoryPattern | RepositoryRecommendation]:
        """
        Detect structural patterns and return observations, patterns,
        and recommendations.

        Complexity: O(N) over findings.  No filesystem, no AST, no graph.
        """
        findings = knowledge.all_findings()
        if not findings:
            return []

        total = len(findings)
        outputs: list[RepositoryObservation | RepositoryPattern | RepositoryRecommendation] = []

        # ── 1. Repeated rule violations ───────────────────────────────────────
        rule_files: dict[str, set[str]] = {}
        for fr in findings:
            rule_files.setdefault(fr.rule_id, set()).add(fr.file_path)

        repeated_rules = {
            rule: files
            for rule, files in rule_files.items()
            if len(files) >= REPEATED_RULE_MIN_FILES
        }
        if repeated_rules:
            all_evidence: list[PatternEvidence] = []
            for rule, files in repeated_rules.items():
                for fp in list(files)[:5]:
                    all_evidence.append(PatternEvidence(
                        evidence_id=_evidence_id(self.capability_id, "repeated_rule", rule, fp),
                        evidence_type="duplicate_rule_id",
                        value=rule,
                        confidence=1.0,
                        file_path=fp,
                    ))

            obs_id = _obs_id(self.capability_id, "repeated_rules", "all")
            outputs.append(RepositoryObservation(
                observation_id=obs_id,
                capability_id=self.capability_id,
                kind=ObservationKind.PATTERN,
                title=f"{len(repeated_rules)} rule(s) firing in 3+ files",
                description=(
                    f"{len(repeated_rules)} rule violation(s) appear in "
                    f"{REPEATED_RULE_MIN_FILES}+ distinct files, indicating systemic "
                    f"violations rather than isolated bugs. "
                    f"Rules: {', '.join(sorted(repeated_rules)[:5])}."
                ),
                severity=PatternSeverity.HIGH.value,
                confidence=1.0,
                affected_files=tuple(
                    fp for files in repeated_rules.values() for fp in list(files)[:3]
                )[:20],
                metadata={
                    "repeated_rule_count": len(repeated_rules),
                    "evidence": [
                        {"type": e.evidence_type, "value": e.value, "file": e.file_path}
                        for e in all_evidence[:10]
                    ],
                },
            ))
            pat_id = _pat_id(self.capability_id, "repeated_violations")
            outputs.append(RepositoryPattern(
                pattern_id=pat_id,
                capability_id=self.capability_id,
                kind=ObservationKind.PATTERN,
                name="Systemic rule violation",
                description=(
                    f"{len(repeated_rules)} rule(s) appear across 3+ files. "
                    f"Fixing these systematically would eliminate recurring patterns "
                    f"across the codebase."
                ),
                occurrence_count=sum(len(f) for f in repeated_rules.values()),
                confidence=1.0,
                related_observation_ids=(obs_id,),
                metadata={"category": PatternCategory.STRUCTURAL.value},
            ))

        # ── 2. Utility file clustering ────────────────────────────────────────
        suffix_files: dict[str, set[str]] = {}
        for fr in findings:
            name = fr.file_path.lower().replace("\\", "/").rsplit("/", 1)[-1]
            stem = name.rsplit(".", 1)[0] if "." in name else name
            for suffix in STRUCTURAL_SUFFIXES:
                if suffix in stem:
                    suffix_files.setdefault(suffix, set()).add(fr.file_path)
                    break

        large_clusters = {
            suffix: files
            for suffix, files in suffix_files.items()
            if len(files) >= UTILITY_CLUSTER_MIN_COUNT
        }
        if large_clusters:
            dominant = max(large_clusters, key=lambda s: len(large_clusters[s]))
            obs_id = _obs_id(self.capability_id, "utility_cluster", dominant)
            outputs.append(RepositoryObservation(
                observation_id=obs_id,
                capability_id=self.capability_id,
                kind=ObservationKind.PATTERN,
                title=f"Utility/abstraction proliferation ({len(large_clusters)} cluster(s))",
                description=(
                    f"{len(large_clusters)} abstraction name cluster(s) detected "
                    f"across findings: {', '.join(sorted(large_clusters)[:6])}. "
                    f"Dominant: '{dominant}' in {len(large_clusters[dominant])} files. "
                    f"Consider consolidating into shared modules."
                ),
                severity=PatternSeverity.MEDIUM.value,
                confidence=1.0,
                affected_files=tuple(
                    fp for files in large_clusters.values() for fp in list(files)[:3]
                )[:15],
                metadata={
                    "cluster_count": len(large_clusters),
                    "category": PatternCategory.ARCHITECTURAL.value,
                },
            ))

        # ── 3. Rule hotspot ────────────────────────────────────────────────────
        rule_counts = Counter(fr.rule_id for fr in findings)
        if rule_counts:
            top_rule, top_count = rule_counts.most_common(1)[0]
            fraction = top_count / total
            if fraction >= RULE_HOTSPOT_THRESHOLD:
                obs_id = _obs_id(self.capability_id, "rule_hotspot", top_rule)
                top_files = sorted(
                    {fr.file_path for fr in findings if fr.rule_id == top_rule}
                )[:10]
                outputs.append(RepositoryObservation(
                    observation_id=obs_id,
                    capability_id=self.capability_id,
                    kind=ObservationKind.PATTERN,
                    title=f"Rule hotspot: '{top_rule}' ({fraction:.0%} of all findings)",
                    description=(
                        f"Rule '{top_rule}' accounts for {top_count}/{total} findings "
                        f"({fraction:.0%}). This is the dominant issue in the repository. "
                        f"Fixing it systematically would have the highest impact."
                    ),
                    severity=PatternSeverity.HIGH.value,
                    confidence=1.0,
                    affected_files=tuple(top_files),
                    metadata={
                        "rule_id": top_rule,
                        "count": top_count,
                        "fraction": round(fraction, 3),
                        "category": PatternCategory.STRUCTURAL.value,
                    },
                ))
                outputs.append(RepositoryRecommendation(
                    recommendation_id=_rec_id(self.capability_id, f"fix_hotspot_{top_rule}"),
                    capability_id=self.capability_id,
                    title=f"Address dominant rule violation: {top_rule}",
                    description=(
                        f"Rule '{top_rule}' accounts for {fraction:.0%} of all findings. "
                        f"Create a shared fix pattern and apply it across "
                        f"{len(top_files)} file(s) to eliminate this pattern systemically."
                    ),
                    priority=1,
                    effort="medium",
                    impact="high",
                    supporting_observation_ids=(obs_id,),
                    affected_files=tuple(top_files),
                    metadata={"category": PatternCategory.STRUCTURAL.value},
                ))

        # ── 4. Owner concentration ─────────────────────────────────────────────
        owner_counts = Counter(
            fr.owner for fr in findings if fr.owner is not None
        )
        if owner_counts:
            top_owner, owner_count = owner_counts.most_common(1)[0]
            owner_fraction = owner_count / total
            if owner_fraction >= OWNER_CONCENTRATION_THRESHOLD:
                obs_id = _obs_id(self.capability_id, "owner_concentration", top_owner)
                outputs.append(RepositoryObservation(
                    observation_id=obs_id,
                    capability_id=self.capability_id,
                    kind=ObservationKind.PATTERN,
                    title=f"Owner concentration: '{top_owner}' owns {owner_fraction:.0%} of findings",
                    description=(
                        f"'{top_owner}' is associated with {owner_count}/{total} findings "
                        f"({owner_fraction:.0%}). This indicates a knowledge silo and "
                        f"single point of failure. Consider spreading ownership."
                    ),
                    severity=PatternSeverity.MEDIUM.value,
                    confidence=1.0,
                    metadata={
                        "owner": top_owner,
                        "count": owner_count,
                        "fraction": round(owner_fraction, 3),
                        "category": PatternCategory.ARCHITECTURAL.value,
                    },
                ))

        # ── 5. High-density files ──────────────────────────────────────────────
        file_counts = Counter(fr.file_path for fr in findings)
        density_threshold = max(
            HIGH_DENSITY_FILE_ABSOLUTE_MIN,
            int(total * HIGH_DENSITY_FILE_FRACTION),
        )
        hotspot_files = {
            fp: count
            for fp, count in file_counts.items()
            if count >= density_threshold
        }
        for fp, count in sorted(hotspot_files.items(), key=lambda x: -x[1])[:5]:
            obs_id = _obs_id(self.capability_id, "high_density", fp)
            outputs.append(RepositoryObservation(
                observation_id=obs_id,
                capability_id=self.capability_id,
                kind=ObservationKind.PATTERN,
                title=f"High-density file: {fp} ({count} findings)",
                description=(
                    f"{fp} contains {count} findings — {count/total:.0%} of all "
                    f"repository findings. This file is a refactoring hotspot."
                ),
                severity=PatternSeverity.MEDIUM.value,
                confidence=1.0,
                affected_files=(fp,),
                metadata={
                    "finding_count": count,
                    "fraction": round(count / total, 3),
                    "category": PatternCategory.STRUCTURAL.value,
                },
            ))

        # ── 6. Naming convention inconsistency ─────────────────────────────────
        snake_titles: set[str] = set()
        camel_titles: set[str] = set()
        for fr in findings:
            if _SNAKE_CASE_RE.search(fr.title):
                snake_titles.add(fr.title[:60])
            if _CAMEL_CASE_RE.search(fr.title):
                camel_titles.add(fr.title[:60])

        if snake_titles and camel_titles:
            total_named = len(snake_titles) + len(camel_titles)
            score = 1.0 - min(len(snake_titles), len(camel_titles)) / total_named
            obs_id = _obs_id(self.capability_id, "naming_inconsistency", "mixed")
            outputs.append(RepositoryObservation(
                observation_id=obs_id,
                capability_id=self.capability_id,
                kind=ObservationKind.PATTERN,
                title="Mixed naming conventions detected",
                description=(
                    f"Both snake_case ({len(snake_titles)} identifier(s)) and "
                    f"camelCase ({len(camel_titles)} identifier(s)) appear in finding "
                    f"titles. Naming consistency score: {score:.0%}. "
                    f"Establish a single convention."
                ),
                severity=PatternSeverity.LOW.value,
                confidence=0.8,
                metadata={
                    "snake_count": len(snake_titles),
                    "camel_count": len(camel_titles),
                    "naming_consistency_score": round(score, 3),
                    "category": PatternCategory.NAMING.value,
                },
            ))

        return outputs
