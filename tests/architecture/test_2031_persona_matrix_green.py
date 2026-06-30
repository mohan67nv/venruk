"""
Y37 — 5-Persona × All Tiers Review Matrix (2031 RC).

The five personas from the product specification:
  1. Solo Developer         — Community tier
  2. Team Lead              — Team tier
  3. Security Engineer      — Business tier
  4. Engineering Executive  — Business/Enterprise tier
  5. Platform / SRE Lead    — Enterprise tier

For each persona × tier combination:
  - Verify correct composition strategy (static vs adaptive)
  - Verify accessible workspace modes
  - Verify accessible domains (tier domain matrix)
  - Verify intent classification for persona's typical query
  - Verify VDS badges/evidence contract for their AI output
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI

from venruk.platform.tier_gate import Tier, TenantConfig, TierFeatureGate
from venruk.platform.intent import UserIntentClassifier
from venruk.intelligence.augmentation import IntelligenceAugmentation
from venruk.intelligence.conversation import EngineeringAssistant
from venruk.workspace import create_workspace


# ── Test harness ──────────────────────────────────────────────────────────────

def _make_client(tmp_path: Path) -> TestClient:
    from venruk.dashboard.v1_routes import register_v1_routes
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    return TestClient(app, raise_server_exceptions=False)


def _tier_header(tier: Tier) -> dict[str, str]:
    return {"X-Venruk-Tier": tier.value}


# ── Persona 1: Solo Developer (Community tier) ────────────────────────────────

class TestPersonaSoloDeveloper:
    """Solo Developer on Community tier. Gets static composition, base modes only."""

    tier = Tier.COMMUNITY

    def test_composition_is_static(self) -> None:
        gate = TierFeatureGate()
        config = TenantConfig(tier=self.tier)
        assert gate.is_adaptive_composition(config) is False

    def test_sees_base_modes_only(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/modes", headers=_tier_header(self.tier))
        ids = {m["id"] for m in r.json()["modes"]}
        # Base modes available
        assert "engineering" in ids
        assert "security" in ids
        assert "executive" in ids
        # 2031 adaptive modes NOT available
        assert "provenance" not in ids
        assert "conversation" not in ids
        assert "threats" not in ids

    def test_blocked_from_org_domain(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/organization/health", headers=_tier_header(self.tier))
        assert r.status_code == 403

    def test_blocked_from_conversation(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.post(
            "/v1/api/conversation/ask",
            json={"question": "hello", "projection": {}},
            headers=_tier_header(self.tier),
        )
        assert r.status_code == 403

    def test_typical_intent_engineering(self) -> None:
        clf = UserIntentClassifier()
        intent = clf.classify(query="fix my findings", current_mode="engineering")
        assert intent.kind in {"triage", "remediate", "review", "investigate", "unknown"}

    def test_basic_intent_endpoint_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get(
            "/v1/api/workspace/intent",
            params={"query": "show critical findings", "mode": "engineering"},
            headers=_tier_header(self.tier),
        )
        assert r.status_code == 200


# ── Persona 2: Team Lead (Team tier) ─────────────────────────────────────────

class TestPersonaTeamLead:
    """Team Lead on Team tier. Gets static composition + memory + org + threats."""

    tier = Tier.TEAM

    def test_composition_is_static(self) -> None:
        gate = TierFeatureGate()
        config = TenantConfig(tier=self.tier)
        # Team tier: static (adaptive requires Business+)
        assert gate.is_adaptive_composition(config) is False

    def test_sees_team_modes(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/modes", headers=_tier_header(self.tier))
        ids = {m["id"] for m in r.json()["modes"]}
        assert "threats" in ids
        assert "memory" in ids
        assert "organization" in ids
        assert "policies" in ids
        # Business-only (provenance, remediation) still hidden
        assert "provenance" not in ids
        assert "remediation" not in ids

    def test_org_domain_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/organization/health", headers=_tier_header(self.tier))
        assert r.status_code == 200

    def test_memory_domain_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get(
            "/v1/api/memory/recall",
            params={"fingerprint": "fp-test", "category": "sqli"},
            headers=_tier_header(self.tier),
        )
        assert r.status_code == 200

    def test_blocked_from_prediction(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/predictions", headers=_tier_header(self.tier))
        assert r.status_code == 403

    def test_typical_intent_planning(self) -> None:
        clf = UserIntentClassifier()
        intent = clf.classify(query="sprint planning capacity roadmap next quarter")
        assert intent.kind in {"plan", "review", "monitor", "unknown"}

    def test_policies_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/policies", headers=_tier_header(self.tier))
        assert r.status_code == 200


# ── Persona 3: Security Engineer (Business tier) ──────────────────────────────

class TestPersonaSecurityEngineer:
    """Security Engineer on Business tier. Gets adaptive composition + all domains."""

    tier = Tier.BUSINESS

    def test_composition_is_adaptive(self) -> None:
        gate = TierFeatureGate()
        config = TenantConfig(tier=self.tier)
        assert gate.is_adaptive_composition(config) is True

    def test_sees_business_modes(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/modes", headers=_tier_header(self.tier))
        ids = {m["id"] for m in r.json()["modes"]}
        assert "provenance" in ids
        assert "remediation" in ids
        assert "threats" in ids

    def test_conversation_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.post(
            "/v1/api/conversation/ask",
            json={"question": "What are the critical findings?", "projection": {}},
            headers=_tier_header(self.tier),
        )
        assert r.status_code == 200

    def test_prediction_domain_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/predictions", headers=_tier_header(self.tier))
        assert r.status_code == 200

    def test_business_impact_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/business-impact", headers=_tier_header(self.tier))
        assert r.status_code == 200

    def test_typical_intent_security(self) -> None:
        clf = UserIntentClassifier()
        intent = clf.classify(query="investigate attack surface critical vulnerability")
        assert intent.kind in {"investigate", "triage", "review"}

    def test_evidence_gate_holds_for_security_augmentation(self, tmp_path: Path) -> None:
        root = tmp_path / "repo"
        root.mkdir()
        (root / "auth.py").write_text("x = 1\n")
        ws = create_workspace(root, persist=False, notify_runtime=False)
        aug = IntelligenceAugmentation()
        result = asyncio.run(aug.augment(ws))
        assert result.passes_evidence_gate()


# ── Persona 4: Engineering Executive (Business tier) ─────────────────────────

class TestPersonaEngineeringExecutive:
    """Engineering Executive on Business tier. Focused on exposure, ROI, trends."""

    tier = Tier.BUSINESS

    def test_business_impact_no_dollar_amounts(self, tmp_path: Path) -> None:
        from venruk.intelligence.business_impact import estimate_business_impact, ExposureLevel
        import dataclasses
        impact = estimate_business_impact("f-exec", severity="critical")
        # Verify exposure_level (not dollar amount)
        assert isinstance(impact.exposure_level, ExposureLevel)
        fields = {f.name for f in dataclasses.fields(type(impact))}
        assert "cost_usd" not in fields
        assert "dollar_impact" not in fields

    def test_typical_intent_executive(self) -> None:
        clf = UserIntentClassifier()
        intent = clf.classify(query="executive summary risk exposure board report")
        assert intent.kind in {"report", "monitor", "plan", "unknown"}

    def test_portfolio_exposure_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/business-impact", headers=_tier_header(self.tier))
        assert r.status_code == 200
        d = r.json()
        assert "portfolio_exposure" in d

    def test_adaptive_compose_for_executive(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get(
            "/v1/api/workspace/compose",
            params={"mode": "executive", "query": "board report risk"},
            headers=_tier_header(self.tier),
        )
        assert r.status_code == 200
        d = r.json()
        assert d["composition_strategy"] == "adaptive"


# ── Persona 5: Platform / SRE Lead (Enterprise tier) ─────────────────────────

class TestPersonaPlatformSRE:
    """Platform / SRE Lead on Enterprise tier. Full access, fleet mode, watch."""

    tier = Tier.ENTERPRISE

    def test_composition_is_adaptive(self) -> None:
        gate = TierFeatureGate()
        config = TenantConfig(tier=self.tier)
        assert gate.is_adaptive_composition(config) is True

    def test_all_domains_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        domains = [
            "/v1/api/organization/health",
            "/v1/api/workspace/predictions",
            "/v1/api/workspace/business-impact",
            "/v1/api/threats/alerts",
        ]
        for path in domains:
            r = client.get(path, headers=_tier_header(self.tier))
            assert r.status_code == 200, f"Enterprise must access {path}"

    def test_live_status_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/live-status", headers=_tier_header(self.tier))
        assert r.status_code == 200
        assert r.json()["watch_status"]["state"] == "idle"

    def test_typical_intent_monitoring(self) -> None:
        clf = UserIntentClassifier()
        intent = clf.classify(query="monitor fleet incidents alerts anomalies")
        assert intent.kind in {"monitor", "investigate", "triage", "unknown"}

    def test_ai_usage_tracking_accessible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/platform/ai-usage", headers=_tier_header(self.tier))
        assert r.status_code == 200

    def test_all_2031_modes_visible(self, tmp_path: Path) -> None:
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/modes", headers=_tier_header(self.tier))
        ids = {m["id"] for m in r.json()["modes"]}
        expected = {
            "engineering", "executive", "security", "fleet", "platform",
            "provenance", "remediation", "threats", "memory", "organization",
            "policies",
        }
        for mode in expected:
            assert mode in ids, f"Enterprise should see mode '{mode}'"


# ── Cross-persona invariants ──────────────────────────────────────────────────

class TestCrossPersonaInvariants:
    """Properties that must hold for ALL personas × ALL tiers."""

    ALL_TIERS = [Tier.COMMUNITY, Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE]

    @pytest.mark.parametrize("tier", ALL_TIERS)
    def test_intent_endpoint_accessible_all_tiers(self, tier: Tier, tmp_path: Path) -> None:
        """Intent classification is a core feature — accessible to ALL tiers."""
        client = _make_client(tmp_path)
        r = client.get(
            "/v1/api/workspace/intent",
            params={"query": "test", "mode": "engineering"},
            headers=_tier_header(tier),
        )
        assert r.status_code == 200

    @pytest.mark.parametrize("tier", ALL_TIERS)
    def test_modes_endpoint_accessible_all_tiers(self, tier: Tier, tmp_path: Path) -> None:
        """Mode registry is accessible to ALL tiers (response filters by tier)."""
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/modes", headers=_tier_header(tier))
        assert r.status_code == 200
        assert "engineering" in {m["id"] for m in r.json()["modes"]}

    @pytest.mark.parametrize("tier", ALL_TIERS)
    def test_live_status_accessible_all_tiers(self, tier: Tier, tmp_path: Path) -> None:
        """Live status is a platform-level endpoint — accessible to ALL tiers."""
        client = _make_client(tmp_path)
        r = client.get("/v1/api/workspace/live-status", headers=_tier_header(tier))
        assert r.status_code == 200

    @pytest.mark.parametrize("tier", ALL_TIERS)
    def test_requires_human_review_for_all_tiers(self, tier: Tier, tmp_path: Path) -> None:
        """Autonomous remediation requires human review on every tier."""
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        class Finding:
            id = f"f-cross-{tier.value}"; severity = "high"
            effort_band = "s"; confidence = "high"
            title = "Cross-tier test"; file_path = "x.py"

        engine = AutonomousRemediationEngine(tmp_path / tier.value)
        record = asyncio.run(engine.remediate(Finding()))
        assert record.requires_human_review is True

    def test_base_modes_superset_at_every_tier(self, tmp_path: Path) -> None:
        """Every tier must see at minimum the 9 base modes."""
        client = _make_client(tmp_path)
        base_modes = {
            "engineering", "executive", "security", "platform",
            "fleet", "repository", "compliance", "trends", "benchmarks",
        }
        for tier in self.ALL_TIERS:
            r = client.get("/v1/api/workspace/modes", headers=_tier_header(tier))
            ids = {m["id"] for m in r.json()["modes"]}
            for mode in base_modes:
                assert mode in ids, f"Base mode '{mode}' must be visible for tier {tier.value}"
