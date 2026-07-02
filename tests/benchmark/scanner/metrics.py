"""Benchmark metrics helpers — recall and FP panel reporting (NE-1 harness v2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from venruk.scanners.sast.corpus_runner import rule_ids_for_corpus_path

MANIFEST_PATH = Path(__file__).parent / "manifest.json"
GATE_NE1_MANIFEST_PATH = Path(__file__).parent / "gate_ne1_manifest.json"
JS_MANIFEST_PATH = Path(__file__).parent / "js_manifest.json"
AUTH_MANIFEST_PATH = Path(__file__).parent / "auth_manifest.json"
CORPUS_DIR = Path(__file__).parent / "vulnerable_samples"


def _load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _rule_ids_for_file(sample_path: Path) -> set[str]:
    return rule_ids_for_corpus_path(sample_path)


def _is_fp_safe(sample: dict[str, Any]) -> bool:
    return bool(sample.get("fp_safe"))


def manifest_recall() -> dict[str, float | int]:
    manifest = _load_manifest()
    samples = [s for s in manifest["samples"] if not _is_fp_safe(s)]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 60),
        "version": manifest.get("version", 0),
        "harness": manifest.get("harness", "v1"),
    }


def fp_panel_summary() -> dict[str, float | int]:
    manifest = _load_manifest()
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if _is_fp_safe(s)]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        if _rule_ids_for_file(path):
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": manifest.get("max_fp_panel_pct", 15),
    }


def auth_corpus_recall() -> dict[str, float | int]:
    if not AUTH_MANIFEST_PATH.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 85, "version": 0}
    manifest = json.loads(AUTH_MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 85),
        "version": manifest.get("version", 0),
    }


def auth_fp_panel_summary() -> dict[str, float | int]:
    if not AUTH_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(AUTH_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if s.get("fp_safe")]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        found = _rule_ids_for_file(path)
        auth_hits = {r for r in found if r.startswith("CC-AUTH")}
        if auth_hits:
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


API_MANIFEST_PATH = Path(__file__).parent / "api_manifest.json"


def api_corpus_recall() -> dict[str, float | int]:
    if not API_MANIFEST_PATH.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 85, "version": 0}
    manifest = json.loads(API_MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 85),
        "version": manifest.get("version", 0),
    }


def api_fp_panel_summary() -> dict[str, float | int]:
    if not API_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(API_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if s.get("fp_safe")]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        found = _rule_ids_for_file(path)
        api_hits = {r for r in found if r.startswith("CC-API")}
        if api_hits:
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


AI_MANIFEST_PATH = Path(__file__).parent / "ai_manifest.json"


def ai_corpus_recall() -> dict[str, float | int]:
    if not AI_MANIFEST_PATH.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 85, "version": 0}
    manifest = json.loads(AI_MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 85),
        "version": manifest.get("version", 0),
    }


def ai_fp_panel_summary() -> dict[str, float | int]:
    if not AI_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(AI_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if s.get("fp_safe")]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        found = _rule_ids_for_file(path)
        ai_hits = {r for r in found if r.startswith("CC-AI")}
        if ai_hits:
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


def benchmark_report_v2() -> dict[str, Any]:
    recall = manifest_recall()
    fp = fp_panel_summary()
    auth = auth_corpus_recall()
    auth_fp = auth_fp_panel_summary()
    api = api_corpus_recall()
    api_fp = api_fp_panel_summary()
    ai = ai_corpus_recall()
    ai_fp = ai_fp_panel_summary()
    return {
        "schema": "native-engine-benchmark/2.0",
        "recall": recall,
        "fp_panel": fp,
        "auth_corpus": auth,
        "auth_fp_panel": auth_fp,
        "api_corpus": api,
        "api_fp_panel": api_fp,
        "ai_corpus": ai,
        "ai_fp_panel": ai_fp,
        "gate_pass": (
            recall["recall_pct"] >= recall["min_recall_pct"]
            and fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]
        ),
        "auth_gate_pass": (
            auth["recall_pct"] >= auth["min_recall_pct"]
            and auth_fp["fp_rate_pct"] <= auth_fp["max_fp_panel_pct"]
        ),
        "api_gate_pass": (
            api["recall_pct"] >= api["min_recall_pct"]
            and api_fp["fp_rate_pct"] <= api_fp["max_fp_panel_pct"]
        ),
        "ai_gate_pass": (
            ai["recall_pct"] >= ai["min_recall_pct"]
            and ai_fp["fp_rate_pct"] <= ai_fp["max_fp_panel_pct"]
        ),
    }


PRIVACY_MANIFEST_PATH = Path(__file__).parent / "privacy_manifest.json"
LOGIC_MANIFEST_PATH = Path(__file__).parent / "logic_manifest.json"
INFRA_MANIFEST_PATH = Path(__file__).parent / "infra_manifest.json"


def _corpus_recall(manifest_path: Path, prefix: str) -> dict[str, float | int]:
    if not manifest_path.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 85, "version": 0}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 85),
        "version": manifest.get("version", 0),
        "prefix": prefix,
    }


def privacy_corpus_recall() -> dict[str, float | int]:
    return _corpus_recall(PRIVACY_MANIFEST_PATH, "CC-PRV")


def logic_corpus_recall() -> dict[str, float | int]:
    return _corpus_recall(LOGIC_MANIFEST_PATH, "CC-LOGIC")


def _infra_rule_ids_for_file(sample_path: Path) -> set[str]:
    from tests.benchmark.scanner.infra_corpus_runner import rule_ids_for_infra_file

    return rule_ids_for_infra_file(sample_path)


def infra_corpus_recall() -> dict[str, float | int]:
    if not INFRA_MANIFEST_PATH.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 85, "version": 0}
    manifest = json.loads(INFRA_MANIFEST_PATH.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    unique_files = {s["file"] for s in samples}
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _infra_rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "unique_files": len(unique_files),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 85),
        "version": manifest.get("version", 0),
        "prefix": "CC-INFRA",
    }


def infra_fp_panel_summary() -> dict[str, float | int]:
    if not INFRA_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(INFRA_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if s.get("fp_safe")]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        found = _infra_rule_ids_for_file(path)
        if {r for r in found if r.startswith("CC-INFRA")}:
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


def privacy_fp_panel_summary() -> dict[str, float | int]:
    if not PRIVACY_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(PRIVACY_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or [s["file"] for s in manifest["samples"] if s.get("fp_safe")]
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        found = _rule_ids_for_file(path)
        if {r for r in found if r.startswith("CC-PRV")}:
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


def taint_corpus_coverage() -> dict[str, float | int]:
    from venruk.scanners.sast.taint import collect_taint_coverage

    files = (
        "taint_sql_via_replace.py",
        "taint_cmd_via_alias.py",
        "taint_path_via_alias.py",
    )
    totals = {
        "sources_discovered": 0,
        "sinks_discovered": 0,
        "reachable_paths": 0,
        "covered_paths": 0,
    }
    for name in files:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        report = collect_taint_coverage(path.read_text(encoding="utf-8"), name)
        totals["sources_discovered"] += report.sources_discovered
        totals["sinks_discovered"] += report.sinks_discovered
        totals["reachable_paths"] += report.reachable_paths
        totals["covered_paths"] += report.covered_paths
    reachable = totals["reachable_paths"]
    coverage_pct = round(totals["covered_paths"] / reachable * 100, 1) if reachable else 0.0
    totals["coverage_pct"] = coverage_pct
    return totals


def _manifest_recall_from_path(
    manifest_path: Path,
    *,
    use_corpus_path: bool = False,
) -> dict[str, float | int]:
    if not manifest_path.is_file():
        return {"hits": 0, "samples": 0, "recall_pct": 0.0, "min_recall_pct": 90, "version": 0}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    samples = [s for s in manifest["samples"] if not s.get("fp_safe")]
    hits = 0
    for sample in samples:
        path = CORPUS_DIR / sample["file"]
        if not path.exists():
            continue
        found = _rule_ids_for_file(path)
        if found & set(sample["expected_rule_ids"]):
            hits += 1
    recall = hits / len(samples) if samples else 0.0
    return {
        "hits": hits,
        "samples": len(samples),
        "recall_pct": round(recall * 100, 1),
        "min_recall_pct": manifest.get("min_recall_pct", 90),
        "version": manifest.get("version", 0),
        "harness": manifest.get("harness", "v2"),
    }


def gate_ne1_recall() -> dict[str, float | int]:
    return _manifest_recall_from_path(GATE_NE1_MANIFEST_PATH)


def gate_ne1_fp_panel_summary() -> dict[str, float | int]:
    if not GATE_NE1_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(GATE_NE1_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("fp_panel") or []
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        if _rule_ids_for_file(path):
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": manifest.get("max_fp_panel_pct", 15),
    }


def design_partner_fp_panel_summary() -> dict[str, float | int]:
    if not GATE_NE1_MANIFEST_PATH.is_file():
        return {"panel_size": 0, "false_positives": 0, "fp_rate_pct": 0.0, "max_fp_panel_pct": 15}
    manifest = json.loads(GATE_NE1_MANIFEST_PATH.read_text(encoding="utf-8"))
    panel = manifest.get("design_partner_fp_panel") or []
    false_positives = 0
    checked = 0
    for name in panel:
        path = CORPUS_DIR / name
        if not path.exists():
            continue
        checked += 1
        if _rule_ids_for_file(path):
            false_positives += 1
    rate = false_positives / checked * 100 if checked else 0.0
    return {
        "panel_size": checked,
        "false_positives": false_positives,
        "fp_rate_pct": round(rate, 1),
        "max_fp_panel_pct": 15,
    }


def js_ts_corpus_recall() -> dict[str, float | int | bool | str]:
    if not JS_MANIFEST_PATH.is_file():
        return {
            "hits": 0,
            "samples": 0,
            "recall_pct": 0.0,
            "min_recall_pct": 60,
            "compose_required": True,
            "status": "compose_required",
        }
    manifest = json.loads(JS_MANIFEST_PATH.read_text(encoding="utf-8"))
    min_pct = int(manifest.get("min_recall_pct", 60))
    report = _manifest_recall_from_path(JS_MANIFEST_PATH)
    recall = float(report["recall_pct"])
    compose_required = recall < min_pct
    return {
        **report,
        "min_recall_pct": min_pct,
        "compose_required": compose_required,
        "status": "native_pass" if not compose_required else "compose_required",
        "prefix": "CC-JS|CC-AUTH-JS",
    }


def critical_reachability_attach() -> dict[str, float | int]:
    from venruk.scanners.sast.corpus_runner import run_js_corpus_sast, run_python_corpus_sast

    prefixes = ("CC-AUTH-", "CC-AI-", "CC-AUTH-JS-")
    scan_files = [
        "auth_idor/flask_post_no_auth.py",
        "auth_idor/fastapi_delete_open.py",
        "auth_idor/flask_orm_get_idor.py",
        "broken_access/flask_admin_open.py",
        "agent_vulnerable/llm_to_subprocess.py",
        "agent_vulnerable/llm_to_eval.py",
        "agent_vulnerable/auto_approve_tool.py",
        "agent_vulnerable/mcp_no_approval.py",
        "js/express_post_no_auth.js",
        "js/idor_findone.js",
    ]
    critical_total = 0
    hooked = 0
    seen: set[tuple[str, str]] = set()
    for rel in scan_files:
        path = CORPUS_DIR / rel
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8")
        if rel.endswith(".js"):
            findings = run_js_corpus_sast(source, str(path))
        else:
            findings = run_python_corpus_sast(source, str(path))
        for finding in findings:
            rule_id = finding.rule_id or ""
            if not rule_id.startswith(prefixes):
                continue
            key = (rel, rule_id)
            if key in seen:
                continue
            seen.add(key)
            critical_total += 1
            if finding.metadata.get("reachability_hook"):
                hooked += 1
    attach_pct = round(hooked / critical_total * 100, 1) if critical_total else 100.0
    return {
        "critical_findings": critical_total,
        "reachability_hook_attached": hooked,
        "attach_pct": attach_pct,
        "min_attach_pct": 80,
    }


def gate_ne1_report() -> dict[str, Any]:
    recall = gate_ne1_recall()
    fp = gate_ne1_fp_panel_summary()
    partner_fp = design_partner_fp_panel_summary()
    js = js_ts_corpus_recall()
    reach = critical_reachability_attach()
    taint = taint_corpus_coverage()
    return {
        "schema": "gate-ne1-certification/1.0",
        "gate_ne1_recall": recall,
        "fp_panel": fp,
        "design_partner_fp_panel": partner_fp,
        "js_ts_corpus": js,
        "reachability_attach": reach,
        "taint_coverage": taint,
        "gate_pass": (
            recall["recall_pct"] >= recall["min_recall_pct"]
            and fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]
            and partner_fp["fp_rate_pct"] <= partner_fp["max_fp_panel_pct"]
            and reach["attach_pct"] >= reach["min_attach_pct"]
            and (not js.get("compose_required") or js.get("status") == "native_pass")
        ),
    }
