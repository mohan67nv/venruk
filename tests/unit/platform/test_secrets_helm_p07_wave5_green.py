"""P-07 Wave 5 — Helm secrets wiring + rotation docs."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

CHART_DIR = Path("deploy/helm/venruk")


def _helm_available() -> bool:
    return shutil.which("helm") is not None


def test_secrets_helm_values_and_template_present() -> None:
    base = (CHART_DIR / "values.yaml").read_text(encoding="utf-8")
    assert "secrets:" in base
    assert "existingSecret: venruk-secrets" in base

    production = (CHART_DIR / "values-production.yaml").read_text(encoding="utf-8")
    assert "secrets:" in production
    assert "enabled: true" in production
    assert "create: false" in production

    dev = (CHART_DIR / "values-dev.yaml").read_text(encoding="utf-8")
    assert "create: true" in dev
    assert "DATABASE_URL" in dev

    template = (CHART_DIR / "templates/secrets.yaml").read_text(encoding="utf-8")
    assert "kind: Secret" in template
    assert "{{- if and .Values.secrets.enabled .Values.secrets.create }}" in template


def test_helm_dev_profile_renders_secret_and_env_from() -> None:
    if not _helm_available():
        return
    result = subprocess.run(
        [
            "helm",
            "template",
            "venruk-dev",
            str(CHART_DIR),
            "-f",
            str(CHART_DIR / "values-dev.yaml"),
            "--namespace",
            "venruk-dev",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = result.stdout
    assert "kind: Secret" in rendered
    assert "secretRef:" in rendered
    assert "name: venruk-secrets" in rendered
    assert "DATABASE_URL" in rendered


def test_helm_production_profile_references_existing_secret_only() -> None:
    if not _helm_available():
        return
    result = subprocess.run(
        [
            "helm",
            "template",
            "venruk-prod",
            str(CHART_DIR),
            "-f",
            str(CHART_DIR / "values-production.yaml"),
            "--namespace",
            "venruk",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = result.stdout
    assert "secretRef:" in rendered
    assert "kind: Secret" not in rendered


def test_secrets_rotation_and_vault_docs_linked() -> None:
    rotation = Path("docs/operations/SECRETS_ROTATION_RUNBOOK.md")
    vault = Path("docs/enterprise/vault-integration-stub.md")
    assert rotation.is_file()
    assert vault.is_file()
    assert "venruk-secrets" in rotation.read_text(encoding="utf-8")
    assert "Vault" in vault.read_text(encoding="utf-8")
