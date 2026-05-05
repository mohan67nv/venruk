"""
GA-7E RootCauseTracer — deterministic trace from any engineering conclusion
back to its root evidence sources.

This engine answers: "Why did Venruk make this recommendation?"
by walking the evidence chain backwards:

  Recommendation → Correlation → Decision → Knowledge Observation → Pattern → Finding → Entity

Traversal is pure reference-following — no ML, no heuristics.
Every step is deterministic and reproducible.

Usage
-----
::

    tracer = RootCauseTracer()
    trace = tracer.why("recommendation", recommendation_id, platform_result)
    print(trace.explanation)
"""
from __future__ import annotations

from typing import Any

from venruk.intelligence.explainability.explainability_models import (
    EXPLAINABILITY_VERSION,
    RootCauseTrace,
)


class RootCauseTracer:
    """
    Deterministic evidence chain tracer.

    Walks from any engineering object backward through its reference
    graph to find root evidence.
    """

    TRACER_VERSION: str = EXPLAINABILITY_VERSION

    def why(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> RootCauseTrace:
        """
        Trace the root cause of a specific object.

        Parameters
        ----------
        object_type:      "decision", "recommendation", "capability", "correlation".
        object_id:         the ID of the object to trace.
        platform_result:   an EngineeringIntelligencePlatform.PlatformResult
                           containing all connected objects.

        Returns
        -------
        RootCauseTrace with the complete chain, root evidence, and explanation.
        """
        if platform_result is None:
            return RootCauseTrace.build(
                object_id=object_id,
                object_type=object_type,
                explanation="No platform result provided — cannot trace.",
            )

        chain, root_objects, root_evidence, decision_path = self._trace(
            object_type, object_id, platform_result, depth=0, max_depth=10
        )

        explanation = self._explain_trace(object_type, object_id, chain, root_objects)

        return RootCauseTrace.build(
            object_id=object_id,
            object_type=object_type,
            chain=tuple(chain),
            root_evidence=tuple(root_evidence),
            root_objects=tuple(root_objects),
            decision_path=tuple(decision_path),
            explanation=explanation,
        )

    def trace(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> RootCauseTrace:
        """Alias for why() — explicit trace semantics."""
        return self.why(object_type, object_id, platform_result)

    def _trace(
        self,
        object_type: str,
        object_id: str,
        result: Any,
        depth: int,
        max_depth: int,
    ) -> tuple[list[str], list[str], list[str], list[str]]:
        """Recursive backward trace. Returns (chain, root_objects, root_evidence, decision_path)."""
        chain: list[str] = [str(object_id)[:30]]
        root_objects: list[str] = []
        root_evidence: list[str] = []
        decision_path: list[str] = []

        if depth >= max_depth or result is None:
            return chain, root_objects, root_evidence, decision_path

        # Recommendations — look for capability evidence
        if object_type == "recommendation":
            recs = getattr(result, "recommendations", ()) or ()
            for r in recs:
                rid = getattr(r, "recommendation_id", "")
                if rid == object_id:
                    chain.append("recommendation")
                    decision_path.append(f"recommendation:{rid}")
                    cap_id = getattr(r, "capability_id", "")
                    if cap_id:
                        sub_chain, sub_roots, sub_ev, sub_path = self._trace(
                            "capability", cap_id, result, depth + 1, max_depth
                        )
                        chain.extend(sub_chain)
                        root_objects.extend(sub_roots)
                        root_evidence.extend(sub_ev)
                        decision_path.extend(sub_path)
                    ev = getattr(r, "evidence", ()) or ()
                    root_evidence.extend(str(e)[:100] for e in ev)
                    affected = getattr(r, "affected_entity_ids", ()) or ()
                    root_objects.extend(str(a) for a in affected)

        # Capabilities — trace to producers
        elif object_type == "capability":
            caps = getattr(result, "capabilities", ()) or ()
            for c in caps:
                cid = getattr(c, "capability_id", "")
                if cid == object_id:
                    chain.append("capability")
                    decision_path.append(f"capability:{cid}")
                    producers = getattr(c, "providers", ()) or ()
                    root_objects.extend(str(p) for p in producers)
                    ev = getattr(c, "evidence", ()) or ()
                    root_evidence.extend(str(e)[:100] for e in ev)

        # Decisions — trace to rules and entities
        elif object_type == "decision":
            decs = getattr(result, "decisions", ()) or ()
            for d in decs:
                did = getattr(d, "decision_id", "")
                if did == object_id:
                    chain.append("decision")
                    decision_path.append(f"decision:{did}")
                    rule_id = getattr(d, "rule_id", "")
                    if rule_id:
                        root_objects.append(rule_id)
                    affected = getattr(d, "affected_entity_ids", ()) or ()
                    root_objects.extend(str(a) for a in affected)
                    ev = getattr(d, "evidence", ()) or ()
                    # DecisionEvidence is a namedtuple — get description strings
                    for e in ev:
                        desc = getattr(e, "description", str(e))
                        root_evidence.append(str(desc)[:100])

        # Initiatives — trace to root causes and decisions
        elif object_type == "initiative":
            inits = getattr(result, "initiatives", ()) or ()
            for i in inits:
                iid = getattr(i, "initiative_id", "")
                if iid == object_id:
                    chain.append("initiative")
                    decision_path.append(f"initiative:{iid}")
                    rc_ids = getattr(i, "root_cause_ids", ()) or ()
                    for rc_id in rc_ids:
                        sub_chain, sub_roots, sub_ev, sub_path = self._trace(
                            "root_cause", rc_id, result, depth + 1, max_depth
                        )
                        chain.extend(sub_chain)
                        root_objects.extend(sub_roots)
                        root_evidence.extend(sub_ev)
                        decision_path.extend(sub_path)

        # Root causes — collect evidence directly
        elif object_type == "root_cause":
            rcs = getattr(result, "root_causes", ()) or ()
            for rc in rcs:
                rcid = getattr(rc, "root_cause_id", "")
                if rcid == object_id:
                    decision_path.append(f"root_cause:{rcid}")
                    ev = getattr(rc, "evidence", ()) or ()
                    for e in ev:
                        desc = getattr(e, "description", str(e))
                        root_evidence.append(str(desc)[:100])
                    root_objects.append(str(getattr(rc, "title", "")))

        # Entities — terminal evidence
        elif object_type == "entity":
            root_objects.append(object_id)
            root_evidence.append(f"Entity reference: {object_id}")

        return chain, root_objects, root_evidence, decision_path

    @staticmethod
    def _explain_trace(
        object_type: str,
        object_id: str,
        chain: list[str],
        root_objects: list[str],
    ) -> str:
        if not root_objects:
            return (
                f"No root evidence found for {object_type} '{object_id}'. "
                f"The chain traversed {len(chain)} step(s) but reached no "
                f"terminal evidence."
            )
        return (
            f"Root cause of {object_type} '{object_id}': "
            f"{len(root_objects)} root object(s) contribute. "
            f"Evidence chain: {len(chain)} steps traced. "
            f"Root sources: {', '.join(str(r)[:40] for r in root_objects[:5])}"
        )