"""GA-5C GREEN tests — RepositoryDNA models + RepositoryDNACapability contracts."""
from __future__ import annotations
import dataclasses
import pytest
from datetime import datetime, UTC
from unittest.mock import MagicMock

from venruk.intelligence.repository.dna import (
    ArchitecturalStyleCandidate, DNACharacteristic, DNAConfidence,
    DNAEvidence, MaturityScore, OwnershipShare, RepositoryDNA,
    RepositorySizeProfile,
)
from venruk.intelligence.repository.capabilities.dna import RepositoryDNACapability
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.models import (
    ObservationKind, RepositoryObservation, RepositoryMetrics,
    RepositoryKnowledgeSnapshot,
)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _fr(rule_id="rule.a", file_path="src/auth.py", title="issue", owner="alice"):
    fr = MagicMock()
    fr.rule_id = rule_id
    fr.file_path = file_path
    fr.title = title
    fr.owner = owner
    return fr


def _knowledge(findings):
    class FakeRiskSummary:
        total_findings = len(findings)
        reachable_findings = 0
        mean_risk_score = 3.0
        analysis_complete = True

    class FakeContext:
        scan_id = "scan-dna"
        has_attack_paths = False
        analysis_complete = True
        grade = "B"
        store_backend = "filesystem"

    ctx = FakeContext()
    ctx.findings = findings
    k = MagicMock()
    k.context = ctx
    k.scan_id = "scan-dna"
    k.has_findings = len(findings) > 0
    k.has_attack_paths = False
    k.analysis_complete = True
    k.total_findings = len(findings)
    k.all_findings.return_value = findings
    k.reachable_findings.return_value = []
    k.risk_summary.return_value = FakeRiskSummary()
    return k


# ── DNAEvidence ────────────────────────────────────────────────────────────────

class TestDNAEvidence:
    def test_frozen(self):
        ev = DNAEvidence("file_extension", ".py")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "changed"

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            DNAEvidence("t", "v", confidence=1.5)

    def test_count_validation(self):
        with pytest.raises(ValueError):
            DNAEvidence("t", "v", count=-1)

    def test_defaults(self):
        ev = DNAEvidence("t", "v")
        assert ev.count == 1
        assert ev.confidence == 1.0
        assert ev.examples == ()


# ── DNAConfidence ─────────────────────────────────────────────────────────────

class TestDNAConfidence:
    def test_frozen(self):
        c = DNAConfidence(0.8, "high")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            c.score = 0.5

    def test_score_validation(self):
        with pytest.raises(ValueError):
            DNAConfidence(1.5, "high")

    def test_from_score_high(self):
        c = DNAConfidence.from_score(0.9)
        assert c.level == "high"

    def test_from_score_medium(self):
        c = DNAConfidence.from_score(0.5)
        assert c.level == "medium"

    def test_from_score_low(self):
        c = DNAConfidence.from_score(0.2)
        assert c.level == "low"

    def test_from_score_insufficient(self):
        c = DNAConfidence.from_score(0.05)
        assert c.level == "insufficient_data"


# ── MaturityScore ─────────────────────────────────────────────────────────────

class TestMaturityScore:
    def test_frozen(self):
        m = MaturityScore(0.5, "moderate")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.score = 0.8

    def test_from_fraction_strong(self):
        m = MaturityScore.from_fraction(0.20)
        assert m.level == "strong"
        assert m.score > 0.0

    def test_from_fraction_moderate(self):
        m = MaturityScore.from_fraction(0.08)
        assert m.level == "moderate"

    def test_from_fraction_minimal(self):
        m = MaturityScore.from_fraction(0.02)
        assert m.level == "minimal"

    def test_from_fraction_none(self):
        m = MaturityScore.from_fraction(0.0)
        assert m.level == "none"
        assert m.score == 0.0

    def test_is_present(self):
        assert MaturityScore.from_fraction(0.1).is_present is True
        assert MaturityScore.from_fraction(0.0).is_present is False


# ── RepositoryDNA ─────────────────────────────────────────────────────────────

