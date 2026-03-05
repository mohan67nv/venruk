"""
GA-7A GREEN contract tests — Engineering Intelligence Orchestrator.

Tests are grouped by concern:
  1. Package structure and exports
  2. OrchestratorConfig / IntelligenceSummary / PlatformVersions models
  3. OrchestratorMetrics
  4. OrchestratorDiagnostics / EngineStatus
  5. EngineeringIntelligenceOrchestrator — construction
  6. Lazy evaluation — each engine runs at most once
  7. Public API surface contracts
  8. analysis_complete()
  9. summary() completeness
 10. OrchestratorProvider convenience factory
 11. Error isolation
 12. Reserved API (search, ask)
 13. End-to-end integration
"""
from __future__ import annotations

import dataclasses
from datetime import UTC, datetime

import pytest

from venruk.intelligence.platform.models import (
    PLATFORM_VERSION,
    IntelligenceSummary,
    OrchestratorConfig,
    PlatformVersions,
)
from venruk.intelligence.platform.metrics import OrchestratorMetrics
from venruk.intelligence.platform.diagnostics import EngineStatus, OrchestratorDiagnostics
from venruk.intelligence.platform.orchestrator import EngineeringIntelligenceOrchestrator
from venruk.intelligence.platform.provider import OrchestratorProvider
from venruk.intelligence.platform import (
    PLATFORM_VERSION as _PVER,
    EngineeringIntelligenceOrchestrator as _EIO,
    OrchestratorConfig as _Cfg,
    IntelligenceSummary as _IS,
    OrchestratorMetrics as _OM,
    OrchestratorDiagnostics as _OD,
)


# ── Fixture helpers ────────────────────────────────────────────────────────────

def _make_scan(scan_id: str = "scan-ga7a", n_findings: int = 2):
    from datetime import datetime
    from venruk.core.models import (
        ConfidenceLevel, Finding, FindingCategory, Location,
        ScanResult, ScanMode, ScoreCard, Severity,
    )
    loc = Location(file_path="src/app.py", start_line=10, end_line=12)
    finding = Finding(
        id=f"{scan_id}-f001",
        title="SQL Injection",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=loc,
        rule_id="SEC-001",
        scanner="sast",
        owner="team-a",
        tags=["sql"],
    )
    return ScanResult(
        scan_id=scan_id,
        project_name="test-repo",
        scan_mode=ScanMode.FULL,
        files_scanned=20,
        lines_scanned=1000,
        duration_seconds=1.0,
        scanners_run=["sast"],
        scores=ScoreCard(security_score=70.0, overall_score=72.0),
        findings=[
            Finding(
                id=f"{scan_id}-f{i:03d}",
                title="SQL Injection",
                description="desc",
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                confidence=ConfidenceLevel.HIGH,
                location=loc,
                rule_id="SEC-001",
                scanner="sast",
                owner="team-a",
                tags=["sql"],
            )
            for i in range(n_findings)
        ],
        metadata={
            "attack_paths": {
                "schema_version": "attack_paths.v1",
                "entrypoints": [],
                "attack_paths": [],
                "finding_meta": {},
                "stats": {"entrypoints": 0, "attack_paths": 0, "findings_reachable": 0},
                "node_locations": {},
                "limits_hit": {},
                "finding_diagnostics": {},
                "analysis_complete": True,
            }
        },
        scan_completed_at=datetime(2026, 6, 25, tzinfo=UTC),
    )


def _make_context(scan_id: str = "scan-ga7a", n_findings: int = 2):
    from venruk.intelligence.context._context import IntelligenceContext
    return IntelligenceContext(
        scan_result=_make_scan(scan_id, n_findings),
        attack_paths_block=None,
        scan_manifest=None,
    )


def _orchestrator(scan_id: str = "scan-ga7a", n_findings: int = 2, **cfg_kw) -> EngineeringIntelligenceOrchestrator:
    ctx = _make_context(scan_id, n_findings=n_findings)
    return EngineeringIntelligenceOrchestrator(
        context=ctx,
        config=OrchestratorConfig(**cfg_kw),
    )


# ── 1. Package structure ───────────────────────────────────────────────────────

class TestPackageExports:
    def test_platform_version_matches(self):
        assert _PVER == "platform/1.0"

    def test_all_symbols_exported(self):
        assert _EIO is not None
        assert _Cfg is not None
        assert _IS is not None
        assert _OM is not None
        assert _OD is not None


# ── 2. Models ─────────────────────────────────────────────────────────────────

