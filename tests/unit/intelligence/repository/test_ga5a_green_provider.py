"""GA-5A GREEN tests — RepositoryIntelligenceProvider + RepositoryIntelligenceContext."""
from __future__ import annotations
import dataclasses
import pytest
from unittest.mock import MagicMock, patch
from venruk.intelligence.repository.context import (
    RepositoryIntelligenceContext,
    RepositoryIntelligenceProvider,
)
from venruk.intelligence.repository.models import (
    RepositoryIntelligenceResult, RepositoryMetrics,
)
from venruk.intelligence.repository.registry import CapabilityRegistry


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fake_intel_context(scan_id="scan-test"):
    ctx = MagicMock()
    ctx.scan_id = scan_id
    ctx.findings = [object()]
    ctx.has_attack_paths = False
    ctx.analysis_complete = True
    ctx.grade = "A"
    ctx.store_backend = "filesystem"
    return ctx


def _empty_result(scan_id="scan-test"):
    from venruk.intelligence.repository.models import RepositoryMetrics
    return RepositoryIntelligenceResult(
        scan_id=scan_id,
        repository_metrics=RepositoryMetrics(capabilities_run=0),
    )


# ── RepositoryIntelligenceContext tests ───────────────────────────────────────

class TestRepositoryIntelligenceContext:
    def _ctx(self, **kw):
        defaults = dict(
            result=_empty_result(),
            intelligence_context=_fake_intel_context(),
            scan_id="scan-test",
        )
        defaults.update(kw)
        return RepositoryIntelligenceContext(**defaults)

    def test_frozen(self):
        ctx = self._ctx()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ctx.scan_id = "changed"

    def test_scan_id(self):
        ctx = self._ctx(scan_id="scan-xyz")
        assert ctx.scan_id == "scan-xyz"

    def test_observations_delegated(self):
        ctx = self._ctx()
        assert ctx.observations == ()

    def test_patterns_delegated(self):
        ctx = self._ctx()
        assert ctx.patterns == ()

    def test_insights_delegated(self):
        ctx = self._ctx()
        assert ctx.insights == ()

    def test_recommendations_delegated(self):
        ctx = self._ctx()
        assert ctx.recommendations == ()

    def test_metrics_delegated(self):
        ctx = self._ctx()
        assert ctx.metrics is not None

    def test_is_empty_true(self):
        ctx = self._ctx()
        assert ctx.is_empty is True

    def test_intelligence_context_accessible(self):
        intel_ctx = _fake_intel_context()
        ctx = self._ctx(intelligence_context=intel_ctx)
        assert ctx.intelligence_context is intel_ctx

    def test_capabilities_run_default(self):
        ctx = self._ctx()
        assert ctx.capabilities_run == 0

    def test_engine_version(self):
        ctx = self._ctx()
        assert "repository-intelligence" in ctx.engine_version


# ── RepositoryIntelligenceProvider tests ─────────────────────────────────────

class TestRepositoryIntelligenceProvider:
    def test_build_returns_context(self):
        intel_ctx = _fake_intel_context()
        with patch("venruk.intelligence.query.engine.RepositoryQueryEngine") as MockQE, \
             patch("venruk.intelligence.repository.engine.RepositoryIntelligenceEngine") as MockEngine, \
             patch("venruk.intelligence.repository.knowledge.RepositoryKnowledge") as MockKnowledge:
            mock_knowledge = MockKnowledge.return_value
            mock_knowledge.scan_id = "scan-test"
            mock_knowledge.total_findings = 1
            mock_knowledge.risk_summary.return_value = MagicMock(
                total_findings=1, reachable_findings=0, mean_risk_score=3.0,
                analysis_complete=True,
            )
            mock_knowledge.has_findings = True
            mock_result = _empty_result()
            MockEngine.return_value.run.return_value = mock_result

            provider = RepositoryIntelligenceProvider(intel_ctx)
            ctx = provider.build()

        assert isinstance(ctx, RepositoryIntelligenceContext)

    def test_build_uses_provided_registry(self):
        intel_ctx = _fake_intel_context()
        registry = CapabilityRegistry()

        with patch("venruk.intelligence.query.engine.RepositoryQueryEngine"), \
             patch("venruk.intelligence.repository.engine.RepositoryIntelligenceEngine") as MockEngine, \
             patch("venruk.intelligence.repository.knowledge.RepositoryKnowledge") as MockKnowledge:
            mock_knowledge = MockKnowledge.return_value
            mock_knowledge.scan_id = "scan-test"
            mock_knowledge.total_findings = 0
            mock_knowledge.risk_summary.return_value = MagicMock(
                total_findings=0, reachable_findings=0, mean_risk_score=0.0,
                analysis_complete=True,
            )
            mock_result = _empty_result()
            MockEngine.return_value.run.return_value = mock_result

            provider = RepositoryIntelligenceProvider(intel_ctx, registry=registry)
            ctx = provider.build()

        assert isinstance(ctx, RepositoryIntelligenceContext)

    def test_build_accepts_trust_params(self):
        intel_ctx = _fake_intel_context()
        identity = {"user": "test"}
        audit = MagicMock()

        with patch("venruk.intelligence.query.engine.RepositoryQueryEngine"), \
             patch("venruk.intelligence.repository.engine.RepositoryIntelligenceEngine") as MockEngine, \
             patch("venruk.intelligence.repository.knowledge.RepositoryKnowledge") as MockKnowledge:
            mock_knowledge = MockKnowledge.return_value
            mock_knowledge.scan_id = "scan-test"
            mock_knowledge.total_findings = 0
            mock_knowledge.risk_summary.return_value = MagicMock(
                total_findings=0, reachable_findings=0, mean_risk_score=0.0,
                analysis_complete=True,
            )
            mock_result = _empty_result()
            MockEngine.return_value.run.return_value = mock_result

            provider = RepositoryIntelligenceProvider(
                intel_ctx, identity_context=identity, audit_emitter=audit
            )
            ctx = provider.build()

        assert isinstance(ctx, RepositoryIntelligenceContext)

    def test_provider_default_empty_registry(self):
        intel_ctx = _fake_intel_context()
        with patch("venruk.intelligence.query.engine.RepositoryQueryEngine"), \
             patch("venruk.intelligence.repository.engine.RepositoryIntelligenceEngine") as MockEngine, \
             patch("venruk.intelligence.repository.knowledge.RepositoryKnowledge") as MockKnowledge:
            mock_knowledge = MockKnowledge.return_value
            mock_knowledge.scan_id = "scan-test"
            mock_knowledge.total_findings = 0
            mock_knowledge.risk_summary.return_value = MagicMock(
                total_findings=0, reachable_findings=0, mean_risk_score=0.0,
                analysis_complete=True,
            )
            mock_result = _empty_result()
            MockEngine.return_value.run.return_value = mock_result

            provider = RepositoryIntelligenceProvider(intel_ctx)
            ctx = provider.build()

        assert isinstance(ctx, RepositoryIntelligenceContext)
