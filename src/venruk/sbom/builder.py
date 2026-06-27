"""Build SBOM components from dependency manifests."""
from __future__ import annotations

from pathlib import Path

from venruk.scanners.dependencies import DependencyScanner
from venruk.sbom.models import SBOMComponent


def collect_sbom_components(project_path: Path) -> list[SBOMComponent]:
    scanner = DependencyScanner()
    python_deps, _ = scanner._collect_python_deps(project_path)
    node_deps, _ = scanner._collect_node_deps(project_path)
    components: list[SBOMComponent] = []

    for dep in python_deps + node_deps:
        ecosystem = scanner._infer_ecosystem(dep)
        version = (
            dep.version_spec.replace("==", "").replace(">=", "").strip() or "unknown"
        )
        purl = f"pkg:{ecosystem.lower()}/{dep.name}@{version}"
        components.append(
            SBOMComponent(
                name=dep.name,
                version=version,
                purl=purl,
                ecosystem=ecosystem,
                is_dev=dep.is_dev,
                properties={"venruk:is_dev": str(dep.is_dev).lower()},
            )
        )
    return components
