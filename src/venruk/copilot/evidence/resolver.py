"""EvidenceResolver — grounds answers in PlatformResult (GA-10 v2.0)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.evidence.citation import Citation
from venruk.copilot.evidence.ranking import EvidenceRanking
from venruk.copilot.evidence.selection import EvidenceSelection


class EvidenceResolver:
    def resolve(self, query: str, intent: str, platform_result: Any | None) -> tuple[Citation, ...]:
        if platform_result is None:
            return ()

        scan_id = str(getattr(platform_result, "scan_id", "") or "")
        citations: list[Citation] = []

        if scan_id:
            citations.append(Citation(scan_id=scan_id, source="gen1", ref_id=scan_id, label="PlatformResult"))

        finding_count = int(getattr(platform_result, "finding_count", 0) or 0)
        if intent == "risk" and finding_count:
            citations.append(
                Citation(scan_id=scan_id, source="gen1", ref_id="findings", label=f"{finding_count} findings")
            )

        cap_count = int(getattr(platform_result, "capability_count", 0) or 0)
        if intent in ("search", "dependency") and cap_count:
            citations.append(
                Citation(scan_id=scan_id, source="gen1", ref_id="capabilities", label=f"{cap_count} capabilities")
            )

        health = getattr(platform_result, "repository_health", None)
        if intent == "history" and health is not None:
            citations.append(
                Citation(scan_id=scan_id, source="gen1", ref_id="health", label=str(health))
            )

        ranked = EvidenceRanking().rank(tuple(citations), intent)
        return EvidenceSelection().select(ranked)
