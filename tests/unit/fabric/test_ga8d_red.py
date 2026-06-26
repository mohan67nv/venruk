"""GA-8D RED — Organization Intelligence Platform characterization tests."""
from __future__ import annotations
import pytest


class TestRed_8D_R1_HealthEngine:
    def test_health_engine_importable(self):
        try:
            from venruk.fabric.health import OrganizationHealthEngine
        except ImportError:
            pytest.fail("8D-R1: OrganizationHealthEngine missing")

    def test_org_health_importable(self):
        try:
            from venruk.fabric.health import OrganizationHealth
        except ImportError:
            pytest.fail("8D-R1: OrganizationHealth missing")

    def test_health_is_platform_result(self):
        from venruk.fabric.health import OrganizationHealth
        from venruk.platform import PlatformResult
        assert issubclass(OrganizationHealth, PlatformResult)

    def test_health_engine_has_compute(self):
        from venruk.fabric.health import OrganizationHealthEngine
        assert hasattr(OrganizationHealthEngine(), "compute")


class TestRed_8D_R2_Portfolio:
    def test_portfolio_engine_importable(self):
        try:
            from venruk.fabric.portfolio import EngineeringPortfolioEngine
        except ImportError:
            pytest.fail("8D-R2: EngineeringPortfolioEngine missing")

    def test_portfolio_summary_importable(self):
        try:
            from venruk.fabric.portfolio import PortfolioSummary
        except ImportError:
            pytest.fail("8D-R2: PortfolioSummary missing")

    def test_portfolio_summary_is_platform_result(self):
        from venruk.fabric.portfolio import PortfolioSummary
        from venruk.platform import PlatformResult
        assert issubclass(PortfolioSummary, PlatformResult)


class TestRed_8D_R3_Search:
    def test_search_engine_importable(self):
        try:
            from venruk.fabric.search import OrganizationSearchEngine
        except ImportError:
            pytest.fail("8D-R3: OrganizationSearchEngine missing")

    def test_search_result_importable(self):
        try:
            from venruk.fabric.search import OrganizationSearchResult
        except ImportError:
            pytest.fail("8D-R3: OrganizationSearchResult missing")

    def test_search_result_is_platform_result(self):
        from venruk.fabric.search import OrganizationSearchResult
        from venruk.platform import PlatformResult
        assert issubclass(OrganizationSearchResult, PlatformResult)


class TestRed_8D_R4_Risk:
    def test_risk_engine_importable(self):
        try:
            from venruk.fabric.risk import OrganizationRiskEngine
        except ImportError:
            pytest.fail("8D-R4: OrganizationRiskEngine missing")

    def test_risk_summary_importable(self):
        try:
            from venruk.fabric.risk import OrganizationRiskSummary
        except ImportError:
            pytest.fail("8D-R4: OrganizationRiskSummary missing")

    def test_risk_summary_is_platform_result(self):
        from venruk.fabric.risk import OrganizationRiskSummary
        from venruk.platform import PlatformResult
        assert issubclass(OrganizationRiskSummary, PlatformResult)


class TestRed_8D_R5_FabricAPI:
    def _fabric(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        return EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))

    def test_has_organization_health(self):
        assert hasattr(self._fabric(), "organization_health_report")

    def test_has_organization_portfolio(self):
        assert hasattr(self._fabric(), "organization_portfolio")

    def test_has_organization_risks(self):
        assert hasattr(self._fabric(), "organization_risks")

    def test_has_organization_dashboard(self):
        assert hasattr(self._fabric(), "organization_dashboard")

    def test_has_organization_search_api(self):
        assert hasattr(self._fabric(), "organization_search")