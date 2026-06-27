"""SBOM scanner plugin — composition over dependencies scanner."""
from __future__ import annotations

from venruk.core.models import Finding, ScanContext
from venruk.plugins.base import BaseScannerPlugin
from venruk.sbom.builder import collect_sbom_components


class SBOMScanner(BaseScannerPlugin):
    _name = "sbom"
    _version = "1.0.0"
    _description = "SBOM component discovery from project manifests"
    _categories = ["supply_chain"]
    _supported_languages = ["*"]

    def scan(self, context: ScanContext) -> list[Finding]:
        # SBOM scanner enriches supply-chain plane; findings optional in P5-2
        collect_sbom_components(context.manifest.root_path)
        return []
