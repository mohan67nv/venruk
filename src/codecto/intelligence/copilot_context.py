"""
Copilot Context Engine — Phase E1.

A deterministic, read-only context assembly layer that composes structured
intelligence from multiple analysis subsystems into rich ``CopilotContext``
objects for consumption by Copilot, Fix Agent, Dashboard, API, and Validation.

Design principles
-----------------
1. **No LLM calls.**  This module never invokes any AI provider.  It prepares
   context *for* an LLM; the LLM itself lives in the CLI layer.
2. **No graph mutations.**  The builder is strictly read-only.
3. **Deterministic.**  Same inputs in any order → identical output.  All
   collections are sorted by stable keys before being stored in tuples.
4. **Fully serialisable.**  Every model supports ``to_dict()`` / ``from_dict()``
   with a stable, versioned schema.
5. **Graceful degradation.**  Any of the optional inputs (``graph``,
   ``reachability_report``, ``risk_attribution_report``, ``attack_paths``) may
   be ``None``.  The builder populates whatever it can from the available data.
6. **Additive.**  This module does not modify or replace the existing
   ``copilot.py`` CLI.  It is a new, independent intelligence layer.

Models
------
  ``CopilotContextType``   — enum for the four query modes.
  ``CopilotQuestion``      — a structured, pre-generated question with
                             context type and evidence provenance.
  ``CopilotContext``       — the fully assembled context for one query,
                             carrying finding, ownership, reachability,
                             attack paths, pre-generated questions, and
                             evidence provenance.
  ``CopilotContextSummary``— compact single-record summary for display or
                             list rendering.

Builder
-------
  ``CopilotContextBuilder``
      Constructed once per analysis session, reused for multiple queries.

      Methods:
        ``build_for_finding(finding_id)``
            Context for a single finding: owner, reachability status,
            attack paths, related same-owner findings.

        ``build_for_owner(owner_name)``
            Context for a team or individual owner: all findings,
            severity breakdown, file ownership, reachability summary.

        ``build_for_attack_path(path_id)``
            Context for a single attack path: full path detail, the
            finding it reaches, the entrypoint it starts from.

        ``build_overview(top_n)``
            Codebase-wide risk overview: top findings, top owners,
            reachability summary, attack path summary.

        ``summarize(context)``
            Derive a ``CopilotContextSummary`` from a built context.

Deterministic ID scheme
-----------------------
  ``context_id``   = sha256(``<context_type>:<query_ref>``)[:12]
  ``question_id``  = sha256(``<context_id>:<question_text>``)[:8]

Context type vocabulary (``context_type`` string field)
-------------------------------------------------------
  ``"finding"``     — single finding context
  ``"owner"``       — single owner/team context
  ``"attack_path"`` — single attack path context
  ``"overview"``    — codebase-wide overview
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
    from codecto.intelligence.graph import KnowledgeGraph
    from codecto.intelligence.reachability_models import (
        AttackPath,
        ReachabilityReport,
    )
    from codecto.intelligence.risk_attribution_models import RiskAttributionReport


# ── Constants ─────────────────────────────────────────────────────────────────

_SCHEMA_VERSION = "copilot_context.v1"
_PRODUCER = "copilot_context_builder.v1"
_DEFAULT_TOP_N = 10


# ── Helpers ───────────────────────────────────────────────────────────────────

def _sha256_prefix(text: str, length: int = 12) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:length]


def _context_id(context_type: str, query_ref: str) -> str:
    """Deterministic context ID: sha256('<type>:<ref>')[:12]."""
    return _sha256_prefix(f"{context_type}:{query_ref}")


def _question_id(context_id: str, question_text: str) -> str:
    """Deterministic question ID: sha256('<context_id>:<question>')[:8]."""
    return _sha256_prefix(f"{context_id}:{question_text}", 8)


def _serialize_finding(finding: Finding) -> dict[str, Any]:
    """Serialize a Finding to a lean, JSON-compatible dict."""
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
        "cvss_score": finding.cvss_score,
    }


# ── Enums ─────────────────────────────────────────────────────────────────────

class CopilotContextType(str, Enum):
    """The four query modes supported by ``CopilotContextBuilder``."""

    FINDING = "finding"
    """Context assembled for a single finding."""

    OWNER = "owner"
    """Context assembled for a team or individual owner."""

    ATTACK_PATH = "attack_path"
    """Context assembled for a specific attack path."""

    OVERVIEW = "overview"
    """Codebase-wide risk overview context."""


# ── CopilotQuestion ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CopilotQuestion:
    """
    A structured, pre-generated question derived from analysis context.

    Questions are deterministic: same inputs produce the same question text,
    ID, and evidence.  They are created by ``CopilotContextBuilder`` and
    embedded in ``CopilotContext.questions``.

    Downstream consumers may:
      - Render questions as suggested prompts in a chat UI.
      - Pass them to an LLM with the parent context as the system prompt.
      - Filter by ``priority`` to show only the most important questions.
      - Use ``evidence`` to trace why this question was generated.
    """

    question_id: str
    """Deterministic ID derived from ``(context_id, question_text)``."""

    question: str
    """The question text.  Human-readable, LLM-ready."""

    context_type: str
    """One of ``"finding"``, ``"owner"``, ``"attack_path"``, ``"overview"``."""

    ref_id: str
    """
    ID or name of the subject: finding_id, owner_name, attack_path_id, or
    ``"overview"`` for overview contexts.
    """

    priority: int = 3
    """
    Importance of this question in the context (1 = highest, 5 = lowest).
    Consumers may filter by priority to control verbosity.
    """

    evidence: AnalysisEvidence | None = field(default=None)
    """Optional provenance tracing which analysis artifacts triggered this question."""

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "question_id": self.question_id,
            "question": self.question,
            "context_type": self.context_type,
            "ref_id": self.ref_id,
            "priority": self.priority,
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CopilotQuestion:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            question_id=data["question_id"],
            question=data["question"],
            context_type=data["context_type"],
            ref_id=data["ref_id"],
            priority=int(data.get("priority", 3)),
            evidence=evidence,
        )


# ── CopilotContext ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CopilotContext:
    """
    Fully assembled context for one query, ready for LLM or API consumption.

    A ``CopilotContext`` is immutable and fully serialisable.  It carries all
    intelligence relevant to the query in a single portable object — no graph
    or report re-querying required at consumption time.

    Fields are populated based on ``context_type``:

    FINDING context
    ~~~~~~~~~~~~~~~
      finding            — serialized Finding dict
      reachability       — ReachabilityMeta dict for this finding (or None)
      attack_paths       — AttackPath dicts leading to this finding
      owner_summary      — OwnerRiskSummary dict for this finding's owner
      related_findings   — other findings owned by the same owner (top N)

    OWNER context
    ~~~~~~~~~~~~~
      owner_name         — the raw owner name
      owner_summary      — OwnerRiskSummary dict for this owner
      owned_findings     — all finding dicts owned by this owner
      files_owned        — file paths owned (from ownership graph)
      attack_paths       — attack paths reaching any finding of this owner

    ATTACK_PATH context
    ~~~~~~~~~~~~~~~~~~~
      attack_path        — serialized AttackPath dict
      finding            — the finding this path leads to
      entrypoint_node_id — the entrypoint node this path starts from
      path_length        — number of steps in the path

    OVERVIEW context
    ~~~~~~~~~~~~~~~~
      risk_summary       — overall risk statistics dict
      top_findings       — top N findings by severity weight
      top_owners         — top N owners by risk score
      reachable_count    — number of reachable findings
      unreachable_count  — number of unreachable findings
      unknown_count      — number of unknown findings

    All context types
    ~~~~~~~~~~~~~~~~~
      context_id         — deterministic ID
      context_type       — one of the CopilotContextType values
      query_ref          — the ID/name that was queried
      questions          — pre-generated questions for this context
      evidence           — provenance for this context assembly
      schema_version     — schema version string
    """

    # ── Identity ────────────────────────────────────────────────────────────
    context_id: str
    context_type: str
    query_ref: str

    # ── Finding context fields ───────────────────────────────────────────────
    finding: dict[str, Any] | None = field(default=None)
    reachability: dict[str, Any] | None = field(default=None)
    attack_paths: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    owner_summary: dict[str, Any] | None = field(default=None)
    related_findings: tuple[dict[str, Any], ...] = field(default_factory=tuple)

    # ── Owner context fields ────────────────────────────────────────────────
    owner_name: str = ""
    owned_findings: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    files_owned: tuple[str, ...] = field(default_factory=tuple)

    # ── Attack path context fields ───────────────────────────────────────────
    attack_path: dict[str, Any] | None = field(default=None)
    entrypoint_node_id: str = ""
    path_length: int = 0

    # ── Overview context fields ─────────────────────────────────────────────
    risk_summary: dict[str, Any] | None = field(default=None)
    top_findings: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    top_owners: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    reachable_count: int = 0
    unreachable_count: int = 0
    unknown_count: int = 0

    # ── Common fields ────────────────────────────────────────────────────────
    questions: tuple[CopilotQuestion, ...] = field(default_factory=tuple)
    evidence: AnalysisEvidence | None = field(default=None)
    schema_version: str = _SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "context_id": self.context_id,
            "context_type": self.context_type,
            "query_ref": self.query_ref,
            "finding": self.finding,
            "reachability": self.reachability,
            "attack_paths": list(self.attack_paths),
            "owner_summary": self.owner_summary,
            "related_findings": list(self.related_findings),
            "owner_name": self.owner_name,
            "owned_findings": list(self.owned_findings),
            "files_owned": list(self.files_owned),
            "attack_path": self.attack_path,
            "entrypoint_node_id": self.entrypoint_node_id,
            "path_length": self.path_length,
            "risk_summary": self.risk_summary,
            "top_findings": list(self.top_findings),
            "top_owners": list(self.top_owners),
            "reachable_count": self.reachable_count,
            "unreachable_count": self.unreachable_count,
            "unknown_count": self.unknown_count,
            "questions": [q.to_dict() for q in self.questions],
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CopilotContext:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            schema_version=data.get("schema_version", _SCHEMA_VERSION),
            context_id=data["context_id"],
            context_type=data["context_type"],
            query_ref=data["query_ref"],
            finding=data.get("finding"),
            reachability=data.get("reachability"),
            attack_paths=tuple(data.get("attack_paths") or []),
            owner_summary=data.get("owner_summary"),
            related_findings=tuple(data.get("related_findings") or []),
            owner_name=data.get("owner_name", ""),
            owned_findings=tuple(data.get("owned_findings") or []),
            files_owned=tuple(data.get("files_owned") or []),
            attack_path=data.get("attack_path"),
            entrypoint_node_id=data.get("entrypoint_node_id", ""),
            path_length=int(data.get("path_length", 0)),
            risk_summary=data.get("risk_summary"),
            top_findings=tuple(data.get("top_findings") or []),
            top_owners=tuple(data.get("top_owners") or []),
            reachable_count=int(data.get("reachable_count", 0)),
            unreachable_count=int(data.get("unreachable_count", 0)),
            unknown_count=int(data.get("unknown_count", 0)),
            questions=tuple(
                CopilotQuestion.from_dict(q) for q in (data.get("questions") or [])
            ),
            evidence=evidence,
        )


# ── CopilotContextSummary ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class CopilotContextSummary:
    """
    Compact single-record summary of a ``CopilotContext``.

    Used for list rendering, sorting, and quick display — avoids sending the
    full context to a consumer that only needs a headline.
    """

    context_id: str
    context_type: str
    query_ref: str
    headline: str
    """One-line human-readable summary of the context."""

    severity: str
    """Dominant severity: ``"critical"`` | ``"high"`` | … | ``"none"``."""

    reachability_status: str
    """``"reachable"`` | ``"unreachable"`` | ``"unknown"`` | ``"N/A"``."""

    owner: str
    """Primary owner name (or ``""`` for overview)."""

    finding_count: int
    attack_path_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "context_id": self.context_id,
            "context_type": self.context_type,
            "query_ref": self.query_ref,
            "headline": self.headline,
            "severity": self.severity,
            "reachability_status": self.reachability_status,
            "owner": self.owner,
            "finding_count": self.finding_count,
            "attack_path_count": self.attack_path_count,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CopilotContextSummary:
        return cls(
            context_id=data["context_id"],
            context_type=data["context_type"],
            query_ref=data["query_ref"],
            headline=data["headline"],
            severity=data.get("severity", "none"),
            reachability_status=data.get("reachability_status", "N/A"),
            owner=data.get("owner", ""),
            finding_count=int(data.get("finding_count", 0)),
            attack_path_count=int(data.get("attack_path_count", 0)),
        )


# ── Internal question generators ──────────────────────────────────────────────

def _make_question(
    context_id: str,
    context_type: str,
    ref_id: str,
    question: str,
    priority: int,
    evidence: AnalysisEvidence | None = None,
) -> CopilotQuestion:
    return CopilotQuestion(
        question_id=_question_id(context_id, question),
        question=question,
        context_type=context_type,
        ref_id=ref_id,
        priority=priority,
        evidence=evidence,
    )


def _questions_for_finding(
    context_id: str,
    finding_dict: dict[str, Any],
    reachability: dict[str, Any] | None,
    attack_paths: tuple[dict[str, Any], ...],
) -> tuple[CopilotQuestion, ...]:
    ct = CopilotContextType.FINDING.value
    fid = finding_dict.get("id", context_id)
    title = finding_dict.get("title", fid)
    severity = finding_dict.get("severity", "unknown")
    owner = finding_dict.get("owner", "Unknown")
    rule_id = finding_dict.get("rule_id", "")
    file_path = finding_dict.get("file_path") or "unknown file"

    questions: list[CopilotQuestion] = []

    questions.append(_make_question(
        context_id, ct, fid,
        f"What is the root cause and risk of '{title}' ({severity})?",
        priority=1,
    ))
    questions.append(_make_question(
        context_id, ct, fid,
        f"What remediation steps should the owner '{owner}' take to fix {rule_id}?",
        priority=1,
    ))

    if reachability:
        status = reachability.get("status", "unknown")
        if status == "reachable":
            questions.append(_make_question(
                context_id, ct, fid,
                f"'{title}' is reachable from an external entrypoint — what is the exploitability risk?",
                priority=1,
            ))
            if attack_paths:
                questions.append(_make_question(
                    context_id, ct, fid,
                    f"Walk through the attack path that leads to '{title}' in {file_path}.",
                    priority=2,
                ))
        elif status == "unreachable":
            questions.append(_make_question(
                context_id, ct, fid,
                f"'{title}' is currently unreachable — under what conditions could it become exploitable?",
                priority=3,
            ))
        else:
            questions.append(_make_question(
                context_id, ct, fid,
                f"Reachability for '{title}' is unknown — what analysis gaps exist?",
                priority=2,
            ))
    else:
        questions.append(_make_question(
            context_id, ct, fid,
            f"Is '{title}' in {file_path} reachable from a public-facing entry point?",
            priority=2,
        ))

    questions.append(_make_question(
        context_id, ct, fid,
        f"What is the OWASP/CWE classification for {rule_id} and how does it apply here?",
        priority=4,
    ))

    return tuple(sorted(questions, key=lambda q: (q.priority, q.question_id)))


def _questions_for_owner(
    context_id: str,
    owner_name: str,
    owner_summary: dict[str, Any] | None,
    owned_findings: tuple[dict[str, Any], ...],
) -> tuple[CopilotQuestion, ...]:
    ct = CopilotContextType.OWNER.value
    questions: list[CopilotQuestion] = []

    total = len(owned_findings)
    questions.append(_make_question(
        context_id, ct, owner_name,
        f"What are the top security priorities for '{owner_name}' across their {total} findings?",
        priority=1,
    ))

    if owner_summary:
        critical = owner_summary.get("critical", 0)
        high = owner_summary.get("high", 0)
        reachable = owner_summary.get("reachable_findings", 0)
        if critical or high:
            questions.append(_make_question(
                context_id, ct, owner_name,
                f"'{owner_name}' has {critical} CRITICAL and {high} HIGH findings — what should be fixed first?",
                priority=1,
            ))
        if reachable:
            questions.append(_make_question(
                context_id, ct, owner_name,
                f"{reachable} finding(s) owned by '{owner_name}' are reachable from external entry points — what is the blast radius?",
                priority=2,
            ))

    questions.append(_make_question(
        context_id, ct, owner_name,
        f"Which files owned by '{owner_name}' have the highest concentration of vulnerabilities?",
        priority=3,
    ))
    questions.append(_make_question(
        context_id, ct, owner_name,
        f"What security training or tooling would most reduce risk for '{owner_name}'?",
        priority=4,
    ))

    return tuple(sorted(questions, key=lambda q: (q.priority, q.question_id)))


def _questions_for_attack_path(
    context_id: str,
    path_id: str,
    path_dict: dict[str, Any],
    finding_dict: dict[str, Any] | None,
) -> tuple[CopilotQuestion, ...]:
    ct = CopilotContextType.ATTACK_PATH.value
    questions: list[CopilotQuestion] = []
    confidence = path_dict.get("confidence", "UNKNOWN")
    path_len = len(path_dict.get("path", []))
    title = finding_dict.get("title", "the finding") if finding_dict else "the finding"

    questions.append(_make_question(
        context_id, ct, path_id,
        f"Explain how an attacker would traverse this {path_len}-step path to reach '{title}'.",
        priority=1,
    ))
    questions.append(_make_question(
        context_id, ct, path_id,
        f"This attack path has {confidence} confidence — what would increase confidence?",
        priority=2,
    ))
    questions.append(_make_question(
        context_id, ct, path_id,
        f"What is the first step in this attack path and how can it be hardened?",
        priority=2,
    ))
    questions.append(_make_question(
        context_id, ct, path_id,
        f"Which node in this attack path is the best point to add a security control?",
        priority=3,
    ))

    return tuple(sorted(questions, key=lambda q: (q.priority, q.question_id)))


def _questions_for_overview(
    context_id: str,
    risk_summary: dict[str, Any],
    top_owners: tuple[dict[str, Any], ...],
) -> tuple[CopilotQuestion, ...]:
    ct = CopilotContextType.OVERVIEW.value
    questions: list[CopilotQuestion] = []
    ref = "overview"

    total = risk_summary.get("total_findings", 0)
    reachable = risk_summary.get("reachable_findings", 0)
    critical = risk_summary.get("critical", 0)

    questions.append(_make_question(
        context_id, ct, ref,
        f"Across {total} findings, what are the most critical security risks in this codebase?",
        priority=1,
    ))
    if reachable:
        questions.append(_make_question(
            context_id, ct, ref,
            f"{reachable} finding(s) are confirmed reachable — what should be fixed immediately?",
            priority=1,
        ))
    if critical:
        questions.append(_make_question(
            context_id, ct, ref,
            f"There are {critical} CRITICAL severity findings — which represent the highest exploitability risk?",
            priority=2,
        ))
    if top_owners:
        top_owner_name = top_owners[0].get("owner", "the top owner")
        questions.append(_make_question(
            context_id, ct, ref,
            f"'{top_owner_name}' has the highest risk score — what is their immediate action plan?",
            priority=2,
        ))
    questions.append(_make_question(
        context_id, ct, ref,
        "What percentage of findings are reachable from a public-facing entry point?",
        priority=3,
    ))
    questions.append(_make_question(
        context_id, ct, ref,
        "Which security debt items should be addressed in the next sprint?",
        priority=4,
    ))

    return tuple(sorted(questions, key=lambda q: (q.priority, q.question_id)))


# ── CopilotContextBuilder ─────────────────────────────────────────────────────

class CopilotContextBuilder:
    """
    Assembles deterministic, read-only ``CopilotContext`` objects from
    existing intelligence outputs.

    The builder is constructed once per analysis session and may be called
    multiple times.  It never modifies graph nodes, finding objects, or any
    of its inputs.

    Args:
        findings:               All correlated findings (pre-enriched by
                                ``EnrichmentStage``).
        graph:                  Optional ``KnowledgeGraph`` from ``GraphStage``.
                                Used for file ownership lookups.
        reachability_report:    Optional ``ReachabilityReport`` from ``RiskStage``.
        risk_attribution_report: Optional ``RiskAttributionReport`` from ``RiskStage``.
        attack_paths:           Optional list of ``AttackPath`` objects from
                                ``RiskStage``.
    """

    def __init__(
        self,
        findings: list[Finding],
        graph: KnowledgeGraph | None = None,
        reachability_report: ReachabilityReport | None = None,
        risk_attribution_report: RiskAttributionReport | None = None,
        attack_paths: list[AttackPath] | None = None,
    ) -> None:
        self._findings = list(findings)
        self._graph = graph
        self._rr = reachability_report
        self._rar = risk_attribution_report
        self._attack_paths: list[AttackPath] = list(attack_paths or [])

        # ── Pre-build O(1) lookup tables ─────────────────────────────────────
        self._finding_by_id: dict[str, Finding] = {f.id: f for f in self._findings}

        # finding_id → list[AttackPath]
        self._paths_for_finding: dict[str, list[AttackPath]] = {}
        for ap in self._attack_paths:
            self._paths_for_finding.setdefault(ap.finding_id, []).append(ap)

        # path_id → AttackPath
        self._path_by_id: dict[str, AttackPath] = {ap.id: ap for ap in self._attack_paths}

        # owner_name → list[Finding]  (sorted by severity weight desc, then id asc)
        self._findings_by_owner: dict[str, list[Finding]] = {}
        for f in self._findings:
            owner = f.owner or "Unknown"
            self._findings_by_owner.setdefault(owner, []).append(f)
        for owner_list in self._findings_by_owner.values():
            owner_list.sort(key=lambda f: (-f.severity.weight, f.id))

    # ── Public API ────────────────────────────────────────────────────────────

    def build_for_finding(self, finding_id: str) -> CopilotContext:
        """
        Assemble context for a single finding.

        Includes:
          - Full finding metadata
          - Reachability verdict and diagnostics
          - Attack paths leading to this finding (sorted by confidence)
          - Risk summary for the finding's owner
          - Top N related findings from the same owner

        Args:
            finding_id: The ``Finding.id`` to assemble context for.

        Returns:
            ``CopilotContext`` with ``context_type="finding"``.
        """
        ctx_id = _context_id(CopilotContextType.FINDING.value, finding_id)
        finding = self._finding_by_id.get(finding_id)

        # Finding dict
        finding_dict: dict[str, Any] | None = (
            _serialize_finding(finding) if finding else None
        )

        # Reachability
        reachability_dict: dict[str, Any] | None = None
        if self._rr and finding_id in self._rr.finding_meta:
            meta = self._rr.finding_meta[finding_id]
            reachability_dict = meta.to_finding_metadata()
            reachability_dict["finding_id"] = finding_id

        # Attack paths — sort deterministically: confidence DESC (HIGH first), then id ASC
        raw_paths = sorted(
            self._paths_for_finding.get(finding_id, []),
            key=lambda p: (_confidence_sort_key(p.confidence), p.id),
        )
        attack_path_dicts = tuple(ap.to_dict() for ap in raw_paths)

        # Owner summary
        owner_summary_dict: dict[str, Any] | None = None
        owner_name = (finding.owner or "Unknown") if finding else "Unknown"
        if self._rar:
            summary = self._rar.owner_summaries.get(owner_name)
            if summary:
                owner_summary_dict = summary.to_dict()

        # Related findings: same owner, excluding this finding, top 5
        related_raw = [
            f for f in self._findings_by_owner.get(owner_name, [])
            if f.id != finding_id
        ][:5]
        related_dicts = tuple(_serialize_finding(f) for f in related_raw)

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.FINDING, finding_id)]
        if finding and finding.location:
            evidence_refs.append(
                EvidenceRef(EvidenceKind.GRAPH_NODE, finding.location.file_path)
            )
        if owner_name:
            evidence_refs.append(EvidenceRef(EvidenceKind.OWNER, owner_name))
        if reachability_dict:
            evidence_refs.append(
                EvidenceRef(
                    EvidenceKind.REACHABILITY_VERDICT,
                    finding_id,
                    detail=reachability_dict.get("status", "unknown"),
                )
            )
        for ap in raw_paths:
            evidence_refs.append(EvidenceRef(EvidenceKind.ATTACK_PATH, ap.id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        # Questions
        questions = _questions_for_finding(
            ctx_id, finding_dict or {}, reachability_dict, attack_path_dicts
        )

        return CopilotContext(
            context_id=ctx_id,
            context_type=CopilotContextType.FINDING.value,
            query_ref=finding_id,
            finding=finding_dict,
            reachability=reachability_dict,
            attack_paths=attack_path_dicts,
            owner_summary=owner_summary_dict,
            owner_name=owner_name,
            related_findings=related_dicts,
            questions=questions,
            evidence=evidence,
        )

    def build_for_owner(self, owner_name: str) -> CopilotContext:
        """
        Assemble context for a team or individual owner.

        Includes:
          - All findings owned by this owner (sorted by severity DESC)
          - Owner risk summary (from ``RiskAttributionReport``)
          - Files owned (from ``OwnershipGraph`` via graph traversal)
          - Attack paths to any findings of this owner

        Args:
            owner_name: Raw owner name as stored in ``finding.owner``.

        Returns:
            ``CopilotContext`` with ``context_type="owner"``.
        """
        ctx_id = _context_id(CopilotContextType.OWNER.value, owner_name)

        # Owned findings — already sorted by severity DESC, id ASC
        owner_findings = self._findings_by_owner.get(owner_name, [])
        owned_finding_dicts = tuple(_serialize_finding(f) for f in owner_findings)

        # Owner risk summary
        owner_summary_dict: dict[str, Any] | None = None
        if self._rar:
            summary = self._rar.owner_summaries.get(owner_name)
            if summary:
                owner_summary_dict = summary.to_dict()

        # Files owned — from graph RESPONSIBLE_FOR edges
        files_owned: tuple[str, ...] = ()
        if self._graph:
            from codecto.intelligence.ownership_graph import files_for_owner
            from codecto.intelligence.graph_ids import GraphIdResolver

            # Try both team and owner node IDs (we don't know which it is)
            team_id = GraphIdResolver.format_team_id(owner_name)
            owner_id = GraphIdResolver.format_owner_id(owner_name)
            raw_files: list[str] = []
            for node_id in (team_id, owner_id):
                raw_files.extend(files_for_owner(self._graph, node_id))
            files_owned = tuple(sorted(set(raw_files)))

        # Attack paths to any finding of this owner
        owner_finding_ids = {f.id for f in owner_findings}
        owner_paths = sorted(
            [ap for ap in self._attack_paths if ap.finding_id in owner_finding_ids],
            key=lambda p: (_confidence_sort_key(p.confidence), p.id),
        )
        owner_path_dicts = tuple(ap.to_dict() for ap in owner_paths)

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.OWNER, owner_name)]
        for f in owner_findings:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, f.id))
        for ap in owner_paths:
            evidence_refs.append(EvidenceRef(EvidenceKind.ATTACK_PATH, ap.id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        # Questions
        questions = _questions_for_owner(
            ctx_id, owner_name, owner_summary_dict, owned_finding_dicts
        )

        return CopilotContext(
            context_id=ctx_id,
            context_type=CopilotContextType.OWNER.value,
            query_ref=owner_name,
            owner_name=owner_name,
            owned_findings=owned_finding_dicts,
            files_owned=files_owned,
            attack_paths=owner_path_dicts,
            owner_summary=owner_summary_dict,
            questions=questions,
            evidence=evidence,
        )

    def build_for_attack_path(self, path_id: str) -> CopilotContext:
        """
        Assemble context for a specific attack path.

        Includes:
          - Full attack path details (nodes, edges, confidence)
          - The finding this path leads to
          - The entrypoint this path starts from
          - Owner of the target finding

        Args:
            path_id: The deterministic ``AttackPath.id`` to look up.

        Returns:
            ``CopilotContext`` with ``context_type="attack_path"``.
        """
        ctx_id = _context_id(CopilotContextType.ATTACK_PATH.value, path_id)
        ap = self._path_by_id.get(path_id)

        path_dict: dict[str, Any] | None = ap.to_dict() if ap else None

        finding_dict: dict[str, Any] | None = None
        entrypoint_node_id = ""
        if ap:
            entrypoint_node_id = ap.path[0] if ap.path else ap.entrypoint_id
            target = self._finding_by_id.get(ap.finding_id)
            if target:
                finding_dict = _serialize_finding(target)

        path_length = len(ap.path) if ap and ap.path else 0

        # Evidence
        evidence_refs: list[EvidenceRef] = []
        if ap:
            evidence_refs.append(EvidenceRef(EvidenceKind.ATTACK_PATH, ap.id))
            evidence_refs.append(
                EvidenceRef(EvidenceKind.ENTRYPOINT, ap.entrypoint_id)
            )
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, ap.finding_id))
            for node_id in ap.path:
                evidence_refs.append(EvidenceRef(EvidenceKind.GRAPH_NODE, node_id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        # Questions
        questions = _questions_for_attack_path(
            ctx_id, path_id, path_dict or {}, finding_dict
        )

        return CopilotContext(
            context_id=ctx_id,
            context_type=CopilotContextType.ATTACK_PATH.value,
            query_ref=path_id,
            attack_path=path_dict,
            finding=finding_dict,
            entrypoint_node_id=entrypoint_node_id,
            path_length=path_length,
            questions=questions,
            evidence=evidence,
        )

    def build_overview(self, top_n: int = _DEFAULT_TOP_N) -> CopilotContext:
        """
        Assemble a codebase-wide risk overview context.

        Includes:
          - Overall risk statistics (finding counts by severity, reachability)
          - Top N findings by severity weight (deterministically ordered)
          - Top N owners by risk score (deterministically ordered)
          - Attack path summary statistics

        Args:
            top_n: Maximum number of findings and owners to include.
                   Defaults to 10.  Must be >= 1.

        Returns:
            ``CopilotContext`` with ``context_type="overview"``.
        """
        top_n = max(1, top_n)
        ctx_id = _context_id(CopilotContextType.OVERVIEW.value, "overview")

        # Risk summary
        risk_summary = self._build_risk_summary()

        # Top N findings: sort by (severity_weight DESC, finding_id ASC)
        sorted_findings = sorted(
            self._findings,
            key=lambda f: (-f.severity.weight, f.id),
        )
        top_finding_dicts = tuple(
            _serialize_finding(f) for f in sorted_findings[:top_n]
        )

        # Top N owners: sort by (risk_score DESC, owner_name ASC)
        top_owner_dicts = tuple(self._top_owners(top_n))

        # Reachability counts
        reachable = 0
        unreachable = 0
        unknown = 0
        if self._rr:
            reachable = len(self._rr.reachable_finding_ids())
            unreachable = len(self._rr.unreachable_finding_ids())
            unknown = len(self._rr.unknown_finding_ids())

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.HEURISTIC, "codebase_overview")]
        for f in sorted_findings[:top_n]:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, f.id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        # Questions
        questions = _questions_for_overview(ctx_id, risk_summary, top_owner_dicts)

        return CopilotContext(
            context_id=ctx_id,
            context_type=CopilotContextType.OVERVIEW.value,
            query_ref="overview",
            risk_summary=risk_summary,
            top_findings=top_finding_dicts,
            top_owners=top_owner_dicts,
            reachable_count=reachable,
            unreachable_count=unreachable,
            unknown_count=unknown,
            questions=questions,
            evidence=evidence,
        )

    def summarize(self, context: CopilotContext) -> CopilotContextSummary:
        """
        Derive a ``CopilotContextSummary`` from a previously built context.

        This is a pure derivation — no additional lookups are performed.
        The summary is deterministic: same context always yields the same
        summary.

        Args:
            context: A ``CopilotContext`` produced by this builder.

        Returns:
            ``CopilotContextSummary`` for the given context.
        """
        severity = "none"
        reachability_status = "N/A"
        owner = context.owner_name or ""
        finding_count = 0
        attack_path_count = 0

        ct = context.context_type
        if ct == CopilotContextType.FINDING.value:
            if context.finding:
                severity = context.finding.get("severity", "none")
            if context.reachability:
                reachability_status = context.reachability.get("status", "unknown")
            finding_count = 1
            attack_path_count = len(context.attack_paths)
            title = context.finding.get("title", context.query_ref) if context.finding else context.query_ref
            headline = f"[{severity.upper()}] {title} — owner: {owner} ({reachability_status})"

        elif ct == CopilotContextType.OWNER.value:
            owner = context.owner_name
            finding_count = len(context.owned_findings)
            attack_path_count = len(context.attack_paths)
            if context.owned_findings:
                severity = context.owned_findings[0].get("severity", "none")
            if context.owner_summary:
                reachable = context.owner_summary.get("reachable_findings", 0)
                reachability_status = "reachable" if reachable else "unknown"
            headline = f"Owner '{owner}': {finding_count} findings, {attack_path_count} attack paths"

        elif ct == CopilotContextType.ATTACK_PATH.value:
            attack_path_count = 1
            if context.finding:
                severity = context.finding.get("severity", "none")
                owner = context.finding.get("owner", "")
            reachability_status = "reachable"  # attack paths are by definition reachable
            pl = context.path_length
            conf = context.attack_path.get("confidence", "UNKNOWN") if context.attack_path else "UNKNOWN"
            headline = f"Attack path ({conf} confidence, {pl} steps) → {context.query_ref}"
            finding_count = 1

        else:  # overview
            if context.risk_summary:
                total = context.risk_summary.get("total_findings", 0)
                owners = context.risk_summary.get("owners_count", 0)
                reachable = context.reachable_count
                headline = f"Overview: {total} findings, {owners} owners, {reachable} reachable"
            else:
                headline = "Codebase overview"
            finding_count = len(context.top_findings)
            attack_path_count = len(self._attack_paths)
            if context.top_findings:
                severity = context.top_findings[0].get("severity", "none")

        return CopilotContextSummary(
            context_id=context.context_id,
            context_type=context.context_type,
            query_ref=context.query_ref,
            headline=headline,
            severity=severity,
            reachability_status=reachability_status,
            owner=owner,
            finding_count=finding_count,
            attack_path_count=attack_path_count,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _build_risk_summary(self) -> dict[str, Any]:
        """Compute overall risk statistics from available data."""
        from codecto.core.models import Severity

        counts: dict[str, int] = {s.value: 0 for s in Severity}
        total_risk_score = 0.0
        for f in self._findings:
            counts[f.severity.value] += 1
            total_risk_score += f.severity.weight

        reachable = 0
        unreachable = 0
        unknown = 0
        not_analyzed = len(self._findings)
        if self._rr:
            reachable = len(self._rr.reachable_finding_ids())
            unreachable = len(self._rr.unreachable_finding_ids())
            unknown = len(self._rr.unknown_finding_ids())
            not_analyzed = len(self._findings) - len(self._rr.finding_meta)

        return {
            "total_findings": len(self._findings),
            "owners_count": len(self._findings_by_owner),
            "total_attack_paths": len(self._attack_paths),
            "total_risk_score": round(total_risk_score, 2),
            "critical": counts["critical"],
            "high": counts["high"],
            "medium": counts["medium"],
            "low": counts["low"],
            "info": counts["info"],
            "reachable_findings": reachable,
            "unreachable_findings": unreachable,
            "unknown_findings": unknown,
            "not_analyzed_findings": not_analyzed,
        }

    def _top_owners(self, top_n: int) -> list[dict[str, Any]]:
        """Return top N owners by risk score, breaking ties by owner name."""
        if self._rar:
            summaries = sorted(
                self._rar.owner_summaries.values(),
                key=lambda s: (-s.risk_score, s.owner),
            )
            return [s.to_dict() for s in summaries[:top_n]]

        # Fallback: derive from findings if no RiskAttributionReport
        owner_scores: dict[str, float] = {}
        owner_counts: dict[str, int] = {}
        for f in self._findings:
            owner = f.owner or "Unknown"
            owner_scores[owner] = owner_scores.get(owner, 0.0) + f.severity.weight
            owner_counts[owner] = owner_counts.get(owner, 0) + 1

        sorted_owners = sorted(
            owner_scores.items(),
            key=lambda kv: (-kv[1], kv[0]),
        )
        return [
            {
                "owner": name,
                "owner_node_id": f"team:{name}",
                "risk_score": score,
                "total_findings": owner_counts[name],
            }
            for name, score in sorted_owners[:top_n]
        ]


# ── Confidence sort key (higher confidence = lower sort key = appears first) ──

def _confidence_sort_key(confidence: Any) -> int:
    """Return 0 for HIGH, 1 for MEDIUM, 2 for LOW, 3 for everything else."""
    _map = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    val = confidence.value if hasattr(confidence, "value") else str(confidence)
    return _map.get(val, 3)
