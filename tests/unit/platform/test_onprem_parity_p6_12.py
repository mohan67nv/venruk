"""P6-12 — on-prem / air-gapped parity verification."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.onprem_parity import verify_onprem_parity


def test_onprem_parity_passes_with_enterprise_profile(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ENTERPRISE_PROFILE", "1")
    monkeypatch.setenv("VENRUK_STORE_BACKEND", "filesystem")
    monkeypatch.setenv("VENRUK_AI_PROVIDER", "ollama")
    monkeypatch.setenv("VENRUK_OLLAMA_HOST", "http://127.0.0.1:11434")
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = verify_onprem_parity(project_root=tmp_path)
    assert result["status"] == "ok"
    assert all(result["checks"].values())
    assert "venruk scan ." in result["demo_commands"][0]

    evidence = {
        "sprint": "P6-12",
        "status": "passed",
        "checks": result["checks"],
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-12-onprem-parity.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")


def test_onprem_parity_fails_when_cloud_ai_enabled(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ENTERPRISE_PROFILE", "1")
    monkeypatch.setenv("VENRUK_STORE_BACKEND", "filesystem")
    monkeypatch.setenv("VENRUK_AI_PROVIDER", "openai")
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")

    result = verify_onprem_parity(project_root=tmp_path)
    assert result["status"] == "degraded"
    assert result["checks"]["cloud_ai_disabled"] is False
