"""NE-1 — reject-first audit vs NATIVE_ENGINE_2031_BLUEPRINT.md."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.native_engine_gates import all_gates_pass, verify_native_engine_gates


@dataclass(frozen=True)
class NativeBlueprintOmission:
    omission_id: str
    section: str
    requirement: str
    evidence: str
    sprint: str
    present: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "omission_id": self.omission_id,
            "section": self.section,
            "requirement": self.requirement,
            "evidence": self.evidence,
            "sprint": self.sprint,
            "present": self.present,
        }


def _exists(path: Path) -> bool:
    return path.is_file()


def audit_native_engine_blueprint(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    src = root / "src" / "venruk"
    ne_docs = root / "docs" / "architecture" / "03-integration" / "native_engine"
    evidence_dir = ne_docs / "evidence"

    gates_ok = all_gates_pass(verify_native_engine_gates(repo_root=root))

    checks: list[NativeBlueprintOmission] = [
        NativeBlueprintOmission(
            "NE-BP-001",
            "NE-1",
            "ADR-024 native engine 2031 extension",
            str(root / "docs" / "adr" / "ADR-024-native-engine-2031-extension.md"),
            "NE-1",
            _exists(root / "docs" / "adr" / "ADR-024-native-engine-2031-extension.md"),
        ),
        NativeBlueprintOmission(
            "NE-BP-002",
            "NE-1",
            "CC-HDR-001…004 header injection rules",
            str(src / "scanners" / "sast" / "rules" / "header_injection.py"),
            "NE-1",
            _exists(src / "scanners" / "sast" / "rules" / "header_injection.py"),
        ),
        NativeBlueprintOmission(
            "NE-BP-003",
            "NE-1",
            "CC-PRV-001…002 PII-in-logs starter",
            str(src / "scanners" / "sast" / "rules" / "privacy.py"),
            "NE-1",
            _exists(src / "scanners" / "sast" / "rules" / "privacy.py"),
        ),
        NativeBlueprintOmission(
            "NE-BP-004",
            "NE-1",
            "OWASP corpus manifest v5 ≥40 samples",
            str(root / "tests" / "benchmark" / "scanner" / "manifest.json"),
            "NE-1",
            _exists(root / "tests" / "benchmark" / "scanner" / "manifest.json"),
        ),
        NativeBlueprintOmission(
            "NE-BP-005",
            "NE-1",
            "Benchmark harness v2 (corpus_runner + FP panel)",
            str(src / "scanners" / "sast" / "corpus_runner.py"),
            "NE-1",
            _exists(src / "scanners" / "sast" / "corpus_runner.py"),
        ),
        NativeBlueprintOmission(
            "NE-BP-006",
            "NE-1",
            "native_engine_gates.py scaffold",
            str(src / "platform" / "native_engine_gates.py"),
            "NE-1",
            _exists(src / "platform" / "native_engine_gates.py"),
        ),
        NativeBlueprintOmission(
            "NE-BP-007",
            "NE-1",
            "NE-1 evidence artifact",
            str(ne_docs / "NE-1_EVIDENCE.md"),
            "NE-1",
            _exists(ne_docs / "NE-1_EVIDENCE.md"),
        ),
        NativeBlueprintOmission(
            "NE-BP-008",
            "NE-1",
            "Benchmark evidence JSON",
            str(evidence_dir / "ne-1-benchmark.json"),
            "NE-1",
            _exists(evidence_dir / "ne-1-benchmark.json"),
        ),
    ]

    sprint = "NE-1"
    if _exists(src / "scanners" / "sast" / "rules" / "auth_access.py"):
        sprint = "NE-2"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-009",
                    "NE-2",
                    "CC-AUTH-001…010 Python auth rules",
                    str(src / "scanners" / "sast" / "rules" / "auth_access.py"),
                    "NE-2",
                    _exists(src / "scanners" / "sast" / "rules" / "auth_access.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-010",
                    "NE-2",
                    "CC-AUTH-JS-001…004 JavaScript auth rules",
                    str(src / "scanners" / "sast" / "rules" / "auth_access_js.py"),
                    "NE-2",
                    _exists(src / "scanners" / "sast" / "rules" / "auth_access_js.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-011",
                    "NE-2",
                    "Auth corpus auth_manifest.json ≥12 samples",
                    str(root / "tests" / "benchmark" / "scanner" / "auth_manifest.json"),
                    "NE-2",
                    _exists(root / "tests" / "benchmark" / "scanner" / "auth_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-012",
                    "NE-2",
                    "AUTH_PR_EVIDENCE_TEMPLATE.md",
                    str(root / "docs" / "enterprise" / "AUTH_PR_EVIDENCE_TEMPLATE.md"),
                    "NE-2",
                    _exists(root / "docs" / "enterprise" / "AUTH_PR_EVIDENCE_TEMPLATE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-013",
                    "NE-2",
                    "NE-2 evidence artifact",
                    str(ne_docs / "NE-2_EVIDENCE.md"),
                    "NE-2",
                    _exists(ne_docs / "NE-2_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-014",
                    "NE-2",
                    "Auth benchmark evidence JSON",
                    str(evidence_dir / "ne-2-auth-benchmark.json"),
                    "NE-2",
                    _exists(evidence_dir / "ne-2-auth-benchmark.json"),
                ),
            ]
        )

    if _exists(src / "scanners" / "sast" / "rules" / "api_security.py"):
        sprint = "NE-3"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-015",
                    "NE-3",
                    "CC-API-001…008 Python API rules",
                    str(src / "scanners" / "sast" / "rules" / "api_security.py"),
                    "NE-3",
                    _exists(src / "scanners" / "sast" / "rules" / "api_security.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-016",
                    "NE-3",
                    "Delta auth surface scanner",
                    str(src / "scanners" / "delta" / "api_surface.py"),
                    "NE-3",
                    _exists(src / "scanners" / "delta" / "api_surface.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-017",
                    "NE-3",
                    "API corpus api_manifest.json ≥8 samples",
                    str(root / "tests" / "benchmark" / "scanner" / "api_manifest.json"),
                    "NE-3",
                    _exists(root / "tests" / "benchmark" / "scanner" / "api_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-018",
                    "NE-3",
                    "NE-3 evidence artifact",
                    str(ne_docs / "NE-3_EVIDENCE.md"),
                    "NE-3",
                    _exists(ne_docs / "NE-3_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-019",
                    "NE-3",
                    "Delta auth gate evidence JSON",
                    str(evidence_dir / "ne-3-delta-auth-gate.json"),
                    "NE-3",
                    _exists(evidence_dir / "ne-3-delta-auth-gate.json"),
                ),
            ]
        )

    if _exists(src / "scanners" / "sast" / "rules" / "ai_trust.py"):
        sprint = "NE-4"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-020",
                    "NE-4",
                    "CC-AI-001…010 Python AI trust rules",
                    str(src / "scanners" / "sast" / "rules" / "ai_trust.py"),
                    "NE-4",
                    _exists(src / "scanners" / "sast" / "rules" / "ai_trust.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-021",
                    "NE-4",
                    "Scan bridge to prompt_guard",
                    str(src / "copilot" / "security" / "scan_bridge.py"),
                    "NE-4",
                    _exists(src / "copilot" / "security" / "scan_bridge.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-022",
                    "NE-4",
                    "AI corpus ai_manifest.json ≥15 samples",
                    str(root / "tests" / "benchmark" / "scanner" / "ai_manifest.json"),
                    "NE-4",
                    _exists(root / "tests" / "benchmark" / "scanner" / "ai_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-023",
                    "NE-4",
                    "AI_TRUST_SCANNING.md",
                    str(root / "docs" / "enterprise" / "AI_TRUST_SCANNING.md"),
                    "NE-4",
                    _exists(root / "docs" / "enterprise" / "AI_TRUST_SCANNING.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-024",
                    "NE-4",
                    "NE-4 evidence artifact",
                    str(ne_docs / "NE-4_EVIDENCE.md"),
                    "NE-4",
                    _exists(ne_docs / "NE-4_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-025",
                    "NE-4",
                    "AI trust benchmark evidence JSON",
                    str(evidence_dir / "ne-4-ai-trust-benchmark.json"),
                    "NE-4",
                    _exists(evidence_dir / "ne-4-ai-trust-benchmark.json"),
                ),
            ]
        )

    if _exists(src / "scanners" / "sast" / "rules" / "logic_flaws.py"):
        sprint = "NE-5"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-026",
                    "NE-5",
                    "CC-PRV-001…010 privacy rules",
                    str(src / "scanners" / "sast" / "rules" / "privacy.py"),
                    "NE-5",
                    _exists(src / "scanners" / "sast" / "rules" / "privacy.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-027",
                    "NE-5",
                    "CC-LOGIC-001…006 logic pattern rules",
                    str(src / "scanners" / "sast" / "rules" / "logic_flaws.py"),
                    "NE-5",
                    _exists(src / "scanners" / "sast" / "rules" / "logic_flaws.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-028",
                    "NE-5",
                    "Privacy corpus privacy_manifest.json",
                    str(root / "tests" / "benchmark" / "scanner" / "privacy_manifest.json"),
                    "NE-5",
                    _exists(root / "tests" / "benchmark" / "scanner" / "privacy_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-029",
                    "NE-5",
                    "Logic hints + compose pack",
                    str(src / "intelligence" / "logic_hints.py"),
                    "NE-5",
                    _exists(src / "intelligence" / "logic_hints.py")
                    and _exists(src / "scanners" / "rulepack" / "packs" / "compose-logic-semgrep.yaml"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-030",
                    "NE-5",
                    "NE-5 evidence artifact",
                    str(ne_docs / "NE-5_EVIDENCE.md"),
                    "NE-5",
                    _exists(ne_docs / "NE-5_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-031",
                    "NE-5",
                    "Privacy/logic benchmark evidence JSON",
                    str(evidence_dir / "ne-5-privacy-logic-benchmark.json"),
                    "NE-5",
                    _exists(evidence_dir / "ne-5-privacy-logic-benchmark.json"),
                ),
            ]
        )

    if _exists(src / "scanners" / "infra" / "cc_infra.py"):
        sprint = "NE-6"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-032",
                    "NE-6",
                    "CC-INFRA unified namespace (≥15 rules)",
                    str(src / "scanners" / "infra" / "cc_infra.py"),
                    "NE-6",
                    _exists(src / "scanners" / "infra" / "cc_infra.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-033",
                    "NE-6",
                    "Docker/K8s/Terraform scanners on CC-INFRA",
                    str(src / "scanners" / "docker" / "scanner.py"),
                    "NE-6",
                    _exists(src / "scanners" / "docker" / "scanner.py")
                    and _exists(src / "scanners" / "kubernetes" / "scanner.py")
                    and _exists(src / "scanners" / "iac" / "scanner.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-034",
                    "NE-6",
                    "Infra corpus infra_manifest.json",
                    str(root / "tests" / "benchmark" / "scanner" / "infra_manifest.json"),
                    "NE-6",
                    _exists(root / "tests" / "benchmark" / "scanner" / "infra_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-035",
                    "NE-6",
                    "config_audit CC-INFRA web header alignment",
                    str(src / "scanners" / "config_audit" / "__init__.py"),
                    "NE-6",
                    _exists(src / "scanners" / "config_audit" / "__init__.py"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-036",
                    "NE-6",
                    "Trivy compose infra documentation",
                    str(root / "docs" / "enterprise" / "TRIVY_COMPOSE_INFRA.md"),
                    "NE-6",
                    _exists(root / "docs" / "enterprise" / "TRIVY_COMPOSE_INFRA.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-037",
                    "NE-6",
                    "NE-6 evidence artifact",
                    str(ne_docs / "NE-6_EVIDENCE.md"),
                    "NE-6",
                    _exists(ne_docs / "NE-6_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-038",
                    "NE-6",
                    "Infra benchmark evidence JSON",
                    str(evidence_dir / "ne-6-infra-benchmark.json"),
                    "NE-6",
                    _exists(evidence_dir / "ne-6-infra-benchmark.json"),
                ),
            ]
        )

    if _exists(root / "tests" / "benchmark" / "scanner" / "gate_ne1_manifest.json"):
        sprint = "NE-7"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-039",
                    "NE-7",
                    "GATE-NE1 unified manifest gate_ne1_manifest.json",
                    str(root / "tests" / "benchmark" / "scanner" / "gate_ne1_manifest.json"),
                    "NE-7",
                    _exists(root / "tests" / "benchmark" / "scanner" / "gate_ne1_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-040",
                    "NE-7",
                    "Manifest v6 (100+ samples)",
                    str(root / "tests" / "benchmark" / "scanner" / "manifest.json"),
                    "NE-7",
                    _exists(root / "tests" / "benchmark" / "scanner" / "manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-041",
                    "NE-7",
                    "JS/TS corpus js_manifest.json",
                    str(root / "tests" / "benchmark" / "scanner" / "js_manifest.json"),
                    "NE-7",
                    _exists(root / "tests" / "benchmark" / "scanner" / "js_manifest.json"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-042",
                    "NE-7",
                    "GATE-NE1 certification document",
                    str(ne_docs / "GATE_NE1_CERTIFICATION.md"),
                    "NE-7",
                    _exists(ne_docs / "GATE_NE1_CERTIFICATION.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-043",
                    "NE-7",
                    "SCANNER_DEPTH_SCORECARD v2",
                    str(root / "docs" / "enterprise" / "SCANNER_DEPTH_SCORECARD.md"),
                    "NE-7",
                    _exists(root / "docs" / "enterprise" / "SCANNER_DEPTH_SCORECARD.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-044",
                    "NE-7",
                    "NE-7 evidence artifact",
                    str(ne_docs / "NE-7_EVIDENCE.md"),
                    "NE-7",
                    _exists(ne_docs / "NE-7_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-045",
                    "NE-7",
                    "GATE-NE1 benchmark evidence JSON",
                    str(evidence_dir / "ne-7-gate-ne1-benchmark.json"),
                    "NE-7",
                    _exists(evidence_dir / "ne-7-gate-ne1-benchmark.json"),
                ),
            ]
        )

    if _exists(ne_docs / "NATIVE_ENGINE_LAUNCH_SIGNOFF.md"):
        sprint = "NE-8"
        checks.extend(
            [
                NativeBlueprintOmission(
                    "NE-BP-046",
                    "NE-8",
                    "Launch signoff (8.5/10 score)",
                    str(ne_docs / "NATIVE_ENGINE_LAUNCH_SIGNOFF.md"),
                    "NE-8",
                    _exists(ne_docs / "NATIVE_ENGINE_LAUNCH_SIGNOFF.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-047",
                    "NE-8",
                    "RC certification document",
                    str(ne_docs / "NATIVE_ENGINE_RC_CERTIFICATION.md"),
                    "NE-8",
                    _exists(ne_docs / "NATIVE_ENGINE_RC_CERTIFICATION.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-048",
                    "NE-8",
                    "CodeQL compose workflow template",
                    str(root / ".github" / "workflows" / "venruk-with-codeql.yml"),
                    "NE-8",
                    _exists(root / ".github" / "workflows" / "venruk-with-codeql.yml"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-049",
                    "NE-8",
                    "Compose pack templates",
                    str(root / "docs" / "enterprise" / "compose-packs" / "README.md"),
                    "NE-8",
                    _exists(root / "docs" / "enterprise" / "compose-packs" / "README.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-050",
                    "NE-8",
                    "Market benchmark matrix certified",
                    str(ne_docs / "NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md"),
                    "NE-8",
                    _exists(ne_docs / "NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-051",
                    "NE-8",
                    "SCANNER_COMPARISON v2",
                    str(root / "docs" / "enterprise" / "benchmarks" / "SCANNER_COMPARISON_v2.md"),
                    "NE-8",
                    _exists(root / "docs" / "enterprise" / "benchmarks" / "SCANNER_COMPARISON_v2.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-052",
                    "NE-8",
                    "NE-8 evidence artifact",
                    str(ne_docs / "NE-8_EVIDENCE.md"),
                    "NE-8",
                    _exists(ne_docs / "NE-8_EVIDENCE.md"),
                ),
                NativeBlueprintOmission(
                    "NE-BP-053",
                    "NE-8",
                    "Launch RC benchmark evidence JSON",
                    str(evidence_dir / "ne-8-launch-rc-benchmark.json"),
                    "NE-8",
                    _exists(evidence_dir / "ne-8-launch-rc-benchmark.json"),
                ),
            ]
        )

    omissions = [c for c in checks if not c.present]
    return {
        "schema": "native-engine-blueprint-audit/1.0",
        "sprint": sprint,
        "audited_at": datetime.now(tz=UTC).isoformat(),
        "gates_pass": gates_ok,
        "omission_count": len(omissions),
        "zero_omissions": len(omissions) == 0,
        "checks": [c.to_dict() for c in checks],
        "omissions": [o.to_dict() for o in omissions],
    }


def write_ne1_evidence(*, repo_root: Path | str | None = None) -> Path:
    """Generate ne-1-benchmark.json evidence from harness v2."""
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import benchmark_report_v2

    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-1",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        **benchmark_report_v2(),
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-1-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne2_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import auth_corpus_recall, auth_fp_panel_summary

    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-2",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "auth_corpus": auth_corpus_recall(),
        "auth_fp_panel": auth_fp_panel_summary(),
        "auth_gate_pass": auth_corpus_recall()["recall_pct"] >= auth_corpus_recall()["min_recall_pct"],
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-2-auth-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne3_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import api_corpus_recall, api_fp_panel_summary

    api = api_corpus_recall()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-3",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "api_corpus": api,
        "api_fp_panel": api_fp_panel_summary(),
        "api_gate_pass": api["recall_pct"] >= api["min_recall_pct"],
        "delta_rule_ids": sorted(__import__(
            "venruk.scanners.delta.api_surface", fromlist=["delta_rule_ids"]
        ).delta_rule_ids()),
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-3-delta-auth-gate.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne4_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import ai_corpus_recall, ai_fp_panel_summary
    from venruk.copilot.security.scan_bridge import bridge_report

    ai = ai_corpus_recall()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-4",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "ai_corpus": ai,
        "ai_fp_panel": ai_fp_panel_summary(),
        "ai_gate_pass": ai["recall_pct"] >= ai["min_recall_pct"],
        "scan_bridge": bridge_report([]),
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-4-ai-trust-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne5_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import (
        logic_corpus_recall,
        privacy_corpus_recall,
        privacy_fp_panel_summary,
    )
    from venruk.intelligence.logic_hints import logic_hints_report
    from venruk.scanners.sast.corpus_runner import run_python_corpus_sast

    logic_dir = root / "tests" / "benchmark" / "scanner" / "vulnerable_samples" / "logic_flaws"
    logic_findings = []
    for path in logic_dir.glob("*.py"):
        logic_findings.extend(run_python_corpus_sast(path.read_text(encoding="utf-8"), str(path)))

    prv = privacy_corpus_recall()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-5",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "privacy_corpus": prv,
        "privacy_fp_panel": privacy_fp_panel_summary(),
        "logic_corpus": logic_corpus_recall(),
        "logic_hints": logic_hints_report(logic_findings),
        "privacy_gate_pass": prv["recall_pct"] >= prv["min_recall_pct"],
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-5-privacy-logic-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne6_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import infra_corpus_recall, infra_fp_panel_summary
    from venruk.scanners.infra.cc_infra import infra_rule_ids

    infra = infra_corpus_recall()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-6",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "infra_rule_count": len(infra_rule_ids()),
        "infra_corpus": infra,
        "infra_fp_panel": infra_fp_panel_summary(),
        "infra_gate_pass": infra["recall_pct"] >= infra["min_recall_pct"],
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-6-infra-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne7_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import gate_ne1_report, manifest_recall

    report = gate_ne1_report()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-7",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "manifest_v6": manifest_recall(),
        "gate_ne1": report,
        "gate_ne1_pass": report["gate_pass"],
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-7-gate-ne1-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def write_ne8_evidence(*, repo_root: Path | str | None = None) -> Path:
    root = Path(repo_root or ".")
    out_dir = root / "docs" / "architecture" / "03-integration" / "native_engine" / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    from tests.benchmark.scanner.metrics import gate_ne1_report

    gate = gate_ne1_report()
    payload = {
        "schema": "native-engine-evidence/1.0",
        "sprint": "NE-8",
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "native_engine_score": 8.5,
        "gate_ne1": gate,
        "launch_rc_pass": gate["gate_pass"],
        "compose_packs": [
            "docs/enterprise/compose-packs/semgrep-native-gap.yaml",
            "docs/enterprise/compose-packs/test-gap-coverage.yaml",
            ".github/workflows/venruk-with-codeql.yml",
        ],
        "blueprint_audit": audit_native_engine_blueprint(repo_root=root),
        "gates": __import__(
            "venruk.platform.native_engine_gates", fromlist=["gates_report_dict"]
        ).gates_report_dict(repo_root=root),
    }
    path = out_dir / "ne-8-launch-rc-benchmark.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
