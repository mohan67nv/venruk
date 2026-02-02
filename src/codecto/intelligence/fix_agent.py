"""
Fix Agent Foundation — Phase F1.

A deterministic, read-only prioritization and planning layer that answers
"what should be fixed first and why" without generating any fixes.

Design principles
-----------------
1. **No LLM calls.**  Zero AI provider imports.  All hints and rationales are
   rule-based derivations from structured finding metadata.
2. **No patch generation.**  No file modifications, no unified diffs produced,
   no PR creation — that is the responsibility of a future AI Fix Agent step.
3. **No graph mutations.**  Strictly read-only.
4. **Deterministic.**  Same inputs in any order → identical output.  All
   collections are sorted by stable composite keys before storage.
5. **Fully serialisable.**  Every model supports ``to_dict()`` / ``from_dict()``
   with a stable versioned schema.
6. **Graceful degradation.**  Every optional input (graph, reachability_report,
   risk_attribution_report, attack_paths, copilot_context_builder) may be
   ``None``.  The builder populates whatever it can.
7. **Additive.**  This module does not modify any existing module.

Priority scoring
----------------
``priority_score`` is a deterministic float that combines:

  ``severity_weight × reachability_multiplier × confidence_multiplier``
  ``    + attack_path_bonus``

  severity_weight:
    CRITICAL=15  HIGH=8  MEDIUM=3  LOW=1  INFO=0  (from Severity.weight)

  reachability_multiplier:
    "reachable"       → 3.0  (confirmed exploitable)
    "unknown"         → 1.5  (conservative treatment)
    "not_analyzed"    → 1.2  (neutral — analysis not run)
    "unreachable"     → 0.5  (deprioritised but not ignored)

  confidence_multiplier:
    HIGH → 1.0  MEDIUM → 0.9  LOW → 0.8  N/A → 1.0

  attack_path_bonus:
    min(attack_path_count, 5) × 0.5  (capped to avoid skewing order)

Priority thresholds:
  IMMEDIATE  score >= 40  (CRITICAL + reachable: 15×3 = 45)
  URGENT     score >= 18  (HIGH + reachable: 8×3 = 24)
  IMPORTANT  score >=  5  (MEDIUM + reachable: 3×3 = 9; CRITICAL + unreachable: 15×0.5 = 7.5)
  DEFERRED   score >= 0.5 (LOW + reachable: 1×3 = 3; HIGH + unreachable: 8×0.5 = 4)
  BACKGROUND score <  0.5 (INFO only: 0×anything = 0)

Fix hints
---------
``FixHint`` objects are rule-based structural remediation hints derived
from ``FindingCategory``, ``cwe_id``, and ``owasp_id``.  They tell
developers *what kind* of fix is needed, without generating the actual
code change.  Each hint carries a ``confidence`` label and a ``source``
string identifying the pattern that triggered it.

Models
------
  ``FixPriority``  — urgency enum: IMMEDIATE | URGENT | IMPORTANT | DEFERRED | BACKGROUND
  ``FixHint``      — single structural remediation hint
  ``FixCandidate`` — per-finding prioritised fix record
  ``FixPlan``      — ordered collection of candidates with summary statistics
  ``FixContext``   — enriched single-candidate context with CopilotContext
                     question texts (when available)

Builder
-------
  ``FixAgentBuilder``

      ``build_candidate(finding_id)``
          Priority score + hints for a single finding.

      ``build_plan_for_owner(owner_name)``
          Ordered FixPlan covering all findings owned by this owner.

      ``build_plan_for_attack_path(path_id)``
          FixPlan scoped to the target finding of a specific attack path,
          enriched with path context.

      ``build_global_plan(max_candidates)``
          Full-codebase FixPlan, sorted by priority_score DESC then
          finding_id ASC, capped at max_candidates.

      ``build_context(finding_id)``
          Enriched FixContext linking a candidate to its CopilotContext
          questions (if a CopilotContextBuilder was provided).

Plan ID scheme (deterministic)
-------------------------------
  plan_id = sha256("plan:<plan_type>:<scope_ref>")[:12]
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any

from codecto.intelligence.analysis_provenance import (
    AnalysisEvidence,
    EvidenceKind,
    EvidenceRef,
)

if TYPE_CHECKING:
    from codecto.core.models import Finding
    from codecto.intelligence.copilot_context import CopilotContextBuilder
    from codecto.intelligence.graph import KnowledgeGraph
    from codecto.intelligence.reachability_models import (
        AttackPath,
        ReachabilityReport,
    )
    from codecto.intelligence.risk_attribution_models import RiskAttributionReport


# ── Constants ─────────────────────────────────────────────────────────────────

_FIX_PLAN_VERSION = "fix_plan.v1"
_FIX_CONTEXT_VERSION = "fix_context.v1"
_PRODUCER = "fix_agent_builder.v1"
_DEFAULT_MAX_CANDIDATES = 50

# Reachability → score multiplier
_REACH_MULT: dict[str, float] = {
    "reachable": 3.0,
    "unknown": 1.5,
    "not_analyzed": 1.2,
    "unreachable": 0.5,
}

# Reachability confidence → score multiplier
_CONF_MULT: dict[str, float] = {
    "HIGH": 1.0,
    "MEDIUM": 0.9,
    "LOW": 0.8,
    "N/A": 1.0,
}

# Priority thresholds (score → FixPriority)
_PRIORITY_THRESHOLDS: list[tuple[float, str]] = [
    (40.0, "immediate"),
    (18.0, "urgent"),
    (5.0, "important"),
    (0.5, "deferred"),
]


# ── Fix hints knowledge base ───────────────────────────────────────────────────

# (hint_text, confidence, source)
_HintTuple = tuple[str, str, str]

_CATEGORY_HINTS: dict[str, list[_HintTuple]] = {
    "security": [
        (
            "Identify the root cause and apply the OWASP-recommended control for this category.",
            "MEDIUM",
            "category:security",
        ),
    ],
    "secret": [
        (
            "Rotate the exposed credential immediately before any code changes.",
            "HIGH",
            "category:secret",
        ),
        (
            "Move secrets to a secrets manager (Vault, AWS Secrets Manager) or environment variables.",
            "HIGH",
            "category:secret",
        ),
        (
            "Audit git history to confirm the secret was not committed to version control.",
            "HIGH",
            "category:secret",
        ),
    ],
    "dependency": [
        (
            "Update the dependency to the patched version cited in the advisory.",
            "HIGH",
            "category:dependency",
        ),
        (
            "Check transitive dependencies for the same vulnerable version.",
            "MEDIUM",
            "category:dependency",
        ),
        (
            "Review the upstream release notes for breaking changes before updating.",
            "LOW",
            "category:dependency",
        ),
    ],
    "docker": [
        (
            "Update the base image to a patched version and rebuild.",
            "HIGH",
            "category:docker",
        ),
        (
            "Run the container as a non-root user (USER directive in Dockerfile).",
            "MEDIUM",
            "category:docker",
        ),
    ],
    "kubernetes": [
        (
            "Apply least-privilege Pod Security Standards (restricted profile).",
            "MEDIUM",
            "category:kubernetes",
        ),
        (
            "Add resource limits and liveness/readiness probes to all containers.",
            "LOW",
            "category:kubernetes",
        ),
    ],
    "iac": [
        (
            "Apply the principle of least privilege to IAC-defined permissions.",
            "MEDIUM",
            "category:iac",
        ),
        (
            "Enable encryption at rest and in transit for all IAC-defined storage resources.",
            "MEDIUM",
            "category:iac",
        ),
    ],
    "configuration": [
        (
            "Harden the configuration following the applicable CIS benchmark.",
            "MEDIUM",
            "category:configuration",
        ),
    ],
    "supply_chain": [
        (
            "Pin dependency versions and verify checksums (e.g., hash pinning in requirements.txt).",
            "HIGH",
            "category:supply_chain",
        ),
        (
            "Enable supply-chain security scanning (e.g., SLSA, Sigstore) in CI.",
            "MEDIUM",
            "category:supply_chain",
        ),
    ],
    "architecture": [
        (
            "Review the architectural decision against OWASP Application Architecture guidelines.",
            "LOW",
            "category:architecture",
        ),
    ],
    "quality": [
        (
            "Refactor to eliminate the quality issue and add a regression test.",
            "LOW",
            "category:quality",
        ),
    ],
    "compliance": [
        (
            "Verify the finding against the applicable compliance framework (PCI DSS, SOC 2, HIPAA).",
            "MEDIUM",
            "category:compliance",
        ),
    ],
    "performance": [
        (
            "Profile the hot path and apply the recommended optimization.",
            "LOW",
            "category:performance",
        ),
    ],
}

_CWE_HINTS: dict[str, _HintTuple] = {
    "CWE-89": (
        "Use parameterized queries or prepared statements to prevent SQL injection.",
        "HIGH",
        "cwe:CWE-89",
    ),
    "CWE-79": (
        "Apply context-aware output encoding (HTML, JS, URL) to prevent XSS.",
        "HIGH",
        "cwe:CWE-79",
    ),
    "CWE-78": (
        "Avoid passing user input to OS commands; use allowlists if unavoidable.",
        "HIGH",
        "cwe:CWE-78",
    ),
    "CWE-22": (
        "Canonicalize and validate file paths against a known base directory to prevent traversal.",
        "HIGH",
        "cwe:CWE-22",
    ),
    "CWE-798": (
        "Remove hardcoded credentials; use environment variables or a dedicated secrets manager.",
        "HIGH",
        "cwe:CWE-798",
    ),
    "CWE-330": (
        "Replace non-cryptographic random with a CSPRNG (e.g., Python secrets, os.urandom).",
        "HIGH",
        "cwe:CWE-330",
    ),
    "CWE-502": (
        "Avoid deserializing untrusted data; if necessary, use a safe deserialization format.",
        "HIGH",
        "cwe:CWE-502",
    ),
    "CWE-287": (
        "Verify authentication tokens server-side on every request; reject client-supplied claims.",
        "HIGH",
        "cwe:CWE-287",
    ),
    "CWE-276": (
        "Apply least-privilege permissions to files and resources.",
        "MEDIUM",
        "cwe:CWE-276",
    ),
    "CWE-400": (
        "Add rate limiting, timeouts, and per-request resource caps to prevent exhaustion.",
        "MEDIUM",
        "cwe:CWE-400",
    ),
    "CWE-916": (
        "Use a password hashing algorithm with a cost factor (bcrypt, argon2, scrypt).",
        "HIGH",
        "cwe:CWE-916",
    ),
    "CWE-918": (
        "Validate and allowlist outbound URLs server-side to prevent SSRF.",
        "HIGH",
        "cwe:CWE-918",
    ),
    "CWE-611": (
        "Disable external entity processing in the XML parser to prevent XXE.",
        "HIGH",
        "cwe:CWE-611",
    ),
    "CWE-601": (
        "Validate redirect destinations against an allowlist before following.",
        "MEDIUM",
        "cwe:CWE-601",
    ),
    "CWE-434": (
        "Validate file type, content, and size on the server-side; store uploads outside web root.",
        "HIGH",
        "cwe:CWE-434",
    ),
}

# OWASP prefix (A01, A02, …) → hint
_OWASP_HINTS: dict[str, _HintTuple] = {
    "A01": (
        "Review access control implementation against OWASP A01:Broken Access Control controls.",
        "HIGH",
        "owasp:A01",
    ),
    "A02": (
        "Ensure cryptographic configurations use current algorithms and minimum key lengths.",
        "HIGH",
        "owasp:A02",
    ),
    "A03": (
        "Sanitize and validate all user-supplied input before any downstream use.",
        "HIGH",
        "owasp:A03",
    ),
    "A04": (
        "Harden the security configuration per OWASP A04 and disable debug/default features.",
        "MEDIUM",
        "owasp:A04",
    ),
    "A05": (
        "Keep all components updated and subscribe to CVE feeds for used dependencies.",
        "MEDIUM",
        "owasp:A05",
    ),
    "A06": (
        "Identify and update all vulnerable components, including transitive dependencies.",
        "HIGH",
        "owasp:A06",
    ),
    "A07": (
        "Strengthen authentication mechanisms and enforce MFA; invalidate sessions on logout.",
        "HIGH",
        "owasp:A07",
    ),
    "A08": (
        "Validate and sign data before deserialization; prefer safe formats such as JSON.",
        "HIGH",
        "owasp:A08",
    ),
    "A09": (
        "Enable structured logging with severity levels; sanitize log inputs; monitor anomalies.",
        "MEDIUM",
        "owasp:A09",
    ),
    "A10": (
        "Validate all server-side requests and restrict outbound network access via allowlists.",
        "HIGH",
        "owasp:A10",
    ),
}


# ── Internal helpers ───────────────────────────────────────────────────────────

def _sha256_prefix(text: str, length: int = 12) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:length]


def _plan_id(plan_type: str, scope_ref: str) -> str:
    return _sha256_prefix(f"plan:{plan_type}:{scope_ref}")


def _hint_id(source: str, hint_text: str) -> str:
    return _sha256_prefix(f"hint:{source}:{hint_text}", 8)


def _compute_priority_score(
    severity_weight: float,
    reachability_status: str,
    reachability_confidence: str,
    attack_path_count: int,
) -> float:
    reach_mult = _REACH_MULT.get(reachability_status, 1.0)
    conf_mult = _CONF_MULT.get(reachability_confidence, 1.0)
    path_bonus = min(attack_path_count, 5) * 0.5
    return round(severity_weight * reach_mult * conf_mult + path_bonus, 4)


def _score_to_priority(score: float) -> FixPriority:
    for threshold, name in _PRIORITY_THRESHOLDS:
        if score >= threshold:
            return FixPriority(name)
    return FixPriority.BACKGROUND


def _build_rationale(
    severity: str,
    reachability_status: str,
    reachability_confidence: str,
    attack_path_count: int,
    priority: FixPriority,
) -> str:
    parts: list[str] = [f"{severity.upper()} severity"]
    if reachability_status == "reachable":
        parts.append("confirmed reachable from an external entry point")
    elif reachability_status == "unreachable":
        parts.append("confirmed unreachable (deprioritised)")
    elif reachability_status == "unknown":
        parts.append("reachability unknown — treated conservatively")
    elif reachability_status == "not_analyzed":
        parts.append("reachability analysis not performed")

    if reachability_confidence not in ("N/A", "HIGH"):
        parts.append(f"{reachability_confidence.lower()} confidence analysis")

    if attack_path_count == 1:
        parts.append("1 known attack path")
    elif attack_path_count > 1:
        parts.append(f"{attack_path_count} known attack paths")

    return f"[{priority.value.upper()}] {'; '.join(parts)}."


def _generate_fix_hints(finding: Finding) -> list[FixHint]:
    """
    Derive rule-based structural fix hints from finding metadata.

    Priority: CWE > OWASP > Category.  Duplicates are de-duplicated by
    ``(source, hint_text)`` before return.  Order within the same source is
    stable (list position).  Results are sorted by ``(confidence DESC,
    hint_id ASC)`` for determinism.
    """
    seen: set[tuple[str, str]] = set()
    raw: list[FixHint] = []

    def _add(hint_text: str, confidence: str, source: str) -> None:
        key = (source, hint_text)
        if key in seen:
            return
        seen.add(key)
        raw.append(
            FixHint(
                hint_id=_hint_id(source, hint_text),
                category=source.split(":")[0],
                hint=hint_text,
                confidence=confidence,
                source=source,
            )
        )

    # 1. CWE-specific hints (highest specificity)
    if finding.cwe_id:
        cwe = finding.cwe_id.upper().split(":")[0]  # normalise "CWE-89:..."
        if cwe in _CWE_HINTS:
            _add(*_CWE_HINTS[cwe])

    # 2. OWASP prefix hints
    if finding.owasp_id:
        owasp_prefix = finding.owasp_id[:3].upper()  # "A01", "A02", …
        if owasp_prefix in _OWASP_HINTS:
            _add(*_OWASP_HINTS[owasp_prefix])

    # 3. Category hints (broadest)
    cat_key = finding.category.value.lower()
    for hint_text, confidence, source in _CATEGORY_HINTS.get(cat_key, []):
        _add(hint_text, confidence, source)

    # Sort: HIGH confidence first, then by hint_id for stability
    _conf_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    return sorted(raw, key=lambda h: (_conf_order.get(h.confidence, 9), h.hint_id))


# ══════════════════════════════════════════════════════════════════════════════
# Models
# ══════════════════════════════════════════════════════════════════════════════

class FixPriority(str, Enum):
    """
    Urgency level for a fix candidate.

    Values are ordered from most to least urgent.  ``order`` returns a
    numeric rank (1 = most urgent) for sorting.
    """

    IMMEDIATE = "immediate"
    """
    Fix immediately — critical finding confirmed reachable from an external
    entry point (priority_score >= 40).
    """

    URGENT = "urgent"
    """
    Fix in the current sprint — high severity reachable, or critical
    with uncertain reachability (priority_score >= 18).
    """

    IMPORTANT = "important"
    """
    Fix in the near term — medium severity reachable, or high severity
    with uncertain or unanalysed reachability (priority_score >= 5).
    """

    DEFERRED = "deferred"
    """
    Schedule for a future sprint — lower severity or confirmed unreachable
    (priority_score >= 0.5).
    """

    BACKGROUND = "background"
    """
    Fix when resources allow — INFO findings or zero-weight severities
    (priority_score < 0.5).
    """

    @property
    def order(self) -> int:
        """Numeric urgency rank: 1 (most urgent) to 5 (least urgent)."""
        return {
            "immediate": 1,
            "urgent": 2,
            "important": 3,
            "deferred": 4,
            "background": 5,
        }[self.value]


# ── FixHint ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FixHint:
    """
    A single structural remediation hint derived deterministically from
    finding metadata.

    Hints are NOT LLM-generated.  They are rule-based and deterministic:
    the same finding always produces the same hints in the same order.

    ``source`` identifies what triggered the hint: ``"cwe:CWE-89"``,
    ``"owasp:A03"``, or ``"category:secret"``.
    """

    hint_id: str
    """Deterministic ID: sha256("hint:<source>:<hint_text>")[:8]."""

    category: str
    """Broad category: ``"cwe"``, ``"owasp"``, or ``"category"``."""

    hint: str
    """Human-readable structural remediation guidance."""

    confidence: str
    """``"HIGH"`` | ``"MEDIUM"`` | ``"LOW"``."""

    source: str
    """Trigger pattern (e.g. ``"cwe:CWE-89"``, ``"category:secret"``)."""

    def to_dict(self) -> dict[str, Any]:
        return {
            "hint_id": self.hint_id,
            "category": self.category,
            "hint": self.hint,
            "confidence": self.confidence,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FixHint:
        return cls(
            hint_id=data["hint_id"],
            category=data["category"],
            hint=data["hint"],
            confidence=data.get("confidence", "MEDIUM"),
            source=data["source"],
        )


# ── FixCandidate ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FixCandidate:
    """
    A single finding as a prioritised fix candidate.

    Immutable once created.  ``priority_score`` is a deterministic float
    used for sorting (higher = more urgent).  ``priority`` is the
    human-readable urgency tier derived from ``priority_score``.

    ``finding_dict`` is a serialised snapshot of the finding at the time the
    candidate was built; it carries all metadata a fix agent needs without
    requiring the original ``Finding`` object.
    """

    finding_id: str
    """Canonical finding ID."""

    finding_dict: dict[str, Any] | None
    """Serialised Finding snapshot, or ``None`` if the finding was not found."""

    priority: FixPriority
    """Urgency tier derived from ``priority_score``."""

    priority_score: float
    """
    Numeric urgency score.  Higher = more urgent.
    Formula: ``severity_weight × reach_mult × conf_mult + path_bonus``.
    """

    reachability_status: str
    """One of ``"reachable"``, ``"unreachable"``, ``"unknown"``, ``"not_analyzed"``."""

    reachability_confidence: str
    """``"HIGH"``, ``"MEDIUM"``, ``"LOW"``, or ``"N/A"``."""

    attack_path_count: int
    """Number of attack paths leading to this finding."""

    owner: str
    """Raw owner name (same as ``finding.owner``)."""

    fix_rationale: str
    """
    One-sentence human-readable explanation of why this priority was assigned.
    Deterministic: same inputs → same rationale.
    """

    fix_hints: tuple[FixHint, ...]
    """Rule-based structural fix hints, sorted by confidence DESC then hint_id ASC."""

    evidence: AnalysisEvidence | None = field(default=None)
    """Optional provenance for this candidate."""

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "finding_id": self.finding_id,
            "finding_dict": self.finding_dict,
            "priority": self.priority.value,
            "priority_score": self.priority_score,
            "reachability_status": self.reachability_status,
            "reachability_confidence": self.reachability_confidence,
            "attack_path_count": self.attack_path_count,
            "owner": self.owner,
            "fix_rationale": self.fix_rationale,
            "fix_hints": [h.to_dict() for h in self.fix_hints],
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FixCandidate:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            finding_id=data["finding_id"],
            finding_dict=data.get("finding_dict"),
            priority=FixPriority(data["priority"]),
            priority_score=float(data["priority_score"]),
            reachability_status=data.get("reachability_status", "not_analyzed"),
            reachability_confidence=data.get("reachability_confidence", "N/A"),
            attack_path_count=int(data.get("attack_path_count", 0)),
            owner=data.get("owner", "Unknown"),
            fix_rationale=data.get("fix_rationale", ""),
            fix_hints=tuple(FixHint.from_dict(h) for h in data.get("fix_hints", [])),
            evidence=evidence,
        )


# ── FixPlan ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FixPlan:
    """
    An ordered collection of ``FixCandidate`` objects with summary statistics.

    ``candidates`` is always sorted: ``priority_score`` descending,
    ``finding_id`` ascending as tie-breaker.  This ordering is deterministic
    and stable across identical inputs regardless of the order findings were
    supplied to the builder.

    ``by_priority`` counts how many candidates fall into each ``FixPriority``
    tier.  ``total_risk_score`` is the sum of all ``priority_score`` values.
    """

    plan_id: str
    """Deterministic ID: sha256("plan:<plan_type>:<scope_ref>")[:12]."""

    plan_type: str
    """One of ``"owner"``, ``"attack_path"``, ``"global"``, ``"finding"``."""

    scope_ref: str
    """Owner name, attack path ID, ``"global"``, or finding ID."""

    candidates: tuple[FixCandidate, ...]
    """Sorted fix candidates (priority_score DESC, finding_id ASC)."""

    total_risk_score: float
    """Sum of all candidate ``priority_score`` values."""

    by_priority: dict[str, int]
    """
    Count of candidates per priority tier.
    Keys: ``"immediate"``, ``"urgent"``, ``"important"``,
          ``"deferred"``, ``"background"``.
    """

    schema_version: str = _FIX_PLAN_VERSION

    evidence: AnalysisEvidence | None = field(default=None)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "plan_id": self.plan_id,
            "plan_type": self.plan_type,
            "scope_ref": self.scope_ref,
            "candidates": [c.to_dict() for c in self.candidates],
            "total_risk_score": self.total_risk_score,
            "by_priority": dict(self.by_priority),
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FixPlan:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            schema_version=data.get("schema_version", _FIX_PLAN_VERSION),
            plan_id=data["plan_id"],
            plan_type=data["plan_type"],
            scope_ref=data["scope_ref"],
            candidates=tuple(FixCandidate.from_dict(c) for c in data.get("candidates", [])),
            total_risk_score=float(data.get("total_risk_score", 0.0)),
            by_priority=dict(data.get("by_priority", {})),
            evidence=evidence,
        )

    @property
    def immediate_count(self) -> int:
        return self.by_priority.get("immediate", 0)

    @property
    def urgent_count(self) -> int:
        return self.by_priority.get("urgent", 0)

    @property
    def important_count(self) -> int:
        return self.by_priority.get("important", 0)


# ── FixContext ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FixContext:
    """
    Enriched context for a single ``FixCandidate``.

    Links the candidate to its ``CopilotContext`` questions (when a
    ``CopilotContextBuilder`` was provided to ``FixAgentBuilder``), giving
    downstream consumers both the structural fix guidance and the contextual
    questions in one portable object.

    ``copilot_question_texts`` contains the pre-generated question strings
    from the linked ``CopilotContext``, sorted by priority then question_id
    for determinism.
    """

    candidate: FixCandidate
    """The prioritised fix candidate."""

    copilot_question_texts: tuple[str, ...]
    """
    Pre-generated questions from the linked ``CopilotContext``, if available.
    Empty tuple when no ``CopilotContextBuilder`` was supplied.
    """

    schema_version: str = _FIX_CONTEXT_VERSION

    evidence: AnalysisEvidence | None = field(default=None)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "candidate": self.candidate.to_dict(),
            "copilot_question_texts": list(self.copilot_question_texts),
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FixContext:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            candidate=FixCandidate.from_dict(data["candidate"]),
            copilot_question_texts=tuple(data.get("copilot_question_texts") or []),
            schema_version=data.get("schema_version", _FIX_CONTEXT_VERSION),
            evidence=evidence,
        )


# ══════════════════════════════════════════════════════════════════════════════
# FixAgentBuilder
# ══════════════════════════════════════════════════════════════════════════════

class FixAgentBuilder:
    """
    Assembles deterministic, read-only fix prioritization data from existing
    intelligence outputs.

    The builder is constructed once per analysis session and may be called
    multiple times for different findings, owners, and plans.  It never
    modifies graph nodes, finding objects, or any of its inputs.

    Args:
        findings:                All correlated findings (pre-enriched by
                                 ``EnrichmentStage``).
        graph:                   Optional ``KnowledgeGraph`` (currently reserved
                                 for future graph-traversal fix hints; not yet
                                 used beyond what ``CopilotContextBuilder`` does).
        reachability_report:     Optional ``ReachabilityReport`` from
                                 ``RiskStage``.
        risk_attribution_report: Optional ``RiskAttributionReport`` from
                                 ``RiskStage``.
        attack_paths:            Optional list of ``AttackPath`` objects.
        copilot_context_builder: Optional ``CopilotContextBuilder``.  When
                                 provided, ``build_context()`` populates
                                 ``FixContext.copilot_question_texts`` from
                                 the linked ``CopilotContext``.
    """

    def __init__(
        self,
        findings: list[Finding],
        graph: KnowledgeGraph | None = None,
        reachability_report: ReachabilityReport | None = None,
        risk_attribution_report: RiskAttributionReport | None = None,
        attack_paths: list[AttackPath] | None = None,
        copilot_context_builder: CopilotContextBuilder | None = None,
    ) -> None:
        self._findings = list(findings)
        self._graph = graph
        self._rr = reachability_report
        self._rar = risk_attribution_report
        self._attack_paths: list[AttackPath] = list(attack_paths or [])
        self._copilot = copilot_context_builder

        # ── O(1) lookup tables ────────────────────────────────────────────────
        self._finding_by_id: dict[str, Finding] = {f.id: f for f in self._findings}

        # finding_id → list[AttackPath]
        self._paths_for_finding: dict[str, list[AttackPath]] = {}
        for ap in self._attack_paths:
            self._paths_for_finding.setdefault(ap.finding_id, []).append(ap)

        # path_id → AttackPath
        self._path_by_id: dict[str, AttackPath] = {ap.id: ap for ap in self._attack_paths}

        # owner_name → list[Finding] (sorted by priority_score desc later)
        self._findings_by_owner: dict[str, list[Finding]] = {}
        for f in self._findings:
            owner = f.owner or "Unknown"
            self._findings_by_owner.setdefault(owner, []).append(f)

    # ── Public API ────────────────────────────────────────────────────────────

    def build_candidate(self, finding_id: str) -> FixCandidate:
        """
        Build a ``FixCandidate`` for a single finding.

        Args:
            finding_id: The ``Finding.id`` to build a candidate for.

        Returns:
            ``FixCandidate`` with computed priority, score, rationale, and hints.
            If the finding is not found, returns a placeholder candidate with
            ``FixPriority.BACKGROUND`` and ``finding_dict=None``.
        """
        finding = self._finding_by_id.get(finding_id)
        finding_dict = _serialize_finding(finding) if finding else None

        # Reachability
        reach_status = "not_analyzed"
        reach_conf = "N/A"
        if self._rr and finding_id in self._rr.finding_meta:
            meta = self._rr.finding_meta[finding_id]
            reach_status = meta.status.value
            reach_conf = meta.confidence.value

        # Attack paths
        path_count = len(self._paths_for_finding.get(finding_id, []))

        # Severity
        severity_weight = finding.severity.weight if finding else 0.0
        severity_str = finding.severity.value if finding else "unknown"

        # Score and priority
        score = _compute_priority_score(
            severity_weight, reach_status, reach_conf, path_count
        )
        priority = _score_to_priority(score)

        # Rationale
        rationale = _build_rationale(
            severity_str, reach_status, reach_conf, path_count, priority
        )

        # Fix hints (rule-based)
        hints: tuple[FixHint, ...] = ()
        if finding is not None:
            hints = tuple(_generate_fix_hints(finding))

        # Owner
        owner = (finding.owner or "Unknown") if finding else "Unknown"

        # Evidence
        evidence_refs: list[EvidenceRef] = [
            EvidenceRef(EvidenceKind.FINDING, finding_id),
        ]
        if finding and finding.location:
            evidence_refs.append(
                EvidenceRef(EvidenceKind.GRAPH_NODE, finding.location.file_path)
            )
        if reach_status != "not_analyzed":
            evidence_refs.append(
                EvidenceRef(
                    EvidenceKind.REACHABILITY_VERDICT,
                    finding_id,
                    detail=f"{reach_status} ({reach_conf})",
                )
            )
        for ap in self._paths_for_finding.get(finding_id, []):
            evidence_refs.append(EvidenceRef(EvidenceKind.ATTACK_PATH, ap.id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return FixCandidate(
            finding_id=finding_id,
            finding_dict=finding_dict,
            priority=priority,
            priority_score=score,
            reachability_status=reach_status,
            reachability_confidence=reach_conf,
            attack_path_count=path_count,
            owner=owner,
            fix_rationale=rationale,
            fix_hints=hints,
            evidence=evidence,
        )

    def build_plan_for_owner(self, owner_name: str) -> FixPlan:
        """
        Build a ``FixPlan`` covering all findings owned by *owner_name*.

        Candidates are sorted: ``priority_score`` DESC, ``finding_id`` ASC.

        Args:
            owner_name: Raw owner name as stored in ``finding.owner``.

        Returns:
            ``FixPlan`` with ``plan_type="owner"``.
        """
        owner_findings = self._findings_by_owner.get(owner_name, [])
        candidates = _sort_candidates(
            [self.build_candidate(f.id) for f in owner_findings]
        )

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.OWNER, owner_name)]
        for c in candidates:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, c.finding_id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return _make_plan(
            plan_type="owner",
            scope_ref=owner_name,
            candidates=candidates,
            evidence=evidence,
        )

    def build_plan_for_attack_path(self, path_id: str) -> FixPlan:
        """
        Build a ``FixPlan`` scoped to the target finding of a specific attack path.

        The plan contains exactly one candidate — the finding the path leads to —
        with its reachability annotated as ``"reachable"`` since an explicit
        attack path exists.  The plan evidence carries the path, entrypoint, and
        target finding references.

        Args:
            path_id: The deterministic ``AttackPath.id``.

        Returns:
            ``FixPlan`` with ``plan_type="attack_path"``.
            Empty plan if the path_id is not found.
        """
        ap = self._path_by_id.get(path_id)
        if ap is None:
            return _make_plan(
                plan_type="attack_path",
                scope_ref=path_id,
                candidates=[],
                evidence=None,
            )

        candidate = self.build_candidate(ap.finding_id)

        # Evidence for the plan (path-level)
        evidence_refs = [
            EvidenceRef(EvidenceKind.ATTACK_PATH, path_id),
            EvidenceRef(EvidenceKind.ENTRYPOINT, ap.entrypoint_id),
            EvidenceRef(EvidenceKind.FINDING, ap.finding_id),
        ]
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return _make_plan(
            plan_type="attack_path",
            scope_ref=path_id,
            candidates=[candidate],
            evidence=evidence,
        )

    def build_global_plan(
        self, max_candidates: int = _DEFAULT_MAX_CANDIDATES
    ) -> FixPlan:
        """
        Build a codebase-wide ``FixPlan`` covering all findings.

        Candidates are sorted by ``priority_score`` DESC then ``finding_id``
        ASC, capped at ``max_candidates``.

        Args:
            max_candidates: Maximum number of candidates to include.
                            Defaults to 50.  Must be >= 1.

        Returns:
            ``FixPlan`` with ``plan_type="global"``.
        """
        max_candidates = max(1, max_candidates)

        all_candidates = _sort_candidates(
            [self.build_candidate(f.id) for f in self._findings]
        )[:max_candidates]

        # Evidence: top-10 findings by priority
        evidence_refs = [EvidenceRef(EvidenceKind.HEURISTIC, "global_fix_plan")]
        for c in all_candidates[:10]:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, c.finding_id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return _make_plan(
            plan_type="global",
            scope_ref="global",
            candidates=list(all_candidates),
            evidence=evidence,
        )

    def build_context(self, finding_id: str) -> FixContext:
        """
        Build an enriched ``FixContext`` for a single finding.

        When a ``CopilotContextBuilder`` was provided to the constructor,
        the context includes the pre-generated CopilotContext question texts.

        Args:
            finding_id: The ``Finding.id`` to build context for.

        Returns:
            ``FixContext`` containing the ``FixCandidate`` and optional
            question texts.
        """
        candidate = self.build_candidate(finding_id)

        # CopilotContext questions (optional)
        question_texts: tuple[str, ...] = ()
        if self._copilot is not None:
            copilot_ctx = self._copilot.build_for_finding(finding_id)
            question_texts = tuple(
                q.question for q in copilot_ctx.questions
            )

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.FINDING, finding_id)]
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return FixContext(
            candidate=candidate,
            copilot_question_texts=question_texts,
            evidence=evidence,
        )


# ── Private plan helpers ──────────────────────────────────────────────────────

def _sort_candidates(candidates: list[FixCandidate]) -> list[FixCandidate]:
    """Sort by priority_score DESC, finding_id ASC."""
    return sorted(candidates, key=lambda c: (-c.priority_score, c.finding_id))


def _make_plan(
    plan_type: str,
    scope_ref: str,
    candidates: list[FixCandidate],
    evidence: AnalysisEvidence | None,
) -> FixPlan:
    sorted_cands = _sort_candidates(candidates)
    total_score = round(sum(c.priority_score for c in sorted_cands), 4)
    by_priority: dict[str, int] = {p.value: 0 for p in FixPriority}
    for c in sorted_cands:
        by_priority[c.priority.value] += 1

    return FixPlan(
        plan_id=_plan_id(plan_type, scope_ref),
        plan_type=plan_type,
        scope_ref=scope_ref,
        candidates=tuple(sorted_cands),
        total_risk_score=total_score,
        by_priority=by_priority,
        evidence=evidence,
    )


def _serialize_finding(finding: Finding) -> dict[str, Any]:
    """Lean, JSON-compatible Finding snapshot for FixCandidate.finding_dict."""
    return {
        "id": finding.id,
        "title": finding.title,
        "description": finding.description,
        "severity": finding.severity.value,
        "severity_weight": finding.severity.weight,
        "category": finding.category.value,
        "confidence": finding.confidence.value,
        "rule_id": finding.rule_id,
        "scanner": finding.scanner,
        "owner": finding.owner or "Unknown",
        "ownership_resolution_method": finding.metadata.get(
            "ownership_resolution_method", "Fallback"
        ),
        "file_path": finding.location.file_path if finding.location else None,
        "start_line": finding.location.start_line if finding.location else None,
        "cwe_id": finding.cwe_id,
        "owasp_id": finding.owasp_id,
        "fix_suggestion": finding.fix_suggestion,
        "effort_minutes": finding.effort_minutes,
        "tags": list(finding.tags),
    }
