"""Scan-pipeline finding correlation (composition layer).

The legacy scan correlator lives in ``intelligence/correlation.py`` but is
shadowed by the Gen1 ``intelligence/correlation/`` package. Pipeline stages
load it explicitly without modifying frozen Gen1 packages.
"""
from __future__ import annotations

import importlib.util
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.core.models import Finding

_MODULE_PATH = (
    Path(__file__).resolve().parent.parent / "intelligence" / "correlation.py"
)


@lru_cache(maxsize=1)
def _load_scan_correlation_module():
    spec = importlib.util.spec_from_file_location(
        "_venruk_scan_finding_correlation",
        _MODULE_PATH,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load scan correlation module at {_MODULE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def correlate_scan_findings(findings: list[Finding]) -> list[Finding]:
    """Run scan-level finding correlation (dependency groups, hotspots, rules)."""
    module = _load_scan_correlation_module()
    engine = module.CorrelationEngine()
    return engine.correlate(findings)
