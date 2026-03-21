"""GA-8D GREEN — Organization Intelligence Platform contract tests."""
from __future__ import annotations
import pytest
from datetime import datetime, UTC

from venruk.platform import PlatformResult
from venruk.fabric.health import OrganizationHealthEngine, OrganizationHealth, HealthDimension
from venruk.fabric.portfolio import EngineeringPortfolioEngine, PortfolioSummary
from venruk.fabric.search import OrganizationSearchEngine, OrganizationSearchResult
from venruk.fabric.risk import OrganizationRiskEngine, OrganizationRiskSummary, OrganizationMetrics, OrganizationDiagnostics


def _full_fabric():
    """Build a fabric with 3 repos and AuthService duplicated."""
    from venruk.fabric.fabric import EngineeringIntelligenceFabric
    from venruk.fabric import FabricConfig
    from venruk.fabric.descriptor import RepositoryDescriptor
    from venruk.intelligence.memory.memory import RepositoryMemory
    from venruk.intelligence.memory.store import InMemoryStore
    from venruk.intelligence.memory.identity import StableEntityIdentity
    f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
    specs = [
        ("r1", "Auth Service", "payments", "auth-team", ("python",), ("django",)),
        ("r2", "Payment Gateway", "payments", "payments-team", ("python",), ("fastapi",)),
        ("r3", "Frontend App", "frontend", "frontend-team", ("typescript",), ("react",)),
    ]
    for rid, name, domain, team, langs, fws in specs:
        f.register_repository(RepositoryDescriptor.build(
            rid, name, owner=team, domain=domain, team=team,
            languages=langs, frameworks=fws, status="active",
        ))
        mem = RepositoryMemory(rid, InMemoryStore())
        for ename in ["AuthService", f"Svc_{rid}"]:
            ident = StableEntityIdentity.build("module", ename)
            mem._graph.add_node(ident, f"s{rid}", datetime.now(UTC))
            mem._index.add_node(mem._graph.node(ident.canonical_id))
        f.notify_scan_complete(rid, f"scan-{rid}", memory=mem)
    return f


# ══════════════════════════════════════════════════════════════════════════════
# Health Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationHealth:
    def test_health_inherits_platform_result(self):
        f = _full_fabric()
        h = f.organization_health_report()
        assert isinstance(h, PlatformResult)

    def test_health_is_frozen(self):
        f = _full_fabric()
        h = f.organization_health_report()
        with pytest.raises(Exception):
            h.overall_score = 99.0

    def test_health_has_dimensions(self):
        f = _full_fabric()
        h = f.organization_health_report()
        assert len(h.dimensions) >= 4

    def test_health_overall_score_normalized(self):
        f = _full_fabric()
        h = f.organization_health_report()
        assert 0.0 <= h.overall_score <= 10.0

    def test_health_label_set(self):
        f = _full_fabric()
        h = f.organization_health_report()
        assert h.overall_label in ("excellent", "good", "fair", "poor", "unknown")

    def test_dimension_frozen(self):
        d = HealthDimension.build("test", 8.0)
        with pytest.raises(Exception):
            d.score = 0.0

    def test_dimension_labels(self):
        assert HealthDimension.build("d", 9.0).label == "excellent"
        assert HealthDimension.build("d", 7.0).label == "good"
        assert HealthDimension.build("d", 5.0).label == "fair"
        assert HealthDimension.build("d", 2.0).label == "poor"
        assert HealthDimension.build("d", 0.0).label == "unknown"

    def test_health_counts_repos(self):
        f = _full_fabric()
        h = f.organization_health_report()
        assert h.active_repos == 3
        assert h.total_repos == 3


