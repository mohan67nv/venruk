"""NE-4 — CC-AI-* rules and AI trust corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rule_context import build_context
from venruk.scanners.sast.rules.ai_trust import ai_rule_ids, check_ai_trust
from venruk.scanners.sast.corpus_runner import rule_ids_for_source
from tests.benchmark.scanner.metrics import ai_corpus_recall, ai_fp_panel_summary

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
AI_MANIFEST = Path("tests/benchmark/scanner/ai_manifest.json")


def _ai_rules(sample: str) -> set[str]:
    path = CORPUS / sample
    source = path.read_text(encoding="utf-8")
    parser = PythonAstParser()
    root = parser.parse(source, str(path))
    ctx = build_context(root.raw_node)
    return {f.rule_id for f in check_ai_trust(root, str(path), "test", ctx)}


def test_ai_rule_count_at_least_ten() -> None:
    assert len(ai_rule_ids()) >= 10


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("agent_vulnerable/llm_to_subprocess.py", "CC-AI-001"),
        ("agent_vulnerable/llm_to_eval.py", "CC-AI-002"),
        ("agent_vulnerable/llm_to_sql.py", "CC-AI-003"),
        ("agent_vulnerable/auto_approve_tool.py", "CC-AI-004"),
        ("agent_vulnerable/mcp_no_approval.py", "CC-AI-005"),
        ("agent_vulnerable/fail_open_tool_handler.py", "CC-AI-006"),
        ("agent_vulnerable/render_llm_unsafe.py", "CC-AI-007"),
        ("agent_vulnerable/fstring_system_prompt.py", "CC-AI-008"),
        ("agent_vulnerable/concat_system_prompt.py", "CC-AI-009"),
        ("agent_vulnerable/jinja_llm_output.py", "CC-AI-010"),
    ],
)
def test_ai_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = _ai_rules(sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_ai_corpus_recall_meets_ne4_gate() -> None:
    report = ai_corpus_recall()
    assert report["samples"] >= 15
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_ai_fp_panel_quiet() -> None:
    fp = ai_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(AI_MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_ai_manifest_samples(file_name: str) -> None:
    manifest = json.loads(AI_MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_source(path.read_text(encoding="utf-8"), str(path))
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        ai_hits = {r for r in found if r.startswith("CC-AI")}
        assert not ai_hits
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
