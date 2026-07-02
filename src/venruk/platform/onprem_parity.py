"""P6-12 — on-prem / air-gapped parity verification."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def verify_onprem_parity(*, project_root: Path | str | None = None) -> dict[str, Any]:
    """
    Verify Enterprise on-prem profile: local store, Ollama copilot, no cloud AI egress.
    """
    root = Path(project_root or os.environ.get("VENRUK_PROJECT_ROOT", ".")).resolve()
    store_backend = os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
    ai_provider = os.environ.get("VENRUK_AI_PROVIDER", os.environ.get("VENRUK_COPILOT_PROVIDER", "")).lower()
    ollama_host = os.environ.get("VENRUK_OLLAMA_HOST", os.environ.get("OLLAMA_HOST", ""))
    auth_mode = os.environ.get("VENRUK_AUTH_MODE", "solo").lower()
    enterprise = os.environ.get("VENRUK_ENTERPRISE_PROFILE", "0") == "1"

    checks = {
        "enterprise_profile": enterprise,
        "local_store_backend": store_backend in {"filesystem", "postgresql"},
        "ollama_configured": ai_provider == "ollama" or bool(ollama_host),
        "cloud_ai_disabled": ai_provider not in {"openai", "anthropic", "google", "mistral"},
        "production_auth_when_enterprise": (not enterprise) or auth_mode == "production",
        "project_root_writable": root.exists() and os.access(root, os.W_OK),
    }
    passed = all(checks.values())
    return {
        "status": "ok" if passed else "degraded",
        "checks": checks,
        "demo_commands": [
            "venruk scan .",
            "venruk dashboard serve",
            "venruk ask 'summarize critical findings'",
        ],
    }
