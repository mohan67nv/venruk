"""P-07 Wave 1 — Helm environment profiles + staging deploy validation."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

CHART_DIR = Path("deploy/helm/venruk")
PROFILES = ("dev", "staging", "production")


def _helm_available() -> bool:
    return shutil.which("helm") is not None


def test_helm_profile_values_exist() -> None:
    for profile in PROFILES:
        path = CHART_DIR / f"values-{profile}.yaml"
        assert path.is_file(), f"missing {path}"
        text = path.read_text(encoding="utf-8")
        assert f"profile: {profile}" in text
        assert "cells:" in text
        assert "config:" in text


def test_helm_template_staging_profile_renders() -> None:
    if not _helm_available():
        return
    values = CHART_DIR / "values-staging.yaml"
    result = subprocess.run(
        [
            "helm",
            "template",
            "venruk-staging",
            str(CHART_DIR),
            "-f",
            str(values),
            "--namespace",
            "venruk-staging",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = result.stdout
    assert "venruk.dev/profile: staging" in rendered
    assert "venruk-api" in rendered
    assert "venruk-dashboard" in rendered
    assert "venruk-worker" in rendered
    assert "/health/ready" in rendered
    assert "VENRUK_STORE_BACKEND" in rendered
    assert "prometheus.io/scrape" in rendered


def test_helm_lint_all_profiles() -> None:
    if not _helm_available():
        return
    subprocess.run(["helm", "lint", str(CHART_DIR)], check=True)
    for profile in PROFILES:
        subprocess.run(
            ["helm", "lint", str(CHART_DIR), "-f", str(CHART_DIR / f"values-{profile}.yaml")],
            check=True,
        )
