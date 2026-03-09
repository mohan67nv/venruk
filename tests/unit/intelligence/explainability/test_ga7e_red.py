"""GA-7E Engineering Explainability — RED characterization tests."""
from __future__ import annotations
import pytest


class TestRed_7E_R1_Package:
    def test_package_importable(self):
        try: import venruk.intelligence.explainability  # noqa
        except ImportError: pytest.fail("7E-R1a")

    def test_version_exists(self):
        try: from venruk.intelligence.explainability.explainability_models import EXPLAINABILITY_VERSION  # noqa
        except ImportError: pytest.fail("7E-R1b")


class TestRed_7E_R2_Models:
    def test_explainability_record_frozen(self):
        try:
            from venruk.intelligence.explainability.explainability_models import ExplainabilityRecord
            assert ExplainabilityRecord.__dataclass_params__.frozen
        except ImportError: pytest.fail("7E-R2a")

    def test_evidence_graph_node_frozen(self):
        try:
            from venruk.intelligence.explainability.evidence_graph import EvidenceGraphNode
            assert EvidenceGraphNode.__dataclass_params__.frozen
        except ImportError: pytest.fail("7E-R2b")

    def test_root_cause_trace_frozen(self):
        try:
            from venruk.intelligence.explainability.explainability_models import RootCauseTrace
            assert RootCauseTrace.__dataclass_params__.frozen
        except ImportError: pytest.fail("7E-R2c")


class TestRed_7E_R3_Engine:
    def test_explainability_engine_importable(self):
        try: from venruk.intelligence.explainability.engine import ExplainabilityEngine  # noqa
        except ImportError: pytest.fail("7E-R3a")

    def test_engine_has_explain(self):
        try:
            from venruk.intelligence.explainability.engine import ExplainabilityEngine
            assert hasattr(ExplainabilityEngine, "explain")
        except ImportError: pytest.fail("7E-R3b")


class TestRed_7E_R4_Tracer:
    def test_tracer_importable(self):
        try: from venruk.intelligence.explainability.trace import RootCauseTracer  # noqa
        except ImportError: pytest.fail("7E-R4a")


class TestRed_7E_R5_Explanation:
    def test_explanation_engine_importable(self):
        try: from venruk.intelligence.explainability.explain import ExplanationEngine  # noqa
        except ImportError: pytest.fail("7E-R5a")


class TestRed_7E_R6_TopLevelExports:
    def test_exports(self):
        try:
            from venruk.intelligence.explainability import (
                EXPLAINABILITY_VERSION,
                ExplainabilityRecord, EvidenceGraphNode, RootCauseTrace,
                ExplainabilityEngine, RootCauseTracer, ExplanationEngine,
            )  # noqa
        except ImportError: pytest.fail("7E-R6: top-level exports missing")