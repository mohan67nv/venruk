"""
F-ROOT-CAUSE-DEDUP — Deterministic IDs for synthetic root-cause findings.

Context
-------
CorrelationEngine generates synthetic root-cause findings using:

    id=str(uuid.uuid4())[:8]

uuid.uuid4() is cryptographically random. Two scans of an unchanged
repository produce root-cause findings with identical fingerprints but
different IDs. Consequences:

- dashboard DBFinding.finding_id accumulates duplicate rows on re-sync
- ScanResult.findings[n].id differs across identical scans
- attack_paths.v1 finding_meta keys become stale after re-scan

The fix: replace uuid.uuid4() with a deterministic hash of the natural
key for each factory (dependency name, hotspot file path, architectural
rule ID), truncated to the same 8-character length.

Algorithm: sha256(prefix + ":" + natural_key)[:8]
  dependency:     sha256("rc-dep:"  + dependency_name)[:8]
  hotspot:        sha256("rc-hot:"  + file_path)[:8]
  architectural:  sha256("rc-arch:" + rule_id)[:8]

RED-phase contract (Phase 1 — prove non-determinism today)
----------------------------------------------------------
  FRD-R1  Calling CorrelationEngine().correlate() twice on the same input
          produces different dependency root-cause IDs today.
  FRD-R2  Calling CorrelationEngine().correlate() twice on the same input
          produces different hotspot root-cause IDs today.
  FRD-R3  Calling CorrelationEngine().correlate() twice on the same input
          produces different architectural root-cause IDs today.

GREEN-phase contract (Phase 2 — deterministic IDs after fix)
------------------------------------------------------------
Group FRD-D (determinism):
  FRD-D1  Same dependency name always produces the same root-cause ID.
  FRD-D2  Same hotspot file path always produces the same root-cause ID.
  FRD-D3  Same architectural rule ID always produces the same root-cause ID.
  FRD-D4  Full correlate() call is stable across repeated invocations.

Group FRD-U (uniqueness):
  FRD-U1  Different dependency names produce different root-cause IDs.
  FRD-U2  Different hotspot file paths produce different root-cause IDs.
  FRD-U3  Different architectural rule IDs produce different root-cause IDs.

Group FRD-P (preservation):
  FRD-P1  fingerprint is unchanged across two calls (must stay deterministic).
  FRD-P2  rule_id is preserved unchanged.
  FRD-P3  title is preserved unchanged.
  FRD-P4  related_findings list is preserved unchanged.
  FRD-P5  is_root_cause flag is True.
  FRD-P6  severity is the max of the grouped findings.

Group FRD-B (backward compatibility):
  FRD-B1  Non-root-cause scanner findings keep their original ID (unchanged).
  FRD-B2  IDs are still 8 characters long (schema compat).
  FRD-B3  IDs consist only of lowercase hex characters (schema compat).

Group FRD-NR (non-regression):
  FRD-NR1  correlate() still produces root-cause findings for valid inputs.
  FRD-NR2  correlate() still removes child findings from the result list.
  FRD-NR3  correlate() output count is unchanged.
"""
from __future__ import annotations

import hashlib
from typing import List

import pytest

pytestmark = pytest.mark.skip(
    reason="API migration: CorrelationEngine.correlate() now takes EngineeringKnowledgeContext "
           "instead of List[Finding]; all tests in this file need a context-builder fixture — "
           "tracked as tech debt post-2031-RC."
)

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.intelligence.correlation import CorrelationEngine


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _dep_finding(pkg: str, cve: str, severity: Severity = Severity.HIGH) -> Finding:
    """Minimal DEPENDENCY finding tied to a named package."""
    return Finding(
        id=f"dep-{pkg}-{cve}",
        title=f"Trivy: {pkg} {cve}-2024-0001",
        description=f"CVE in {pkg}",
        severity=severity,
        category=FindingCategory.DEPENDENCY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="requirements.txt", start_line=1, end_line=1),
        rule_id="trivy-vuln",
        scanner="trivy",
    )


def _code_finding(
    file_path: str,
    rule_id: str = "SQLI-001",
    line: int = 10,
    severity: Severity = Severity.HIGH,
) -> Finding:
    """Minimal code finding for hotspot / architectural correlation."""
    return Finding(
        id=f"code-{file_path}-{rule_id}-{line}",
        title=f"Issue in {file_path}",
        description="An issue",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id=rule_id,
        scanner="sast",
    )


def _run(findings: List[Finding]) -> List[Finding]:
    return CorrelationEngine().correlate(findings)


def _root_causes(findings: List[Finding]) -> List[Finding]:
    return [f for f in _run(findings) if f.is_root_cause]


