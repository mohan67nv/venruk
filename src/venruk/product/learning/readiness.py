"""Gen10 readiness report — evidence volume, calibration, wisdom coverage (L6)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.platform.eng_capability_catalog import full_catalog
from venruk.product.learning.memory_update import MemoryUpdateService
from venruk.product.learning.store import LearningRepository

GEN10_READINESS_VERSION = "gen10-readiness/1.0"

GEN10_CAPABILITY_IDS: tuple[str, ...] = (
    "ENG-0900",
    "ENG-0901",
    "ENG-0902",
    "ENG-0903",
    "ENG-0904",
    "ENG-0905",
    "ENG-0906",
    "ENG-0907",
)


def build_gen10_readiness_report(project_root: Path | str) -> dict[str, Any]:
    """Report consumed by Gen10 program charter — capabilities stay missing."""
    root = Path(project_root).resolve()
    store = LearningRepository(root)
    memory = MemoryUpdateService(root)
    catalog = full_catalog()

    calibration = store.get_active_calibration("default")
    validation = store.validation_summary()
    wisdom = store.wisdom_summary()
    gen10_status = {
        eng_id: catalog[eng_id].status for eng_id in GEN10_CAPABILITY_IDS
    }

    return {
        "schema_version": GEN10_READINESS_VERSION,
        "evidence_volume": {
            "outcome_count": store.outcome_count(),
            "memory_entries": memory.memory_count(),
            "pattern_count": len(store.list_patterns()),
            "validation_verdicts": validation.get("total", 0),
            "learning_runs": len(store.list_runs()),
        },
        "calibration_reliability": {
            "active": calibration.to_dict() if calibration else None,
            "sample_n": calibration.sample_n if calibration else 0,
            "reliability_score": calibration.reliability_score if calibration else 0.0,
            "calibration_factor": calibration.calibration_factor if calibration else 1.0,
        },
        "wisdom_coverage": wisdom,
        "validation_summary": validation,
        "gen10_capabilities": gen10_status,
        "gen10_implemented": False,
        "gen10_guard_pass": all(status == "missing" for status in gen10_status.values()),
        "program_phases": "L1-L6",
    }
