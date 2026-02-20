"""
Venruk serialization contract helpers.

This module provides pure validation and version-inspection utilities for
every serialization schema used by Venruk.  It contains no I/O, no model
constructors, and no side-effects — it is safe to import anywhere.

Serialization philosophy
------------------------
1. **Round-trip fidelity**: ``Model.from_dict(model.to_dict())`` must
   reconstruct an identical object for every field that ``to_dict()``
   serialises.  No information loss is acceptable.

2. **Forward compatibility** (old reader, new data): unknown keys
   encountered during ``from_dict()`` are silently ignored.  A newer
   tool version may add keys that an older reader has not seen; the older
   reader must still function correctly on the fields it does understand.

3. **Backward compatibility** (new reader, old data): missing optional
   keys are filled from documented defaults identical to the dataclass
   field defaults.  A reader must never raise on missing optional fields.

4. **Schema versioning**: each top-level serialized object embeds a
   ``schema_version`` key.  Readers check this version and can branch on
   migration paths when needed.  The current supported versions are listed
   in ``venruk.core.versions``.

5. **Storage-agnostic**: the serialized form is a plain Python ``dict``
   containing only JSON-safe scalars (str, int, float, bool, None, list,
   dict).  The same dict can be stored in JSON, MessagePack, SQLite, or
   any other backend without modification.

6. **O(N) complexity**: serialization/deserialization must remain O(N)
   in the number of findings / attack paths.  No quadratic scans,
   no reflection, no deep copies beyond what the data structure requires.

Schema evolution strategy
-------------------------
* Additive-only changes (new optional keys, new enum values) do NOT
  require a version bump.  The new key is simply absent in old data and
  filled from a default.
* Backward-incompatible changes (removed required keys, changed semantics
  of existing keys) require a version bump.  A migration function is added
  to the ``_MIGRATIONS`` registry below.
* A schema version is removed from ``SUPPORTED_*`` sets only after the
  migration path has been documented and the deprecation period passed
  (minimum one major release cycle).

Usage example::

    from venruk.core.serialization import (
        validate_scan_schema,
        validate_finding_schema,
        is_supported_version,
        current_schema_version,
    )

    ok, errors = validate_scan_schema(raw_dict)
    if not ok:
        raise ValueError(f"Invalid scan data: {errors}")
"""

from __future__ import annotations

from typing import Any

from venruk.core.versions import (
    ATTACK_PATHS_V1,
    CURRENT_INTELLIGENCE_SCHEMA,
    FINDING_V1,
    SCAN_RESULT_V1,
    SUPPORTED_FINDING_VERSIONS,
    SUPPORTED_SCAN_RESULT_VERSIONS,
)

# ── Required keys per schema ──────────────────────────────────────────────────

_SCAN_RESULT_REQUIRED: frozenset[str] = frozenset(
    {"scan_id", "findings", "scores"}
)

_FINDING_REQUIRED: frozenset[str] = frozenset(
    {"id", "title", "description", "severity", "category",
     "confidence", "location", "rule_id", "scanner"}
)

_LOCATION_REQUIRED: frozenset[str] = frozenset({"start_line", "end_line"})


# ── Public helpers ─────────────────────────────────────────────────────────────


def current_schema_version() -> str:
    """
    Return the current intelligence schema version string.

    This is the version stamped into new scan artifacts.  It reflects
    the combined maturity level of all intelligence sub-blocks.

    Returns
    -------
    str
        Current intelligence schema version, e.g. ``"3.0"``.
    """
    return CURRENT_INTELLIGENCE_SCHEMA


def is_supported_version(schema_version: str, domain: str = "scan_result") -> bool:
    """
    Return ``True`` if *schema_version* can be read by the current code.

    Parameters
    ----------
    schema_version:
        The value of the ``schema_version`` key found in serialized data.
    domain:
        Which schema family to check.  Supported values:
        ``"scan_result"``, ``"finding"``, ``"attack_paths"``.

    Returns
    -------
    bool
        ``True`` if the version is in the supported set for *domain*.

    Examples
    --------
    >>> is_supported_version("scan_result.v1")
    True
    >>> is_supported_version("scan_result.v99")
    False
    >>> is_supported_version("finding.v1", domain="finding")
    True
    """
    if domain == "scan_result":
        return schema_version in SUPPORTED_SCAN_RESULT_VERSIONS
    if domain == "finding":
        return schema_version in SUPPORTED_FINDING_VERSIONS
    if domain == "attack_paths":
        return schema_version == ATTACK_PATHS_V1
    return False


