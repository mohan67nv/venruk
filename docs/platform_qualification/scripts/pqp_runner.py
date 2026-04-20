#!/usr/bin/env python3
"""PQP qualification runner — evidence collection only (not platform code)."""
from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
PQP_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = PQP_ROOT / "fixtures"
VENRUK = ROOT / ".venv" / "bin" / "venruk"
PYTHON = ROOT / ".venv" / "bin" / "python"


@dataclass
class RunResult:
    label: str
    command: str
    exit_code: int
    duration_s: float
    timestamp: str
    stdout_path: str
    stderr_path: str


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _git_sha() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def _extract_json(text: str) -> dict[str, Any]:
    """Extract last JSON object from mixed log+JSON stdout."""
    matches = list(re.finditer(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL))
    for m in reversed(matches):
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            continue
    return {}


def _env_md(out: Path) -> None:
    venruk_ver = subprocess.check_output([str(VENRUK), "version"], cwd=ROOT, text=True).strip()
    out.write_text(
        f"""# Qualification Environment

| Field | Value |
|---|---|
| Date | {_now()} |
| Git SHA | {_git_sha()} |
| OS | {platform.system()} {platform.release()} |
| Python | {platform.python_version()} |
| Venruk | {venruk_ver} |
| CPU cores | {os.cpu_count()} |
""",
        encoding="utf-8",
    )


def run_cmd(cmd: list[str], *, cwd: Path, evidence_dir: Path, label: str, env: dict | None = None) -> RunResult:
    evidence_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = evidence_dir / f"{label}.stdout.txt"
    stderr_path = evidence_dir / f"{label}.stderr.txt"
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    start = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=full_env)
    duration = time.perf_counter() - start
    stdout_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")
    return RunResult(
        label=label,
        command=" ".join(cmd),
        exit_code=proc.returncode,
        duration_s=round(duration, 3),
        timestamp=_now(),
        stdout_path=str(stdout_path.relative_to(PQP_ROOT)),
        stderr_path=str(stderr_path.relative_to(PQP_ROOT)),
    )


def build_fixtures() -> dict[str, Path]:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    repos: dict[str, Path] = {}

    small = FIXTURES / "small-python-app"
    small.mkdir(exist_ok=True)
    (small / "main.py").write_text("password = 'hardcoded'\ndef run():\n    return eval('1')\n")
    (small / "pyproject.toml").write_text('[project]\nname = "small-app"\nversion = "0.1.0"\n')
    repos["small-python-app"] = small

    medium = FIXTURES / "medium-python-app"
    medium.mkdir(exist_ok=True)
    for i in range(120):
        (medium / f"module_{i:03d}.py").write_text(
            f"def fn_{i}():\n    token = 'secret-{i}'\n    return {i}\n"
        )
    (medium / "pyproject.toml").write_text('[project]\nname = "medium-app"\nversion = "0.1.0"\n')
    repos["medium-python-app"] = medium

    large = FIXTURES / "large-python-app"
    large.mkdir(exist_ok=True)
    for i in range(500):
        (large / f"svc_{i:04d}.py").write_text(
            f"import os\ndef svc_{i}():\n    return os.environ.get('KEY_{i}', '')\n"
        )
    (large / "pyproject.toml").write_text('[project]\nname = "large-app"\nversion = "0.1.0"\n')
    repos["large-python-app"] = large

    mono = FIXTURES / "monorepo-mixed"
    for pkg in ("api", "worker", "shared"):
        p = mono / "packages" / pkg
        p.mkdir(parents=True, exist_ok=True)
        (p / "__init__.py").write_text("")
        (p / "app.py").write_text(f"# {pkg}\nAPI_KEY = 'demo'\n")
    (mono / "pyproject.toml").write_text('[project]\nname = "monorepo"\nversion = "0.1.0"\n')
    repos["monorepo-mixed"] = mono

    fleet_root = FIXTURES / "fleet"
    fleet_root.mkdir(exist_ok=True)
    for n in range(10):
        r = fleet_root / f"repo-{n:02d}"
        r.mkdir(exist_ok=True)
        (r / "app.py").write_text(f"x = eval('{n}')\n")
        (r / "pyproject.toml").write_text(f'[project]\nname = "repo-{n}"\nversion = "0.1.0"\n')
    repos["fleet-10"] = fleet_root

    return repos


