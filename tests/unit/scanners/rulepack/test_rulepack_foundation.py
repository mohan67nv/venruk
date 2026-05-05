"""Unit tests — Rule pack foundation (Sprint P5-2)."""
from __future__ import annotations

import time

import pytest

from venruk.core.models import ScanContext
from venruk.scanners.rulepack import (
    RulePackExecutor,
    RulePackLoader,
    get_rulepack_registry,
    reset_rulepack_registry,
    validate_pack,
)
from venruk.scanners.rulepack.models import RuleCategory, RuleDefinition, RuleMetadata, RulePackManifest, RuleSeverity
from venruk.scanners.rulepack.packs import load_builtin_packs


@pytest.fixture(autouse=True)
def _clean_registry() -> None:
    reset_rulepack_registry()
    yield
    reset_rulepack_registry()


def test_builtin_packs_load_and_validate() -> None:
    registry = get_rulepack_registry()
    load_builtin_packs(registry)
    assert len(registry.pack_ids) == 8
    assert registry.total_rules == 18
    for pack_id in registry.pack_ids:
        manifest = registry.get_pack(pack_id)
        rules = registry.get_rules(pack_id)
        assert validate_pack(manifest, rules) == []


def test_rule_trust_metadata_present() -> None:
    registry = get_rulepack_registry()
    load_builtin_packs(registry)
    rules = registry.get_rules("pack-v2-python")
    assert rules
    trust = rules[0].metadata.trust
    assert trust is not None
    assert trust.content_hash
    assert trust.provenance.engine_name == "rulepack"
    assert trust.scope.value == "repository"


def test_rulepack_loader_latency_budget() -> None:
    loader = RulePackLoader()
    start = time.perf_counter()
    loader.discover_and_load()
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert loader.registry.total_rules == 18
    assert elapsed_ms < 500, f"Rule load took {elapsed_ms:.1f}ms (budget 500ms)"


def test_rulepack_executor_finds_eval(tmp_path) -> None:
    py_file = tmp_path / "bad.py"
    py_file.write_text("result = eval(user_input)\n")
    manifest_path = tmp_path
    from venruk.core.models import ProjectManifest

    manifest = ProjectManifest(
        root_path=str(tmp_path),
        source_files=["bad.py"],
        languages=["python"],
    )
    context = ScanContext(manifest=manifest, config=None)
    findings = RulePackExecutor().execute(context)
    rule_ids = {f.rule_id for f in findings}
    assert "CC-PY2-001" in rule_ids


def test_rules_for_language_index() -> None:
    registry = get_rulepack_registry()
    load_builtin_packs(registry)
    py_rules = registry.rules_for_language("python")
    assert len(py_rules) == 3
    js_rules = registry.rules_for_language("typescript")
    assert len(js_rules) == 3


def test_duplicate_rule_id_rejected() -> None:
    registry = get_rulepack_registry()
    meta = RuleMetadata(
        rule_id="CC-TEST-001",
        title="t",
        description="d",
        category=RuleCategory.QUALITY,
        severity=RuleSeverity.LOW,
        languages=("python",),
    )

    def noop(_ctx, _fp, _content):
        return []

    rules = [
        RuleDefinition(metadata=meta, execute=noop),
        RuleDefinition(metadata=meta, execute=noop),
    ]
    manifest = RulePackManifest(
        pack_id="pack-test",
        name="Test",
        version="1.0.0",
        description="d",
        languages=("python",),
        rule_count=2,
    )
    with pytest.raises(ValueError, match="Duplicate rule_id"):
        registry.register(manifest, rules)
