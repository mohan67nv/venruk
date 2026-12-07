"""P-10 Wave 2 — visual regression baseline manifest and CI gate stub."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

MOCK_REGISTRY_REL = "docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY.json"
MOCKS_DIR_REL = "docs/PRODUCTION_READINESS/FRONTEND/mocks"
EXPECTED_MOCK_COUNT = 39
PIXEL_DIFF_ENGINE = "stub"


@dataclass(frozen=True)
class MockBaseline:
    mock_id: str
    name: str
    png_file: str
    mock_asset: str
    route: str | None = None
    trigger: str | None = None
    theme_reference: str | None = None


def _registry_path(project_root: Path) -> Path:
    return project_root / MOCK_REGISTRY_REL


def _load_registry(project_root: Path) -> dict[str, Any]:
    path = _registry_path(project_root)
    if not path.exists():
        msg = f"Mock registry missing: {MOCK_REGISTRY_REL}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def _mock_baselines(registry: dict[str, Any]) -> tuple[MockBaseline, ...]:
    rows: list[MockBaseline] = []
    for entry in registry.get("mocks", []):
        mock_asset = entry.get("mock_asset") or f"{MOCKS_DIR_REL}/{entry['file']}"
        rows.append(
            MockBaseline(
                mock_id=entry["id"],
                name=entry["name"],
                png_file=entry["file"],
                mock_asset=mock_asset,
                route=entry.get("route"),
                trigger=entry.get("trigger"),
                theme_reference=entry.get("theme_reference"),
            )
        )
    return tuple(rows)


def visual_regression_manifest(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    registry = _load_registry(root)
    baselines = _mock_baselines(registry)
    return {
        "schema": "visual-regression/1.0",
        "registry_path": MOCK_REGISTRY_REL,
        "mocks_dir": MOCKS_DIR_REL,
        "mock_count": len(baselines),
        "expected_mock_count": EXPECTED_MOCK_COUNT,
        "pixel_diff_engine": PIXEL_DIFF_ENGINE,
        "pixel_diff_status": "stub_only",
        "mocks": [asdict(row) for row in baselines],
    }


def verify_visual_regression_baselines(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    registry = _load_registry(root)
    baselines = _mock_baselines(registry)
    rows: list[dict[str, Any]] = []
    missing: list[str] = []

    for baseline in baselines:
        asset_path = root / baseline.mock_asset
        present = asset_path.is_file()
        if not present:
            missing.append(baseline.mock_asset)
        rows.append({**asdict(baseline), "present": present})

    present_count = sum(1 for row in rows if row["present"])
    registry_valid = len(baselines) == EXPECTED_MOCK_COUNT
    return {
        "registry_present": True,
        "registry_valid": registry_valid,
        "baselines_total": len(baselines),
        "baselines_present": present_count,
        "all_baselines_present": present_count == len(baselines) == EXPECTED_MOCK_COUNT,
        "missing_assets": missing,
        "mocks": rows,
    }


def assess_visual_regression_gate(project_root: Path | str) -> dict[str, Any]:
    verification = verify_visual_regression_baselines(project_root)
    baseline_gate_pass = verification["all_baselines_present"]
    return {
        "schema": "visual-regression-gate/1.0",
        "manifest": visual_regression_manifest(project_root),
        "verification": verification,
        "baseline_gate_pass": baseline_gate_pass,
        "pixel_diff_gate_pass": False,
        "pixel_diff_note": "Playwright pixelmatch deferred; baseline manifest gate only",
        "gate_ready": baseline_gate_pass,
    }