class TestOrchestratorConfig:
    def test_frozen(self):
        c = OrchestratorConfig()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            c.run_reasoning = False  # type: ignore[misc]

    def test_defaults(self):
        c = OrchestratorConfig()
        assert c.run_reasoning
        assert c.run_correlation
        assert c.run_evolution
        assert c.evolution_snapshots == ()

    def test_custom_flags(self):
        c = OrchestratorConfig(run_reasoning=False, run_correlation=False)
        assert not c.run_reasoning
        assert not c.run_correlation


class TestPlatformVersions:
    def test_frozen(self):
        v = PlatformVersions()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            v.platform_version = "x"  # type: ignore[misc]

    def test_platform_version(self):
        v = PlatformVersions()
        assert v.platform_version == PLATFORM_VERSION


class TestIntelligenceSummary:
    def test_frozen(self):
        s = IntelligenceSummary()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            s.analysis_complete = True  # type: ignore[misc]

    def test_health_score_str_na(self):
        assert IntelligenceSummary().health_score_str == "N/A"

    def test_health_score_str_with_value(self):
        s = IntelligenceSummary(repository_health_score=7.5, health_grade="B")
        assert "7.5" in s.health_score_str
        assert "B" in s.health_score_str

    def test_analysis_complete_defaults_false(self):
        assert not IntelligenceSummary().analysis_complete


# ── 3. OrchestratorMetrics ────────────────────────────────────────────────────

class TestOrchestratorMetrics:
    def test_frozen(self):
        m = OrchestratorMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.total_ms = 999.0  # type: ignore[misc]

    def test_compute_ms_is_sum(self):
        m = OrchestratorMetrics(
            query_engine_build_ms=10.0,
            repository_engine_ms=20.0,
            knowledge_engine_ms=15.0,
            reasoning_engine_ms=5.0,
            correlation_engine_ms=5.0,
            evolution_engine_ms=5.0,
        )
        assert m.compute_ms == pytest.approx(60.0)

    def test_defaults_zero(self):
        m = OrchestratorMetrics()
        assert m.total_ms == 0.0
        assert m.cache_hits == 0


# ── 4. OrchestratorDiagnostics / EngineStatus ─────────────────────────────────

class TestEngineStatus:
    def test_succeeded_when_ran_no_error(self):
        s = EngineStatus("knowledge_engine", ran=True)
        assert s.succeeded

    def test_not_succeeded_when_error(self):
        s = EngineStatus("knowledge_engine", ran=True, error="boom")
        assert not s.succeeded

    def test_status_label_ok(self):
        assert EngineStatus("x", ran=True).status_label == "ok"

    def test_status_label_error(self):
        assert EngineStatus("x", ran=True, error="e").status_label == "error"

    def test_status_label_skipped(self):
        assert EngineStatus("x", skipped=True).status_label == "skipped"

    def test_status_label_cached(self):
        assert EngineStatus("x", cached=True).status_label == "cached"


class TestOrchestratorDiagnostics:
    def test_frozen(self):
        d = OrchestratorDiagnostics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            d.trust_status = "ok"  # type: ignore[misc]

    def test_default_none_statuses_get_filled(self):
        d = OrchestratorDiagnostics()
        assert d.query_engine is not None
        assert d.reasoning_engine is not None

    def test_all_succeeded_no_runs(self):
        """Default OrchestratorDiagnostics has no runs — all_succeeded is False."""
        d = OrchestratorDiagnostics()
        assert not d.all_succeeded  # nothing has run yet

    def test_not_all_succeeded_when_error(self):
        bad = EngineStatus("knowledge_engine", ran=True, error="boom")
        d = OrchestratorDiagnostics(knowledge_engine=bad)
        assert not d.all_succeeded

    def test_engine_statuses_tuple_length(self):
        d = OrchestratorDiagnostics()
        assert len(d.engine_statuses) == 6


# ── 5. Orchestrator construction ──────────────────────────────────────────────

class TestOrchestratorConstruction:
    def test_instantiable(self):
        o = _orchestrator()
        assert o is not None

    def test_platform_version_constant(self):
        assert EngineeringIntelligenceOrchestrator.PLATFORM_VERSION == "platform/1.0"

    def test_no_engines_run_on_construction(self):
        ctx = _make_context()
        # Constructing must not trigger any engine
        import time
        t0 = time.monotonic()
        EngineeringIntelligenceOrchestrator(context=ctx)
        elapsed = (time.monotonic() - t0) * 1000
        assert elapsed < 200, f"construction took {elapsed:.0f}ms — possible eager execution"

    def test_custom_config_accepted(self):
        cfg = OrchestratorConfig(run_reasoning=False)
        ctx = _make_context()
        o = EngineeringIntelligenceOrchestrator(context=ctx, config=cfg)
        assert o is not None


# ── 6. Lazy evaluation ────────────────────────────────────────────────────────

