#!/usr/bin/env python3
"""Merge domain manifests into manifest.json v6 + gate_ne1_manifest.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS = ROOT / "vulnerable_samples"
DOMAIN_MANIFESTS = (
    ROOT / "manifest.json",
    ROOT / "auth_manifest.json",
    ROOT / "api_manifest.json",
    ROOT / "ai_manifest.json",
    ROOT / "privacy_manifest.json",
    ROOT / "logic_manifest.json",
    ROOT / "infra_manifest.json",
)
JS_MANIFEST = ROOT / "js_manifest.json"


def _merge_entries() -> tuple[list[dict], list[str]]:
    entries: list[dict] = []
    seen: set[tuple[str, tuple[str, ...]]] = set()
    fp_panel: list[str] = []
    fp_seen: set[str] = set()

    for path in DOMAIN_MANIFESTS:
        if not path.is_file():
            continue
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for name in manifest.get("fp_panel") or []:
            if name not in fp_seen:
                fp_seen.add(name)
                fp_panel.append(name)
        for sample in manifest.get("samples", []):
            key = (sample["file"], tuple(sample.get("expected_rule_ids", [])))
            if key in seen:
                continue
            seen.add(key)
            entries.append(dict(sample))

    if JS_MANIFEST.is_file():
        js = json.loads(JS_MANIFEST.read_text(encoding="utf-8"))
        for name in js.get("fp_panel") or []:
            if name not in fp_seen:
                fp_seen.add(name)
                fp_panel.append(name)
        for sample in js.get("samples", []):
            key = (sample["file"], tuple(sample.get("expected_rule_ids", [])))
            if key in seen:
                continue
            seen.add(key)
            entries.append(dict(sample))

    return entries, fp_panel


def main() -> None:
    samples, fp_panel = _merge_entries()
    missing = [s["file"] for s in samples if not (CORPUS / s["file"]).is_file()]
    if missing:
        raise SystemExit(f"Missing corpus files: {missing[:5]}")

    v6 = {
        "version": 6,
        "description": "Unified OWASP corpus v6 — NE-7 GATE-NE1 (recall ≥90%)",
        "harness": "v2",
        "min_recall_pct": 90,
        "max_fp_panel_pct": 15,
        "fp_panel": fp_panel,
        "samples": samples,
    }
    (ROOT / "manifest.json").write_text(json.dumps(v6, indent=2) + "\n", encoding="utf-8")

    gate = {
        "version": 1,
        "description": "GATE-NE1 certification corpus — unified native engine benchmark",
        "min_recall_pct": 90,
        "max_fp_panel_pct": 15,
        "corpus_root": "vulnerable_samples",
        "fp_panel": fp_panel,
        "design_partner_fp_panel": [
            "safe_static_log.py",
            "auth_idor/safe_flask_get_with_auth.py",
            "agent_vulnerable/safe_grounded_prompt.py",
        ],
        "samples": samples,
    }
    gate_path = ROOT / "gate_ne1_manifest.json"
    gate_path.write_text(json.dumps(gate, indent=2) + "\n", encoding="utf-8")

    vuln = [s for s in samples if not s.get("fp_safe")]
    print(f"manifest v6: {len(vuln)} vulnerable, {len(fp_panel)} fp panel entries")


if __name__ == "__main__":
    main()
