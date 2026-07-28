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
from venruk.product.delight.engines import DelightEngines, DelightExperience
from venruk.product.delight.runtime import (
    DelightPolicy,
    DelightRuntime,
    get_delight_runtime,
    reset_delight_runtime,
)

__all__ = [
    "GuardrailPipeline",
    "GuardrailRejection",
    "GuardrailResult",
    "ExperienceRequest",
    "DelightEngines",
    "DelightExperience",
    "DelightPolicy",
    "DelightRuntime",
    "get_delight_runtime",
    "reset_delight_runtime",
]