# ══════════════════════════════════════════════════════════════════════════════
# Portfolio Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestPortfolio:
    def test_portfolio_inherits_platform_result(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        assert isinstance(p, PlatformResult)

    def test_portfolio_is_frozen(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        with pytest.raises(Exception):
            p.total_repos = 0

    def test_portfolio_counts_repos(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        assert p.total_repos == 3
        assert p.active_repos == 3

    def test_portfolio_has_domains(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        domain_names = {d.domain for d in p.domains}
        assert "payments" in domain_names
        assert "frontend" in domain_names

    def test_portfolio_has_technology(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        assert "python" in p.technology.languages
        assert "typescript" in p.technology.languages

    def test_portfolio_unique_teams(self):
        f = _full_fabric()
        p = f.organization_portfolio()
        assert p.unique_teams == 3


# ══════════════════════════════════════════════════════════════════════════════
# Search Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationSearch:
    def test_search_inherits_platform_result(self):
        f = _full_fabric()
        r = f.organization_search("auth")
        assert isinstance(r, PlatformResult)

    def test_search_is_frozen(self):
        f = _full_fabric()
        r = f.organization_search("auth")
        with pytest.raises(Exception):
            r.query = "changed"

    def test_search_finds_repos_by_name(self):
        f = _full_fabric()
        r = f.organization_search("auth")
        repo_hits = [h for h in r.hits if h.hit_type == "repository"]
        assert len(repo_hits) >= 1

    def test_search_finds_entities(self):
        f = _full_fabric()
        r = f.organization_search("authservice")
        entity_hits = [h for h in r.hits if h.hit_type == "entity"]
        assert len(entity_hits) >= 1

    def test_search_empty_query_finds_repos(self):
        f = _full_fabric()
        r = f.organization_search("payment")
        assert r.total_results >= 1

    def test_search_domain_filter(self):
        f = _full_fabric()
        r = f.organization_search("", filters={"domain": "payments"})
        assert all(
            h.hit_type != "repository" or "payments" in h.description
            for h in r.hits
        )

    def test_search_empty_result(self):
        f = _full_fabric()
        r = f.organization_search("this_definitely_doesnt_exist_xyz_abc")
        assert r.is_empty


# ══════════════════════════════════════════════════════════════════════════════
# Risk Engine
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationRisk:
    def test_risk_summary_inherits_platform_result(self):
        f = _full_fabric()
        risks = f.organization_risks()
        assert isinstance(risks, PlatformResult)

    def test_risk_summary_is_frozen(self):
        f = _full_fabric()
        risks = f.organization_risks()
        with pytest.raises(Exception):
            risks.total_risks = 0

    def test_risk_summary_counts(self):
        f = _full_fabric()
        risks = f.organization_risks()
        assert risks.total_risks == risks.critical_risks + risks.high_risks + risks.medium_risks + risks.low_risks

    def test_duplication_decisions_become_risks(self):
        f = _full_fabric()
        risks = f.organization_risks()
        dup_risks = [r for r in risks.risks if r.risk_type == "consolidation"]
        assert len(dup_risks) >= 1  # AuthService in all 3 repos


# ══════════════════════════════════════════════════════════════════════════════
# Dashboard
# ══════════════════════════════════════════════════════════════════════════════

class TestDashboard:
    def test_dashboard_has_health(self):
        f = _full_fabric()
        d = f.organization_dashboard()
        assert "health" in d
        assert "overall_score" in d["health"]

    def test_dashboard_has_portfolio(self):
        f = _full_fabric()
        d = f.organization_dashboard()
        assert "portfolio" in d
        assert d["portfolio"]["total_repos"] == 3

    def test_dashboard_has_risks(self):
        f = _full_fabric()
        d = f.organization_dashboard()
        assert "risks" in d
        assert "total" in d["risks"]

    def test_dashboard_has_decisions(self):
        f = _full_fabric()
        d = f.organization_dashboard()
        assert "decisions" in d


# ══════════════════════════════════════════════════════════════════════════════
# Metrics & Diagnostics
# ══════════════════════════════════════════════════════════════════════════════

class TestMetricsDiagnostics:
    def test_org_metrics_inherits_platform_metrics(self):
        from venruk.platform import PlatformMetrics
        assert issubclass(OrganizationMetrics, PlatformMetrics)

    def test_org_diagnostics_inherits_platform_diagnostics(self):
        from venruk.platform import PlatformDiagnostics
        assert issubclass(OrganizationDiagnostics, PlatformDiagnostics)

    def test_diagnostics_healthy_default(self):
        f = _full_fabric()
        d = f.organization_diagnostics()
        assert d.is_healthy
        assert d.registry_available

    def test_metrics_total_repos(self):
        f = _full_fabric()
        m = f.organization_metrics()
        assert m.total_repos == 3
        assert m.active_repos == 3