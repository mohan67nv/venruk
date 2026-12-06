"""P-09 Wave 2 — launch documentation manifest and link verification."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LaunchDocEntry:
    doc_id: str
    title: str
    path: str
    category: str


LAUNCH_DOCS: tuple[LaunchDocEntry, ...] = (
    LaunchDocEntry("install", "Installation guide", "docs/engineering/PACKAGING.md", "documentation"),
    LaunchDocEntry("product-guide", "Product guide", "docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md", "documentation"),
    LaunchDocEntry("day-one", "Day-One journey", "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md", "onboarding"),
    LaunchDocEntry("ga-checklist", "GA checklist", "docs/PRODUCTION_READINESS/06_GA_CHECKLIST.md", "launch"),
    LaunchDocEntry("launch-program", "Launch program", "docs/PRODUCTION_READINESS/05_LAUNCH_PROGRAM.md", "launch"),
    LaunchDocEntry("trust-center", "Trust center", "docs/enterprise/TRUST_CENTER.md", "trust"),
    LaunchDocEntry("openapi", "OpenAPI contract", "docs/api/openapi_v1.json", "api"),
    LaunchDocEntry("mock-registry", "Mock registry map", "docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY_MAP.md", "frontend"),
)


def launch_docs_manifest() -> dict[str, Any]:
    return {
        "schema": "launch-docs/1.0",
        "docs": [asdict(entry) for entry in LAUNCH_DOCS],
    }


def verify_launch_docs(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    missing: list[str] = []
    present: list[str] = []
    for entry in LAUNCH_DOCS:
        path = root / entry.path
        if path.exists():
            present.append(entry.path)
        else:
            missing.append(entry.path)
    total = len(LAUNCH_DOCS)
    verified = len(present)
    return {
        "schema": "launch-docs-verification/1.0",
        "docs_total": total,
        "docs_present": verified,
        "docs_missing": missing,
        "all_docs_present": len(missing) == 0,
        "coverage_ratio": round(verified / total, 4) if total else 1.0,
    }
