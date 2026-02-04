"""
CallSite contract models — Phase C2.7.

Purpose
-------
Introduce first-class call-site records as a pure data-contract layer BEFORE
``ReachabilityAnalyzer`` is implemented.  Having a stable, tested contract
means the analyzer can be built and validated against it without any model
churn at integration time.

Design constraints
------------------
- **No graph dependency.**  This module does not import from
  ``intelligence.graph``, ``intelligence.graph_ids``, or any graph-layer
  module.  Call-site models are graph-agnostic by design.
- **No pipeline dependency.**  No imports from ``pipeline.*`` or
  ``stages.*``.
- **No AST-builder changes.**  The future ``CallSiteExtractor`` that
  populates these models will live in its own module; the AST builder is
  unchanged by this phase.
- **No reachability changes.**  ``ReachabilityAnalyzer`` (canonical, P0.3+)
  is not touched.  ``ReachabilityEngine`` (legacy) was deleted in P0.4.
- **Deterministic IDs.**  ``CallSite.generate_id()`` always produces the
  same string for the same source location.
- **JSON serializable.**  Every model provides ``as_dict()`` /
  ``from_dict()`` round-trip support.
- **Immutable records.**  ``CallSite`` and ``CallResolution`` are frozen
  dataclasses.

Data model overview
-------------------

    CallSite (frozen dataclass)
    │  A single call expression at a specific source location.
    │  Records the caller's canonical callable ID, the raw callee
    │  expression as written in source, and the precise span.
    │
    ├── CallResolution (frozen dataclass)
    │      The resolution outcome for one CallSite.
    │      Attached to a CallSite via CallSiteReport.resolutions.
    │
    └── CallResolutionState (str Enum)
           RESOLVED   — single unambiguous callee identified
           UNRESOLVED — no matching callee found
           AMBIGUOUS  — multiple candidate callees; cannot pick one
           DYNAMIC    — cannot resolve statically (getattr, functools, etc.)

    CallSiteReport (mutable dataclass)
    │  Aggregation of all CallSite records discovered in a scope
    │  (a file, a package, or an entire repository).  Provides
    │  per-state counts, filtering, and summary reporting.

ID scheme
---------
    callsite:<repo_relative_path>:<start_line>:<start_col>

The position (start_line, start_col) uniquely identifies a call expression
within a file; two calls cannot occupy the same byte position.

Future integration points
-------------------------
- ``CallSiteExtractor`` (not yet implemented): populates CallSiteReport from
  AST data and stores it in ``PipelineContext.call_site_report``.
- ``ReachabilityAnalyzer`` (not yet implemented): reads ``CallSiteReport``
  and resolves each ``UNRESOLVED`` / ``AMBIGUOUS`` site using the
  ``KnowledgeGraph`` and canonical callable aliases.
- ``GraphValidator``: may add checks for orphaned call sites (caller not in
  graph, etc.) in a future phase.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from codecto.intelligence.graph_schema import CALLSITE_ID_PREFIX


# ── Resolution state ──────────────────────────────────────────────────────────

class CallResolutionState(str, Enum):
    """
    The outcome of attempting to resolve a call expression to its callee.

    Variants
    --------
    RESOLVED
        Exactly one callee was found and the match is unambiguous.
        ``CallResolution.resolved_callee_id`` is set.
        ``CallResolution.confidence`` is expected to be high (≥ 0.8).

    UNRESOLVED
        No matching callee was found in the graph or known symbol table.
        This may indicate a cross-module call, a missing import, or a call
        to a stdlib/third-party function outside the analysed scope.
        ``CallResolution.resolved_callee_id`` is ``None``.
        ``CallResolution.candidate_callee_ids`` is empty.

    AMBIGUOUS
        Two or more candidate callees match the expression.  This occurs
        when multiple callables share the same simple name in the graph
        (e.g. ``func:<path>:validate`` absorbed both ``UserService.validate``
        and ``AdminService.validate`` due to legacy ID collision).
        ``CallResolution.candidate_callee_ids`` contains all candidates.
        ``CallResolution.resolved_callee_id`` is ``None``.

    DYNAMIC
        The call expression cannot be resolved statically.  Examples:
          - ``getattr(obj, method_name)()``
          - ``functools.partial(fn, *args)``
          - Call through a variable whose value is not statically known.
        Both ``resolved_callee_id`` and ``candidate_callee_ids`` are empty.
        ``CallResolution.confidence`` is 0.0.
    """

    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"
    AMBIGUOUS = "ambiguous"
    DYNAMIC = "dynamic"


# ── CallSite ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CallSite:
    """
    A first-class record representing a single call expression in source code.

    A ``CallSite`` captures the static facts about a call: where it appears
    (file, span), who makes it (``caller_callable_id``), and what it calls
    (``callee_expression``, ``callee_name``).  It does NOT store the
    resolution outcome; that is held separately in ``CallSiteReport.resolutions``
    keyed by ``CallSite.id``.

    This separation allows the same ``CallSite`` record to be re-resolved
    as the graph grows (e.g. after a new file is parsed) without mutating
    the call-site facts.

    Attributes
    ----------
    id : str
        Deterministic identifier.  Generate with ``CallSite.generate_id()``.
        Format: ``callsite:<file_path>:<start_line>:<start_col>``

    caller_callable_id : str
        Canonical callable ID of the enclosing function/method, i.e. the
        callable that *contains* this call site.
        Format: ``callable:<lang>:<path>:<qualified_name>:<start>-<end>``
        (Phase C2.6 canonical form) or legacy ``func:<path>:<name>``.

    file_path : str
        Repo-relative POSIX path of the source file containing this call.

    callee_expression : str
        The full call expression as written in source, e.g.
        ``"self.validate()"`` or ``"UserService().process(data)"``.
        Preserved verbatim for debugging and future display.

    callee_name : str
        The simple name extracted from ``callee_expression`` — the attribute
        or function name that will be looked up during resolution, e.g.
        ``"validate"`` or ``"process"``.

    start_line : int
        First line of the call expression (1-based, inclusive).

    start_col : int
        First column of the call expression (0-based, inclusive).

    end_line : int
        Last line of the call expression (1-based, inclusive).

    end_col : int
        Last column of the call expression (0-based, exclusive).
    """

    id: str
    caller_callable_id: str
    file_path: str
    callee_expression: str
    callee_name: str
    start_line: int
    start_col: int
    end_line: int
    end_col: int

    # ── ID generation ─────────────────────────────────────────────────────────

    @staticmethod
    def generate_id(file_path: str, start_line: int, start_col: int) -> str:
        """
        Generate the deterministic ID for a call site at the given location.

        The ID encodes the source position, which is unique within a file:
        no two call expressions can start at the same line and column.

        Args:
            file_path:  Repo-relative POSIX path to the source file.
            start_line: First line of the call expression (1-based).
            start_col:  First column of the call expression (0-based).

        Returns:
            A string of the form ``"callsite:<file_path>:<start_line>:<start_col>"``.

        Examples::

            CallSite.generate_id("src/services/user.py", 42, 8)
            → "callsite:src/services/user.py:42:8"
        """
        return f"{CALLSITE_ID_PREFIX}:{file_path}:{start_line}:{start_col}"

    # ── Serialization ─────────────────────────────────────────────────────────

    def as_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-safe plain dict."""
        return {
            "id": self.id,
            "caller_callable_id": self.caller_callable_id,
            "file_path": self.file_path,
            "callee_expression": self.callee_expression,
            "callee_name": self.callee_name,
            "start_line": self.start_line,
            "start_col": self.start_col,
            "end_line": self.end_line,
            "end_col": self.end_col,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CallSite":
        """
        Deserialize from a plain dict (as produced by ``as_dict()``).

        Args:
            data: Dict with the same keys as ``as_dict()`` output.

        Returns:
            A new ``CallSite`` instance.
        """
        return cls(
            id=data["id"],
            caller_callable_id=data["caller_callable_id"],
            file_path=data["file_path"],
            callee_expression=data["callee_expression"],
            callee_name=data["callee_name"],
            start_line=int(data["start_line"]),
            start_col=int(data["start_col"]),
            end_line=int(data["end_line"]),
            end_col=int(data["end_col"]),
        )


# ── CallResolution ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CallResolution:
    """
    The resolution outcome for a single ``CallSite``.

    A ``CallResolution`` is attached to a ``CallSite`` via
    ``CallSiteReport.resolutions[callsite_id]``.  It records the result of
    attempting to resolve the call expression to a concrete callee in the
    graph.

    Attributes
    ----------
    state : CallResolutionState
        The outcome of the resolution attempt.

    resolved_callee_id : str | None
        The canonical callable ID of the resolved callee.
        Set only when ``state == RESOLVED``.  ``None`` otherwise.
        Format matches ``CallSite.caller_callable_id``.

    candidate_callee_ids : tuple[str, ...]
        All candidate callee IDs when resolution is ambiguous.
        Non-empty only when ``state == AMBIGUOUS``.
        The caller's graph node carries a ``callable_collisions`` list that
        records the distinct qualified names for each candidate.

    confidence : float
        Resolution confidence in the range ``[0.0, 1.0]``.
        Recommended defaults by state:
          - RESOLVED:   1.0  (exact canonical match)
          - AMBIGUOUS:  0.5  (multiple candidates; pick is uncertain)
          - UNRESOLVED: 0.0  (no evidence)
          - DYNAMIC:    0.0  (statically unknowable)

    Validation
    ----------
    ``__post_init__`` enforces:
      - ``confidence`` is in ``[0.0, 1.0]``.
      - ``RESOLVED`` state requires ``resolved_callee_id`` to be set.
      - ``AMBIGUOUS`` state requires at least one ``candidate_callee_id``.
    """

    state: CallResolutionState
    resolved_callee_id: str | None = None
    candidate_callee_ids: tuple[str, ...] = ()
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(
                f"confidence must be in [0.0, 1.0], got {self.confidence!r}"
            )
        if self.state is CallResolutionState.RESOLVED and self.resolved_callee_id is None:
            raise ValueError(
                "CallResolution with state RESOLVED requires resolved_callee_id to be set."
            )
        if self.state is CallResolutionState.AMBIGUOUS and not self.candidate_callee_ids:
            raise ValueError(
                "CallResolution with state AMBIGUOUS requires at least one "
                "entry in candidate_callee_ids."
            )

    # ── Convenience constructors ──────────────────────────────────────────────

    @classmethod
    def resolved(cls, callee_id: str, confidence: float = 1.0) -> "CallResolution":
        """
        Construct a RESOLVED resolution.

        Args:
            callee_id:  Canonical callable ID of the resolved callee.
            confidence: Confidence score (default 1.0).

        Returns:
            A ``CallResolution`` with ``state=RESOLVED``.
        """
        return cls(
            state=CallResolutionState.RESOLVED,
            resolved_callee_id=callee_id,
            candidate_callee_ids=(),
            confidence=confidence,
        )

    @classmethod
    def unresolved(cls, confidence: float = 0.0) -> "CallResolution":
        """
        Construct an UNRESOLVED resolution.

        Args:
            confidence: Confidence score (default 0.0).

        Returns:
            A ``CallResolution`` with ``state=UNRESOLVED``.
        """
        return cls(
            state=CallResolutionState.UNRESOLVED,
            resolved_callee_id=None,
            candidate_callee_ids=(),
            confidence=confidence,
        )

    @classmethod
    def ambiguous(
        cls,
        candidates: list[str] | tuple[str, ...],
        confidence: float = 0.5,
    ) -> "CallResolution":
        """
        Construct an AMBIGUOUS resolution.

        Args:
            candidates: List or tuple of candidate callee IDs.
            confidence: Confidence score (default 0.5).

        Returns:
            A ``CallResolution`` with ``state=AMBIGUOUS``.
        """
        return cls(
            state=CallResolutionState.AMBIGUOUS,
            resolved_callee_id=None,
            candidate_callee_ids=tuple(candidates),
            confidence=confidence,
        )

    @classmethod
    def dynamic(cls) -> "CallResolution":
        """
        Construct a DYNAMIC resolution for statically unresolvable calls.

        Returns:
            A ``CallResolution`` with ``state=DYNAMIC`` and ``confidence=0.0``.
        """
        return cls(
            state=CallResolutionState.DYNAMIC,
            resolved_callee_id=None,
            candidate_callee_ids=(),
            confidence=0.0,
        )

    # ── Serialization ─────────────────────────────────────────────────────────

    def as_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-safe plain dict."""
        return {
            "state": self.state.value,
            "resolved_callee_id": self.resolved_callee_id,
            "candidate_callee_ids": list(self.candidate_callee_ids),
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CallResolution":
        """
        Deserialize from a plain dict (as produced by ``as_dict()``).

        Args:
            data: Dict with keys ``state``, ``resolved_callee_id``,
                  ``candidate_callee_ids``, ``confidence``.

        Returns:
            A new ``CallResolution`` instance.
        """
        return cls(
            state=CallResolutionState(data["state"]),
            resolved_callee_id=data.get("resolved_callee_id"),
            candidate_callee_ids=tuple(data.get("candidate_callee_ids", [])),
            confidence=float(data.get("confidence", 0.0)),
        )


# ── CallSiteReport ────────────────────────────────────────────────────────────

@dataclass
class CallSiteReport:
    """
    Aggregation of all ``CallSite`` records discovered in a given scope.

    A ``CallSiteReport`` is the container that the future ``CallSiteExtractor``
    will produce and that ``ReachabilityAnalyzer`` will consume.  It holds:

      - An ordered list of ``CallSite`` records.
      - A mapping of ``callsite_id → CallResolution`` for resolved sites.

    The two collections are kept separate so that:
      1. ``CallSite`` records are immutable facts from the source (stable).
      2. ``CallResolution`` records can be updated as the graph evolves
         (mutable — re-resolution is cheap and non-destructive).

    Attributes
    ----------
    call_sites : list[CallSite]
        All call sites, in discovery order.  Append-only after construction.

    resolutions : dict[str, CallResolution]
        Maps ``callsite_id → CallResolution`` for sites that have been
        resolved.  Sites without an entry are implicitly UNRESOLVED.
    """

    call_sites: list[CallSite] = field(default_factory=list)
    resolutions: dict[str, CallResolution] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Build the O(1) membership-test set from any pre-populated call_sites.
        # Handles the case where the dataclass is constructed with a non-empty
        # call_sites list (e.g. tests that pass call_sites=[...] directly).
        # Phase C2.8.1 P1#2.
        self._known_ids: set[str] = {cs.id for cs in self.call_sites}

    # ── Mutation API ──────────────────────────────────────────────────────────

    def add(
        self,
        call_site: CallSite,
        resolution: CallResolution | None = None,
    ) -> None:
        """
        Append a ``CallSite`` to the report, optionally with its resolution.

        If ``resolution`` is provided, it is stored in ``self.resolutions``
        under ``call_site.id``.  If a resolution already exists for that ID,
        it is replaced.

        Also maintains the internal ``_known_ids`` set so that subsequent
        calls to ``resolve()`` execute in O(1).

        Args:
            call_site:  The call site to add.
            resolution: Optional resolution to associate with the site.
        """
        self.call_sites.append(call_site)
        self._known_ids.add(call_site.id)  # O(1) update — Phase C2.8.1 P1#2
        if resolution is not None:
            self.resolutions[call_site.id] = resolution

    def resolve(self, callsite_id: str, resolution: CallResolution) -> None:
        """
        Attach or update the resolution for an existing call site.

        Useful when resolution is computed in a separate pass from discovery.

        Args:
            callsite_id: The ``id`` of a ``CallSite`` already in
                         ``self.call_sites``.
            resolution:  The resolution to store.

        Raises:
            KeyError: If ``callsite_id`` is not the id of any call site in
                      ``self.call_sites``.  This prevents attaching orphaned
                      resolutions to non-existent sites.
        """
        # O(1) membership check via the internal set — Phase C2.8.1 P1#2.
        # Previously this rebuilt {cs.id for cs in self.call_sites} each call,
        # which is O(N) per invocation and O(N²) total for a ReachabilityAnalyzer
        # loop over N call sites.
        if callsite_id not in self._known_ids:
            raise KeyError(
                f"Cannot attach resolution: no CallSite with id '{callsite_id}' "
                "in this report."
            )
        self.resolutions[callsite_id] = resolution

    # ── Count properties ──────────────────────────────────────────────────────

    @property
    def total(self) -> int:
        """Total number of call sites in the report."""
        return len(self.call_sites)

    @property
    def resolved_count(self) -> int:
        """Number of call sites with a RESOLVED resolution."""
        return sum(
            1 for r in self.resolutions.values()
            if r.state is CallResolutionState.RESOLVED
        )

    @property
    def unresolved_count(self) -> int:
        """
        Number of call sites with no resolution OR an UNRESOLVED resolution.

        Sites that have no entry in ``self.resolutions`` are implicitly
        UNRESOLVED and are included in this count.
        """
        resolved_ids = set(self.resolutions)
        implicit_unresolved = sum(
            1 for cs in self.call_sites if cs.id not in resolved_ids
        )
        explicit_unresolved = sum(
            1 for r in self.resolutions.values()
            if r.state is CallResolutionState.UNRESOLVED
        )
        return implicit_unresolved + explicit_unresolved

    @property
    def ambiguous_count(self) -> int:
        """Number of call sites with an AMBIGUOUS resolution."""
        return sum(
            1 for r in self.resolutions.values()
            if r.state is CallResolutionState.AMBIGUOUS
        )

    @property
    def dynamic_count(self) -> int:
        """Number of call sites with a DYNAMIC resolution."""
        return sum(
            1 for r in self.resolutions.values()
            if r.state is CallResolutionState.DYNAMIC
        )

    @property
    def resolution_rate(self) -> float:
        """
        Fraction of call sites that are RESOLVED (``0.0`` to ``1.0``).

        Returns ``0.0`` for an empty report.
        """
        if self.total == 0:
            return 0.0
        return self.resolved_count / self.total

    # ── Filtering ─────────────────────────────────────────────────────────────

    def by_state(self, state: CallResolutionState) -> list[CallSite]:
        """
        Return all call sites whose resolution matches ``state``.

        Implicitly UNRESOLVED sites (no resolution entry) are included when
        ``state == CallResolutionState.UNRESOLVED``.

        Args:
            state: The resolution state to filter by.

        Returns:
            List of ``CallSite`` instances matching the requested state.
        """
        result = []
        for cs in self.call_sites:
            resolution = self.resolutions.get(cs.id)
            if resolution is None:
                if state is CallResolutionState.UNRESOLVED:
                    result.append(cs)
            elif resolution.state is state:
                result.append(cs)
        return result

    def by_file(self, file_path: str) -> list[CallSite]:
        """
        Return all call sites in the given source file.

        Args:
            file_path: Repo-relative POSIX path to filter by.

        Returns:
            List of ``CallSite`` instances from the specified file.
        """
        return [cs for cs in self.call_sites if cs.file_path == file_path]

    def by_caller(self, caller_callable_id: str) -> list[CallSite]:
        """
        Return all call sites made by the given callable.

        Args:
            caller_callable_id: The ``caller_callable_id`` to match.

        Returns:
            List of ``CallSite`` instances from that callable.
        """
        return [cs for cs in self.call_sites if cs.caller_callable_id == caller_callable_id]

    # ── Summary ───────────────────────────────────────────────────────────────

    def summary(self) -> str:
        """
        One-line human-readable summary of the report.

        Example::

            "total=8  resolved=5  unresolved=2  ambiguous=1  dynamic=0  rate=0.625"
        """
        return (
            f"total={self.total}  "
            f"resolved={self.resolved_count}  "
            f"unresolved={self.unresolved_count}  "
            f"ambiguous={self.ambiguous_count}  "
            f"dynamic={self.dynamic_count}  "
            f"rate={self.resolution_rate:.3f}"
        )

    # ── Serialization ─────────────────────────────────────────────────────────

    def as_dict(self) -> dict[str, Any]:
        """
        Serialize the full report to a JSON-safe plain dict.

        Structure::

            {
                "call_sites": [<CallSite.as_dict()>, ...],
                "resolutions": {
                    "<callsite_id>": <CallResolution.as_dict()>,
                    ...
                }
            }
        """
        return {
            "call_sites": [cs.as_dict() for cs in self.call_sites],
            "resolutions": {
                cid: res.as_dict()
                for cid, res in self.resolutions.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CallSiteReport":
        """
        Deserialize from a plain dict (as produced by ``as_dict()``).

        Args:
            data: Dict with keys ``call_sites`` (list) and
                  ``resolutions`` (dict).

        Returns:
            A new ``CallSiteReport`` instance.
        """
        report = cls()
        for cs_data in data.get("call_sites", []):
            # Use add() rather than direct append so _known_ids is maintained.
            report.add(CallSite.from_dict(cs_data))
        for cid, res_data in data.get("resolutions", {}).items():
            report.resolutions[cid] = CallResolution.from_dict(res_data)
        return report
