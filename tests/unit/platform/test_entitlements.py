"""Entitlements manifest — parity with tiering spec v3."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from venruk.platform.entitlements import (
    adaptive_composition_tiers_from_manifest,
    get_tier_entitlements,
    load_manifest,
    tier_entitlements_table,
)
from venruk.platform.tier_gate import MANAGED_AI_OPS_MONTHLY, Tier


def test_manifest_loads() -> None:
    manifest = load_manifest()
    assert manifest["version"]
    assert manifest["trial_days"] == 21


def test_web_manifest_matches_python_source() -> None:
    root = Path(__file__).resolve().parents[3]
    py_manifest = json.loads((root / "src/venruk/platform/entitlements_manifest.json").read_text())
    web_manifest = json.loads(
        (root / "src/venruk/dashboard/web/src/lib/entitlements_manifest.json").read_text()
    )
    assert py_manifest == web_manifest


def test_free_tier_ai_quota() -> None:
    ent = get_tier_entitlements("free")
    assert ent.ai_ask_monthly == 150
    assert ent.venruk_ai is False
    assert ent.org_learning_scope == "repo"


def test_pro_adaptive_and_ai() -> None:
    ent = get_tier_entitlements("pro")
    assert ent.adaptive_composition is True
    assert ent.ai_ask_monthly == 1000
    assert ent.venruk_ai is True


def test_managed_ai_ops_synced_to_tier_gate() -> None:
    for tier in Tier:
        ent = tier_entitlements_table().get(tier.value)
        if ent is None:
            continue
        assert MANAGED_AI_OPS_MONTHLY[tier] == ent.ai_ask_monthly


def test_adaptive_includes_pro() -> None:
    adaptive = adaptive_composition_tiers_from_manifest()
    assert "pro" in adaptive
    assert "free" not in adaptive


def test_pricing_launch_minimums() -> None:
    pricing = load_manifest()["pricing"]
    assert pricing["pro_monthly_usd"] == 25
    assert pricing["pro_annual_usd_per_month"] == 19
    assert pricing["founding_dev_usd_per_month"] == 12
