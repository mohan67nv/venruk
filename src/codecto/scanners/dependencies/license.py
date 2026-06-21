"""
License analysis for Python and npm packages.

Detects:
- Copyleft licenses (GPL, AGPL) that may require source disclosure
- Missing / unknown licenses
- License incompatibilities

SPDX identifier reference: https://spdx.org/licenses/
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from codecto.scanners.dependencies.parsers.pip import Dependency

# ── License classification ─────────────────────────────────────────────────────

#: Permissive licenses that are safe for commercial use
PERMISSIVE = frozenset({
    "mit", "apache-2.0", "apache 2.0", "bsd-2-clause", "bsd-3-clause",
    "isc", "mpl-2.0", "cc0-1.0", "unlicense", "0bsd",
    "python-2.0", "psf-2.0", "psf", "wtfpl",
})

#: Weak copyleft — can be used in projects but requires changes to the lib itself
WEAK_COPYLEFT = frozenset({
    "lgpl-2.0", "lgpl-2.1", "lgpl-3.0", "mpl-2.0",
    "eupl-1.1", "eupl-1.2", "cddl-1.0",
})

#: Strong copyleft — typically requires entire project to be open-sourced
STRONG_COPYLEFT = frozenset({
    "gpl-2.0", "gpl-3.0", "agpl-3.0", "agpl-1.0",
    "gpl-2.0-only", "gpl-3.0-only",
    "agpl-3.0-only", "agpl-3.0-or-later",
})

#: Totally non-commercial or proprietary
NON_COMMERCIAL = frozenset({
    "cc-by-nc-4.0", "cc-by-nc-sa-4.0", "proprietary", "commercial",
    "busl-1.1",  # Business Source License
})


@dataclass
class LicenseIssue:
    """A license problem found for a dependency."""

    package_name: str
    license_id: str
    issue_type: str  # "copyleft", "weak_copyleft", "non_commercial", "unknown"
    message: str
    is_dev: bool


def analyse_licenses(
    deps: list[Dependency],
    package_license_map: dict[str, str],  # name → license string from registry
) -> list[LicenseIssue]:
    """
    Analyse the licenses of a list of dependencies.

    Args:
        deps: Parsed dependency list.
        package_license_map: Map of {package_name: spdx_license_id}.
                             Usually populated from PyPI/npm API metadata.

    Returns:
        List of LicenseIssue for packages with concerning licenses.
    """
    issues: list[LicenseIssue] = []

    for dep in deps:
        raw_license = package_license_map.get(dep.name, "").strip()
        normalised = _normalise_license(raw_license)

        if not raw_license or raw_license.upper() in ("UNKNOWN", "NONE", ""):
            issues.append(LicenseIssue(
                package_name=dep.name,
                license_id="UNKNOWN",
                issue_type="unknown",
                message=f"'{dep.name}' has no license declared. Verify before use.",
                is_dev=dep.is_dev,
            ))

        elif normalised in STRONG_COPYLEFT:
            issues.append(LicenseIssue(
                package_name=dep.name,
                license_id=raw_license,
                issue_type="copyleft",
                message=(
                    f"'{dep.name}' uses a strong copyleft license ({raw_license}). "
                    "Depending on usage, your code may also need to be open-sourced."
                ),
                is_dev=dep.is_dev,
            ))

        elif normalised in NON_COMMERCIAL:
            issues.append(LicenseIssue(
                package_name=dep.name,
                license_id=raw_license,
                issue_type="non_commercial",
                message=(
                    f"'{dep.name}' uses a non-commercial license ({raw_license}). "
                    "Commercial use is restricted."
                ),
                is_dev=dep.is_dev,
            ))

        elif normalised in WEAK_COPYLEFT:
            issues.append(LicenseIssue(
                package_name=dep.name,
                license_id=raw_license,
                issue_type="weak_copyleft",
                message=(
                    f"'{dep.name}' uses a weak copyleft license ({raw_license}). "
                    "Changes to this library must be disclosed, but your code is unaffected."
                ),
                is_dev=dep.is_dev,
            ))

    return issues


def _normalise_license(license_str: str) -> str:
    """Normalise a license string for comparison."""
    # Remove parentheses/AND/OR operators (rough handling of compound expressions)
    cleaned = re.sub(r"[\(\)ANDOR\s]+", " ", license_str, flags=re.IGNORECASE)
    return cleaned.strip().lower()