def validate_scan_schema(data: Any) -> tuple[bool, list[str]]:
    """
    Validate that *data* is structurally sound as a serialized ``ScanResult``.

    This is a **structural** validator — it checks required keys and basic
    types.  It does not reconstruct a ``ScanResult`` object.  Use
    ``ScanResult.from_dict(data)`` for full deserialization.

    Parameters
    ----------
    data:
        The raw value to validate (expected to be a ``dict``).

    Returns
    -------
    tuple[bool, list[str]]
        ``(True, [])`` if the data is structurally valid.
        ``(False, [<error message>, ...])`` otherwise.

    Notes
    -----
    * Unknown keys are **not** reported as errors (forward compatibility).
    * Missing optional keys are **not** reported as errors.
    * Only missing *required* keys and wrong top-level types are flagged.
    """
    errors: list[str] = []

    if not isinstance(data, dict):
        return False, [f"expected dict, got {type(data).__name__}"]

    # Schema version check (advisory — old data may lack this key)
    sv = data.get("schema_version")
    if sv and not is_supported_version(sv, domain="scan_result"):
        errors.append(
            f"unsupported schema_version '{sv}'; "
            f"supported: {sorted(SUPPORTED_SCAN_RESULT_VERSIONS)}"
        )

    # Required keys
    for key in _SCAN_RESULT_REQUIRED:
        if key not in data:
            errors.append(f"missing required key '{key}'")

    # findings must be a list
    if "findings" in data and not isinstance(data["findings"], list):
        errors.append(
            f"'findings' must be a list, got {type(data['findings']).__name__}"
        )

    # scores must be a dict
    if "scores" in data and not isinstance(data["scores"], dict):
        errors.append(
            f"'scores' must be a dict, got {type(data['scores']).__name__}"
        )

    return len(errors) == 0, errors


def validate_finding_schema(data: Any) -> tuple[bool, list[str]]:
    """
    Validate that *data* is structurally sound as a serialized ``Finding``.

    Parameters
    ----------
    data:
        The raw value to validate (expected to be a ``dict``).

    Returns
    -------
    tuple[bool, list[str]]
        ``(True, [])`` if valid; ``(False, [<error>, ...])`` otherwise.

    Notes
    -----
    * Unknown keys are not flagged (forward compatibility).
    * Only missing required keys and wrong location types are reported.
    """
    errors: list[str] = []

    if not isinstance(data, dict):
        return False, [f"expected dict, got {type(data).__name__}"]

    # Schema version (advisory)
    sv = data.get("schema_version")
    if sv and not is_supported_version(sv, domain="finding"):
        errors.append(
            f"unsupported finding schema_version '{sv}'; "
            f"supported: {sorted(SUPPORTED_FINDING_VERSIONS)}"
        )

    # Required top-level keys
    for key in _FINDING_REQUIRED:
        if key not in data:
            errors.append(f"missing required key '{key}'")

    # location sub-structure
    loc = data.get("location")
    if loc is not None:
        if not isinstance(loc, dict):
            errors.append(
                f"'location' must be a dict, got {type(loc).__name__}"
            )
        else:
            # Must have either "file" or "file_path"
            if "file" not in loc and "file_path" not in loc:
                errors.append(
                    "location missing 'file' (or legacy 'file_path') key"
                )
            for sub in _LOCATION_REQUIRED:
                if sub not in loc:
                    errors.append(f"location missing required key '{sub}'")

    return len(errors) == 0, errors


def check_round_trip(original_dict: dict[str, Any], restored_dict: dict[str, Any]) -> list[str]:
    """
    Compare two serialized scan-result dicts and return a list of
    field-level differences.

    Intended for debugging and test assertions.  Differences in the
    ``summary`` block (computed properties) are excluded because they are
    derived, not stored.

    Parameters
    ----------
    original_dict:
        Result of ``scan.to_dict()`` on the original object.
    restored_dict:
        Result of ``scan.to_dict()`` on ``ScanResult.from_dict(original_dict)``.

    Returns
    -------
    list[str]
        Empty list if the dicts are equivalent.  Otherwise a description
        of each difference found.
    """
    diffs: list[str] = []
    skip = {"summary"}  # derived, not stored

    for key in set(original_dict) | set(restored_dict):
        if key in skip:
            continue
        if key not in original_dict:
            diffs.append(f"key '{key}' present in restored but absent in original")
            continue
        if key not in restored_dict:
            diffs.append(f"key '{key}' absent in restored but present in original")
            continue
        ov, rv = original_dict[key], restored_dict[key]
        if key == "findings":
            if len(ov) != len(rv):
                diffs.append(
                    f"findings count: original={len(ov)}, restored={len(rv)}"
                )
        elif ov != rv:
            diffs.append(f"key '{key}': original={ov!r}, restored={rv!r}")

    return diffs
