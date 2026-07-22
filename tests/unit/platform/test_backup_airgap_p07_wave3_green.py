"""P-07 Wave 3 — backup/restore drill + air-gap bundle."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

CHART_DIR = Path("deploy/helm/venruk")


def _helm_available() -> bool:
    return shutil.which("helm") is not None


def test_backup_helm_values_and_template_present() -> None:
    base = (CHART_DIR / "values.yaml").read_text(encoding="utf-8")
    assert "backup:" in base
    assert "enabled: false" in base
    assert 'schedule: "0 2 * * *"' in base

    production = (CHART_DIR / "values-production.yaml").read_text(encoding="utf-8")
    assert "backup:" in production
    assert "enabled: true" in production

    template = Path("deploy/helm/venruk/templates/backup-cronjob.yaml").read_text(encoding="utf-8")
    assert "kind: CronJob" in template
    assert "venruk-backup.sh" in template
    assert "{{- if .Values.backup.enabled }}" in template


def test_helm_production_profile_renders_backup_cronjob() -> None:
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
    assert "kind: CronJob" in rendered
    assert "name: venruk-backup" in rendered
    assert "venruk-backup.sh" in rendered
    assert "claimName: venruk-backups" in rendered


def test_restore_drill_round_trip() -> None:
    env = os.environ.copy()
    env.pop("VENRUK_PROJECT_ROOT", None)
    env.pop("DATABASE_URL", None)
    env.pop("SUPABASE_DB_URL", None)
    result = subprocess.run(
        ["bash", "scripts/backup/run_restore_drill.sh"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    assert "Restore drill OK" in result.stdout


def test_airgap_bundle_build_and_verify() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "bundle"
        subprocess.run(
            ["bash", "scripts/release/build_airgap_bundle.sh", str(out)],
            check=True,
            capture_output=True,
            text=True,
        )
        tarball = out / "venruk-airgap-bundle.tar.gz"
        assert tarball.is_file()

        extract = Path(tmp) / "extract"
        extract.mkdir()
        with tarfile.open(tarball) as tf:
            tf.extractall(extract)

        bundle_dir = next(extract.iterdir())
        subprocess.run(
            ["bash", "scripts/release/verify_airgap_bundle.sh", str(bundle_dir)],
            check=True,
            capture_output=True,
            text=True,
        )

        manifest = json.loads((bundle_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["schema"] == "venruk-airgap-bundle/1.0"
        assert "deploy/helm/venruk/Chart.yaml" in manifest["files"]
