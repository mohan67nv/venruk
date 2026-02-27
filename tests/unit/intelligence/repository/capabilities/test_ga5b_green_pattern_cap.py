"""
GA-5B GREEN tests — RepositoryPatternCapability contracts.

All tests use only RepositoryKnowledge via a fake engine — zero filesystem
access, zero AST, zero graph traversal. Validates the platform invariant.
"""
from __future__ import annotations
import pytest
from unittest.mock import MagicMock

from venruk.intelligence.repository.capabilities.pattern import (
    RepositoryPatternCapability,
    REPEATED_RULE_MIN_FILES,
    RULE_HOTSPOT_THRESHOLD,
    OWNER_CONCENTRATION_THRESHOLD,
    STRUCTURAL_SUFFIXES,
)
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.models import (
    ObservationKind, PatternCategory, PatternSeverity,
    RepositoryObservation, RepositoryPattern, RepositoryRecommendation,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fr(rule_id="rule.a", file_path="src/a.py", title="snake_case issue",
        owner="alice", severity=None):
    fr = MagicMock()
    fr.rule_id = rule_id
    fr.file_path = file_path
    fr.title = title
    fr.owner = owner
    fr.severity = severity or MagicMock()
    fr.is_reachable = False
    return fr


def _knowledge(findings):
    """Build a fake RepositoryKnowledge from a list of fake FindingResult."""
    class FakeRiskSummary:
        total_findings = len(findings)
        reachable_findings = 0
        mean_risk_score = 3.0
        analysis_complete = True

    class FakeQueryEngine:
        pass

    class FakeContext:
        scan_id = "scan-pattern"
        has_attack_paths = False
        analysis_complete = True
        grade = "B"
        store_backend = "filesystem"

    ctx = FakeContext()
    ctx.findings = findings

    k = MagicMock()
    k.context = ctx
    k.engine = FakeQueryEngine()
    k.scan_id = "scan-pattern"
    k.has_findings = len(findings) > 0
    k.has_attack_paths = False
    k.analysis_complete = True
    k.grade = "B"
    k.total_findings = len(findings)
    k.all_findings.return_value = findings
    k.reachable_findings.return_value = []
    k.risk_summary.return_value = FakeRiskSummary()
    return k


# ── Class-level contracts ─────────────────────────────────────────────────────

class TestPatternCapabilityClassContracts:
    def test_subclass_of_capability(self):
        assert issubclass(RepositoryPatternCapability, RepositoryCapability)

    def test_capability_id_set(self):
        assert RepositoryPatternCapability.capability_id == "capability.repository_pattern"

    def test_version_set(self):
        assert RepositoryPatternCapability.version == "1.0.0"

    def test_requires_findings(self):
        assert RepositoryPatternCapability.requires_findings is True

    def test_does_not_require_attack_paths(self):
        assert RepositoryPatternCapability.requires_attack_paths is False

    def test_instantiable(self):
        cap = RepositoryPatternCapability()
        assert cap is not None

    def test_describe_returns_dict(self):
        cap = RepositoryPatternCapability()
        d = cap.describe()
        assert d["capability_id"] == "capability.repository_pattern"
        assert "description" in d


# ── Empty / minimal input ─────────────────────────────────────────────────────

class TestPatternCapabilityEmptyInput:
    def test_empty_findings_returns_empty(self):
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge([]))
        assert result == []

    def test_single_finding_no_repeated_rule_patterns(self):
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge([_fr()]))
        # A single finding cannot produce repeated-rule or rule-hotspot patterns
        patterns = [r for r in result if isinstance(r, RepositoryPattern)]
        assert len(patterns) == 0

    def test_can_run_with_findings(self):
        cap = RepositoryPatternCapability()
        knowledge = _knowledge([_fr()])
        assert cap.can_run(knowledge) is True

    def test_cannot_run_without_findings(self):
        cap = RepositoryPatternCapability()
        knowledge = _knowledge([])
        knowledge.has_findings = False
        assert cap.can_run(knowledge) is False


# ── Repeated rule violations ──────────────────────────────────────────────────

class TestRepeatedRuleViolations:
    def _make_repeated(self, n_files=4):
        """Same rule in n_files distinct files."""
        return [
            _fr(rule_id="rule.sql_injection", file_path=f"src/module{i}.py")
            for i in range(n_files)
        ]

    def test_detects_repeated_rule(self):
        cap = RepositoryPatternCapability()
        findings = self._make_repeated(REPEATED_RULE_MIN_FILES)
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert any("rule" in o.title.lower() or "firing" in o.title.lower() for o in obs)

    def test_no_detection_below_threshold(self):
        cap = RepositoryPatternCapability()
        findings = self._make_repeated(REPEATED_RULE_MIN_FILES - 1)
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert not any("firing" in o.title for o in obs)

    def test_observation_has_pattern_kind(self):
        cap = RepositoryPatternCapability()
        findings = self._make_repeated(4)
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert all(o.kind == ObservationKind.PATTERN for o in obs)

    def test_pattern_emitted_for_repeated_rule(self):
        cap = RepositoryPatternCapability()
        findings = self._make_repeated(4)
        result = cap.run(_knowledge(findings))
        patterns = [r for r in result if isinstance(r, RepositoryPattern)]
        assert len(patterns) >= 1

    def test_observation_capability_id_correct(self):
        cap = RepositoryPatternCapability()
        findings = self._make_repeated(4)
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        for o in obs:
            assert o.capability_id == "capability.repository_pattern"


