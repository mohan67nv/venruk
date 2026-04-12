"""Built-in v2 rule packs — Sprint P5-2."""
from __future__ import annotations

import re

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from venruk.scanners.rulepack.models import (
    RuleCategory,
    RuleDefinition,
    RuleMetadata,
    RulePackManifest,
    RuleSeverity,
    build_rule_trust,
)
from venruk.scanners.rulepack.registry import RulePackRegistry

_PACK_VERSION = "2.0.0"


def _finding(
    rule_id: str,
    title: str,
    file_path: str,
    line: int,
    severity: Severity,
    scanner: str = "sast",
) -> Finding:
    return Finding(
        id=f"{rule_id}:{file_path}:{line}",
        rule_id=rule_id,
        title=title,
        description=title,
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        scanner=scanner,
    )


def _regex_rule(
    *,
    rule_id: str,
    title: str,
    category: RuleCategory,
    severity: RuleSeverity,
    languages: tuple[str, ...],
    pattern: str,
    pack_id: str,
    message: str | None = None,
) -> RuleDefinition:
    compiled = re.compile(pattern)
    sev_map = {
        RuleSeverity.CRITICAL: Severity.CRITICAL,
        RuleSeverity.HIGH: Severity.HIGH,
        RuleSeverity.MEDIUM: Severity.MEDIUM,
        RuleSeverity.LOW: Severity.LOW,
        RuleSeverity.INFO: Severity.INFO,
    }

    def execute(_ctx: ScanContext, file_path: str, content: str) -> list[Finding]:
        hits: list[Finding] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if compiled.search(line):
                hits.append(
                    _finding(
                        rule_id,
                        message or title,
                        file_path,
                        idx,
                        sev_map[severity],
                    )
                )
        return hits

    meta = RuleMetadata(
        rule_id=rule_id,
        title=title,
        description=title,
        category=category,
        severity=severity,
        tags=("phase5", "v2"),
        languages=languages,
        trust=build_rule_trust(
            rule_id=rule_id,
            pack_id=pack_id,
            pack_version=_PACK_VERSION,
            content=f"{rule_id}:{pattern}",
        ),
    )
    return RuleDefinition(metadata=meta, execute=execute)


def _register_pack(
    registry: RulePackRegistry,
    *,
    pack_id: str,
    name: str,
    languages: tuple[str, ...],
    rules: list[RuleDefinition],
) -> None:
    manifest = RulePackManifest(
        pack_id=pack_id,
        name=name,
        version=_PACK_VERSION,
        description=f"Phase 5 v2 rule pack — {name}",
        languages=languages,
        rule_count=len(rules),
        tags=("v2", "phase5"),
    )
    registry.register(manifest, rules)


