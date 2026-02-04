"""
CLI utilities — shared helpers for all CLI commands.

These utilities are intentionally thin wrappers over core models.  They must
not import pipeline stages, intelligence modules, or any heavy dependencies.

``find_finding``
    Canonical finding-lookup helper used by any CLI command that accepts a
    finding identifier as a CLI argument.  Centralises the resolution
    precedence so that all commands behave consistently:

        1. Exact ``Finding.id`` match        (scanner-assigned UUID / slug)
        2. ``Finding.rule_id`` match         (e.g. "SQLI-001", "SECRET_LEAK")
        3. Case-insensitive substring of id  (fuzzy / partial match)

    No CLI command should duplicate this lookup logic inline.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from codecto.core.models import Finding


def find_finding(finding_id: str, findings: "list[Finding]") -> "Finding | None":
    """
    Resolve a user-supplied identifier to a ``Finding`` object.

    Resolution order (first match wins):
      1. Exact ``Finding.id`` match.
      2. ``Finding.rule_id`` match.
      3. Case-insensitive substring of ``Finding.id``.

    Args:
        finding_id: User-supplied string from CLI argument.
        findings:   List of ``Finding`` objects to search.

    Returns:
        The first matching ``Finding``, or ``None`` if no match found.

    Examples::

        find_finding("SQLI-abc123", result.findings)  # exact id
        find_finding("SQLI-001", result.findings)      # rule_id
        find_finding("sqli", result.findings)          # substring (fuzzy)
    """
    # Pass 1: exact Finding.id match
    for f in findings:
        if f.id == finding_id:
            return f

    # Pass 2: rule_id match (scanner rule identifiers, e.g. "SQLI-001")
    for f in findings:
        if f.rule_id == finding_id:
            return f

    # Pass 3: case-insensitive substring of Finding.id (fuzzy / partial)
    lower = finding_id.lower()
    for f in findings:
        if lower in f.id.lower():
            return f

    return None