# ── Rule hotspot ──────────────────────────────────────────────────────────────

class TestRuleHotspot:
    def test_detects_hotspot(self):
        """One rule in 70% of all findings."""
        dominant = [_fr(rule_id="rule.dom", file_path=f"src/{i}.py") for i in range(7)]
        others = [_fr(rule_id=f"rule.other{i}", file_path=f"src/x{i}.py") for i in range(3)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(dominant + others))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert any("hotspot" in o.title.lower() for o in obs)

    def test_hotspot_emits_recommendation(self):
        dominant = [_fr(rule_id="rule.dom", file_path=f"src/{i}.py") for i in range(7)]
        others = [_fr(rule_id="rule.other", file_path=f"src/x{i}.py") for i in range(3)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(dominant + others))
        recs = [r for r in result if isinstance(r, RepositoryRecommendation)]
        assert len(recs) >= 1

    def test_no_hotspot_below_threshold(self):
        """Distribute findings evenly — no hotspot."""
        findings = [_fr(rule_id=f"rule.{i % 5}", file_path=f"src/f{i}.py") for i in range(20)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert not any("hotspot" in o.title.lower() for o in obs)


# ── Owner concentration ────────────────────────────────────────────────────────

class TestOwnerConcentration:
    def test_detects_concentration(self):
        concentrated = [_fr(owner="alice", file_path=f"src/{i}.py") for i in range(6)]
        others = [_fr(owner="bob", file_path=f"src/b{i}.py") for i in range(4)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(concentrated + others))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert any("concentration" in o.title.lower() or "alice" in o.title for o in obs)

    def test_no_concentration_with_null_owners(self):
        """Findings with None owner must not crash."""
        findings = [_fr(owner=None, file_path=f"src/{i}.py") for i in range(10)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(findings))
        assert isinstance(result, list)


# ── High-density files ────────────────────────────────────────────────────────

class TestHighDensityFile:
    def test_detects_high_density(self):
        dense = [_fr(file_path="src/god_class.py") for _ in range(8)]
        sparse = [_fr(file_path=f"src/mod{i}.py") for i in range(12)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(dense + sparse))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert any("god_class.py" in o.title or "god_class.py" in " ".join(o.affected_files)
                   for o in obs)

    def test_observation_has_affected_files(self):
        dense = [_fr(file_path="src/monolith.py") for _ in range(10)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(dense))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        # high-density observation should put the file in affected_files
        high_density_obs = [o for o in obs if "monolith.py" in o.title or
                            any("monolith.py" in fp for fp in o.affected_files)]
        assert len(high_density_obs) >= 1


# ── Naming inconsistency ──────────────────────────────────────────────────────

class TestNamingInconsistency:
    def test_detects_mixed_conventions(self):
        snake = [_fr(title=f"snake_case_issue_{i}") for i in range(3)]
        camel = [_fr(title=f"camelCaseIssue{i}") for i in range(3)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(snake + camel))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert any("naming" in o.title.lower() or "convention" in o.title.lower()
                   for o in obs)

    def test_no_inconsistency_all_snake(self):
        findings = [_fr(title=f"all_snake_case_title_{i}") for i in range(5)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(findings))
        obs = [r for r in result if isinstance(r, RepositoryObservation)]
        assert not any("naming" in o.title.lower() for o in obs)


# ── Platform invariant contracts ──────────────────────────────────────────────

class TestPlatformInvariant:
    def test_constant_exists(self):
        from venruk.intelligence.repository import PLATFORM_INVARIANT_NO_TRAVERSAL
        assert "traversal" in PLATFORM_INVARIANT_NO_TRAVERSAL.lower()

    def test_capability_uses_all_findings_not_filesystem(self):
        """Verify capability only calls knowledge.all_findings(), not any I/O."""
        import inspect
        src = inspect.getsource(RepositoryPatternCapability.run)
        assert "open(" not in src
        assert "os.walk" not in src
        assert "pathlib" not in src
        assert "ast.parse" not in src
        assert "subprocess" not in src

    def test_run_returns_list_always(self):
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge([]))
        assert isinstance(result, list)

    def test_all_outputs_are_correct_types(self):
        findings = [_fr(rule_id="rule.sql_injection", file_path=f"src/{i}.py")
                    for i in range(5)]
        cap = RepositoryPatternCapability()
        result = cap.run(_knowledge(findings))
        for item in result:
            assert isinstance(
                item,
                (RepositoryObservation, RepositoryPattern, RepositoryRecommendation)
            ), f"Unexpected type: {type(item)}"

    def test_observations_have_deterministic_ids(self):
        """Same input must produce same observation IDs."""
        findings = [_fr(rule_id="rule.x", file_path=f"src/{i}.py") for i in range(4)]
        cap = RepositoryPatternCapability()
        r1 = [o for o in cap.run(_knowledge(findings))
              if isinstance(o, RepositoryObservation)]
        r2 = [o for o in cap.run(_knowledge(findings))
              if isinstance(o, RepositoryObservation)]
        ids1 = {o.observation_id for o in r1}
        ids2 = {o.observation_id for o in r2}
        assert ids1 == ids2
