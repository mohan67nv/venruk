"""MRP-11 / IF IS9 — backup CronJob evidence."""
from __future__ import annotations

from pathlib import Path


def test_backup_cronjob_manifest_present() -> None:
    cron = Path("deploy/k8s/backup-cronjob.yaml").read_text(encoding="utf-8")
    assert "kind: CronJob" in cron
    assert "venruk-backup" in cron
    assert "venruk-backup.sh" in cron
    assert 'schedule: "0 2 * * *"' in cron