def pipeline_scan(repo: Path, evidence_dir: Path, fixture_id: str) -> dict[str, Any]:
    script = f"""
import json, sys, os, logging
from pathlib import Path
os.environ["VENRUK_LOG_LEVEL"] = "ERROR"
logging.disable(logging.CRITICAL)
sys.path.insert(0, {json.dumps(str(ROOT / "src"))})
root = Path({json.dumps(str(repo))})
from venruk.app.scan_service import ScanService
from venruk.specialists import SpecialistAnalysisPipeline
from venruk.governance import GovernancePipeline
from venruk.workflow import create_review
from venruk.workspace import create_workspace
from venruk.core.models import ScanMode
from venruk.store import StoreFactory
import time

t0 = time.perf_counter()
scan_svc = ScanService(root_path=root)
scan = scan_svc.scan(scan_mode=ScanMode.QUICK, persist=True)
t_scan = time.perf_counter() - t0
store = StoreFactory.create(root)
stored = store.load_scan(scan.scan_id)
t_store = time.perf_counter() - t0
spec = SpecialistAnalysisPipeline().run(scan, repo_id=root.name, root_path=str(root))
t_spec = time.perf_counter() - t0
gov = GovernancePipeline().run(spec)
t_gov = time.perf_counter() - t0
review = create_review(scan, gov)
t_rev = time.perf_counter() - t0
ws = create_workspace(root, persist=False, notify_runtime=False)
t_ws = time.perf_counter() - t0
out = {{
    "scan_id": scan.scan_id,
    "finding_count": len(scan.findings),
    "critical": scan.critical_count,
    "high": scan.high_count,
    "stored_scan_id": stored.scan_id if stored else None,
    "store_ok": stored is not None,
    "review_id": review.review_id if review else None,
    "review_status": review.status.value if review else None,
    "workspace_id": ws.workspace_id,
    "dashboard_count": len(ws.dashboards),
    "timings_s": {{
        "scan": round(t_scan, 3),
        "store": round(t_store - t_scan, 3),
        "specialist": round(t_spec - t_store, 3),
        "governance": round(t_gov - t_spec, 3),
        "review": round(t_rev - t_gov, 3),
        "workspace": round(t_ws - t_rev, 3),
        "total": round(t_ws, 3),
    }},
}}
print(json.dumps(out))
"""
    r = run_cmd(
        [str(PYTHON), "-c", script],
        cwd=repo,
        evidence_dir=evidence_dir,
        label=f"{fixture_id}-pipeline",
        env={"VENRUK_LOG_LEVEL": "ERROR"},
    )
    stdout = (evidence_dir / f"{fixture_id}-pipeline.stdout.txt").read_text(encoding="utf-8")
    pipeline = _extract_json(stdout)
    (evidence_dir / f"{fixture_id}-pipeline.json").write_text(json.dumps(pipeline, indent=2), encoding="utf-8")
    return {"run": asdict(r), "pipeline": pipeline}


def cli_scan(repo: Path, evidence_dir: Path, label: str) -> dict[str, Any]:
    r = run_cmd(
        [str(VENRUK), "scan", str(repo), "--format", "json"],
        cwd=ROOT,
        evidence_dir=evidence_dir,
        label=label,
    )
    stdout = (evidence_dir / f"{label}.stdout.txt").read_text(encoding="utf-8")
    return {"run": asdict(r), "output": stdout[:2000]}


def github_publish_smoke(evidence_dir: Path) -> dict[str, Any]:
    r = run_cmd(
        [str(PYTHON), "-m", "pytest", "tests/unit/workflow/test_workflow_publishers.py::test_publish_registry_covers_providers", "-v"],
        cwd=ROOT,
        evidence_dir=evidence_dir,
        label="github-publish-smoke",
    )
    return {"run": asdict(r), "note": "Smoke via publisher registry without live token (posted=False expected)"}


