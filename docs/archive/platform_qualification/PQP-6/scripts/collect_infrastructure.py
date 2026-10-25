"""Automated evidence collection for PQP-6 Infrastructure review."""
from __future__ import annotations

import json
from pathlib import Path

from common import ROOT, category_dir, run_cmd, write_environment_md

CATEGORY = "infrastructure"


def _exists(path: str) -> bool:
    return (ROOT / path).exists()


def collect(version: str) -> dict:
    out = category_dir(version, CATEGORY) / "bundle" / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    write_environment_md(out / "environment.md")

    artifacts = {
        "Dockerfile": _exists("Dockerfile"),
        "docker-compose.yml": _exists("docker-compose.yml"),
        "deploy/k8s": _exists("deploy/k8s"),
        "migrations": _exists("migrations"),
        "scripts/backup": _exists("scripts/backup"),
        "src/venruk/trust/jwt_auth.py": _exists("src/venruk/trust/jwt_auth.py"),
    }

    checks = {}
    if artifacts["docker-compose.yml"]:
        checks["docker_compose_validate"] = run_cmd(["docker", "compose", "config", "-q"])
    checks["jwt_rbac_tests"] = run_cmd(
        [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/unit/trust/test_jwt_rbac.py", "-q", "--tb=short"]
    )

    perf = Path(__file__).resolve().parents[2] / "PQP-5" / "evidence" / "summary.json"
    perf_ref = json.loads(perf.read_text()) if perf.exists() else {}

    summary = {
        "category": CATEGORY,
        "artifacts": artifacts,
        "checks": checks,
        "pqp5_performance_ref": perf_ref.get("sla", {}),
        "k8s_manifest_count": len(list((ROOT / "deploy/k8s").glob("*.yaml"))) if _exists("deploy/k8s") else 0,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary
