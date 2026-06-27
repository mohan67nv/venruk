"""Evidence system (GA-10 v2.0)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.evidence.citation import Citation
from venruk.copilot.evidence.collector import EvidenceCollector
from venruk.copilot.evidence.formatter import EvidenceFormatter
from venruk.copilot.evidence.ranking import EvidenceRanking
from venruk.copilot.evidence.resolver import EvidenceResolver
from venruk.copilot.evidence.selection import EvidenceSelection
from venruk.copilot.evidence.summary import EvidenceSummary

__all__ = [
    "Citation",
    "EvidenceCollector",
    "EvidenceFormatter",
    "EvidenceRanking",
    "EvidenceResolver",
    "EvidenceSelection",
    "EvidenceSummary",
]
