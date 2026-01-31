"""
Analysis Provenance Foundation — Phase C5.1.

Introduces generic evidence and provenance contracts that downstream
analysis components (Ownership, Risk Attribution, Copilot, Fix Agent,
Validation) can attach to findings, attack paths, and reachability reports.

This module is **model-only**.  It contains:
  - ``EvidenceKind``    — controlled vocabulary for evidence source types.
  - ``EvidenceRef``     — a single, atomic reference to one piece of evidence.
  - ``AnalysisEvidence``— an ordered, deduplicated collection of EvidenceRef
                          records produced during one analysis step.

Design principles
-----------------
1. **Additive only.**  No existing models, APIs, or pipeline behaviour is
   changed.  ``EvidenceRef`` and ``AnalysisEvidence`` are new, standalone
   models.
2. **No dependencies.**  This module does not import from ``graph``,
   ``pipeline``, ``stages``, or any heavy sub-package.  Only the standard
   library is used.
3. **Deterministic serialisation.**  ``to_dict()`` / ``from_dict()`` always
   produce the same JSON-compatible dict for the same data, so evidence can
   be cached, compared, and stored without ambiguity.
4. **Frozen / append-only.**  ``EvidenceRef`` is frozen (immutable once
   created).  ``AnalysisEvidence`` is immutable after construction.
5. **Deduplication.**  ``AnalysisEvidence`` silently deduplicates references
   by ``(kind, ref_id)`` during construction, keeping the first occurrence.
6. **Sorting.**  Items in ``AnalysisEvidence`` are stored in a deterministic
   order: ``(kind.value, ref_id)`` ascending.

Provenance vocabulary (``EvidenceKind``)
-----------------------------------------
The vocabulary is intentionally open-ended; new kinds can be added without
breaking existing serialised evidence.  Unknown kinds encountered during
``from_dict()`` are preserved as the ``UNKNOWN`` sentinel.

Consumer integration examples
------------------------------
Attaching evidence to an ``AttackPath``::

    evidence = AnalysisEvidence.from_refs([
        EvidenceRef(EvidenceKind.AST_NODE, "func:src/api/routes.py:get_users"),
        EvidenceRef(EvidenceKind.CALL_SITE, "callsite:src/api/routes.py:42:8"),
    ])
    attack_path.evidence = evidence          # via the optional field added in C5.1

Attaching evidence to a ``ReachabilityReport``::

    report.analysis_evidence = AnalysisEvidence.from_refs([
        EvidenceRef(EvidenceKind.ENTRYPOINT, ep.id),
        EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/api/routes.py:create_item"),
    ])

Round-trip serialisation::

    d = evidence.to_dict()
    restored = AnalysisEvidence.from_dict(d)
    assert restored == evidence
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ── EvidenceKind ──────────────────────────────────────────────────────────────

class EvidenceKind(str, Enum):
    """
    Controlled vocabulary for the type of analysis artifact a reference
    points to.

    New values may be added in future phases without breaking existing
    serialised evidence; unknown values round-trip via ``UNKNOWN``.
    """

    # ── Graph / AST artefacts ─────────────────────────────────────────────────
    AST_NODE = "ast_node"
    """A Python AST node identified by its canonical callable ID."""

    GRAPH_NODE = "graph_node"
    """A ``KnowledgeGraph`` node (file, function, class, API, vulnerability)."""

    CALL_SITE = "call_site"
    """A ``CallSite`` record (``callsite:<path>:<line>:<col>``)."""

    # ── Reachability artefacts ────────────────────────────────────────────────
    ENTRYPOINT = "entrypoint"
    """An ``Entrypoint`` record by its deterministic ID."""

    ATTACK_PATH = "attack_path"
    """An ``AttackPath`` record by its deterministic ID."""

    REACHABILITY_VERDICT = "reachability_verdict"
    """
    A ``ReachabilityMeta`` verdict referenced by finding ID.
    Useful when evidence explains WHY a verdict was assigned.
    """

    # ── Ownership / configuration artefacts ───────────────────────────────────
    OWNER = "owner"
    """A team or individual owner identified by slug or email."""

    CONFIG_ENTRY = "config_entry"
    """
    A CodeCTO configuration key/value pair used to reach a decision.
    The ``ref_id`` is typically ``"<section>.<key>=<value>"``.
    """

    # ── External system artefacts ─────────────────────────────────────────────
    FINDING = "finding"
    """A scanner finding by its ID."""

    RULE = "rule"
    """A scanner rule by its rule_id (e.g. ``"SEC-001"``"""

    CVE = "cve"
    """A CVE identifier (e.g. ``"CVE-2023-12345"``)."""

    SBOM_COMPONENT = "sbom_component"
    """A software component referenced in an SBOM."""

    # ── Metadata ──────────────────────────────────────────────────────────────
    HEURISTIC = "heuristic"
    """
    A named heuristic or inference rule that contributed to a decision.
    The ``ref_id`` is the heuristic name (e.g. ``"route_decorator_match"``).
    """

    UNKNOWN = "unknown"
    """Sentinel for unknown kinds encountered during deserialisation."""

    @classmethod
    def _missing_(cls, value: object) -> EvidenceKind:
        """Return ``UNKNOWN`` for unrecognised kind strings."""
        return cls.UNKNOWN


# ── EvidenceRef ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EvidenceRef:
    """
    A single, atomic reference to one piece of analysis evidence.

    ``EvidenceRef`` is immutable once created.  It records:

    * **kind** — what type of artefact is being referenced
      (see ``EvidenceKind``).
    * **ref_id** — the unique identifier of that artefact within its domain.
      The format depends on ``kind``; examples:

        ``EvidenceKind.GRAPH_NODE``     → ``"func:src/api/routes.py:get_users"``
        ``EvidenceKind.CALL_SITE``      → ``"callsite:src/api/routes.py:42:8"``
        ``EvidenceKind.ENTRYPOINT``     → ``"entrypoint:api:a1b2c3d4"``
        ``EvidenceKind.CVE``            → ``"CVE-2023-12345"``
        ``EvidenceKind.HEURISTIC``      → ``"route_decorator_match"``

    * **detail** — optional human-readable annotation explaining why this
      artefact is relevant.  Not used for equality or hashing.

    Equality and hashing are based on ``(kind, ref_id)`` only, so two
    ``EvidenceRef`` objects with the same kind and ref_id but different
    detail strings are considered equal.  This enables deduplication in
    ``AnalysisEvidence`` without discarding useful detail text.
    """

    kind: EvidenceKind
    """Category of evidence artefact."""

    ref_id: str
    """
    Unique identifier of the artefact within its domain.
    Must be a non-empty string.
    """

    detail: str = ""
    """
    Optional human-readable annotation (free-form text).
    Not used for equality/hashing; may be empty.
    """

    def __post_init__(self) -> None:
        if not self.ref_id:
            raise ValueError("EvidenceRef.ref_id must be a non-empty string")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EvidenceRef):
            return NotImplemented
        return self.kind == other.kind and self.ref_id == other.ref_id

    def __hash__(self) -> int:
        return hash((self.kind, self.ref_id))

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible dict.  Omits ``detail`` when empty."""
        d: dict[str, Any] = {
            "kind": self.kind.value,
            "ref_id": self.ref_id,
        }
        if self.detail:
            d["detail"] = self.detail
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceRef:
        """Reconstruct from a serialised dict.  Unknown kinds become UNKNOWN."""
        return cls(
            kind=EvidenceKind(data["kind"]),
            ref_id=data["ref_id"],
            detail=data.get("detail", ""),
        )


# ── AnalysisEvidence ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class AnalysisEvidence:
    """
    An ordered, deduplicated collection of ``EvidenceRef`` records produced
    during one analysis step.

    ``AnalysisEvidence`` is immutable (frozen dataclass).  Create instances
    via the ``from_refs()`` class method, which applies deduplication and
    deterministic sorting.

    Deduplication
    -------------
    References with the same ``(kind, ref_id)`` pair are deduplicated:
    the **first** occurrence is kept, subsequent ones are silently dropped.
    Deduplication happens before sorting.

    Ordering
    --------
    After deduplication, items are sorted by ``(kind.value, ref_id)``
    ascending.  This guarantees identical serialised output for the same
    logical evidence regardless of the order the references were collected.

    Filtering
    ---------
    ``by_kind(kind)`` returns a new ``AnalysisEvidence`` containing only
    references of the requested kind.

    Serialisation
    -------------
    Round-trip guaranteed::

        evidence == AnalysisEvidence.from_dict(evidence.to_dict())

    Analysis metadata
    -----------------
    * ``producer``  — identifies the analysis component that created this
                      evidence set (e.g. ``"reachability_analyzer.v2"``).
    * ``version``   — optional schema version string for future migration.
    """

    refs: tuple[EvidenceRef, ...] = field(default_factory=tuple)
    """Deduplicated, sorted evidence references."""

    producer: str = ""
    """
    Identifier of the analysis component that produced this evidence.
    Examples: ``"reachability_analyzer.v2"``, ``"ownership_engine.v1"``.
    """

    version: str = "provenance.v1"
    """Schema version for forward/backward compatibility."""

    @classmethod
    def empty(cls, producer: str = "", version: str = "provenance.v1") -> AnalysisEvidence:
        """Return an empty evidence set."""
        return cls(refs=(), producer=producer, version=version)

    @classmethod
    def from_refs(
        cls,
        refs: list[EvidenceRef],
        producer: str = "",
        version: str = "provenance.v1",
    ) -> AnalysisEvidence:
        """
        Construct from a list of ``EvidenceRef`` records.

        Deduplication (by ``(kind, ref_id)``) is applied first — keeping the
        first occurrence — then the remaining items are sorted by
        ``(kind.value, ref_id)`` for deterministic output.

        Args:
            refs:     Input references (any order, may contain duplicates).
            producer: Name of the analysis component.
            version:  Schema version string.
        """
        seen: dict[tuple[EvidenceKind, str], EvidenceRef] = {}
        for ref in refs:
            key = (ref.kind, ref.ref_id)
            if key not in seen:
                seen[key] = ref
        deduped = sorted(seen.values(), key=lambda r: (r.kind.value, r.ref_id))
        return cls(refs=tuple(deduped), producer=producer, version=version)

    # ── Derived views ─────────────────────────────────────────────────────────

    def by_kind(self, kind: EvidenceKind) -> AnalysisEvidence:
        """
        Return a new ``AnalysisEvidence`` containing only refs of ``kind``.

        ``producer`` and ``version`` are preserved.  Ordering within the
        filtered set is unchanged.
        """
        filtered = tuple(r for r in self.refs if r.kind == kind)
        return AnalysisEvidence(refs=filtered, producer=self.producer, version=self.version)

    def merge(self, other: AnalysisEvidence) -> AnalysisEvidence:
        """
        Return a new ``AnalysisEvidence`` combining ``self`` and ``other``.

        Deduplication and sorting are re-applied.  ``self.producer`` is used
        for the merged result; ``other.producer`` is discarded.  The version
        of ``self`` is kept.
        """
        return AnalysisEvidence.from_refs(
            list(self.refs) + list(other.refs),
            producer=self.producer,
            version=self.version,
        )

    def ref_ids(self, kind: EvidenceKind | None = None) -> list[str]:
        """
        Return a list of all ``ref_id`` strings, optionally filtered by kind.

        Preserves the stored (sorted) ordering.
        """
        if kind is None:
            return [r.ref_id for r in self.refs]
        return [r.ref_id for r in self.refs if r.kind == kind]

    def __len__(self) -> int:
        return len(self.refs)

    def __bool__(self) -> bool:
        return bool(self.refs)

    def __contains__(self, ref: object) -> bool:
        """Support ``ref in evidence`` for ``EvidenceRef`` objects."""
        return isinstance(ref, EvidenceRef) and ref in self.refs

    # ── Serialisation ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        """
        Return a JSON-compatible dict.

        The ``refs`` list is already in deterministic sorted order, so
        ``json.dumps(evidence.to_dict())`` produces stable output.
        """
        return {
            "refs": [r.to_dict() for r in self.refs],
            "producer": self.producer,
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AnalysisEvidence:
        """
        Reconstruct from a serialised dict.

        The ``refs`` list from the dict is treated as already-sorted input;
        deduplication is still applied for safety (idempotent).
        """
        refs = [EvidenceRef.from_dict(r) for r in data.get("refs", [])]
        return cls.from_refs(
            refs,
            producer=data.get("producer", ""),
            version=data.get("version", "provenance.v1"),
        )
