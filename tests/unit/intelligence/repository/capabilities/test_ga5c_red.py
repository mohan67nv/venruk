"""
GA-5C Repository DNA Engine — RED characterization tests.

All tests MUST FAIL before implementation.

Gaps proven:
  5C-R1   venruk.intelligence.repository.dna module does not exist
  5C-R2   RepositoryDNA immutable model does not exist
  5C-R3   DNAEvidence, DNAConfidence, DNACharacteristic do not exist
  5C-R4   RepositoryDNACapability does not exist
  5C-R5   RepositoryMetrics missing dna fields
  5C-R6   RepositoryKnowledgeSnapshot missing dna_version + dna_generated_at
  5C-R7   RepositoryDNA not exported from repository package
  5C-R8   RepositoryDNACapability not exported from capabilities package
"""
from __future__ import annotations
import pytest


class TestRed_5C_R1_DnaModuleMissing:
    def test_dna_module_importable(self):
        try:
            import venruk.intelligence.repository.dna  # noqa
        except ImportError:
            pytest.fail("5C-R1: venruk.intelligence.repository.dna missing")

    def test_dna_module_has_repository_dna(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA  # noqa
        except ImportError:
            pytest.fail("5C-R1b: RepositoryDNA not in dna module")


class TestRed_5C_R2_RepositoryDNAMissing:
    def test_repository_dna_is_frozen(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            assert RepositoryDNA.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("5C-R2: RepositoryDNA not a frozen dataclass")

    def test_has_scan_id(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "scan_id" in fields
        except ImportError:
            pytest.fail("5C-R2b")

    def test_has_detected_languages(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "detected_languages" in fields
        except ImportError:
            pytest.fail("5C-R2c")

    def test_has_repository_health_score(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "repository_health_score" in fields
        except ImportError:
            pytest.fail("5C-R2d")

    def test_has_testing_maturity(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "testing_maturity" in fields
        except ImportError:
            pytest.fail("5C-R2e")

    def test_has_security_maturity(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "security_maturity" in fields
        except ImportError:
            pytest.fail("5C-R2f")

    def test_has_ownership_distribution(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "ownership_distribution" in fields
        except ImportError:
            pytest.fail("5C-R2g")

    def test_has_characteristics(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "characteristics" in fields
        except ImportError:
            pytest.fail("5C-R2h")

    def test_has_dna_version(self):
        try:
            from venruk.intelligence.repository.dna import RepositoryDNA
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDNA)}
            assert "dna_version" in fields
        except ImportError:
            pytest.fail("5C-R2i")


class TestRed_5C_R3_DnaSubModelsMissing:
    def test_dna_evidence_importable(self):
        try:
            from venruk.intelligence.repository.dna import DNAEvidence  # noqa
        except ImportError:
            pytest.fail("5C-R3a: DNAEvidence missing")

    def test_dna_evidence_is_frozen(self):
        try:
            from venruk.intelligence.repository.dna import DNAEvidence
            assert DNAEvidence.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("5C-R3b")

    def test_dna_confidence_importable(self):
        try:
            from venruk.intelligence.repository.dna import DNAConfidence  # noqa
        except ImportError:
            pytest.fail("5C-R3c: DNAConfidence missing")

    def test_dna_characteristic_importable(self):
        try:
            from venruk.intelligence.repository.dna import DNACharacteristic  # noqa
        except ImportError:
            pytest.fail("5C-R3d: DNACharacteristic missing")

    def test_dna_characteristic_is_frozen(self):
        try:
            from venruk.intelligence.repository.dna import DNACharacteristic
            assert DNACharacteristic.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("5C-R3e")

    def test_maturity_score_importable(self):
        try:
            from venruk.intelligence.repository.dna import MaturityScore  # noqa
        except ImportError:
            pytest.fail("5C-R3f: MaturityScore missing")

    def test_repository_size_profile_importable(self):
        try:
            from venruk.intelligence.repository.dna import RepositorySizeProfile  # noqa
        except ImportError:
            pytest.fail("5C-R3g: RepositorySizeProfile missing")


class TestRed_5C_R4_DnaCapabilityMissing:
    def test_capability_importable(self):
        try:
            from venruk.intelligence.repository.capabilities.dna import (
                RepositoryDNACapability,  # noqa
            )
        except ImportError:
            pytest.fail("5C-R4: RepositoryDNACapability missing")

    def test_capability_id(self):
        try:
            from venruk.intelligence.repository.capabilities.dna import RepositoryDNACapability
            assert RepositoryDNACapability.capability_id != "capability.base"
        except ImportError:
            pytest.fail("5C-R4b")

    def test_capability_is_subclass(self):
        try:
            from venruk.intelligence.repository.capabilities.dna import RepositoryDNACapability
            from venruk.intelligence.repository.capability import RepositoryCapability
            assert issubclass(RepositoryDNACapability, RepositoryCapability)
        except ImportError:
            pytest.fail("5C-R4c")


class TestRed_5C_R5_MetricsDnaFields:
    def test_metrics_has_dna_generation_time(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryMetrics)}
            assert "dna_generation_time_ms" in fields
        except ImportError:
            pytest.fail("5C-R5a")

    def test_metrics_has_dna_characteristics_count(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryMetrics)}
            assert "dna_characteristics_count" in fields
        except ImportError:
            pytest.fail("5C-R5b")

    def test_metrics_has_dna_confidence_score(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryMetrics)}
            assert "dna_confidence_score" in fields
        except ImportError:
            pytest.fail("5C-R5c")

    def test_metrics_backward_compat(self):
        from venruk.intelligence.repository.models import RepositoryMetrics
        m = RepositoryMetrics()
        assert m.total_observations == 0
        assert m.duplicate_candidates == 0


class TestRed_5C_R6_SnapshotDnaFields:
    def test_snapshot_has_dna_version(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "dna_version" in fields
        except ImportError:
            pytest.fail("5C-R6a")

    def test_snapshot_has_dna_generated_at(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "dna_generated_at" in fields
        except ImportError:
            pytest.fail("5C-R6b")

    def test_snapshot_backward_compat(self):
        from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.is_reproducible() is True


class TestRed_5C_R7_RepositoryDnaExports:
    def test_repository_dna_in_package(self):
        try:
            from venruk.intelligence.repository import RepositoryDNA  # noqa
        except ImportError:
            pytest.fail("5C-R7: RepositoryDNA not in repository __init__")

    def test_dna_evidence_in_package(self):
        try:
            from venruk.intelligence.repository import DNAEvidence  # noqa
        except ImportError:
            pytest.fail("5C-R7b: DNAEvidence not in repository __init__")

    def test_dna_characteristic_in_package(self):
        try:
            from venruk.intelligence.repository import DNACharacteristic  # noqa
        except ImportError:
            pytest.fail("5C-R7c")


class TestRed_5C_R8_CapabilityExports:
    def test_dna_cap_in_capabilities_package(self):
        try:
            from venruk.intelligence.repository.capabilities import (
                RepositoryDNACapability,  # noqa
            )
        except ImportError:
            pytest.fail("5C-R8: RepositoryDNACapability not in capabilities __init__")

    def test_dna_cap_in_repository_package(self):
        try:
            from venruk.intelligence.repository import RepositoryDNACapability  # noqa
        except ImportError:
            pytest.fail("5C-R8b: not in repository __init__")
