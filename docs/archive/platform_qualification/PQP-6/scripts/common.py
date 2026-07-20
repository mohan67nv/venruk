"""Shared utilities for PQP-6 multi-model review execution."""
from __future__ import annotations

import json
import platform
import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

Category = Literal["architecture", "infrastructure", "implementation", "enterprise"]

ROOT = Path(__file__).resolve().parents[4]
PQP6_ROOT = Path(__file__).resolve().parents[1]
PROMPTS_DIR = PQP6_ROOT / "promts_individual_models"
PYTHON = ROOT / ".venv" / "bin" / "python"

CATEGORIES: dict[Category, dict[str, str]] = {
    "architecture": {
        "output_file": "ARCHITECTURE_REVIEW.md",
        "prompt_glob": "*_ARCHITECTURE.md",
        "review_doc": "ARCHITECTURE_REVIEW.md",
    },
    "infrastructure": {
        "output_file": "INFRASTRUCTURE_REVIEW.md",
        "prompt_glob": "*_INFRA.md",
        "review_doc": "INFRASTRUCTURE_REVIEW.md",
    },
    "implementation": {
        "output_file": "IMPLEMENTATION_REVIEW.md",
        "prompt_glob": "*_IMPLEMENTATION.md",
        "review_doc": "IMPLEMENTATION_REVIEW.md",
    },
    "enterprise": {
        "output_file": "CTO_PRODUCT_REVIEW.md",
        "prompt_glob": "*_ENTERPRISE.md",
        "review_doc": "CTO_PRODUCT_REVIEW.md",
    },
}


@dataclass
class RunManifest:
    version: str
    git_sha: str
    timestamp: str
    categories: list[str] = field(default_factory=list)
    models: dict[str, list[str]] = field(default_factory=dict)
    status: str = "prepared"

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def git_sha() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def results_root(version: str) -> Path:
    """Versioned results directory: results/v2/"""
    v = version.removeprefix("v")
    return PQP6_ROOT / "results" / f"v{v}"


def category_dir(version: str, category: Category) -> Path:
    return results_root(version) / category


def find_prompt(category: Category, prompt_path: Path | None = None) -> Path:
    if prompt_path:
        p = prompt_path if prompt_path.is_absolute() else PQP6_ROOT / prompt_path
        if not p.exists():
            raise FileNotFoundError(f"Prompt not found: {p}")
        return p
    pattern = CATEGORIES[category]["prompt_glob"]
    matches = sorted(PROMPTS_DIR.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"No prompt matching {pattern} in {PROMPTS_DIR}")
    return matches[0]


def write_environment_md(out: Path) -> None:
    venruk_ver = "unknown"
    if (ROOT / ".venv/bin/venruk").exists():
        venruk_ver = subprocess.check_output(
            [str(ROOT / ".venv/bin/venruk"), "version"], cwd=ROOT, text=True
        ).strip()
    out.write_text(
        f"""# PQP-6 Review Environment

| Field | Value |
|---|---|
| Date | {now_iso()} |
| Git SHA | {git_sha()} |
| OS | {platform.system()} {platform.release()} |
| Python | {platform.python_version()} |
""",
        encoding="utf-8",
    )


def run_cmd(cmd: list[str], *, cwd: Path | None = None) -> dict[str, Any]:
    start = datetime.now(UTC)
    proc = subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
    )
    return {
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "duration_s": (datetime.now(UTC) - start).total_seconds(),
    }


def extract_score(text: str) -> int | None:
    m = re.search(r"(\d+)\s*/\s*100", text)
    return int(m.group(1)) if m else None


def slugify_model(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
