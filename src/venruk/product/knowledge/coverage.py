"""Knowledge coverage dashboard (K7) — freshness + artifact inventory metrics."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.product.knowledge.models import OBJECT_TYPES
from venruk.product.knowledge.store import KnowledgeRepository
from venruk.product.knowledge.templates import template_kinds


class KnowledgeCoverageDashboard:
    """Aggregate coverage metrics for /coverage API and sign-off (§19)."""

    def __init__(self, store: KnowledgeRepository, *, project_root: Path | str = ".") -> None:
        self._store = store
        self._root = Path(project_root).resolve()

    def metrics(self) -> dict[str, Any]:
        base = self._store.coverage()
        blueprints = self._store.list_blueprints()
        reports = self._store.list_reports()
        passports = self._count_passports()
        manifests = self._store.list_manifests()

        blueprint_kinds = {bp.kind for bp in blueprints}
        report_kinds = {rpt.kind for rpt in reports}

        object_coverage_pct = round(
            (base["types_covered"] / base["types_expected"]) * 100, 1
        ) if base["types_expected"] else 100.0

        compliance_dir = self._root / ".venruk" / "knowledge" / "compliance"
        compliance_packs = len(list(compliance_dir.glob("*.json"))) if compliance_dir.exists() else 0

        program_ready = (
            base["types_covered"] >= 9
            and len(blueprint_kinds) >= 3
            and "cto" in report_kinds
            and base["freshness_pct"] >= 0.0
        )

        return {
            **base,
            "object_coverage_pct": object_coverage_pct,
            "object_types_expected": list(OBJECT_TYPES),
            "blueprint_count": len(blueprints),
            "blueprint_kinds": sorted(blueprint_kinds),
            "blueprint_kinds_expected": list(template_kinds()),
            "report_count": len(reports),
            "report_kinds": sorted(report_kinds),
            "passport_count": passports,
            "publication_count": len(manifests),
            "compliance_pack_count": compliance_packs,
            "program_ready": program_ready,
            "freshness_target_pct": 95.0,
            "meets_freshness_target": base["freshness_pct"] >= 95.0,
        }

    def _count_passports(self) -> int:
        path = self._store.passports_path
        if not path.exists():
            return 0
        repos: set[str] = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            import json

            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            rid = record.get("repo_id")
            if rid:
                repos.add(str(rid))
        return len(repos)