class TestLazyEvaluation:
    def test_query_engine_runs_once(self):
        o = _orchestrator()
        rqe1 = o.query_engine()
        rqe2 = o.query_engine()
        assert rqe1 is rqe2  # exact same object

    def test_dna_runs_once(self):
        o = _orchestrator()
        d1 = o.repository_dna()
        d2 = o.repository_dna()
        assert d1 is d2

    def test_knowledge_runs_once(self):
        o = _orchestrator()
        k1 = o.knowledge()
        k2 = o.knowledge()
        assert k1 is k2

    def test_reasoning_runs_once(self):
        o = _orchestrator()
        r1 = o.reasoning()
        r2 = o.reasoning()
        assert r1 is r2

    def test_correlation_runs_once(self):
        o = _orchestrator()
        c1 = o.correlation()
        c2 = o.correlation()
        assert c1 is c2

    def test_evolution_runs_once(self):
        o = _orchestrator()
        e1 = o.evolution()
        e2 = o.evolution()
        assert e1 is e2

    def test_summary_runs_once(self):
        o = _orchestrator()
        s1 = o.summary()
        s2 = o.summary()
        assert s1 is s2

    def test_cache_hits_increment(self):
        o = _orchestrator()
        _ = o.query_engine()
        _ = o.query_engine()
        _ = o.query_engine()
        m = o.metrics()
        assert m.cache_hits >= 2  # at least 2 cache hits for repeated calls


# ── 7. Public API surface ──────────────────────────────────────────────────────

class TestPublicAPI:
    def test_query_engine_not_none(self):
        o = _orchestrator()
        assert o.query_engine() is not None

    def test_repository_dna_not_none(self):
        o = _orchestrator()
        assert o.repository_dna() is not None

    def test_knowledge_not_none(self):
        o = _orchestrator()
        assert o.knowledge() is not None

    def test_reasoning_not_none(self):
        o = _orchestrator()
        r = o.reasoning()
        assert r is not None

    def test_correlation_not_none(self):
        o = _orchestrator()
        c = o.correlation()
        assert c is not None

    def test_evolution_not_none_single_snap(self):
        o = _orchestrator()
        e = o.evolution()
        assert e is not None

    def test_decisions_is_tuple(self):
        o = _orchestrator()
        assert isinstance(o.decisions(), tuple)

    def test_initiatives_is_tuple(self):
        o = _orchestrator()
        assert isinstance(o.initiatives(), tuple)

    def test_repository_health_is_float(self):
        o = _orchestrator()
        h = o.repository_health()
        assert h is not None
        assert isinstance(h, float)

    def test_metrics_returns_metrics(self):
        o = _orchestrator()
        _ = o.summary()  # trigger engines
        m = o.metrics()
        assert isinstance(m, OrchestratorMetrics)
        assert m.total_ms >= 0

    def test_diagnostics_returns_diagnostics(self):
        o = _orchestrator()
        d = o.diagnostics()
        assert isinstance(d, OrchestratorDiagnostics)

    def test_diagnostics_versions_set(self):
        o = _orchestrator()
        _ = o.summary()
        d = o.diagnostics()
        assert d.platform_version == PLATFORM_VERSION
        assert d.knowledge_version != ""
        assert d.reasoning_version != ""


# ── 8. analysis_complete ──────────────────────────────────────────────────────

class TestAnalysisComplete:
    def test_complete_after_full_run(self):
        o = _orchestrator()
        _ = o.summary()
        assert o.analysis_complete()

    def test_reasoning_disabled_still_complete(self):
        o = _orchestrator(run_reasoning=False, run_correlation=False, run_evolution=False)
        _ = o.summary()
        assert o.analysis_complete()


# ── 9. summary() completeness ─────────────────────────────────────────────────

class TestSummary:
    def test_summary_scan_id(self):
        o = _orchestrator("scan-abc")
        s = o.summary()
        assert s.scan_id == "scan-abc"

    def test_summary_produced_at(self):
        o = _orchestrator()
        s = o.summary()
        assert s.produced_at is not None

    def test_summary_health_score(self):
        o = _orchestrator()
        s = o.summary()
        assert s.repository_health_score is not None

    def test_summary_health_grade(self):
        o = _orchestrator()
        s = o.summary()
        assert s.health_grade in ("A", "B", "C", "D", "F")

    def test_summary_finding_count(self):
        o = _orchestrator(n_findings=2)
        s = o.summary()
        assert s.finding_count == 2

    def test_summary_decision_count(self):
        o = _orchestrator()
        s = o.summary()
        assert s.decision_count is not None
        assert s.decision_count >= 0

    def test_summary_platform_versions_set(self):
        o = _orchestrator()
        s = o.summary()
        assert s.platform_versions is not None
        assert s.platform_versions.platform_version == PLATFORM_VERSION

    def test_summary_improving_trends(self):
        o = _orchestrator()
        s = o.summary()
        assert s.improving_trend_count is not None

    def test_summary_analysis_complete(self):
        o = _orchestrator()
        s = o.summary()
        assert isinstance(s.analysis_complete, bool)

    def test_summary_immutable(self):
        o = _orchestrator()
        s = o.summary()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            s.scan_id = "x"  # type: ignore[misc]


