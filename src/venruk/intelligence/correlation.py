import hashlib
from collections import defaultdict
from typing import List

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


def _rc_id(prefix: str, natural_key: str) -> str:
    """
    Return a stable 8-character hex ID for a synthetic root-cause finding.

    Algorithm: sha256(prefix + ":" + natural_key)[:8]

    Prefixes:
      "rc-dep"  — dependency root cause, natural key = package name
      "rc-hot"  — hotspot root cause,    natural key = file path
      "rc-arch" — architectural flaw,    natural key = rule ID

    Length and character set match the original uuid4()[:8] schema so that
    consumers that assume 8-char hex IDs continue to work without change.
    """
    return hashlib.sha256(f"{prefix}:{natural_key}".encode()).hexdigest()[:8]


class CorrelationEngine:
    def __init__(self, hotspot_threshold: int = 5, architectural_threshold: int = 5):
        self.hotspot_threshold = hotspot_threshold
        self.architectural_threshold = architectural_threshold

    def correlate(self, findings: List[Finding]) -> List[Finding]:
        logger.info("correlation_start", total_raw_findings=len(findings))
        root_causes: List[Finding] = []
        correlated_ids: set[str] = set()

        # 1. Dependency Grouping
        dep_groups = self._group_by_dependency(findings)
        for dep, group_findings in dep_groups.items():
            if len(group_findings) > 1:
                root_cause = self._create_dependency_root_cause(dep, group_findings)
                root_causes.append(root_cause)
                correlated_ids.update(f.id for f in group_findings)

        # 2. File Hotspot Correlation
        file_groups = self._group_by_file(findings)
        for file_path, group_findings in file_groups.items():
            if len(group_findings) >= self.hotspot_threshold:
                # Don't double count already correlated dependency issues
                uncorrelated = [f for f in group_findings if f.id not in correlated_ids]
                if len(uncorrelated) >= self.hotspot_threshold:
                    root_cause = self._create_hotspot_root_cause(file_path, uncorrelated)
                    root_causes.append(root_cause)
                    correlated_ids.update(f.id for f in uncorrelated)

        # 3. Architectural Flaw Correlation
        rule_groups = self._group_by_rule(findings)
        for rule_id, group_findings in rule_groups.items():
            uncorrelated = [f for f in group_findings if f.id not in correlated_ids]
            if len(uncorrelated) >= self.architectural_threshold:
                root_cause = self._create_architectural_root_cause(rule_id, uncorrelated)
                root_causes.append(root_cause)
                correlated_ids.update(f.id for f in uncorrelated)

        # Final List: Uncorrelated findings + Root Causes
        final_findings = [f for f in findings if f.id not in correlated_ids]
        final_findings.extend(root_causes)

        logger.info("correlation_complete", root_causes_created=len(root_causes), final_count=len(final_findings))
        return final_findings

    def _group_by_dependency(self, findings: List[Finding]) -> dict[str, List[Finding]]:
        groups = defaultdict(list)
        for f in findings:
            if f.category == FindingCategory.DEPENDENCY:
                # Basic inference: title is "Trivy: PkgName CVE-..."
                if "Trivy:" in f.title:
                    parts = f.title.split(" ")
                    if len(parts) > 1:
                        groups[parts[1]].append(f)
                else:
                    groups[f.title].append(f)
        return dict(groups)

    def _group_by_file(self, findings: List[Finding]) -> dict[str, List[Finding]]:
        groups = defaultdict(list)
        for f in findings:
            if f.location.file_path != "unknown" and f.category != FindingCategory.DEPENDENCY:
                groups[f.location.file_path].append(f)
        return dict(groups)

    def _group_by_rule(self, findings: List[Finding]) -> dict[str, List[Finding]]:
        groups = defaultdict(list)
        for f in findings:
            if f.category != FindingCategory.DEPENDENCY:
                groups[f.rule_id].append(f)
        return dict(groups)

    def _create_dependency_root_cause(self, dependency: str, findings: List[Finding]) -> Finding:
        highest_severity = max((f.severity for f in findings), key=lambda s: s.weight)
        return Finding(
            id=_rc_id("rc-dep", dependency),
            title=f"Root Cause: Vulnerable Dependency '{dependency}'",
            description=f"This dependency has {len(findings)} distinct vulnerabilities. Upgrading this single package resolves all of them.",
            severity=highest_severity,
            category=FindingCategory.DEPENDENCY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="package.json/requirements.txt", start_line=1, end_line=1),
            rule_id="root-cause-dependency",
            scanner="intelligence-correlation",
            is_root_cause=True,
            related_findings=[f.id for f in findings]
        )

    def _create_hotspot_root_cause(self, file_path: str, findings: List[Finding]) -> Finding:
        highest_severity = max((f.severity for f in findings), key=lambda s: s.weight)
        return Finding(
            id=_rc_id("rc-hot", file_path),
            title=f"Root Cause: Code Quality Hotspot in {file_path}",
            description=f"This single file contains {len(findings)} distinct issues across multiple categories. It may be a God Object or highly coupled component requiring immediate refactoring.",
            severity=highest_severity,
            category=FindingCategory.ARCHITECTURE,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path=file_path, start_line=1, end_line=1),
            rule_id="root-cause-hotspot",
            scanner="intelligence-correlation",
            is_root_cause=True,
            related_findings=[f.id for f in findings]
        )

    def _create_architectural_root_cause(self, rule_id: str, findings: List[Finding]) -> Finding:
        highest_severity = max((f.severity for f in findings), key=lambda s: s.weight)
        sample_msg = findings[0].description
        return Finding(
            id=_rc_id("rc-arch", rule_id),
            title=f"Root Cause: Architectural Flaw '{rule_id}'",
            description=f"Systemic issue detected. The rule '{rule_id}' triggered {len(findings)} times across the repository. This indicates a missing centralized security mechanism or lack of developer awareness.\nSample: {sample_msg}",
            severity=highest_severity,
            category=FindingCategory.ARCHITECTURE,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="Multiple Files", start_line=1, end_line=1),
            rule_id="root-cause-systemic",
            scanner="intelligence-correlation",
            is_root_cause=True,
            related_findings=[f.id for f in findings]
        )
