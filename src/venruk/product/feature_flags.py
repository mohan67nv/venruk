"""Product-layer feature flags — per-capability independent deploy (Sprint 9).

Distinct from ``venruk.engineering_os.feature_flags`` (platform/Gen6 gating). These
flags gate PRODUCT capabilities so each PC-* can ship independently. Enabled by
default (product MVP); disable via ``VENRUK_PRODUCT_<NAME>=false`` environment var.
"""
from __future__ import annotations

import os

PRODUCT_FLAGS: tuple[str, ...] = (
    "product.identity",
    "product.voice",
    "product.copilot",
    "product.fix_agent",
    "product.enterprise",
    "product.delight",
    "product.execution",
    "product.execution.auto_apply",
    "product.execution.ci_recovery",
    "product.knowledge",
    "product.knowledge.sync",
    "product.knowledge.external_targets",
    "product.knowledge.due_diligence",
    "product.learning",
    "product.learning.calibration",
    "product.learning.wisdom",
)

# EEP / EKPP sub-flags default OFF (Strategy Phases 2/3 gated separately, §22).
_DEFAULT_OFF: frozenset[str] = frozenset(
    {
        "product.execution.auto_apply",
        "product.execution.ci_recovery",
        "product.knowledge.sync",
        "product.knowledge.external_targets",
        "product.knowledge.due_diligence",
        "product.learning.calibration",
        "product.learning.wisdom",
    }
)

_ENV_PREFIX = "VENRUK_PRODUCT_"


def _env_key(flag: str) -> str:
    # "product.identity" -> "VENRUK_PRODUCT_IDENTITY"
    # "product.execution.auto_apply" -> "VENRUK_PRODUCT_EXECUTION_AUTO_APPLY"
    suffix = flag.split(".", 1)[-1].upper().replace(".", "_")
    return f"{_ENV_PREFIX}{suffix}"


def is_product_enabled(flag: str) -> bool:
    """Product flags default ON (except _DEFAULT_OFF); env var overrides."""
    if flag not in PRODUCT_FLAGS:
        raise KeyError(f"Unknown product flag: {flag}")
    raw = os.environ.get(_env_key(flag))
    if raw is None:
        return flag not in _DEFAULT_OFF
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def product_flag_snapshot() -> dict[str, bool]:
    return {flag: is_product_enabled(flag) for flag in PRODUCT_FLAGS}