class TestRepositoryDNA:
    def _dna(self, **kw):
        defaults = dict(scan_id="s1")
        defaults.update(kw)
        return RepositoryDNA(**defaults)

    def test_frozen(self):
        dna = self._dna()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            dna.scan_id = "changed"

    def test_defaults(self):
        dna = self._dna()
        assert dna.detected_languages == ()
        assert dna.framework_indicators == ()
        assert dna.repository_health_score == 0.0
        assert dna.dna_version == "dna/1.0"
        assert dna.characteristics == ()

    def test_health_score_validation(self):
        with pytest.raises(ValueError):
            self._dna(repository_health_score=11.0)

    def test_primary_language_none(self):
        assert self._dna().primary_language is None

    def test_primary_language_set(self):
        dna = self._dna(detected_languages=("python", "typescript"))
        assert dna.primary_language == "python"

    def test_dominant_owner_none(self):
        assert self._dna().dominant_owner is None

    def test_dominant_owner_set(self):
        os = OwnershipShare("alice", 10, 0.7)
        dna = self._dna(ownership_distribution=(os,))
        assert dna.dominant_owner == "alice"

    def test_primary_architectural_style_none(self):
        assert self._dna().primary_architectural_style is None

    def test_primary_architectural_style(self):
        c1 = ArchitecturalStyleCandidate("mvc", 0.8)
        c2 = ArchitecturalStyleCandidate("layered", 0.3)
        dna = self._dna(architectural_style_candidates=(c2, c1))
        assert dna.primary_architectural_style == "mvc"

    def test_health_grade_a(self):
        dna = self._dna(repository_health_score=9.0)
        assert dna.health_grade() == "A"

    def test_health_grade_f(self):
        dna = self._dna(repository_health_score=1.0)
        assert dna.health_grade() == "F"


# ── RepositoryDNACapability class contracts ────────────────────────────────────

class TestDNACapabilityClassContracts:
    def test_subclass_of_capability(self):
        assert issubclass(RepositoryDNACapability, RepositoryCapability)

    def test_capability_id(self):
        assert RepositoryDNACapability.capability_id == "capability.repository_dna"

    def test_version(self):
        assert RepositoryDNACapability.version == "1.0.0"

    def test_requires_findings(self):
        assert RepositoryDNACapability.requires_findings is True

    def test_does_not_require_attack_paths(self):
        assert RepositoryDNACapability.requires_attack_paths is False

    def test_instantiable(self):
        cap = RepositoryDNACapability()
        assert cap is not None


# ── RepositoryDNACapability run contracts ──────────────────────────────────────