def load_builtin_packs(registry: RulePackRegistry) -> None:
    if registry.pack_ids:
        return

    python_rules = [
        _regex_rule(
            rule_id="CC-PY2-001",
            title="Use of eval() detected",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("python",),
            pattern=r"\beval\s*\(",
            pack_id="pack-v2-python",
        ),
        _regex_rule(
            rule_id="CC-PY2-002",
            title="Use of exec() detected",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("python",),
            pattern=r"\bexec\s*\(",
            pack_id="pack-v2-python",
        ),
        _regex_rule(
            rule_id="CC-PY2-003",
            title="Hardcoded password assignment",
            category=RuleCategory.SECRETS,
            severity=RuleSeverity.MEDIUM,
            languages=("python",),
            pattern=r"(?i)(password|passwd|pwd)\s*=\s*['\"][^'\"]+['\"]",
            pack_id="pack-v2-python",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-python",
        name="Python Security v2",
        languages=("python",),
        rules=python_rules,
    )

    js_rules = [
        _regex_rule(
            rule_id="CC-JS2-001",
            title="Dangerous eval in JavaScript",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("javascript", "typescript"),
            pattern=r"\beval\s*\(",
            pack_id="pack-v2-javascript",
        ),
        _regex_rule(
            rule_id="CC-JS2-002",
            title="innerHTML assignment",
            category=RuleCategory.WEB,
            severity=RuleSeverity.MEDIUM,
            languages=("javascript", "typescript"),
            pattern=r"\.innerHTML\s*=",
            pack_id="pack-v2-javascript",
        ),
        _regex_rule(
            rule_id="CC-JS2-003",
            title="document.write usage",
            category=RuleCategory.WEB,
            severity=RuleSeverity.LOW,
            languages=("javascript", "typescript"),
            pattern=r"document\.write\s*\(",
            pack_id="pack-v2-javascript",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-javascript",
        name="JavaScript/TypeScript Security v2",
        languages=("javascript", "typescript"),
        rules=js_rules,
    )

    go_rules = [
        _regex_rule(
            rule_id="CC-GO2-001",
            title="Weak random source in Go",
            category=RuleCategory.CRYPTO,
            severity=RuleSeverity.MEDIUM,
            languages=("go",),
            pattern=r"math/rand",
            pack_id="pack-v2-go",
        ),
        _regex_rule(
            rule_id="CC-GO2-002",
            title="Gosec-style SQL format string",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("go",),
            pattern=r"fmt\.Sprintf\s*\(\s*\"SELECT",
            pack_id="pack-v2-go",
        ),
        _regex_rule(
            rule_id="CC-GO2-003",
            title="Insecure TLS skip verify",
            category=RuleCategory.CRYPTO,
            severity=RuleSeverity.HIGH,
            languages=("go",),
            pattern=r"InsecureSkipVerify\s*:\s*true",
            pack_id="pack-v2-go",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-go",
        name="Go Security v2",
        languages=("go",),
        rules=go_rules,
    )

    tf_rules = [
        _regex_rule(
            rule_id="CC-TF2-001",
            title="S3 bucket public ACL",
            category=RuleCategory.IAC,
            severity=RuleSeverity.HIGH,
            languages=("terraform",),
            pattern=r"acl\s*=\s*\"public-read\"",
            pack_id="pack-v2-terraform",
        ),
        _regex_rule(
            rule_id="CC-TF2-002",
            title="Security group allows all ingress",
            category=RuleCategory.IAC,
            severity=RuleSeverity.CRITICAL,
            languages=("terraform",),
            pattern=r"0\.0\.0\.0/0",
            pack_id="pack-v2-terraform",
        ),
        _regex_rule(
            rule_id="CC-TF2-003",
            title="Unencrypted RDS instance",
            category=RuleCategory.IAC,
            severity=RuleSeverity.MEDIUM,
            languages=("terraform",),
            pattern=r"storage_encrypted\s*=\s*false",
            pack_id="pack-v2-terraform",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-terraform",
        name="Terraform Security v2",
        languages=("terraform",),
        rules=tf_rules,
    )

    java_rules = [
        _regex_rule(
            rule_id="CC-JV2-001",
            title="Runtime.exec usage",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("java",),
            pattern=r"Runtime\.getRuntime\s*\(\s*\)\.exec",
            pack_id="pack-v2-java",
        ),
        _regex_rule(
            rule_id="CC-JV2-002",
            title="DES cipher usage",
            category=RuleCategory.CRYPTO,
            severity=RuleSeverity.MEDIUM,
            languages=("java",),
            pattern=r"Cipher\.getInstance\s*\(\s*\"DES",
            pack_id="pack-v2-java",
        ),
        _regex_rule(
            rule_id="CC-JV2-003",
            title="SQL string concatenation",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("java",),
            pattern=r"\"SELECT .+\"\s*\+",
            pack_id="pack-v2-java",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-java",
        name="Java Security v2",
        languages=("java",),
        rules=java_rules,
    )

    csharp_rules = [
        _regex_rule(
            rule_id="CC-CS2-001",
            title="Process.Start with user input",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("csharp",),
            pattern=r"Process\.Start\s*\(",
            pack_id="pack-v2-csharp",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-csharp",
        name="C# Security v2",
        languages=("csharp",),
        rules=csharp_rules,
    )

    ruby_rules = [
        _regex_rule(
            rule_id="CC-RB2-001",
            title="Dangerous eval in Ruby",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("ruby",),
            pattern=r"\beval\s*\(",
            pack_id="pack-v2-ruby",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-ruby",
        name="Ruby Security v2",
        languages=("ruby",),
        rules=ruby_rules,
    )

    php_rules = [
        _regex_rule(
            rule_id="CC-PH2-001",
            title="Use of eval in PHP",
            category=RuleCategory.INJECTION,
            severity=RuleSeverity.HIGH,
            languages=("php",),
            pattern=r"\beval\s*\(",
            pack_id="pack-v2-php",
        ),
    ]
    _register_pack(
        registry,
        pack_id="pack-v2-php",
        name="PHP Security v2",
        languages=("php",),
        rules=php_rules,
    )
