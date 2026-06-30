"""
Y32 — FindingFingerprint: stable identity primitive for all Engineering Memory.

LOAD-BEARING: without stable fingerprints, Engineering Memory breaks silently,
Decision Queue loses historical context, and the temporal model collapses.

Identity strategy (primary → structural → contextual):
  1. PRIMARY   — normalized AST fragment hash; survives whitespace + minor refactors
  2. STRUCTURAL — {language, file_path, enclosing_class, enclosing_function, rule_id}
  3. CONTEXTUAL — hash of ±5 lines surrounding context (binary/no-AST fallback)

Matching strategy:
  - PRIMARY match alone = strongest signal
  - Fall back to STRUCTURAL + CONTEXTUAL when AST unavailable
  - Same PRIMARY, different file_path → FindingTransition("moved")
  - Collision (two findings same fingerprint) → most recent wins + audit entry

Cross-scanner deduplication:
  - Same {rule_family, PRIMARY} → one Finding entity, source_scanners merged
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class FindingFingerprint:
    """
    Composite fingerprint that survives refactoring, renames, and line shifts.

    Gen9 upgrade path: replace _hash_ast_fragment with a tree-sitter AST
    normaliser that strips comments, whitespace, and variable names before hashing.
    """

    primary: str
    structural: str
    contextual: str
    rule_family: str

    def matches(self, other: FindingFingerprint) -> bool:
        """True when two fingerprints represent the same finding."""
        return self.primary == other.primary

    def is_moved(self, other: FindingFingerprint) -> bool:
        """True when PRIMARY matches but the structural (file path) changed."""
        return self.primary == other.primary and self.structural != other.structural

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary": self.primary,
            "structural": self.structural,
            "contextual": self.contextual,
            "rule_family": self.rule_family,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FindingFingerprint:
        return cls(
            primary=str(data["primary"]),
            structural=str(data["structural"]),
            contextual=str(data["contextual"]),
            rule_family=str(data.get("rule_family", "")),
        )


@dataclass(frozen=True)
class FindingTransition:
    kind: Literal["new", "moved", "resolved", "regressed", "collision"]
    finding_id: str
    details: str = ""


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()[:32]


def _normalize_code(raw: str) -> str:
    """
    Collapse all whitespace (including inner) to single spaces, strip line ends.

    Gen9 upgrade: replace with tree-sitter AST normalization that also strips
    variable names and comment changes, making the fingerprint refactor-stable.
    """
    import re
    # Collapse any run of whitespace (spaces, tabs, newlines) to a single space
    return re.sub(r"\s+", " ", raw).strip()


class FindingFingerprintEngine:
    """
    Compute and match stable finding fingerprints.

    Today: deterministic hashes over normalized text.
    Gen9: tree-sitter AST fragment normalization for PRIMARY.
    """

    async def compute(
        self,
        *,
        language: str = "",
        file_path: str = "",
        enclosing_class: str = "",
        enclosing_function: str = "",
        rule_id: str = "",
        rule_family: str = "",
        code_fragment: str = "",
        context_lines: list[str] | None = None,
    ) -> FindingFingerprint:
        # PRIMARY — normalized code fragment (AST stub: whitespace-normalized text)
        if code_fragment:
            primary = _sha256("ast:" + _normalize_code(code_fragment))
        else:
            # Fall back to structural when no code fragment available
            primary = _sha256(
                json.dumps(
                    {
                        "language": language,
                        "file_path": file_path,
                        "enclosing_class": enclosing_class,
                        "enclosing_function": enclosing_function,
                        "rule_id": rule_id,
                    },
                    sort_keys=True,
                )
            )

        # STRUCTURAL — stable across line shifts; not across renames
        structural = _sha256(
            json.dumps(
                {
                    "language": language,
                    "file_path": file_path,
                    "enclosing_class": enclosing_class,
                    "enclosing_function": enclosing_function,
                    "rule_id": rule_id,
                },
                sort_keys=True,
            )
        )

        # CONTEXTUAL — ±5 lines of surrounding code; binary/no-AST fallback
        ctx_text = "\n".join((context_lines or [])[:10])
        contextual = _sha256("ctx:" + _normalize_code(ctx_text)) if ctx_text else structural

        return FindingFingerprint(
            primary=primary,
            structural=structural,
            contextual=contextual,
            rule_family=rule_family,
        )

    async def match(
        self,
        fingerprint: FindingFingerprint,
        existing: list[FindingFingerprint],
    ) -> tuple[FindingFingerprint | None, FindingTransition | None]:
        """
        Match a fingerprint against existing ones.

        Returns (matched, transition) where transition is None for direct PRIMARY match,
        FindingTransition("moved") if PRIMARY matches but structural differs,
        and (None, FindingTransition("new")) if no match.
        """
        # 1. Try PRIMARY match (strongest)
        for e in existing:
            if e.primary == fingerprint.primary:
                if e.structural != fingerprint.structural:
                    return e, FindingTransition("moved", finding_id=e.primary, details=f"{e.structural} → {fingerprint.structural}")
                return e, None

        # 2. Fall back to STRUCTURAL + CONTEXTUAL
        for e in existing:
            if e.structural == fingerprint.structural and e.contextual == fingerprint.contextual:
                return e, None

        return None, FindingTransition("new", finding_id=fingerprint.primary)

    async def deduplicate(
        self,
        raw_findings: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Cross-scanner deduplication.

        Same {rule_family, PRIMARY fingerprint} → one entry with source_scanners merged.
        """
        seen: dict[str, dict[str, Any]] = {}
        for f in raw_findings:
            fp = f.get("fingerprint")
            if not isinstance(fp, FindingFingerprint):
                continue
            key = f"{fp.rule_family}:{fp.primary}"
            if key in seen:
                existing_scanners = seen[key].get("source_scanners", [])
                new_scanners = f.get("source_scanners", [])
                seen[key]["source_scanners"] = list(set(existing_scanners + new_scanners))
            else:
                seen[key] = dict(f)
        return list(seen.values()) if seen else raw_findings
