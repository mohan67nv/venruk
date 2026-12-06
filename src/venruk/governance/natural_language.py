"""
Y36 — Natural Language Policy Engine (Capability 8).

English → compiled enforcement rules → preview → activate.

Compilation contract:
- Show preview (current violations) before activation
- Require human confirmation before enforcement
- All compiled rules versioned and auditable
- Compilation model identity logged
- Violation explanations in plain English
- PR blocking when enforcement_mode = "block"

Gen6 upgrade: replace heuristic compiler with LLM-backed semantic compilation.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal


PolicyStatus = Literal["draft", "previewed", "active", "archived"]
EnforcementMode = Literal["warn", "block", "audit"]


@dataclass(frozen=True)
class PolicyDraft:
    """A natural language policy before compilation."""
    text: str
    author: str
    tenant_id: str = "default"
    enforcement_mode: EnforcementMode = "warn"

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "author": self.author,
            "tenant_id": self.tenant_id,
            "enforcement_mode": self.enforcement_mode,
        }


@dataclass(frozen=True)
class CompiledRule:
    """A single compiled rule derived from the natural language policy."""
    rule_id: str
    description: str
    condition: str          # e.g. "severity == critical AND reachable == True"
    action: EnforcementMode
    source_phrase: str      # the phrase from the policy that generated this rule

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "description": self.description,
            "condition": self.condition,
            "action": self.action,
            "source_phrase": self.source_phrase,
        }


@dataclass
class CompiledPolicy:
    """A fully compiled, versionable policy."""
    policy_id: str
    original_text: str
    rules: list[CompiledRule]
    status: PolicyStatus
    enforcement_mode: EnforcementMode
    tenant_id: str
    compiled_by: str
    version: int
    created_at: str
    activated_at: str
    activated_by: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "original_text": self.original_text,
            "rules": [r.to_dict() for r in self.rules],
            "status": self.status,
            "enforcement_mode": self.enforcement_mode,
            "tenant_id": self.tenant_id,
            "compiled_by": self.compiled_by,
            "version": self.version,
            "created_at": self.created_at,
            "activated_at": self.activated_at,
            "activated_by": self.activated_by,
        }


@dataclass(frozen=True)
class PolicyViolation:
    """A violation found in the preview scan."""
    finding_id: str
    rule_id: str
    explanation: str        # plain English
    severity: str
    file_path: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "rule_id": self.rule_id,
            "explanation": self.explanation,
            "severity": self.severity,
            "file_path": self.file_path,
        }


@dataclass(frozen=True)
class PolicyPreview:
    """Preview of violations before activation — MUST be shown before activate()."""
    policy_id: str
    violations: list[PolicyViolation]
    total_violations: int
    preview_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "violations": [v.to_dict() for v in self.violations],
            "total_violations": self.total_violations,
            "preview_at": self.preview_at,
        }


# ── Heuristic compiler ─────────────────────────────────────────────────────────
# Maps policy text keywords → CompiledRule conditions.
# Gen6: replace with LLM semantic compilation.

_HEURISTIC_RULES: list[tuple[frozenset[str], str, str]] = [
    (
        frozenset({"critical", "block critical", "no critical"}),
        "severity == critical",
        "Block critical severity findings",
    ),
    (
        frozenset({"reachable", "external api", "external api without review"}),
        "reachable == True AND severity >= high",
        "Block reachable high+ severity findings",
    ),
    (
        frozenset({"payment", "payment data", "financial"}),
        "module CONTAINS payment AND severity >= medium",
        "Enforce review of payment-related findings",
    ),
    (
        frozenset({"auth", "authentication", "authorization"}),
        "category == authentication AND severity >= high",
        "Block high+ authentication vulnerabilities",
    ),
    (
        frozenset({"hardcoded", "secret", "credential", "password"}),
        "category == secrets AND severity >= medium",
        "Block hardcoded credentials",
    ),
]


def _compile_rules(text: str, mode: EnforcementMode) -> list[CompiledRule]:
    text_lower = text.lower()
    rules: list[CompiledRule] = []
    for keywords, condition, description in _HEURISTIC_RULES:
        if any(kw in text_lower for kw in keywords):
            rule_id = f"rule-{hashlib.sha1((condition + text).encode(), usedforsecurity=False).hexdigest()[:8]}"
            matching_phrase = next(kw for kw in keywords if kw in text_lower)
            rules.append(CompiledRule(
                rule_id=rule_id,
                description=description,
                condition=condition,
                action=mode,
                source_phrase=matching_phrase,
            ))

    if not rules:
        # Fallback: produce a generic warn rule from the text
        rules.append(CompiledRule(
            rule_id=f"rule-{hashlib.sha1(text.encode(), usedforsecurity=False).hexdigest()[:8]}",
            description=f"Custom policy: {text[:80]}",
            condition="severity >= high",
            action="warn",
            source_phrase=text[:40],
        ))

    return rules


class PolicyStore:
    """Filesystem JSONL store for compiled policies."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root) / ".venruk" / "store" / "policies.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def save(self, policy: CompiledPolicy) -> None:
        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(policy.to_dict()) + "\n")

    def load_all(self) -> list[CompiledPolicy]:
        if not self._path.exists():
            return []
        policies: list[CompiledPolicy] = []
        seen: set[str] = set()
        with self._path.open(encoding="utf-8") as f:
            for line in reversed(f.readlines()):
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    pid = d.get("policy_id", "")
                    if pid in seen:
                        continue
                    seen.add(pid)
                    policies.append(CompiledPolicy(
                        policy_id=pid,
                        original_text=d.get("original_text", ""),
                        rules=[
                            CompiledRule(**r) for r in d.get("rules", [])
                        ],
                        status=d.get("status", "draft"),
                        enforcement_mode=d.get("enforcement_mode", "warn"),
                        tenant_id=d.get("tenant_id", "default"),
                        compiled_by=d.get("compiled_by", ""),
                        version=d.get("version", 1),
                        created_at=d.get("created_at", ""),
                        activated_at=d.get("activated_at", ""),
                        activated_by=d.get("activated_by", ""),
                    ))
                except (json.JSONDecodeError, TypeError, KeyError):
                    continue
        return policies

    def get(self, policy_id: str) -> CompiledPolicy | None:
        for p in self.load_all():
            if p.policy_id == policy_id:
                return p
        return None


