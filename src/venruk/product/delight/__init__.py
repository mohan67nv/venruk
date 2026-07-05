"""Developer Delight Engine — product composition layer (Sprint 9 Phase 9.2/9.6).

Implements the delight experiences (PC-01 + PC-02) specified in
``04_DEVELOPER_DELIGHT_ENGINE.md``. The Guardrail pipeline (§67) and Engineering
Truth Principle (§66) are the architectural spine: no experience is emitted
without passing evidence → confidence → policy → privacy → audience → tone →
safety validation.
"""
from venruk.product.delight.guardrails import (
    GuardrailPipeline,
    GuardrailRejection,
    GuardrailResult,
    ExperienceRequest,
)

__all__ = [
    "GuardrailPipeline",
    "GuardrailRejection",
    "GuardrailResult",
    "ExperienceRequest",
]