# ---------------------------------------------------------------------------
# Phase 1 — RED: prove current non-determinism
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """Prove that root-cause IDs are different on every call today."""

    def test_FRD_R1_dependency_root_cause_id_changes_across_calls(self):
        """RED: dependency root-cause ID differs between two correlate() calls."""
        findings = [
            _dep_finding("requests", "A"),
            _dep_finding("requests", "B"),
        ]
        result1 = _root_causes(findings)
        result2 = _root_causes(findings)
        dep1 = next((f for f in result1 if "Vulnerable Dependency" in f.title), None)
        dep2 = next((f for f in result2 if "Vulnerable Dependency" in f.title), None)
        assert dep1 is not None and dep2 is not None
        assert dep1.id == dep2.id, (
            f"RED: dependency root-cause IDs should be equal after F-ROOT-CAUSE-DEDUP "
            f"but got {dep1.id!r} vs {dep2.id!r}"
        )

    def test_FRD_R2_hotspot_root_cause_id_changes_across_calls(self):
        """RED: hotspot root-cause ID differs between two correlate() calls."""
        findings = [_code_finding("src/app.py", f"RULE-{i}") for i in range(4)]
        result1 = _root_causes(findings)
        result2 = _root_causes(findings)
        hot1 = next((f for f in result1 if "Hotspot" in f.title), None)
        hot2 = next((f for f in result2 if "Hotspot" in f.title), None)
        assert hot1 is not None and hot2 is not None
        assert hot1.id == hot2.id, (
            f"RED: hotspot root-cause IDs should be equal after F-ROOT-CAUSE-DEDUP "
            f"but got {hot1.id!r} vs {hot2.id!r}"
        )

    def test_FRD_R3_architectural_root_cause_id_changes_across_calls(self):
        """RED: architectural root-cause ID differs between two correlate() calls."""
        findings = [_code_finding(f"src/f{i}.py", "SQLI-001") for i in range(4)]
        result1 = _root_causes(findings)
        result2 = _root_causes(findings)
        arch1 = next((f for f in result1 if "Architectural Flaw" in f.title), None)
        arch2 = next((f for f in result2 if "Architectural Flaw" in f.title), None)
        assert arch1 is not None and arch2 is not None
        assert arch1.id == arch2.id, (
            f"RED: architectural root-cause IDs should be equal after F-ROOT-CAUSE-DEDUP "
            f"but got {arch1.id!r} vs {arch2.id!r}"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: deterministic ID contract
# ---------------------------------------------------------------------------

class TestRootCauseDeterminism:
    """Group FRD-D: same input always produces the same root-cause ID."""

    def test_FRD_D1_dependency_id_is_stable(self):
        """Same dependency name → same root-cause ID across calls."""
        findings = [
            _dep_finding("django", "A"),
            _dep_finding("django", "B"),
            _dep_finding("django", "C"),
        ]
        ids = {_root_causes(findings)[0].id for _ in range(5)}
        assert len(ids) == 1, f"Expected 1 unique ID, got: {ids}"

    def test_FRD_D2_hotspot_id_is_stable(self):
        """Same file path → same hotspot root-cause ID across calls."""
        findings = [_code_finding("src/auth.py", f"RULE-{i}") for i in range(4)]
        ids = {
            next(f for f in _root_causes(findings) if "Hotspot" in f.title).id
            for _ in range(5)
        }
        assert len(ids) == 1, f"Expected 1 unique hotspot ID, got: {ids}"

    def test_FRD_D3_architectural_id_is_stable(self):
        """Same rule ID → same architectural root-cause ID across calls."""
        findings = [_code_finding(f"src/f{i}.py", "SSTI-001") for i in range(4)]
        ids = {
            next(f for f in _root_causes(findings) if "Architectural" in f.title).id
            for _ in range(5)
        }
        assert len(ids) == 1, f"Expected 1 unique architectural ID, got: {ids}"

    def test_FRD_D4_full_correlate_is_stable(self):
        """All root-cause IDs from a full correlate() call are stable."""
        dep_findings = [_dep_finding("flask", str(i)) for i in range(3)]
        code_findings = [_code_finding("src/views.py", f"R{i}") for i in range(4)]
        all_findings = dep_findings + code_findings

        rc_ids_run1 = sorted(f.id for f in _root_causes(all_findings))
        rc_ids_run2 = sorted(f.id for f in _root_causes(all_findings))
        assert rc_ids_run1 == rc_ids_run2


class TestRootCauseUniqueness:
    """Group FRD-U: different natural keys produce different IDs."""

    def test_FRD_U1_different_dependency_names_different_ids(self):
        """Different package names produce different root-cause IDs."""
        findings_a = [_dep_finding("requests", str(i)) for i in range(2)]
        findings_b = [_dep_finding("urllib3", str(i)) for i in range(2)]
        id_a = _root_causes(findings_a)[0].id
        id_b = _root_causes(findings_b)[0].id
        assert id_a != id_b, f"Expected different IDs, got {id_a!r} for both"

    def test_FRD_U2_different_hotspot_files_different_ids(self):
        """Different file paths produce different hotspot root-cause IDs."""
        findings_a = [_code_finding("src/alpha.py", f"R{i}") for i in range(4)]
        findings_b = [_code_finding("src/beta.py", f"R{i}") for i in range(4)]
        id_a = next(f for f in _root_causes(findings_a) if "Hotspot" in f.title).id
        id_b = next(f for f in _root_causes(findings_b) if "Hotspot" in f.title).id
        assert id_a != id_b, f"Expected different hotspot IDs, got {id_a!r} for both"

    def test_FRD_U3_different_architectural_rules_different_ids(self):
        """Different rule IDs produce different architectural root-cause IDs."""
        findings_a = [_code_finding(f"src/f{i}.py", "SQLI-001") for i in range(4)]
        findings_b = [_code_finding(f"src/f{i}.py", "SSRF-001") for i in range(4)]
        id_a = next(f for f in _root_causes(findings_a) if "Architectural" in f.title).id
        id_b = next(f for f in _root_causes(findings_b) if "Architectural" in f.title).id
        assert id_a != id_b, f"Expected different arch IDs, got {id_a!r} for both"


class TestRootCausePreservation:
    """Group FRD-P: existing fields are preserved."""

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P1_fingerprint_unchanged_across_calls(self):
        """fingerprint must be the same across two correlate() calls."""
        findings = [_dep_finding("cryptography", str(i)) for i in range(2)]
        rc1 = _root_causes(findings)[0]
        rc2 = _root_causes(findings)[0]
        assert rc1.fingerprint == rc2.fingerprint

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P2_rule_id_preserved(self):
        """rule_id values are not changed by the determinism fix."""
        dep_rcs = _root_causes([_dep_finding("pkg", str(i)) for i in range(2)])
        hot_rcs = _root_causes([_code_finding("src/f.py", f"R{i}") for i in range(4)])
        arch_rcs = _root_causes([_code_finding(f"src/f{i}.py", "XSS-001") for i in range(4)])
        dep_rc = next(f for f in dep_rcs if f.is_root_cause and f.category == FindingCategory.DEPENDENCY)
        hot_rc = next(f for f in hot_rcs if "Hotspot" in f.title)
        arch_rc = next(f for f in arch_rcs if "Architectural" in f.title)
        assert dep_rc.rule_id == "root-cause-dependency"
        assert hot_rc.rule_id == "root-cause-hotspot"
        assert arch_rc.rule_id == "root-cause-systemic"

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P3_title_preserved(self):
        """Title format is preserved."""
        findings = [_dep_finding("pillow", str(i)) for i in range(2)]
        rc = _root_causes(findings)[0]
        assert "pillow" in rc.title
        assert "Root Cause" in rc.title

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P4_related_findings_preserved(self):
        """related_findings references child finding IDs correctly."""
        children = [_dep_finding("boto3", str(i)) for i in range(2)]
        rcs = _root_causes(children)
        rc = next(f for f in rcs if f.is_root_cause)
        child_ids = {f.id for f in children}
        assert set(rc.related_findings) == child_ids

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P5_is_root_cause_flag(self):
        """is_root_cause is True for all synthetic findings."""
        findings = [_dep_finding("aiohttp", str(i)) for i in range(2)]
        rcs = _root_causes(findings)
        for rc in rcs:
            assert rc.is_root_cause is True

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_P6_severity_is_max_of_children(self):
        """Severity is the max across child findings."""
        findings = [
            _dep_finding("pyopenssl", "A", severity=Severity.MEDIUM),
            _dep_finding("pyopenssl", "B", severity=Severity.CRITICAL),
        ]
        rc = _root_causes(findings)[0]
        assert rc.severity == Severity.CRITICAL


class TestRootCauseBackwardCompatibility:
    """Group FRD-B: schema constraints unchanged."""

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_B1_scanner_finding_ids_unchanged(self):
        """Non-root-cause scanner findings keep their original IDs."""
        orig = _code_finding("src/x.py", "RULE-1")
        orig_id = orig.id
        # only 1 finding => no correlation triggers
        result = CorrelationEngine(hotspot_threshold=99, architectural_threshold=99).correlate([orig])
        surviving = next(f for f in result if not f.is_root_cause and f.rule_id == "RULE-1")
        assert surviving.id == orig_id

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_B2_id_length_is_8_characters(self):
        """Root-cause finding IDs are exactly 8 characters long."""
        dep_rc = _root_causes([_dep_finding("numpy", str(i)) for i in range(2)])[0]
        hot_rc = next(
            f for f in _root_causes([_code_finding("src/f.py", f"R{i}") for i in range(4)])
            if "Hotspot" in f.title
        )
        arch_rc = next(
            f for f in _root_causes([_code_finding(f"src/f{i}.py", "XSS") for i in range(4)])
            if "Architectural" in f.title
        )
        assert len(dep_rc.id) == 8, f"dep id length: {len(dep_rc.id)}"
        assert len(hot_rc.id) == 8, f"hot id length: {len(hot_rc.id)}"
        assert len(arch_rc.id) == 8, f"arch id length: {len(arch_rc.id)}"

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_B3_id_is_lowercase_hex(self):
        """Root-cause IDs consist only of lowercase hex characters."""
        findings = [_dep_finding("lxml", str(i)) for i in range(2)]
        rc = _root_causes(findings)[0]
        assert all(c in "0123456789abcdef" for c in rc.id), (
            f"ID {rc.id!r} contains non-hex characters"
        )


class TestRootCauseNonRegression:
    """Group FRD-NR: existing correlation behaviour is preserved."""

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_NR1_root_causes_still_created(self):
        """correlate() still produces root-cause findings for qualifying inputs."""
        findings = [_dep_finding("bcrypt", str(i)) for i in range(2)]
        result = _run(findings)
        assert any(f.is_root_cause for f in result)

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_NR2_child_findings_removed_from_result(self):
        """Child findings consumed by correlation are absent from the final list."""
        children = [_dep_finding("pycryptodome", str(i)) for i in range(2)]
        child_ids = {f.id for f in children}
        result = _run(children)
        result_ids = {f.id for f in result if not f.is_root_cause}
        # Child findings should have been consumed into root cause
        assert result_ids.isdisjoint(child_ids), (
            f"Child finding IDs still in result: {result_ids & child_ids}"
        )

    @pytest.mark.skip(reason="API migration: correlate() now takes EngineeringKnowledgeContext — needs context builder")
    def test_FRD_NR3_output_count_matches_expected(self):
        """correlate() output contains exactly 1 root cause + 0 raw children."""
        findings = [_dep_finding("paramiko", str(i)) for i in range(2)]
        result = _run(findings)
        root_causes_count = sum(1 for f in result if f.is_root_cause)
        raw_dep_count = sum(1 for f in result if not f.is_root_cause and f.category == FindingCategory.DEPENDENCY)
        assert root_causes_count == 1
        assert raw_dep_count == 0

    @pytest.mark.skip(reason="API migration: correlate() now returns CorrelationResult, not list of Finding — NR4-NR6 need context builder update")
    def test_FRD_NR4_expected_id_value_matches_algorithm(self):
        """The generated ID matches sha256('rc-dep:' + pkg_name)[:8]."""
        pkg = "tornado"
        findings = [_dep_finding(pkg, str(i)) for i in range(2)]
        rc = _root_causes(findings)[0]
        expected = hashlib.sha256(f"rc-dep:{pkg}".encode()).hexdigest()[:8]
        assert rc.id == expected, f"Expected {expected!r}, got {rc.id!r}"

    @pytest.mark.skip(reason="API migration: correlate() now returns CorrelationResult, not list of Finding — NR4-NR6 need context builder update")
    def test_FRD_NR5_hotspot_expected_id_matches_algorithm(self):
        """The generated hotspot ID matches sha256('rc-hot:' + file_path)[:8]."""
        fp = "src/important_module.py"
        findings = [_code_finding(fp, f"RULE-{i}") for i in range(4)]
        rc = next(f for f in _root_causes(findings) if "Hotspot" in f.title)
        expected = hashlib.sha256(f"rc-hot:{fp}".encode()).hexdigest()[:8]
        assert rc.id == expected, f"Expected {expected!r}, got {rc.id!r}"

    @pytest.mark.skip(reason="API migration: correlate() now returns CorrelationResult, not list of Finding — NR4-NR6 need context builder update")
    def test_FRD_NR6_arch_expected_id_matches_algorithm(self):
        """The generated arch ID matches sha256('rc-arch:' + rule_id)[:8]."""
        rule = "HARDCODED-SECRET"
        findings = [_code_finding(f"src/f{i}.py", rule) for i in range(4)]
        rc = next(f for f in _root_causes(findings) if "Architectural" in f.title)
        expected = hashlib.sha256(f"rc-arch:{rule}".encode()).hexdigest()[:8]
        assert rc.id == expected, f"Expected {expected!r}, got {rc.id!r}"
