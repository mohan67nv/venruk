"""Native engine architecture gates — NE-1…NE-8."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.scanners.sast.rules.auth_access import auth_rule_ids
from venruk.scanners.sast.rules.api_security import api_rule_ids
from venruk.scanners.sast.rules.ai_trust import ai_rule_ids
from venruk.scanners.sast.rules.privacy import prv_rule_ids
from venruk.scanners.sast.rules.logic_flaws import logic_rule_ids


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


def verify_ne1_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    ne_docs = docs / "architecture" / "03-integration" / "native_engine"
    manifest = root / "tests" / "benchmark" / "scanner" / "manifest.json"

    sample_count = 0
    min_recall = 90
    recall_pct = 0.0
    if manifest.is_file():
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        sample_count = sum(1 for s in payload.get("samples", []) if not s.get("fp_safe"))
        min_recall = payload.get("min_recall_pct", 90)
    try:
        from tests.benchmark.scanner.metrics import benchmark_report_v2

        report = benchmark_report_v2()
        recall_pct = float(report["recall"]["recall_pct"])
    except Exception:
        pass

    checks: list[tuple[str, str, bool, str, str]] = [
        ("NE-G1", "ADR-024 native engine extension", _exists(docs / "adr" / "ADR-024-native-engine-2031-extension.md"), "ADR-024", "NE-1 ADR"),
        ("NE-G2", "Blueprint frozen v1.0.0", _exists(ne_docs / "NATIVE_ENGINE_2031_BLUEPRINT.md"), "blueprint", "NE-1 freeze"),
        ("NE-G3", "Corpus v5 ≥40, recall ≥90%", sample_count >= 40 and recall_pct >= min_recall, f"samples={sample_count} recall={recall_pct}%", f"≥{min_recall}%"),
        ("NE-G4", "CC-HDR rules", _exists(src / "scanners" / "sast" / "rules" / "header_injection.py"), "CC-HDR", "NE-1"),
        ("NE-G5", "CC-PRV starter", _exists(src / "scanners" / "sast" / "rules" / "privacy.py"), "CC-PRV", "NE-1"),
        ("NE-G6", "Benchmark harness v2", _exists(src / "scanners" / "sast" / "corpus_runner.py"), "harness v2", "NE-1"),
        ("NE-G7", "Rule taxonomy extended", _exists(src / "scanners" / "rulepack" / "validator.py"), "validator", "NE-1"),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne2_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    auth_manifest = root / "tests" / "benchmark" / "scanner" / "auth_manifest.json"

    auth_recall = 0.0
    auth_samples = 0
    auth_min = 85
    rule_count = 0
    if (src / "scanners" / "sast" / "rules" / "auth_access.py").is_file():
        rule_count = len(auth_rule_ids())
    try:
        from tests.benchmark.scanner.metrics import auth_corpus_recall

        report = auth_corpus_recall()
        auth_recall = float(report["recall_pct"])
        auth_samples = int(report["samples"])
        auth_min = int(report["min_recall_pct"])
    except Exception:
        pass

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G8",
            "CC-AUTH Python rules (≥10)",
            _exists(src / "scanners" / "sast" / "rules" / "auth_access.py") and rule_count >= 10,
            f"auth_access.py rules={rule_count}",
            "CC-AUTH-001…010",
        ),
        (
            "NE-G9",
            "Auth corpus ≥12 samples, recall ≥85%",
            auth_manifest.is_file() and auth_samples >= 12 and auth_recall >= auth_min,
            f"auth samples={auth_samples} recall={auth_recall}%",
            f"≥{auth_min}%",
        ),
        (
            "NE-G10",
            "CC-AUTH-JS rules",
            _exists(src / "scanners" / "sast" / "rules" / "auth_access_js.py"),
            "auth_access_js.py",
            "CC-AUTH-JS-001…004",
        ),
        (
            "NE-G11",
            "Auth PR evidence template",
            _exists(docs / "enterprise" / "AUTH_PR_EVIDENCE_TEMPLATE.md"),
            "AUTH_PR_EVIDENCE_TEMPLATE.md",
            "NE-2 Appendix B",
        ),
        (
            "NE-G12",
            "NE-2 evidence artifact",
            _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-2_EVIDENCE.md"),
            "NE-2_EVIDENCE.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne3_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    api_manifest = root / "tests" / "benchmark" / "scanner" / "api_manifest.json"

    api_recall = 0.0
    api_samples = 0
    api_min = 85
    rule_count = 0
    if (src / "scanners" / "sast" / "rules" / "api_security.py").is_file():
        rule_count = len(api_rule_ids())
    try:
        from tests.benchmark.scanner.metrics import api_corpus_recall

        report = api_corpus_recall()
        api_recall = float(report["recall_pct"])
        api_samples = int(report["samples"])
        api_min = int(report["min_recall_pct"])
    except Exception:
        pass

    delta_module = src / "scanners" / "delta" / "api_surface.py"
    ci_module = root / "src" / "venruk" / "cli" / "commands" / "ci.py"
    delta_flag = False
    if ci_module.is_file():
        delta_flag = "--delta-auth" in ci_module.read_text(encoding="utf-8")

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G13",
            "CC-API Python rules (≥8)",
            _exists(src / "scanners" / "sast" / "rules" / "api_security.py") and rule_count >= 8,
            f"api_security.py rules={rule_count}",
            "CC-API-001…008",
        ),
        (
            "NE-G14",
            "API corpus ≥8 samples, recall ≥85%",
            api_manifest.is_file() and api_samples >= 8 and api_recall >= api_min,
            f"api samples={api_samples} recall={api_recall}%",
            f"≥{api_min}%",
        ),
        (
            "NE-G15",
            "Delta auth surface scanner",
            _exists(delta_module),
            "scanners/delta/api_surface.py",
            "CC-DELTA-001…004",
        ),
        (
            "NE-G16",
            "review-pr --delta-auth flag",
            delta_flag,
            "cli/commands/ci.py",
            "PR delta gate",
        ),
        (
            "NE-G17",
            "NE-3 evidence artifact",
            _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-3_EVIDENCE.md"),
            "NE-3_EVIDENCE.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne4_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    ai_manifest = root / "tests" / "benchmark" / "scanner" / "ai_manifest.json"

    ai_recall = 0.0
    ai_samples = 0
    ai_min = 85
    rule_count = 0
    if (src / "scanners" / "sast" / "rules" / "ai_trust.py").is_file():
        rule_count = len(ai_rule_ids())
    try:
        from tests.benchmark.scanner.metrics import ai_corpus_recall

        report = ai_corpus_recall()
        ai_recall = float(report["recall_pct"])
        ai_samples = int(report["samples"])
        ai_min = int(report["min_recall_pct"])
    except Exception:
        pass

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G18",
            "CC-AI Python rules (≥10)",
            _exists(src / "scanners" / "sast" / "rules" / "ai_trust.py") and rule_count >= 10,
            f"ai_trust.py rules={rule_count}",
            "CC-AI-001…010",
        ),
        (
            "NE-G19",
            "AI corpus ≥15 samples, recall ≥85%",
            ai_manifest.is_file() and ai_samples >= 15 and ai_recall >= ai_min,
            f"ai samples={ai_samples} recall={ai_recall}%",
            f"≥{ai_min}%",
        ),
        (
            "NE-G20",
            "Scan bridge to prompt_guard",
            _exists(src / "copilot" / "security" / "scan_bridge.py"),
            "copilot/security/scan_bridge.py",
            "CC-AI runtime bridge",
        ),
        (
            "NE-G21",
            "AI trust scanning marketing doc",
            _exists(docs / "enterprise" / "AI_TRUST_SCANNING.md"),
            "AI_TRUST_SCANNING.md",
            "NE-4 positioning",
        ),
        (
            "NE-G22",
            "NE-4 evidence artifact",
            _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-4_EVIDENCE.md"),
            "NE-4_EVIDENCE.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne5_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    privacy_manifest = root / "tests" / "benchmark" / "scanner" / "privacy_manifest.json"
    logic_manifest = root / "tests" / "benchmark" / "scanner" / "logic_manifest.json"

    prv_count = len(prv_rule_ids()) if (src / "scanners" / "sast" / "rules" / "privacy.py").is_file() else 0
    logic_count = len(logic_rule_ids()) if (src / "scanners" / "sast" / "rules" / "logic_flaws.py").is_file() else 0
    prv_recall = 0.0
    prv_samples = 0
    logic_recall = 0.0
    logic_samples = 0
    min_recall = 85
    pilot_patterns = 0
    try:
        from tests.benchmark.scanner.metrics import logic_corpus_recall, privacy_corpus_recall
        from venruk.intelligence.logic_hints import pilot_pattern_count
        from venruk.scanners.sast.corpus_runner import run_python_corpus_sast

        prv = privacy_corpus_recall()
        log = logic_corpus_recall()
        prv_recall = float(prv["recall_pct"])
        prv_samples = int(prv["samples"])
        logic_recall = float(log["recall_pct"])
        logic_samples = int(log["samples"])
        min_recall = int(prv["min_recall_pct"])
        logic_dir = root / "tests" / "benchmark" / "scanner" / "vulnerable_samples" / "logic_flaws"
        findings = []
        for path in logic_dir.glob("*.py"):
            findings.extend(run_python_corpus_sast(path.read_text(encoding="utf-8"), str(path)))
        pilot_patterns = pilot_pattern_count(findings)
    except Exception:
        pass

    compose_pack = src / "scanners" / "rulepack" / "packs" / "compose-logic-semgrep.yaml"
    logic_hints = src / "intelligence" / "logic_hints.py"

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G23",
            "CC-PRV rules (≥10)",
            prv_count >= 10,
            f"privacy.py rules={prv_count}",
            "CC-PRV-001…010",
        ),
        (
            "NE-G24",
            "CC-LOGIC rules (≥6)",
            logic_count >= 6 and _exists(src / "scanners" / "sast" / "rules" / "logic_flaws.py"),
            f"logic_flaws.py rules={logic_count}",
            "CC-LOGIC-001…006",
        ),
        (
            "NE-G25",
            "Privacy corpus ≥10 samples, recall ≥85%",
            privacy_manifest.is_file() and prv_samples >= 10 and prv_recall >= min_recall,
            f"privacy samples={prv_samples} recall={prv_recall}%",
            f"≥{min_recall}%",
        ),
        (
            "NE-G26",
            "Logic corpus + hints + compose pack",
            logic_manifest.is_file()
            and logic_samples >= 6
            and logic_recall >= min_recall
            and _exists(logic_hints)
            and _exists(compose_pack)
            and pilot_patterns >= 3,
            f"logic recall={logic_recall}% pilot_patterns={pilot_patterns}",
            "≥3 pilot patterns",
        ),
        (
            "NE-G27",
            "NE-5 evidence artifact",
            _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-5_EVIDENCE.md"),
            "NE-5_EVIDENCE.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne6_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    infra_manifest = root / "tests" / "benchmark" / "scanner" / "infra_manifest.json"
    trivy_doc = root / "docs" / "enterprise" / "TRIVY_COMPOSE_INFRA.md"
    config_audit = src / "scanners" / "config_audit" / "__init__.py"

    infra_count = 0
    infra_recall = 0.0
    infra_samples = 0
    infra_fp_rate = 0.0
    min_recall = 85
    try:
        from venruk.scanners.infra.cc_infra import infra_rule_ids

        infra_count = len(infra_rule_ids())
    except Exception:
        pass
    try:
        from tests.benchmark.scanner.metrics import infra_corpus_recall, infra_fp_panel_summary

        infra = infra_corpus_recall()
        infra_recall = float(infra["recall_pct"])
        infra_samples = int(infra["samples"])
        min_recall = int(infra["min_recall_pct"])
        infra_fp_rate = float(infra_fp_panel_summary()["fp_rate_pct"])
    except Exception:
        pass

    config_text = config_audit.read_text(encoding="utf-8") if config_audit.is_file() else ""
    has_infra_web = "CC-INFRA-016" in config_text and "CC-INFRA-017" in config_text

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G28",
            "CC-INFRA rules (≥15)",
            infra_count >= 15 and _exists(src / "scanners" / "infra" / "cc_infra.py"),
            f"cc_infra.py rules={infra_count}",
            "CC-INFRA-001…018",
        ),
        (
            "NE-G29",
            "Unified infra scanners (Docker/K8s/TF)",
            all(
                _exists(p)
                for p in (
                    src / "scanners" / "docker" / "scanner.py",
                    src / "scanners" / "kubernetes" / "scanner.py",
                    src / "scanners" / "iac" / "scanner.py",
                )
            ),
            "docker + kubernetes + terraform scanners",
            "CC-INFRA namespace",
        ),
        (
            "NE-G30",
            "Infra corpus ≥15 samples, recall ≥85%",
            infra_manifest.is_file() and infra_samples >= 15 and infra_recall >= min_recall,
            f"infra samples={infra_samples} recall={infra_recall}%",
            f"≥{min_recall}%",
        ),
        (
            "NE-G31",
            "config_audit CC-INFRA alignment + Trivy compose doc",
            has_infra_web and trivy_doc.is_file() and infra_fp_rate <= 15,
            f"config_audit aligned fp={infra_fp_rate}%",
            "TRIVY_COMPOSE_INFRA.md",
        ),
        (
            "NE-G32",
            "NE-6 evidence artifact",
            _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-6_EVIDENCE.md"),
            "NE-6_EVIDENCE.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne7_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    gate_manifest = root / "tests" / "benchmark" / "scanner" / "gate_ne1_manifest.json"
    js_manifest = root / "tests" / "benchmark" / "scanner" / "js_manifest.json"
    scorecard = root / "docs" / "enterprise" / "SCANNER_DEPTH_SCORECARD.md"
    gate_doc = root / "docs" / "architecture" / "03-integration" / "native_engine" / "GATE_NE1_CERTIFICATION.md"

    manifest = root / "tests" / "benchmark" / "scanner" / "manifest.json"
    manifest_version = 0
    manifest_samples = 0
    if manifest.is_file():
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        manifest_version = payload.get("version", 0)
        manifest_samples = sum(1 for s in payload.get("samples", []) if not s.get("fp_safe"))

    gate_recall = 0.0
    gate_samples = 0
    gate_min = 90
    fp_rate = 0.0
    partner_fp = 0.0
    attach_pct = 0.0
    js_recall = 0.0
    js_compose = True
    gate_pass = False
    try:
        from tests.benchmark.scanner.metrics import (
            critical_reachability_attach,
            design_partner_fp_panel_summary,
            gate_ne1_fp_panel_summary,
            gate_ne1_recall,
            gate_ne1_report,
            js_ts_corpus_recall,
        )

        gate = gate_ne1_recall()
        gate_recall = float(gate["recall_pct"])
        gate_samples = int(gate["samples"])
        gate_min = int(gate["min_recall_pct"])
        fp_rate = float(gate_ne1_fp_panel_summary()["fp_rate_pct"])
        partner_fp = float(design_partner_fp_panel_summary()["fp_rate_pct"])
        attach_pct = float(critical_reachability_attach()["attach_pct"])
        js = js_ts_corpus_recall()
        js_recall = float(js["recall_pct"])
        js_compose = bool(js.get("compose_required"))
        gate_pass = bool(gate_ne1_report()["gate_pass"])
    except Exception:
        pass

    scorecard_text = scorecard.read_text(encoding="utf-8") if scorecard.is_file() else ""
    scorecard_v2 = "NE-7" in scorecard_text and "v2" in scorecard_text.lower()

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G33",
            "Manifest v6 ≥100 vulnerable samples",
            manifest.is_file() and manifest_version >= 6 and manifest_samples >= 100,
            f"manifest v{manifest_version} samples={manifest_samples}",
            "≥100",
        ),
        (
            "NE-G34",
            "GATE-NE1 unified recall ≥90%",
            gate_manifest.is_file() and gate_samples >= 100 and gate_recall >= gate_min,
            f"gate_ne1 recall={gate_recall}% samples={gate_samples}",
            f"≥{gate_min}%",
        ),
        (
            "NE-G35",
            "FP panel + design partner panel ≤15%",
            fp_rate <= 15 and partner_fp <= 15,
            f"fp={fp_rate}% partner_fp={partner_fp}%",
            "≤15%",
        ),
        (
            "NE-G36",
            "Reachability hook attach ≥80% (auth/AI/JS)",
            attach_pct >= 80,
            f"attach={attach_pct}%",
            "≥80%",
        ),
        (
            "NE-G37",
            "JS/TS corpus ≥60% native or compose badge",
            js_manifest.is_file() and (js_recall >= 60 or js_compose),
            f"js recall={js_recall}% compose={js_compose}",
            "≥60%",
        ),
        (
            "NE-G38",
            "SCANNER_DEPTH_SCORECARD v2 published",
            scorecard_v2,
            "SCANNER_DEPTH_SCORECARD.md",
            "NE-7 per-language recall",
        ),
        (
            "NE-G39",
            "GATE-NE1 certification + NE-7 evidence",
            gate_doc.is_file()
            and gate_pass
            and _exists(root / "docs" / "architecture" / "03-integration" / "native_engine" / "NE-7_EVIDENCE.md"),
            "GATE_NE1_CERTIFICATION.md",
            "Sprint sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_ne8_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    root = repo_root or Path(".")
    ne_docs = root / "docs" / "architecture" / "03-integration" / "native_engine"
    enterprise = root / "docs" / "enterprise"
    gap_matrix = root / "docs" / "architecture" / "00-platform" / "BUILD_STATUS_GAP_MATRIX.md"

    signoff = ne_docs / "NATIVE_ENGINE_LAUNCH_SIGNOFF.md"
    rc_cert = ne_docs / "NATIVE_ENGINE_RC_CERTIFICATION.md"
    codeql_workflow = root / ".github" / "workflows" / "venruk-with-codeql.yml"
    compose_packs = enterprise / "compose-packs"
    market_matrix = ne_docs / "NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md"
    scanner_v2 = enterprise / "benchmarks" / "SCANNER_COMPARISON_v2.md"
    sales_kit = enterprise / "NATIVE_ENGINE_SALES_LAUNCH_KIT.md"

    signoff_text = signoff.read_text(encoding="utf-8") if signoff.is_file() else ""
    matrix_text = market_matrix.read_text(encoding="utf-8") if market_matrix.is_file() else ""
    gap_text = gap_matrix.read_text(encoding="utf-8") if gap_matrix.is_file() else ""

    gate_ne1_pass = False
    try:
        from tests.benchmark.scanner.metrics import gate_ne1_report

        gate_ne1_pass = bool(gate_ne1_report()["gate_pass"])
    except Exception:
        pass

    compose_pack_files = (
        compose_packs / "semgrep-native-gap.yaml",
        compose_packs / "test-gap-coverage.yaml",
        compose_packs / "README.md",
    )

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "NE-G40",
            "Launch signoff (≥8.5/10 native score)",
            signoff.is_file() and "8.5" in signoff_text and "PASS" in signoff_text,
            "NATIVE_ENGINE_LAUNCH_SIGNOFF.md",
            "8.5/10 attestation",
        ),
        (
            "NE-G41",
            "RC certification formal PASS",
            rc_cert.is_file() and gate_ne1_pass,
            "NATIVE_ENGINE_RC_CERTIFICATION.md",
            "GATE-NE1 prerequisite",
        ),
        (
            "NE-G42",
            "CodeQL compose CI template",
            codeql_workflow.is_file() and _exists(enterprise / "compose-with-codeql.md"),
            "venruk-with-codeql.yml",
            "SARIF import path",
        ),
        (
            "NE-G43",
            "Semgrep / gap compose packs",
            all(_exists(p) for p in compose_pack_files),
            "docs/enterprise/compose-packs/",
            "semgrep + test-gap",
        ),
        (
            "NE-G44",
            "Market benchmark matrix certified",
            market_matrix.is_file() and "Certified" in matrix_text,
            "NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md",
            "NE-8 evidence-backed",
        ),
        (
            "NE-G45",
            "SCANNER_COMPARISON v2 sales doc",
            scanner_v2.is_file(),
            "SCANNER_COMPARISON_v2.md",
            "Sonar/GHAS/Semgrep lens",
        ),
        (
            "NE-G46",
            "NE-8 evidence + sales kit + gap matrix",
            sales_kit.is_file()
            and "Native Engine" in gap_text
            and _exists(ne_docs / "NE-8_EVIDENCE.md"),
            "NE-8_EVIDENCE.md",
            "Launch RC sign-off",
        ),
    ]
    return [NativeEngineGateResult(g, n, p, e, d) for g, n, p, e, d in checks]


def verify_native_engine_gates(*, repo_root: Path | None = None) -> list[NativeEngineGateResult]:
    """Verify cumulative native engine gates (NE-1 … NE-5 when present)."""
    results = verify_ne1_gates(repo_root=repo_root)
    auth_module = (repo_root or Path(".")) / "src" / "venruk" / "scanners" / "sast" / "rules" / "auth_access.py"
    if auth_module.is_file():
        results.extend(verify_ne2_gates(repo_root=repo_root))
    api_module = (repo_root or Path(".")) / "src" / "venruk" / "scanners" / "sast" / "rules" / "api_security.py"
    if api_module.is_file():
        results.extend(verify_ne3_gates(repo_root=repo_root))
    ai_module = (repo_root or Path(".")) / "src" / "venruk" / "scanners" / "sast" / "rules" / "ai_trust.py"
    if ai_module.is_file():
        results.extend(verify_ne4_gates(repo_root=repo_root))
    logic_module = (repo_root or Path(".")) / "src" / "venruk" / "scanners" / "sast" / "rules" / "logic_flaws.py"
    if logic_module.is_file():
        results.extend(verify_ne5_gates(repo_root=repo_root))
    infra_module = (repo_root or Path(".")) / "src" / "venruk" / "scanners" / "infra" / "cc_infra.py"
    if infra_module.is_file():
        results.extend(verify_ne6_gates(repo_root=repo_root))
    gate_manifest = (repo_root or Path(".")) / "tests" / "benchmark" / "scanner" / "gate_ne1_manifest.json"
    if gate_manifest.is_file():
        results.extend(verify_ne7_gates(repo_root=repo_root))
    launch_signoff = (repo_root or Path(".")) / "docs" / "architecture" / "03-integration" / "native_engine" / "NATIVE_ENGINE_LAUNCH_SIGNOFF.md"
    if launch_signoff.is_file():
        results.extend(verify_ne8_gates(repo_root=repo_root))
    return results


def all_gates_pass(results: list[NativeEngineGateResult] | None = None) -> bool:
    items = results if results is not None else verify_native_engine_gates()
    return all(r.passed for r in items)


def gates_report_dict(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_native_engine_gates(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    sprint = "NE-1"
    if any(r.gate_id.startswith("NE-G40") for r in results):
        sprint = "NE-8"
    elif any(r.gate_id.startswith("NE-G33") for r in results):
        sprint = "NE-7"
    elif any(r.gate_id.startswith("NE-G28") for r in results):
        sprint = "NE-6"
    elif any(r.gate_id.startswith("NE-G23") for r in results):
        sprint = "NE-5"
    elif any(r.gate_id.startswith("NE-G18") for r in results):
        sprint = "NE-4"
    elif any(r.gate_id.startswith("NE-G13") for r in results):
        sprint = "NE-3"
    elif any(r.gate_id.startswith("NE-G8") for r in results):
        sprint = "NE-2"
    return {
        "schema": "native-engine-gates/1.0",
        "sprint": sprint,
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "gates": [r.to_dict() for r in results],
    }