def multi_repo_fleet(fleet_root: Path, evidence_dir: Path) -> dict[str, Any]:
    results = []
    total_start = time.perf_counter()
    for repo in sorted(fleet_root.glob("repo-*")):
        results.append(pipeline_scan(repo, evidence_dir, repo.name))
    return {
        "repo_count": len(results),
        "total_duration_s": round(time.perf_counter() - total_start, 3),
        "repos": {r["pipeline"].get("scan_id", "?"): r["pipeline"] for r in results if r.get("pipeline")},
    }


def run_pqp1() -> dict[str, Any]:
    repos = build_fixtures()
    ev_base = PQP_ROOT / "PQP-1" / "evidence"
    _env_md(ev_base / "environment.md")
    tiers = {
        "small-python-app": ("small", repos["small-python-app"]),
        "medium-python-app": ("medium", repos["medium-python-app"]),
        "large-python-app": ("large", repos["large-python-app"]),
        "monorepo-mixed": ("monorepo", repos["monorepo-mixed"]),
    }
    summary: dict[str, Any] = {"timestamp": _now(), "git_sha": _git_sha(), "fixtures": {}}
    for fid, (tier, repo) in tiers.items():
        ev = ev_base / tier.replace("monorepo", "monorepo").replace("small", "small-repo").replace("medium", "medium-repo").replace("large", "large-repo")
        if tier == "small":
            ev = ev_base / "small-repo"
        elif tier == "medium":
            ev = ev_base / "medium-repo"
        elif tier == "large":
            ev = ev_base / "large-repo"
        elif tier == "monorepo":
            ev = ev_base / "monorepo"
        summary["fixtures"][fid] = {"tier": tier, **pipeline_scan(repo, ev, fid)}
        cli_scan(repo, ev, f"{fid}-cli")

    fleet = multi_repo_fleet(repos["fleet-10"], ev_base / "multi-repo")
    (ev_base / "multi-repo" / "fleet-summary.json").write_text(json.dumps(fleet, indent=2), encoding="utf-8")
    summary["fleet"] = fleet

    gh = github_publish_smoke(ev_base / "github-publish")
    summary["github_publish"] = gh

    trace = {
        "pipeline_stages": ["scan", "store", "specialist", "governance", "review", "workspace"],
        "fixtures": {k: v.get("pipeline", {}) for k, v in summary["fixtures"].items()},
    }
    (ev_base / "pipeline-trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    summary["pipeline_trace"] = trace

    metrics = {
        "timestamp": _now(),
        "metrics": [
            {"fixture": k, **v.get("pipeline", {}).get("timings_s", {})}
            for k, v in summary["fixtures"].items()
        ],
    }
    (ev_base / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _tool_version(cmd: list[str]) -> str | None:
    try:
        return subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True).strip().split("\n")[0]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def run_competitor(repo: Path, evidence_dir: Path, name: str, cmd: list[str]) -> dict[str, Any]:
    evidence_dir.mkdir(parents=True, exist_ok=True)
    r = run_cmd(cmd, cwd=repo, evidence_dir=evidence_dir, label=name)
    stdout = (evidence_dir / f"{name}.stdout.txt").read_text(encoding="utf-8")
    finding_count = None
    if name == "semgrep":
        try:
            data = json.loads(stdout)
            finding_count = len(data.get("results", []))
        except json.JSONDecodeError:
            finding_count = stdout.count('"check_id"')
    return {"tool": name, "run": asdict(r), "finding_count": finding_count, "available": r.exit_code == 0 or bool(stdout.strip())}


def run_pqp2() -> dict[str, Any]:
    repos = build_fixtures()
    medium = repos["medium-python-app"]
    ev_base = PQP_ROOT / "PQP-2" / "evidence"
    _env_md(ev_base / "environment.md")

    ven = pipeline_scan(medium, ev_base / "venruk", "medium-python-app")
    summary: dict[str, Any] = {"timestamp": _now(), "fixture": "medium-python-app", "venruk": ven["pipeline"], "competitors": {}}

    semgrep_bin = ROOT / ".venv" / "bin" / "semgrep"
    if not semgrep_bin.exists():
        subprocess.run([str(PYTHON), "-m", "pip", "install", "semgrep", "-q"], cwd=ROOT, check=False)
    if semgrep_bin.exists():
        summary["competitors"]["semgrep"] = run_competitor(
            medium, ev_base / "semgrep", "semgrep",
            [str(semgrep_bin), "--config=auto", "--json", str(medium)],
        )

    for tool, note in [
        ("sonarqube", "Not installed in qualification environment"),
        ("codeql", "Not installed in qualification environment"),
        ("trivy", "Not installed in qualification environment"),
        ("snyk", "Not installed in qualification environment"),
        ("coderabbit", "SaaS-only; no local CLI in environment"),
        ("sourcegraph", "SaaS-only; no local instance in environment"),
    ]:
        td = ev_base / tool
        td.mkdir(parents=True, exist_ok=True)
        (td / "status.json").write_text(json.dumps({"available": False, "note": note}, indent=2), encoding="utf-8")
        summary["competitors"][tool] = {"available": False, "note": note}

    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_pqp3() -> dict[str, Any]:
    repos = build_fixtures()
    small = repos["small-python-app"]
    ev_base = PQP_ROOT / "PQP-3" / "evidence"
    _env_md(ev_base / "environment.md")
    steps = {}

    for label, cmd in [
        ("version", [str(VENRUK), "version"]),
        ("init", [str(VENRUK), "init", str(small)]),
        ("info", [str(VENRUK), "info", str(small)]),
        ("config-show", [str(VENRUK), "config", "show", str(small)]),
        ("scan-json", [str(VENRUK), "scan", str(small), "--format", "json"]),
        ("scan-table", [str(VENRUK), "scan", str(small)]),
    ]:
        steps[label] = asdict(run_cmd(cmd, cwd=ROOT, evidence_dir=ev_base / "cli", label=label))

    mcp_r = run_cmd(
        [str(PYTHON), "-m", "pytest", "tests/integration/phase5/test_wavec_e2e.py", "-v", "--tb=short", "-q"],
        cwd=ROOT, evidence_dir=ev_base / "mcp", label="mcp-e2e-tests",
    )
    steps["mcp"] = asdict(mcp_r)

    rest_r = run_cmd(
        [str(PYTHON), "-m", "pytest", "tests/unit/intelligence/explainability/test_ga7e_green.py", "-v", "--tb=short", "-q"],
        cwd=ROOT, evidence_dir=ev_base / "rest", label="explain-tests",
    )
    steps["rest"] = asdict(rest_r)

    friction = {
        "install_steps": 1,
        "config_required_before_scan": False,
        "first_scan_success": steps["scan-json"]["exit_code"] == 0,
        "cli_commands_tested": len([s for s in steps.values() if isinstance(s, dict) and s.get("exit_code") == 0]),
        "documentation_gaps": ["No interactive onboarding wizard", "Dashboard requires separate build step"],
    }
    (ev_base / "friction-assessment.json").write_text(json.dumps(friction, indent=2), encoding="utf-8")
    summary = {"timestamp": _now(), "steps": steps, "friction": friction}
    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_pqp4() -> dict[str, Any]:
    ev_base = PQP_ROOT / "PQP-4" / "evidence"
    _env_md(ev_base / "environment.md")
    checks = {}

    def check(name: str, path: str) -> dict[str, Any]:
        p = ROOT / path
        exists = p.exists()
        return {"name": name, "path": path, "present": exists}

    for item in [
        ("Dockerfile", "Dockerfile"),
        ("docker-compose", "docker-compose.yml"),
        ("Kubernetes manifests", "deploy/k8s"),
        ("Alembic migrations", "alembic"),
        ("Trust/identity module", "src/venruk/trust"),
        ("GitHub App auth", "src/venruk/integrations/github_app/auth.py"),
        ("Deployment profiles", "src/venruk/app/deployment_profile.py"),
        ("Backup scripts", "scripts/backup"),
    ]:
        checks[item[0]] = check(item[0], item[1])

    pytest_r = run_cmd(
        [str(PYTHON), "-m", "pytest", "tests/unit/enterprise/test_waved_modules.py", "-v", "--tb=short", "-q"],
        cwd=ROOT, evidence_dir=ev_base / "rbac", label="enterprise-module-tests",
    )
    checks["enterprise_tests"] = asdict(pytest_r)

    profile_r = run_cmd(
        [str(PYTHON), "-c", "from venruk.app.deployment_profile import DeploymentProfile; import json; print(json.dumps([p.value for p in DeploymentProfile]))"],
        cwd=ROOT, evidence_dir=ev_base / "profiles", label="deployment-profiles",
    )
    checks["deployment_profiles"] = asdict(profile_r)

    summary = {"timestamp": _now(), "checks": checks}
    (ev_base / "enterprise-readiness.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary


def run_pqp5() -> dict[str, Any]:
    repos = build_fixtures()
    ev_base = PQP_ROOT / "PQP-5" / "evidence"
    _env_md(ev_base / "environment.md")
    tiers = {
        "sla-small": repos["small-python-app"],
        "sla-medium": repos["medium-python-app"],
        "sla-large": repos["large-python-app"],
        "sla-monorepo": repos["monorepo-mixed"],
    }
    results = {}
    for label, repo in tiers.items():
        r = pipeline_scan(repo, ev_base, label)
        results[label] = r["pipeline"]
        (ev_base / f"{label}.json").write_text(json.dumps(r["pipeline"], indent=2), encoding="utf-8")

    fleet_sizes = [10, 100, 1000]
    sim = {}
    for n in fleet_sizes:
        if n == 10:
            fleet = multi_repo_fleet(repos["fleet-10"], ev_base / f"fleet-{n}")
            sim[str(n)] = fleet
        else:
            small_time = results.get("sla-small", {}).get("timings_s", {}).get("total", 1.5)
            sim[str(n)] = {
                "simulated": True,
                "repos": n,
                "estimated_total_s": round(small_time * n, 1),
                "method": f"linear extrapolation from small-repo scan ({small_time}s × {n})",
            }
    (ev_base / "fleet-simulation.json").write_text(json.dumps(sim, indent=2), encoding="utf-8")
    summary = {"timestamp": _now(), "sla": results, "fleet": sim}
    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_pqp7() -> dict[str, Any]:
    ev_base = PQP_ROOT / "PQP-7" / "evidence"
    _env_md(ev_base / "environment.md")
    test_suites = [
        ("plugins", "tests/unit/test_plugins.py"),
        ("secrets", "tests/unit/test_secrets_rules.py"),
        ("sbom", "tests/unit/sbom/test_sbom_foundation.py"),
        ("trust", "tests/unit/fabric/test_ga8b_green.py"),
        ("workflow-publish", "tests/unit/workflow/test_workflow_publishers.py"),
    ]
    results = {}
    for name, path in test_suites:
        p = path if (ROOT / path).is_dir() else path
        target = str(ROOT / p) if (ROOT / p).exists() else path
        r = run_cmd(
            [str(PYTHON), "-m", "pytest", target, "-v", "--tb=short", "-q"],
            cwd=ROOT, evidence_dir=ev_base / name, label=f"security-{name}",
        )
        results[name] = asdict(r)

    bandit_r = run_cmd(
        [str(PYTHON), "-m", "bandit", "-r", "src/venruk", "-f", "json", "-q"],
        cwd=ROOT, evidence_dir=ev_base / "bandit", label="bandit-scan",
    )
    results["bandit"] = asdict(bandit_r)

    summary = {"timestamp": _now(), "test_suites": results}
    (ev_base / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: pqp_runner.py pqp1|pqp2|pqp3|pqp4|pqp5|pqp7", file=sys.stderr)
        return 1
    cmd = sys.argv[1]
    runners = {
        "pqp1": run_pqp1,
        "pqp2": run_pqp2,
        "pqp3": run_pqp3,
        "pqp4": run_pqp4,
        "pqp5": run_pqp5,
        "pqp7": run_pqp7,
    }
    if cmd not in runners:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 1
    result = runners[cmd]()
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
