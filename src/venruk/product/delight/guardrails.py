"""DDE Guardrail pipeline (§67) + Safety Rules (§68) + Truth Principle (§66).

Every delight/voice experience MUST pass this pipeline before output. The stages
mirror the spec exactly:

    Engineering Evidence → Confidence → Policy → Privacy → Audience → Tone → Safety → Output

No experience may bypass it (spec §67). This module is intentionally free of any
LLM/formatting concern — it validates; the LLM Formatter (§69) formats only after
a PASS.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

GUARDRAIL_VERSION = "dde-guardrail/1.0"

# §68 — content that may never be produced; individuals are never targeted.
_FORBIDDEN_TARGETS = frozenset({"developer_name", "person", "author_identity", "individual"})
_SECRET_MARKERS = ("password", "secret", "api_key", "apikey", "token", "private_key", "-----begin")


class GuardrailStage(str, Enum):
    EVIDENCE = "evidence"
    CONFIDENCE = "confidence"
    POLICY = "policy"
    PRIVACY = "privacy"
    AUDIENCE = "audience"
    TONE = "tone"
    SAFETY = "safety"


@dataclass(frozen=True)
class ExperienceRequest:
    """Input to any delight/voice experience — must carry evidence."""

    kind: str                      # roast | compliment | wrapped | story | ...
    evidence: tuple[str, ...]      # citations back to workspace/intelligence
    confidence: float              # 0..1
    audience: str = "developer"    # developer | executive | team
    tone: str = "professional"     # professional | playful | educational
    payload: dict[str, Any] = field(default_factory=dict)
    # Enterprise policy (DDE §72): experiences the org has disabled.
    disabled_experiences: frozenset[str] = frozenset()
    humor_allowed: bool = True


@dataclass(frozen=True)
class GuardrailResult:
    passed: bool
    stage_reached: GuardrailStage
    evidence: tuple[str, ...]
    confidence: float
    version: str = GUARDRAIL_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "stage_reached": self.stage_reached.value,
            "evidence": list(self.evidence),
            "confidence": self.confidence,
            "version": self.version,
        }


class GuardrailRejection(Exception):
    """Raised when an experience fails a guardrail stage."""

    def __init__(self, stage: GuardrailStage, reason: str) -> None:
        self.stage = stage
        self.reason = reason
        super().__init__(f"[{stage.value}] {reason}")


_HUMOROUS_KINDS = frozenset({"roast", "meme", "horoscope"})


class GuardrailPipeline:
    """The §67 validation pipeline. Single public entry: ``validate``."""

    MIN_CONFIDENCE = 0.5

    def validate(self, request: ExperienceRequest) -> GuardrailResult:
        self._evidence(request)
        self._confidence(request)
        self._policy(request)
        self._privacy(request)
        self._audience(request)
        self._tone(request)
        self._safety(request)
        return GuardrailResult(
            passed=True,
            stage_reached=GuardrailStage.SAFETY,
            evidence=request.evidence,
            confidence=request.confidence,
        )

    # §66 Engineering Truth Principle — no evidence, no experience.
    def _evidence(self, request: ExperienceRequest) -> None:
        if not request.evidence:
            raise GuardrailRejection(
                GuardrailStage.EVIDENCE,
                "experience has no engineering evidence (Truth Principle §66)",
            )

    def _confidence(self, request: ExperienceRequest) -> None:
        if not (0.0 <= request.confidence <= 1.0):
            raise GuardrailRejection(GuardrailStage.CONFIDENCE, "confidence out of range")
        if request.confidence < self.MIN_CONFIDENCE:
            raise GuardrailRejection(
                GuardrailStage.CONFIDENCE,
                f"confidence {request.confidence} below minimum {self.MIN_CONFIDENCE}",
            )

    # §72 enterprise policy — org may disable experiences / humor.
    def _policy(self, request: ExperienceRequest) -> None:
        if request.kind in request.disabled_experiences:
            raise GuardrailRejection(
                GuardrailStage.POLICY,
                f"experience '{request.kind}' disabled by enterprise policy (§72)",
            )
        if request.kind in _HUMOROUS_KINDS and not request.humor_allowed:
            raise GuardrailRejection(
                GuardrailStage.POLICY,
                f"humor disabled by enterprise policy; '{request.kind}' blocked (§72)",
            )

    # §68 privacy — never expose secrets/confidential data.
    def _privacy(self, request: ExperienceRequest) -> None:
        blob = " ".join(request.evidence).lower()
        for marker in _SECRET_MARKERS:
            if marker in blob:
                raise GuardrailRejection(
                    GuardrailStage.PRIVACY,
                    "evidence appears to contain a secret; refusing (§68)",
                )

    def _audience(self, request: ExperienceRequest) -> None:
        if request.audience not in {"developer", "executive", "team"}:
            raise GuardrailRejection(GuardrailStage.AUDIENCE, f"unknown audience: {request.audience}")

    def _tone(self, request: ExperienceRequest) -> None:
        if request.tone not in {"professional", "playful", "educational"}:
            raise GuardrailRejection(GuardrailStage.TONE, f"unknown tone: {request.tone}")

    # §68 safety — never target individuals.
    def _safety(self, request: ExperienceRequest) -> None:
        target = str(request.payload.get("target", "")).lower()
        if target in _FORBIDDEN_TARGETS:
            raise GuardrailRejection(
                GuardrailStage.SAFETY,
                "humor may never target individuals — only code/architecture/habits (§68)",
            )
