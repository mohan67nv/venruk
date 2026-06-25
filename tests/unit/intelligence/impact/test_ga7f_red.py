"""GA-7F Engineering Impact Platform — RED characterization tests."""
from __future__ import annotations
import pytest


class TestRed_7F_R1_Package:
    def test_importable(self):
        try: import venruk.intelligence.impact  # noqa
        except ImportError: pytest.fail("7F-R1a")
    def test_version(self):
        try: from venruk.intelligence.impact.impact_models import IMPACT_VERSION  # noqa
        except ImportError: pytest.fail("7F-R1b")


class TestRed_7F_R2_Models:
    def test_impact_analysis_frozen(self):
        try:
            from venruk.intelligence.impact.impact_models import ImpactAnalysis
            assert ImpactAnalysis.__dataclass_params__.frozen
        except ImportError: pytest.fail("7F-R2")
    def test_blast_radius_frozen(self):
        try:
            from venruk.intelligence.impact.impact_models import BlastRadius
            assert BlastRadius.__dataclass_params__.frozen
        except ImportError: pytest.fail("7F-R2b")
    def test_simulation_result_frozen(self):
        try:
            from venruk.intelligence.impact.impact_models import SimulationResult
            assert SimulationResult.__dataclass_params__.frozen
        except ImportError: pytest.fail("7F-R2c")


class TestRed_7F_R3_Engine:
    def test_impact_engine(self):
        try: from venruk.intelligence.impact.engine import ImpactPlatform  # noqa
        except ImportError: pytest.fail("7F-R3")
    def test_has_impact(self):
        try:
            from venruk.intelligence.impact.engine import ImpactPlatform
            assert hasattr(ImpactPlatform, "impact")
        except ImportError: pytest.fail("7F-R3b")


class TestRed_7F_R4_Simulation:
    def test_simulation_engine(self):
        try: from venruk.intelligence.impact.simulation import SimulationEngine  # noqa
        except ImportError: pytest.fail("7F-R4")


class TestRed_7F_R5_Exports:
    def test_exports(self):
        try:
            from venruk.intelligence.impact import (
                IMPACT_VERSION, ImpactAnalysis, BlastRadius, SimulationResult,
                ImpactPlatform, SimulationEngine,
            )  # noqa
        except ImportError: pytest.fail("7F-R5")