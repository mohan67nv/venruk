"""CC-INFRA-* unified rule namespace for infrastructure scanners."""

from __future__ import annotations

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)

INFRA_RULE_IDS: tuple[str, ...] = (
    "CC-INFRA-001",  # Docker unpinned image
    "CC-INFRA-002",  # Docker root user
    "CC-INFRA-003",  # Docker secret in ENV
    "CC-INFRA-004",  # Docker SSH port
    "CC-INFRA-005",  # Docker dangerous capability
    "CC-INFRA-006",  # K8s privileged container
    "CC-INFRA-007",  # K8s hostPath mount
    "CC-INFRA-008",  # K8s automount SA token
    "CC-INFRA-009",  # K8s missing NetworkPolicy
    "CC-INFRA-010",  # K8s privilege escalation
    "CC-INFRA-011",  # TF open security group
    "CC-INFRA-012",  # TF unencrypted S3
    "CC-INFRA-013",  # TF hardcoded credentials
    "CC-INFRA-014",  # TF IAM wildcard
    "CC-INFRA-015",  # TF public RDS
    "CC-INFRA-016",  # Missing CSP header config
    "CC-INFRA-017",  # Missing frame/trusted-types headers
    "CC-INFRA-018",  # Exposed internal LoadBalancer
)

LEGACY_MAP: dict[str, str] = {
    "DOCKER-001": "CC-INFRA-001",
    "DOCKER-002": "CC-INFRA-004",
    "DOCKER-003": "CC-INFRA-002",
    "K8S-001": "CC-INFRA-006",
    "K8S-002": "CC-INFRA-009",
    "K8S-003": "CC-INFRA-010",
    "IAC-TF-001": "CC-INFRA-011",
    "IAC-TF-002": "CC-INFRA-012",
    "IAC-TF-003": "CC-INFRA-013",
}


def infra_rule_ids() -> set[str]:
    return set(INFRA_RULE_IDS)


def infra_finding(
    rule_id: str,
    title: str,
    description: str,
    severity: Severity,
    file_path: str,
    scanner: str,
    *,
    start_line: int = 1,
    end_line: int | None = None,
    snippet: str = "",
    legacy_rule_id: str | None = None,
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH,
) -> Finding:
    meta: dict[str, object] = {"infra_surface": True}
    if legacy_rule_id:
        meta["legacy_rule_id"] = legacy_rule_id
    return Finding(
        id=rule_id,
        title=title,
        description=description,
        severity=severity,
        category=FindingCategory.CONFIGURATION,
        confidence=confidence,
        location=Location(
            file_path=file_path,
            start_line=start_line,
            end_line=end_line or start_line,
            snippet=snippet,
        ),
        rule_id=rule_id,
        scanner=scanner,
        metadata=meta,
    )