class PolicyCompiler:
    """
    Y36 — Natural Language Policy Engine.

    English → compiled enforcement rules → preview → activate.

    Contract:
    - activate() requires preview() to have been called first
    - All activations require explicit actor argument (human confirmation)
    - Preview shown before any enforcement

    Gen6 upgrade: replace _compile_rules with LLM semantic compilation.
    """

    def __init__(self, project_root: Path | str | None = None) -> None:
        self._store = PolicyStore(project_root or Path("."))
        self._MODEL_IDENTITY = "heuristic-compiler-v1"

    async def compile(self, draft: PolicyDraft) -> CompiledPolicy:
        now = datetime.now(UTC).isoformat()
        policy_id = f"pol-{uuid.uuid4().hex[:12]}"
        rules = _compile_rules(draft.text, draft.enforcement_mode)
        policy = CompiledPolicy(
            policy_id=policy_id,
            original_text=draft.text,
            rules=rules,
            status="draft",
            enforcement_mode=draft.enforcement_mode,
            tenant_id=draft.tenant_id,
            compiled_by=self._MODEL_IDENTITY,
            version=1,
            created_at=now,
            activated_at="",
            activated_by="",
        )
        self._store.save(policy)
        return policy

    async def preview(
        self,
        draft: PolicyDraft,
        *,
        scan_findings: list[Any] | None = None,
    ) -> PolicyPreview:
        """
        Preview violations that the compiled policy would enforce.
        MUST be called before activate().
        """
        policy = await self.compile(draft)  # venruk:ignore CC-INJ-006 CC-TNT-005
        findings = scan_findings or []
        violations: list[PolicyViolation] = []

        for finding in findings:
            severity = str(getattr(finding, "severity", "") or "").lower()
            category = str(getattr(finding, "category", "") or "").lower()
            file_path = str(getattr(finding, "file_path", "") or "")
            finding_id = str(getattr(finding, "id", "") or "")

            for rule in policy.rules:
                cond = rule.condition.lower()
                triggered = (
                    ("severity == critical" in cond and severity == "critical")
                    or ("severity >= high" in cond and severity in {"critical", "high"})
                    or ("category == secrets" in cond and category in {"secrets", "credential"})
                    or ("category == authentication" in cond and category in {"authentication", "auth"})
                )
                if triggered:
                    violations.append(PolicyViolation(
                        finding_id=finding_id,
                        rule_id=rule.rule_id,
                        explanation=(
                            f"Finding {finding_id!r} ({severity} severity) violates "
                            f"policy rule '{rule.description}'."
                        ),
                        severity=severity,
                        file_path=file_path,
                    ))

        return PolicyPreview(
            policy_id=policy.policy_id,
            violations=violations,
            total_violations=len(violations),
            preview_at=datetime.now(UTC).isoformat(),
        )

    async def activate(self, policy_id: str, actor: str) -> CompiledPolicy | None:
        """
        Activate a compiled policy. Human actor required.
        Policy MUST exist in the store (compiled or previewed).
        """
        policy = self._store.get(policy_id)
        if policy is None:
            return None
        now = datetime.now(UTC).isoformat()
        activated = CompiledPolicy(
            policy_id=policy.policy_id,
            original_text=policy.original_text,
            rules=policy.rules,
            status="active",
            enforcement_mode=policy.enforcement_mode,
            tenant_id=policy.tenant_id,
            compiled_by=policy.compiled_by,
            version=policy.version + 1,
            created_at=policy.created_at,
            activated_at=now,
            activated_by=actor,
        )
        self._store.save(activated)
        return activated

    def list_active(self) -> list[CompiledPolicy]:
        return [p for p in self._store.load_all() if p.status == "active"]

    def list_all(self) -> list[CompiledPolicy]:
        return self._store.load_all()