# ── 10. OrchestratorProvider ──────────────────────────────────────────────────

class TestOrchestratorProvider:
    def test_from_context_returns_orchestrator(self):
        ctx = _make_context()
        provider = OrchestratorProvider()
        o = provider.from_context(ctx)
        assert isinstance(o, EngineeringIntelligenceOrchestrator)

    def test_from_context_with_config(self):
        ctx = _make_context()
        cfg = OrchestratorConfig(run_evolution=False)
        o = OrchestratorProvider().from_context(ctx, config=cfg)
        assert o is not None

    def test_provider_orchestrator_is_functional(self):
        ctx = _make_context()
        o = OrchestratorProvider().from_context(ctx)
        assert o.repository_dna() is not None


# ── 11. Error isolation ───────────────────────────────────────────────────────

class TestErrorIsolation:
    def test_reasoning_disabled_skips_gracefully(self):
        o = _orchestrator(run_reasoning=False)
        assert o.reasoning() is None
        assert o.decisions() == ()

    def test_correlation_disabled_skips_gracefully(self):
        o = _orchestrator(run_correlation=False)
        assert o.correlation() is None
        assert o.initiatives() == ()

    def test_evolution_disabled_skips_gracefully(self):
        o = _orchestrator(run_evolution=False)
        assert o.evolution() is None

    def test_summary_still_produced_when_evolution_disabled(self):
        o = _orchestrator(run_evolution=False)
        s = o.summary()
        assert s is not None
        assert s.improving_trend_count is None  # not computed


# ── 12. Reserved API ──────────────────────────────────────────────────────────

class TestReservedAPI:
    def test_search_raises_not_implemented(self):
        o = _orchestrator()
        with pytest.raises(NotImplementedError):
            o.search("foo")

    def test_ask_raises_not_implemented(self):
        o = _orchestrator()
        with pytest.raises(NotImplementedError):
            o.ask("What is the health score?")


# ── 13. End-to-end integration ────────────────────────────────────────────────

class TestE2EOrchestrator:
    def test_full_pipeline_no_exceptions(self):
        """All engines run without errors on a minimal scan."""
        o = _orchestrator()
        s = o.summary()
        assert s.analysis_complete
        assert s.repository_health_score is not None
        assert s.decision_count is not None
        assert s.correlation_count is not None

    def test_metrics_engines_run_count(self):
        o = _orchestrator()
        _ = o.summary()
        m = o.metrics()
        # At least: query_engine, repository_engine, knowledge_engine,
        # reasoning_engine, correlation_engine, evolution_engine
        assert m.engines_run >= 5

    def test_diagnostics_after_full_run(self):
        o = _orchestrator()
        _ = o.summary()
        d = o.diagnostics()
        assert d.query_engine.ran
        assert d.knowledge_engine.ran
        assert d.reasoning_engine.ran
        assert d.correlation_engine.ran

    def test_evolution_with_prior_snapshots(self):
        """Pass prior snapshot to get a real evolution result."""
        from venruk.intelligence.evolution.diff import snapshot_from_platform
        from datetime import timedelta

        # Create a prior snapshot manually
        prior_snap = snapshot_from_platform(
            "scan-prior",
            datetime(2026, 1, 1, tzinfo=UTC),
            knowledge_version="knowledge/1.0",
        )
        ts = datetime(2026, 6, 25, tzinfo=UTC)
        ctx = _make_context("scan-current")
        o = EngineeringIntelligenceOrchestrator(
            context=ctx,
            config=OrchestratorConfig(
                evolution_snapshots=(prior_snap,),
                captured_at=ts,
            ),
        )
        evo = o.evolution()
        assert evo is not None
        assert evo.snapshot_count == 2  # prior + current
        assert len(evo.trends) > 0  # trends produced

    def test_summary_health_score_str(self):
        o = _orchestrator()
        s = o.summary()
        assert "/10" in s.health_score_str

    def test_repeated_full_runs_are_idempotent(self):
        """Two separate orchestrator instances on same context return same scan_id."""
        ctx = _make_context("scan-idem")
        o1 = EngineeringIntelligenceOrchestrator(context=ctx)
        o2 = EngineeringIntelligenceOrchestrator(context=ctx)
        s1 = o1.summary()
        s2 = o2.summary()
        assert s1.scan_id == s2.scan_id
        assert s1.repository_health_score == s2.repository_health_score
