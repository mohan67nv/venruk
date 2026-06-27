#!/usr/bin/env python3
"""Emit repository health metrics for the technical debt dashboard."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_JSON = ROOT / "docs/engineering/TECH_DEBT_DASHBOARD.json"
OUTPUT_MD = ROOT / "docs/engineering/TECH_DEBT_DASHBOARD.md"


@dataclass
class LintSummary:
    total: int = 0
    auto_fixable: int = 0
    manual_review: int = 0
    top_categories: dict[str, int] = field(default_factory=dict)


@dataclass
class BenchmarkSummary:
    recall_pct: float = 0.0
    min_recall_pct: float = 0.0
    sample_count: int = 0
    manifest_version: int = 0


@dataclass
class TaintSummary:
    sources_discovered: int = 0
    sinks_discovered: int = 0
    reachable_paths: int = 0
    covered_paths: int = 0
    coverage_pct: float = 0.0


@dataclass
class Dashboard:
    generated_at: str
    wave: str
    lint: LintSummary
    benchmark: BenchmarkSummary
    taint: TaintSummary
    gate: dict[str, str]


def _run_ruff_statistics() -> LintSummary:
    proc = subprocess.run(
        ["ruff", "check", "src/", "tests/", "--statistics"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    summary = LintSummary()
    for line in proc.stdout.splitlines():
        match = re.match(r"\s*(\d+)\s+(\S+)", line)
        if not match:
            continue
        count = int(match.group(1))
        code = match.group(2)
        summary.total += count
        summary.top_categories[code] = count
        if "[*]" in line or "[-]" in line:
            summary.auto_fixable += count
    summary.manual_review = max(0, summary.total - summary.auto_fixable)
    # Keep top 10 categories only
    summary.top_categories = dict(
        sorted(summary.top_categories.items(), key=lambda x: -x[1])[:10]
    )
    return summary


def _benchmark_summary() -> BenchmarkSummary:
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    from tests.benchmark.scanner.metrics import manifest_recall

    stats = manifest_recall()


    return BenchmarkSummary(
        recall_pct=float(stats["recall_pct"]),
        min_recall_pct=float(stats["min_recall_pct"]),
        sample_count=int(stats["samples"]),
        manifest_version=int(stats["version"]),
    )


def _taint_summary() -> TaintSummary:
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    from tests.benchmark.scanner.metrics import taint_corpus_coverage

    stats = taint_corpus_coverage()
    return TaintSummary(
        sources_discovered=int(stats["sources_discovered"]),
        sinks_discovered=int(stats["sinks_discovered"]),
        reachable_paths=int(stats["reachable_paths"]),
        covered_paths=int(stats["covered_paths"]),
        coverage_pct=float(stats["coverage_pct"]),
    )


def build_dashboard() -> Dashboard:
    return Dashboard(
        generated_at=datetime.now(UTC).isoformat(),
        wave="A complete / B prep",
        lint=_run_ruff_statistics(),
        benchmark=_benchmark_summary(),
        taint=_taint_summary(),
        gate={
            "check": "lint-gate + format-gate + test-gate + benchmark-scanner + typecheck-gate",
            "check_full": "lint + format-check + typecheck + test (full repo target MRP-08)",
            "ci_workflow": ".github/workflows/venruk-check.yml",
        },
    )


def write_markdown(d: Dashboard) -> None:
    lines = [
        "# Technical Debt Dashboard",
        "",
        f"**Generated:** {d.generated_at}  ",
        f"**Wave:** {d.wave}",
        "",
        "> Regenerate: `uv run python scripts/tech_debt_dashboard.py`",
        "",
        "## Lint",
        "",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Total issues | {d.lint.total} |",
        f"| Auto-fixable (approx) | {d.lint.auto_fixable} |",
        f"| Manual review (approx) | {d.lint.manual_review} |",
        "",
        "### Top categories",
        "",
        "| Code | Count |",
        "|---|---|",
    ]
    for code, count in d.lint.top_categories.items():
        lines.append(f"| {code} | {count} |")
    lines.extend(
        [
            "",
            "## Benchmark",
            "",
            f"| Metric | Value |",
            f"|---|---|",
            f"| Manifest v{d.benchmark.manifest_version} samples | {d.benchmark.sample_count} |",
            f"| Recall | {d.benchmark.recall_pct}% |",
            f"| Gate minimum | {d.benchmark.min_recall_pct}% |",
            "",
            "## Taint coverage (T1 corpus)",
            "",
            f"| Metric | Value |",
            f"|---|---|",
            f"| Sources discovered | {d.taint.sources_discovered} |",
            f"| Sinks discovered | {d.taint.sinks_discovered} |",
            f"| Reachable paths | {d.taint.reachable_paths} |",
            f"| Covered paths | {d.taint.covered_paths} |",
            f"| Coverage | {d.taint.coverage_pct}% |",
            "",
            "## CI gates",
            "",
            f"- **`make check`:** {d.gate['check']}",
            f"- **`make check-full`:** {d.gate['check_full']}",
            f"- **Workflow:** `{d.gate['ci_workflow']}`",
            "",
        ]
    )
    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    dashboard = build_dashboard()
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(asdict(dashboard), indent=2), encoding="utf-8")
    write_markdown(dashboard)
    print(f"Wrote {OUTPUT_JSON}")
    print(f"Wrote {OUTPUT_MD}")


if __name__ == "__main__":
    main()
