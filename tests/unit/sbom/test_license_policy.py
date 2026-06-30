"""IR S4 — SBOM license policy: SPDX expression parsing (R-B-V1.1-3)."""
from __future__ import annotations

import pytest

from venruk.sbom.license_policy import SBOMLicensePolicyEngine
from venruk.sbom.models import SBOMComponent


def _component(name: str, version: str, *licenses: str) -> SBOMComponent:
    return SBOMComponent(
        name=name,
        version=version,
        licenses=licenses,
        purl=f"pkg:pypi/{name}@{version}",
        component_type="library",
    )