class TestDNACapabilityRun:
    def test_empty_returns_empty(self):
        cap = RepositoryDNACapability()
        result = cap.run(_knowledge([]))
        assert result == []

    def test_run_returns_list(self):
        cap = RepositoryDNACapability()
        result = cap.run(_knowledge([_fr()]))
        assert isinstance(result, list)

    def test_run_returns_observation(self):
        cap = RepositoryDNACapability()
        result = cap.run(_knowledge([_fr()]))
        assert len(result) == 1
        assert isinstance(result[0], RepositoryObservation)

    def test_observation_kind_knowledge(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        assert obs.kind == ObservationKind.KNOWLEDGE

    def test_observation_capability_id(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        assert obs.capability_id == "capability.repository_dna"

    def test_metadata_contains_dna(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        assert "repository_dna" in obs.metadata

    def test_dna_in_metadata_is_repository_dna(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        dna = obs.metadata["repository_dna"]
        assert isinstance(dna, RepositoryDNA)

    def test_dna_scan_id_matches(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        dna = obs.metadata["repository_dna"]
        assert dna.scan_id == "scan-dna"

    def test_dna_has_characteristics(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        dna = obs.metadata["repository_dna"]
        assert len(dna.characteristics) >= 5

    def test_dna_produced_at_set(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        dna = obs.metadata["repository_dna"]
        assert dna.produced_at is not None

    def test_metadata_has_performance_fields(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        assert "dna_generation_time_ms" in obs.metadata
        assert "dna_characteristics_count" in obs.metadata
        assert "dna_confidence_score" in obs.metadata


# ── Language detection ────────────────────────────────────────────────────────

class TestDNALanguageDetection:
    def test_detects_python(self):
        findings = [_fr(file_path="src/auth.py") for _ in range(3)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert "python" in dna.detected_languages

    def test_detects_typescript(self):
        findings = [_fr(file_path="src/App.tsx") for _ in range(3)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert "typescript" in dna.detected_languages

    def test_multi_language(self):
        findings = (
            [_fr(file_path=f"src/m{i}.py") for i in range(3)] +
            [_fr(file_path=f"src/m{i}.ts") for i in range(3)]
        )
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert "python" in dna.detected_languages
        assert "typescript" in dna.detected_languages

    def test_unknown_extension_ignored(self):
        findings = [_fr(file_path="src/config.xyz") for _ in range(3)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert "xyz" not in dna.detected_languages


# ── Architectural style detection ─────────────────────────────────────────────

class TestDNAArchitecturalStyle:
    def test_detects_mvc(self):
        findings = (
            [_fr(file_path="src/controllers/auth.py")] * 3 +
            [_fr(file_path="src/models/user.py")] * 3 +
            [_fr(file_path="src/views/login.py")] * 3
        )
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        styles = {c.style for c in dna.architectural_style_candidates}
        assert "mvc" in styles

    def test_detects_layered(self):
        findings = (
            [_fr(file_path="src/api/routes.py")] * 3 +
            [_fr(file_path="src/service/auth_service.py")] * 3 +
            [_fr(file_path="src/repository/user_repo.py")] * 3
        )
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        styles = {c.style for c in dna.architectural_style_candidates}
        assert "layered" in styles


# ── Testing maturity ──────────────────────────────────────────────────────────

class TestDNATestingMaturity:
    def test_detects_testing_maturity(self):
        findings = (
            [_fr(file_path=f"tests/test_auth_{i}.py") for i in range(5)] +
            [_fr(file_path=f"src/module{i}.py") for i in range(5)]
        )
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert dna.testing_maturity.is_present is True

    def test_no_testing_maturity(self):
        findings = [_fr(file_path=f"src/module{i}.py") for i in range(5)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert dna.testing_maturity.level == "none"


# ── AI usage detection ────────────────────────────────────────────────────────

class TestDNAAIUsage:
    def test_detects_ai_usage(self):
        findings = [_fr(file_path="src/llm/client.py") for _ in range(3)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert len(dna.ai_usage_indicators) > 0

    def test_no_ai_usage(self):
        findings = [_fr(file_path=f"src/module{i}.py") for i in range(3)]
        cap = RepositoryDNACapability()
        dna = cap.run(_knowledge(findings))[0].metadata["repository_dna"]
        assert len(dna.ai_usage_indicators) == 0


# ── Platform invariant ────────────────────────────────────────────────────────

class TestDNAPlatformInvariant:
    def test_no_filesystem_access_in_source(self):
        import inspect
        src = inspect.getsource(RepositoryDNACapability.run)
        assert "open(" not in src
        assert "os.walk" not in src
        assert "pathlib" not in src
        assert "ast.parse" not in src

    def test_deterministic_ids(self):
        """Same input produces same observation ID."""
        findings = [_fr(file_path=f"src/m{i}.py") for i in range(5)]
        cap = RepositoryDNACapability()
        r1 = cap.run(_knowledge(findings))
        r2 = cap.run(_knowledge(findings))
        assert r1[0].observation_id == r2[0].observation_id

    def test_dna_version_present(self):
        cap = RepositoryDNACapability()
        obs = cap.run(_knowledge([_fr()]))[0]
        dna = obs.metadata["repository_dna"]
        assert dna.dna_version == "dna/1.0"


# ── Extended model backward compat ───────────────────────────────────────────

class TestGA5CBackwardCompat:
    def test_metrics_dna_fields_default_zero(self):
        m = RepositoryMetrics()
        assert m.dna_generation_time_ms == 0.0
        assert m.dna_characteristics_count == 0
        assert m.dna_confidence_score == 0.0

    def test_metrics_old_fields_unchanged(self):
        m = RepositoryMetrics(total_observations=5, duplicate_candidates=2)
        assert m.total_observations == 5
        assert m.duplicate_candidates == 2
        assert m.dna_generation_time_ms == 0.0

    def test_snapshot_dna_fields_default(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.dna_version is None
        assert snap.dna_generated_at is None

    def test_snapshot_with_dna_fields(self):
        ts = datetime.now(UTC)
        snap = RepositoryKnowledgeSnapshot(scan_id="s1", dna_version="dna/1.0", dna_generated_at=ts)
        assert snap.dna_version == "dna/1.0"
        assert snap.dna_generated_at == ts

    def test_snapshot_backward_compat(self):
        snap = RepositoryKnowledgeSnapshot(scan_id="s1")
        assert snap.is_reproducible() is True
