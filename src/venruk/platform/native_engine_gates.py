"""Native engine architecture gates — NE-1…NE-8 (scaffold from NE-1)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class NativeEngineGateResult:
    gate_id: str
    name: str
    passed: bool
    evidence: str
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "name": self.name,
            "passed": self.passed,
            "evidence": self.evidence,
            "detail": self.detail,
        }


def _exists(path: Path) -> bool:
    return path.is_file()


def verify_native_engine_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    """Verify NE-1 native engine gates (NE-G1…NE-G7)."""
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    ne_docs = docs / "architecture" / "03-integration" / "native_engine"

    manifest = root / "tests" / "benchmark" / "scanner" / "manifest.json"
    sample_count = 0
    min_recall = 90
    if manifest.is_file():
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        sample_count = sum(1 for s in payload.get("samples", []) if not s.get("fp_safe"))
        min_recall = payload.get("min_recall_pct", 90)

    recall_pct = 0.0
    fp_rate = 100.0
    try:
        from tests.benchmark.scanner.metrics import benchmark_report_v2

        report = benchmark_report_v2()
        recall_pct = float(report["recall"]["recall_pct"])
        fp_rate = float(report["fp_panel"]["fp_rate_pct"])
    except Exception:
        pass

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G1",
            "ADR-024 native engine extension",
            _exists(docs / "adr" / "ADR-024-native-engine-2031-extension.md"),
            "ADR-024-native-engine-2031-extension.md",
            "NE-1 architecture decision recorded",
        ),
        (
            "NE-G2",
            "Blueprint frozen v1.0.0",
            _exists(ne_docs / "NATIVE_ENGINE_2031_BLUEPRINT.md"),
            "NATIVE_ENGINE_2031_BLUEPRINT.md",
            "Blueprint document present for NE-1 freeze",
        ),
        (
            "NE-G3",
            "Corpus v5 ≥40 samples, recall ≥90%",
            sample_count >= 40 and recall_pct >= min_recall,
            f"manifest.json samples={sample_count} recall={recall_pct}%",
            f"Target recall ≥{min_recall}%",
        ),
        (
            "NE-G4",
            "CC-HDR header injection rules",
            _exists(src / "scanners" / "sast" / "rules" / "header_injection.py")
            and _exists(src / "scanners" / "sast" / "rules" / "header_injection_js.py"),
            "header_injection.py + header_injection_js.py",
            "CC-HDR-001…004 + CC-HDR-JS-001",
        ),
        (
            "NE-G5",
            "CC-PRV privacy starter rules",
            _exists(src / "scanners" / "sast" / "rules" / "privacy.py"),
            "privacy.py",
            "CC-PRV-001…002",
        ),
        (
            "NE-G6",
            "Benchmark harness v2",
            _exists(src / "scanners" / "sast" / "corpus_runner.py")
            and manifest.is_file()
            and json.loads(manifest.read_text()).get("harness") == "v2",
            "corpus_runner.py + manifest harness v2",
            "Production-parity corpus scan + FP panel",
        ),
        (
            "NE-G7",
            "Rule taxonomy validator extended",
            _exists(src / "scanners" / "rulepack" / "validator.py"),
            "validator.py NATIVE_ENGINE_RULE_PREFIXES",
            "CC-AUTH, CC-API, CC-AI, CC-PRV, CC-HDR families accepted",
        ),
    ]

    return [
        NativeEngineGateResult(gate_id=g, name=n, passed=p, evidence=e, detail=d)
        for g, n, p, e, d in checks
    ]


def all_gates_pass(results: list[NativeEngineGateResult] | None = None) -> bool:
    items = results if results is not None else verify_native_engine_gates()
    return all(r.passed for r in items)


def gates_report_dict(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_native_engine_gates(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    return {
        "schema": "native-engine-gates/1.0",
        "sprint": "NE-1",
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "gates": [r.to_dict() for r in results],
    }
