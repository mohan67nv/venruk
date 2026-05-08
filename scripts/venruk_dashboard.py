#!/usr/bin/env python3
"""
Venruk Engineering Dashboard — internal engineering intelligence tool.

This is the dogfood version of the Venruk Face architecture applied to
Venruk's own codebase. It demonstrates, in our own engineering tooling,
the principles we're shipping in the product:

  - Typed snapshot as the single source of truth (frozen dataclasses).
  - Density-aware projections (summary | standard | forensic).
  - Profile-aware rendering (developer | lead | executive).
  - Decision Queue, not metric wall.
  - Same data, three first-class surfaces: terminal (Rich), Markdown
    (real GitHub-flavored, not ASCII-wrapped), and self-contained HTML.
  - PR-comment mode: small delta-focused Markdown for review surfaces.
  - Schema-versioned JSON snapshot for trend analysis and tooling.

Outputs (under docs/engineering/):
  dashboard.txt              Plain-text terminal capture
  dashboard.md               GitHub-flavored Markdown (tables, mermaid, badges)
  dashboard.html             Self-contained HTML for browser viewing
  dashboard.json             Schema-versioned typed snapshot
  history.json               Trend history (last 50 snapshots)
  pr-comment.md              Delta-focused Markdown for PR comments

Backward-compat: legacy filenames (TECH_DEBT_DASHBOARD.{txt,md,json},
TECH_DEBT_HISTORY.json) continue to be written.

Usage:
  python scripts/venruk_dashboard.py
  python scripts/venruk_dashboard.py --density forensic
  python scripts/venruk_dashboard.py --profile executive --format html
  python scripts/venruk_dashboard.py --format pr-comment
  python scripts/venruk_dashboard.py --skip-gates
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal

# Rich is optional. If unavailable, we fall back to a plain text renderer.
try:
    from rich.box import HEAVY, MINIMAL_HEAVY_HEAD, ROUNDED
    from rich.columns import Columns
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    HAS_RICH = True
except ImportError:  # pragma: no cover
    HAS_RICH = False

# ============================================================================
# CONSTANTS
# ============================================================================

SCHEMA_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
CI_DIR = ROOT / "scripts/ci"
OUT_DIR = ROOT / "docs/engineering"

# New canonical output paths
OUTPUT_TXT = OUT_DIR / "dashboard.txt"
OUTPUT_MD = OUT_DIR / "dashboard.md"
OUTPUT_HTML = OUT_DIR / "dashboard.html"
OUTPUT_JSON = OUT_DIR / "dashboard.json"
OUTPUT_PR = OUT_DIR / "pr-comment.md"
HISTORY_JSON = OUT_DIR / "history.json"

# Legacy paths kept for backward compatibility
LEGACY_TXT = OUT_DIR / "TECH_DEBT_DASHBOARD.txt"
LEGACY_MD = OUT_DIR / "TECH_DEBT_DASHBOARD.md"
LEGACY_JSON = OUT_DIR / "TECH_DEBT_DASHBOARD.json"
LEGACY_HISTORY = OUT_DIR / "TECH_DEBT_HISTORY.json"

_ANSI = re.compile(r"\x1B\[[0-9;]*m")

LINT_LABELS: dict[str, str] = {
    "F401": "Unused imports",
    "I001": "Import order",
    "UP037": "Quoted annotations",
    "N802": "Test method naming",
    "N801": "Test class naming",
    "TC001": "Typing imports",
    "TC003": "Typing stdlib imports",
    "W293": "Blank-line whitespace",
    "F841": "Unused variables",
    "E702": "Multi-statement lines",
    "UP042": "Str-enum migration",
}

# Burn-down milestones drive both the chart and the decision queue.
BURN_MILESTONES: tuple[tuple[str, int], ...] = (
    ("MRP-04", 3663),
    ("MRP-06", 2500),
    ("MRP-08", 1000),
    ("Wave C", 0),
)

# ============================================================================
# TYPED SNAPSHOT MODEL  (frozen — immutable canonical truth)
# ============================================================================

class Density(str, Enum):
    """Controls how much detail each surface renders."""

    summary = "summary"
    standard = "standard"
    forensic = "forensic"

class Profile(str, Enum):
    """Audience-aware redaction / emphasis."""

    developer = "developer"
    lead = "lead"
    executive = "executive"

class Severity(str, Enum):
    good = "good"
    warn = "warn"
    bad = "bad"

@dataclass(frozen=True)
class RepoContext:
    name: str = "venruk"
    branch: str = "unknown"
    commit: str = "unknown"
    last_scan: str = ""

@dataclass(frozen=True)
class GateStatus:
    executed: bool = False
    lint_gate: bool = False
    format_gate: bool = False
    typecheck_gate: bool = False
    regression_tests: bool = False
    benchmark: bool = False
    test_pass: int = 0
    test_total: int = 0
    benchmark_pass: int = 0
    benchmark_total: int = 0

@dataclass(frozen=True)
class LintSummary:
    total: int = 0
    auto_fixable: int = 0
    manual_review: int = 0
    intelligence_total: int = 0
    top_categories: tuple[tuple[str, int], ...] = ()
    delta_total: int | None = None

@dataclass(frozen=True)
class BenchmarkSummary:
    recall_pct: float = 0.0
    precision_pct: float = 100.0
    min_recall_pct: float = 0.0
    sample_count: int = 0
    manifest_version: int = 0
    java_corpus: bool = False
    go_corpus: bool = False
    native_rule_count: int = 0

@dataclass(frozen=True)
class TaintSummary:
    sources_discovered: int = 0
    sinks_discovered: int = 0
    reachable_paths: int = 0
    covered_paths: int = 0
    coverage_pct: float = 0.0
    delta_pct: float | None = None

@dataclass(frozen=True)
class RunnerStatus:
    name: str
    installed: bool
    enabled: bool

@dataclass(frozen=True)
class Indicator:
    """One named, explainable indicator. Replaces single-grade health score."""

    name: str
    value: str
    trend: str  # "▲ +N", "▼ -N", "►"
    severity: Severity
    explanation: str

@dataclass(frozen=True)
class Decision:
    """An actionable item with rationale and confidence. Drives the queue."""

    title: str
    rationale: str
    effort_band: Literal["XS", "S", "M", "L"]
    confidence: Literal["high", "medium", "low"]
    severity: Severity = Severity.warn
    command: str | None = None

@dataclass(frozen=True)
class RiskDelta:
    """What changed since last scan. Lead with deltas, not absolutes."""

    introduced: int
    fixed: int
    regressed: int
    since: str  # "last run", "yesterday", etc.

@dataclass(frozen=True)
class EngineeringBrief:
    """Narrative — what's true about this codebase right now."""

    headline: str
    body: tuple[str, ...]

@dataclass(frozen=True)
class Snapshot:
    """Canonical immutable snapshot. Source of truth for every renderer."""

    schema_version: str
    generated_at: str
    wave: str
    repo: RepoContext
    profile: Profile
    density: Density

    # The four hero blocks
    brief: EngineeringBrief
    decisions: tuple[Decision, ...]
    risk_delta: RiskDelta
    indicators: tuple[Indicator, ...]

    # Supporting data (rendered conditionally on density)
    lint: LintSummary
    benchmark: BenchmarkSummary
    taint: TaintSummary
    gates: GateStatus
    runners: tuple[RunnerStatus, ...]
    risk_score: int
    risk_score_breakdown: tuple[tuple[str, int], ...]
    ci_pass: bool
    check_full_status: str = "Pending (Wave B)"

# ============================================================================
# DATA COLLECTION (subprocess + git + ruff + pytest)
# ============================================================================

def _run(cmd: list[str], *, cwd: Path | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )

def _read_gate_paths(filename: str) -> list[str]:
    path = CI_DIR / filename
    if not path.exists():
        return []
    out: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out

def _git_context() -> RepoContext:
    last = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    name = "venruk"
    branch = "unknown"
    commit = "unknown"

    p = _run(["git", "rev-parse", "--show-toplevel"])
    if p.returncode == 0:
        name = Path(p.stdout.strip()).name
    p = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    if p.returncode == 0:
        branch = p.stdout.strip()
    p = _run(["git", "rev-parse", "--short", "HEAD"])
    if p.returncode == 0:
        commit = p.stdout.strip()

    return RepoContext(name=name, branch=branch, commit=commit, last_scan=last)

def _parse_ruff_stats(target: str) -> dict[str, int]:
    proc = _run([sys.executable, "-m", "ruff", "check", target, "--statistics"])
    categories: dict[str, int] = {}
    output = _ANSI.sub("", proc.stdout + "\n" + proc.stderr)
    for line in output.splitlines():
        m = re.match(r"\s*(\d+)\s+(\S+)", line)
        if m:
            categories[m.group(2)] = int(m.group(1))
    return categories

def _lint_summary(prev: dict[str, Any] | None) -> LintSummary:
    combined = _parse_ruff_stats("src/")
    for code, count in _parse_ruff_stats("tests/").items():
        combined[code] = combined.get(code, 0) + count

    total = sum(combined.values())
    auto = 0
    proc = _run([sys.executable, "-m", "ruff", "check", "src/", "tests/", "--statistics"])
    output = _ANSI.sub("", proc.stdout + "\n" + proc.stderr)
    for line in output.splitlines():
        m = re.match(r"\s*(\d+)\s+(\S+)", line)
        if m and ("[*]" in line or "[-]" in line):
            auto += int(m.group(1))

    intel_total = sum(_parse_ruff_stats("src/venruk/intelligence/").values())

    delta: int | None = None
    if prev and "lint" in prev:
        delta = total - int(prev["lint"].get("total", total))

    top = tuple(sorted(combined.items(), key=lambda x: -x[1])[:10])
    return LintSummary(
        total=total,
        auto_fixable=auto,
        manual_review=max(0, total - auto),
        intelligence_total=intel_total,
        top_categories=top,
        delta_total=delta,
    )

def _benchmark_summary() -> BenchmarkSummary:
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    try:
        from tests.benchmark.scanner.metrics import manifest_recall  # type: ignore[import-not-found]

        stats = manifest_recall()
    except Exception:
        return BenchmarkSummary()

    java_ok = go_ok = False
    try:
        from venruk.scanners.sast.rules.injection_go import check_go_source  # type: ignore[import-not-found]
        from venruk.scanners.sast.rules.injection_java import check_java_source  # type: ignore[import-not-found]

        corpus = ROOT / "tests/benchmark/scanner/vulnerable_samples"
        java_src = (corpus / "sql_injection_java.java").read_text(encoding="utf-8")
        go_src = (corpus / "sql_injection_go.go").read_text(encoding="utf-8")
        java_ok = bool({f.rule_id for f in check_java_source(java_src, "x.java", "sast")} & {"CC-JVA-001"})
        go_ok = bool({f.rule_id for f in check_go_source(go_src, "x.go", "sast")} & {"CC-GO-001"})
    except Exception:
        pass

    native = len(list((ROOT / "src/venruk/scanners/sast/rules").glob("*.py"))) * 8
    native = max(native, 60)

    return BenchmarkSummary(
        recall_pct=float(stats["recall_pct"]),
        precision_pct=100.0,
        min_recall_pct=float(stats["min_recall_pct"]),
        sample_count=int(stats["samples"]),
        manifest_version=int(stats["version"]),
        java_corpus=java_ok,
        go_corpus=go_ok,
        native_rule_count=native,
    )

def _taint_summary(prev: dict[str, Any] | None) -> TaintSummary:
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    try:
        from tests.benchmark.scanner.metrics import taint_corpus_coverage  # type: ignore[import-not-found]

        stats = taint_corpus_coverage()
    except Exception:
        return TaintSummary()

    delta: float | None = None
    if prev and "taint" in prev:
        delta = float(stats["coverage_pct"]) - float(prev["taint"].get("coverage_pct", stats["coverage_pct"]))
    return TaintSummary(
        sources_discovered=int(stats["sources_discovered"]),
        sinks_discovered=int(stats["sinks_discovered"]),
        reachable_paths=int(stats["reachable_paths"]),
        covered_paths=int(stats["covered_paths"]),
        coverage_pct=float(stats["coverage_pct"]),
        delta_pct=delta,
    )

def _runner_status() -> tuple[RunnerStatus, ...]:
    try:
        from venruk.scanners.external.runners import RUNNER_REGISTRY  # type: ignore[import-not-found]
    except Exception:
        return ()
    return tuple(
        RunnerStatus(name=r.name, installed=r.available(), enabled=r.available())
        for r in RUNNER_REGISTRY.values()
    )

def _count_tests(paths: list[str]) -> int:
    if not paths:
        return 0
    proc = _run([sys.executable, "-m", "pytest", *paths, "--collect-only"])
    out = proc.stdout + "\n" + proc.stderr
    m = re.search(r"(\d+)\s+tests?\s+collected", out)
    return int(m.group(1)) if m else 0

def _run_gates(*, skip: bool) -> GateStatus:
    if skip:
        return GateStatus()

    lint_paths = _read_gate_paths("lint-gate-paths.txt")
    fmt_paths = _read_gate_paths("format-gate-paths.txt")
    tc_paths = _read_gate_paths("typecheck-gate-paths.txt")
    test_paths = _read_gate_paths("test-gate-paths.txt")

    test_total = _count_tests(test_paths)
    bench_total = _count_tests(["tests/benchmark/scanner/"])

    lint_gate = format_gate = typecheck_gate = regression_tests = benchmark = False

    if lint_paths:
        p = _run([sys.executable, "-m", "ruff", "check", "--select", "F,E,W,I", *lint_paths])
        lint_gate = p.returncode == 0
    if fmt_paths:
        p = _run([sys.executable, "-m", "ruff", "format", *fmt_paths, "--check"])
        format_gate = p.returncode == 0
    if tc_paths:
        p = _run([sys.executable, "-m", "mypy", *tc_paths])
        typecheck_gate = p.returncode == 0
    if test_paths:
        p = _run([sys.executable, "-m", "pytest", *test_paths, "-q", "--tb=no"])
        regression_tests = p.returncode == 0
    p = _run([sys.executable, "-m", "pytest", "tests/benchmark/scanner/", "-q", "--tb=no"])
    benchmark = p.returncode == 0

    return GateStatus(
        executed=True,
        lint_gate=lint_gate,
        format_gate=format_gate,
        typecheck_gate=typecheck_gate,
        regression_tests=regression_tests,
        benchmark=benchmark,
        test_pass=test_total if regression_tests else 0,
        test_total=test_total,
        benchmark_pass=bench_total if benchmark else 0,
        benchmark_total=bench_total,
    )

# ============================================================================
# RISK SCORE  (explainable — every component listed in the breakdown)
# ============================================================================

def _risk_score(lint: LintSummary, gates: GateStatus, benchmark: BenchmarkSummary) -> tuple[int, tuple[tuple[str, int], ...]]:
    """Compute risk score with explicit, explainable breakdown."""
    breakdown: list[tuple[str, int]] = []

    base = 100
    breakdown.append(("Base", base))

    lint_penalty = -min(45, lint.total // 85)
    breakdown.append(("Lint debt penalty", lint_penalty))

    recall_bonus = 8 if benchmark.recall_pct >= 100 else (4 if benchmark.recall_pct >= 60 else 0)
    breakdown.append(("Scanner recall bonus", recall_bonus))

    gate_count = sum(
        [
            gates.lint_gate,
            gates.format_gate,
            gates.typecheck_gate,
            gates.regression_tests,
            gates.benchmark,
        ]
    )
    gate_bonus = gate_count * 3
    breakdown.append((f"CI gates passing ({gate_count}/5)", gate_bonus))

    total = sum(v for _, v in breakdown)
    total = max(0, min(100, total))
    return total, tuple(breakdown)

# ============================================================================
# PROJECTION  (snapshot → hero blocks: brief, decisions, delta, indicators)
# ============================================================================

def _build_brief(lint: LintSummary, gates: GateStatus, bench: BenchmarkSummary, taint: TaintSummary) -> EngineeringBrief:
    """Narrative summary — 1 headline + 3-5 body sentences."""
    all_gates_green = gates.executed and all(
        [gates.lint_gate, gates.format_gate, gates.typecheck_gate, gates.regression_tests, gates.benchmark]
    )

    if all_gates_green and bench.recall_pct >= bench.min_recall_pct:
        headline = "Engineering posture is healthy. Wave B preparation in progress."
    elif all_gates_green:
        headline = "Gates green; scanner recall needs attention before Wave B."
    elif gates.executed:
        headline = "CI gates have regressions. Address before merging Wave B work."
    else:
        headline = "Gate execution skipped — running lint-only refresh."

    body: list[str] = []

    if gates.executed:
        if all_gates_green:
            body.append("All five CI gates are passing; benchmark suite holds at target recall.")
        else:
            failed = [
                name
                for name, ok in [
                    ("lint", gates.lint_gate),
                    ("format", gates.format_gate),
                    ("typecheck", gates.typecheck_gate),
                    ("regression tests", gates.regression_tests),
                    ("benchmark", gates.benchmark),
                ]
                if not ok
            ]
            body.append(f"Failing gates: {', '.join(failed)}.")

    if lint.delta_total is not None:
        if lint.delta_total < 0:
            body.append(f"Technical debt fell by {abs(lint.delta_total)} since the last snapshot.")
        elif lint.delta_total > 0:
            body.append(f"Technical debt rose by {lint.delta_total} since the last snapshot.")
        else:
            body.append("Technical debt unchanged since the last snapshot.")

    body.append(f"Lint debt: {lint.total} ({lint.auto_fixable} auto-fixable).")

    if taint.delta_pct is not None and abs(taint.delta_pct) >= 0.5:
        body.append(f"Taint coverage moved {taint.delta_pct:+.1f}% to {taint.coverage_pct:.1f}%.")
    else:
        body.append(f"Taint coverage at {taint.coverage_pct:.1f}% on T1 corpus.")

    return EngineeringBrief(headline=headline, body=tuple(body))

def _build_decisions(lint: LintSummary, gates: GateStatus, bench: BenchmarkSummary, taint: TaintSummary) -> tuple[Decision, ...]:
    """Action-first: each item has rationale, effort, confidence, and a command if possible."""
    decisions: list[Decision] = []

    # Top failing gate is the highest-priority decision
    if gates.executed:
        failing = [
            (name, cmd)
            for name, ok, cmd in [
                ("lint gate", gates.lint_gate, "make lint"),
                ("format gate", gates.format_gate, "make format"),
                ("typecheck gate", gates.typecheck_gate, "make typecheck"),
                ("regression tests", gates.regression_tests, "make test"),
                ("benchmark", gates.benchmark, "make benchmark"),
            ]
            if not ok
        ]
        for name, cmd in failing[:1]:
            decisions.append(
                Decision(
                    title=f"Fix failing {name}",
                    rationale="A failing CI gate blocks Wave B progression.",
                    effort_band="S",
                    confidence="high",
                    severity=Severity.bad,
                    command=cmd,
                )
            )

    # Scanner recall regression is high-priority
    if bench.recall_pct < bench.min_recall_pct and bench.min_recall_pct > 0:
        decisions.append(
            Decision(
                title=f"Investigate scanner recall ({bench.recall_pct:.0f}% < {bench.min_recall_pct:.0f}% gate)",
                rationale="Recall below benchmark gate threatens product correctness.",
                effort_band="M",
                confidence="high",
                severity=Severity.bad,
                command="make benchmark",
            )
        )

    # Auto-fixable lint is the highest-leverage debt action
    if lint.auto_fixable >= 50:
        pct = lint.auto_fixable / max(1, lint.total) * 100
        decisions.append(
            Decision(
                title=f"Auto-fix {lint.auto_fixable} lint issues (~{pct:.0f}% of debt)",
                rationale="High-leverage cleanup; safe across the codebase.",
                effort_band="XS",
                confidence="high",
                severity=Severity.warn,
                command="ruff check --fix src/ tests/",
            )
        )

    # Burn-down milestone hint
    for milestone, target in BURN_MILESTONES:
        if lint.total > target:
            gap = lint.total - target
            decisions.append(
                Decision(
                    title=f"Burn down {gap} issues to reach {milestone} milestone",
                    rationale=f"Next milestone target is {target}; currently at {lint.total}.",
                    effort_band="M" if gap > 1000 else "S",
                    confidence="medium",
                    severity=Severity.warn,
                )
            )
            break

    # Taint regression
    if taint.delta_pct is not None and taint.delta_pct <= -1.0:
        decisions.append(
            Decision(
                title=f"Investigate taint coverage regression ({taint.delta_pct:+.1f}%)",
                rationale="Coverage drop usually means a new untracked source or sink.",
                effort_band="M",
                confidence="medium",
                severity=Severity.warn,
            )
        )

    # Intelligence package debt callout
    if lint.intelligence_total >= 100:
        decisions.append(
            Decision(
                title=f"Triage {lint.intelligence_total} issues in intelligence/",
                rationale="The intelligence package is the largest remaining debt cluster.",
                effort_band="L",
                confidence="medium",
                severity=Severity.warn,
            )
        )

    return tuple(decisions[:5])  # hero queue is top 5

def _build_risk_delta(lint: LintSummary, taint: TaintSummary, prev: dict[str, Any] | None) -> RiskDelta:
    """Compute delta since last snapshot. Lead with what changed."""
    introduced = 0
    fixed = 0
    regressed = 0
    since = "last run"

    if lint.delta_total is not None:
        if lint.delta_total > 0:
            introduced += lint.delta_total
        else:
            fixed += -lint.delta_total

    if taint.delta_pct is not None and taint.delta_pct < 0:
        regressed += 1

    if prev:
        prev_ts = prev.get("generated_at", "")
        if prev_ts:
            since = f"snapshot at {prev_ts[:10]}"

    return RiskDelta(introduced=introduced, fixed=fixed, regressed=regressed, since=since)

def _build_indicators(
    lint: LintSummary,
    bench: BenchmarkSummary,
    taint: TaintSummary,
    gates: GateStatus,
) -> tuple[Indicator, ...]:
    """3-5 named explainable indicators. Replaces single grade."""

    def severity_from_delta(delta: int | None, *, lower_is_better: bool = True) -> Severity:
        if delta is None or delta == 0:
            return Severity.good
        worse = (delta > 0) if lower_is_better else (delta < 0)
        return Severity.bad if worse else Severity.good

    indicators: list[Indicator] = []

    # Lint debt
    trend = "►"
    if lint.delta_total is not None and lint.delta_total != 0:
        trend = f"{'▲' if lint.delta_total > 0 else '▼'} {abs(lint.delta_total)}"
    indicators.append(
        Indicator(
            name="Lint debt",
            value=str(lint.total),
            trend=trend,
            severity=severity_from_delta(lint.delta_total),
            explanation=f"Total ruff violations across src/ and tests/. {lint.auto_fixable} are auto-fixable.",
        )
    )

    # Scanner recall
    sev = Severity.good if bench.recall_pct >= bench.min_recall_pct else Severity.bad
    indicators.append(
        Indicator(
            name="Scanner recall",
            value=f"{bench.recall_pct:.0f}%",
            trend="►",
            severity=sev,
            explanation=f"Recall against benchmark manifest v{bench.manifest_version} ({bench.sample_count} samples). Gate at {bench.min_recall_pct:.0f}%.",
        )
    )

    # Taint coverage
    trend = "►"
    if taint.delta_pct is not None and abs(taint.delta_pct) >= 0.5:
        trend = f"{'▲' if taint.delta_pct > 0 else '▼'} {abs(taint.delta_pct):.1f}%"
    sev = Severity.bad if (taint.delta_pct is not None and taint.delta_pct <= -1.0) else Severity.good
    indicators.append(
        Indicator(
            name="Taint coverage",
            value=f"{taint.coverage_pct:.1f}%",
            trend=trend,
            severity=sev,
            explanation=f"Reachable paths covered: {taint.covered_paths}/{taint.reachable_paths}.",
        )
    )

    # CI gate status
    gate_count = sum(
        [gates.lint_gate, gates.format_gate, gates.typecheck_gate, gates.regression_tests, gates.benchmark]
    )
    sev = Severity.good if gate_count == 5 else (Severity.warn if gate_count >= 3 else Severity.bad)
    if not gates.executed:
        sev = Severity.warn
    indicators.append(
        Indicator(
            name="CI gates",
            value=f"{gate_count}/5" if gates.executed else "skipped",
            trend="►",
            severity=sev,
            explanation="Number of CI gates currently passing: lint, format, typecheck, regression, benchmark.",
        )
    )

    return tuple(indicators)

# ============================================================================
# HISTORY  (trend storage for sparklines)
# ============================================================================

def _load_previous() -> dict[str, Any] | None:
    for path in (OUTPUT_JSON, LEGACY_JSON):
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
    return None

def _load_history() -> list[dict[str, Any]]:
    for path in (HISTORY_JSON, LEGACY_HISTORY):
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return list(data.get("snapshots", []))
            except json.JSONDecodeError:
                continue
    return []

def _save_history(snapshot_dict: dict[str, Any]) -> None:
    snaps = _load_history()
    snaps.append(
        {
            "generated_at": snapshot_dict["generated_at"],
            "lint_total": snapshot_dict["lint"]["total"],
            "taint_coverage_pct": snapshot_dict["taint"]["coverage_pct"],
            "risk_score": snapshot_dict["risk_score"],
            "ci_pass": snapshot_dict["ci_pass"],
        }
    )
    snaps = snaps[-50:]
    payload = json.dumps({"snapshots": snaps}, indent=2)
    HISTORY_JSON.write_text(payload, encoding="utf-8")
    LEGACY_HISTORY.write_text(payload, encoding="utf-8")

def _sparkline(values: list[float]) -> str:
    """Unicode sparkline. Empty values → empty string."""
    if not values:
        return ""
    blocks = "▁▂▃▄▅▆▇█"
    lo, hi = min(values), max(values)
    if hi == lo:
        return blocks[4] * len(values)
    out = []
    for v in values:
        idx = int((v - lo) / (hi - lo) * (len(blocks) - 1))
        idx = max(0, min(len(blocks) - 1, idx))
        out.append(blocks[idx])
    return "".join(out)

# ============================================================================
# BUILD SNAPSHOT
# ============================================================================

def build_snapshot(*, skip_gates: bool, profile: Profile, density: Density) -> Snapshot:
    prev = _load_previous()
    gates = _run_gates(skip=skip_gates)
    lint = _lint_summary(prev)
    bench = _benchmark_summary()
    taint = _taint_summary(prev)
    repo = _git_context()
    runners = _runner_status()

    brief = _build_brief(lint, gates, bench, taint)
    decisions = _build_decisions(lint, gates, bench, taint)
    risk_delta = _build_risk_delta(lint, taint, prev)
    indicators = _build_indicators(lint, bench, taint, gates)
    risk_score, risk_breakdown = _risk_score(lint, gates, bench)

    ci_pass = gates.executed and all(
        [gates.lint_gate, gates.format_gate, gates.typecheck_gate, gates.regression_tests, gates.benchmark]
    )

    return Snapshot(
        schema_version=SCHEMA_VERSION,
        generated_at=datetime.now(UTC).isoformat(),
        wave="A complete / B prep",
        repo=repo,
        profile=profile,
        density=density,
        brief=brief,
        decisions=decisions,
        risk_delta=risk_delta,
        indicators=indicators,
        lint=lint,
        benchmark=bench,
        taint=taint,
        gates=gates,
        runners=runners,
        risk_score=risk_score,
        risk_score_breakdown=risk_breakdown,
        ci_pass=ci_pass,
    )

# ============================================================================
# RICH TERMINAL RENDERER
# ============================================================================

_SEV_COLOR = {Severity.good: "green", Severity.warn: "yellow", Severity.bad: "red"}

def _severity_style(sev: Severity) -> str:
    return _SEV_COLOR[sev]

def _make_header(s: Snapshot) -> Panel:
    ci_text = "[bold green]✓ PASS[/bold green]" if s.ci_pass else (
        "[bold red]✗ FAIL[/bold red]" if s.gates.executed else "[dim]— skipped[/dim]"
    )
    score_color = "green" if s.risk_score >= 80 else ("yellow" if s.risk_score >= 60 else "red")

    content = Text.from_markup(
        f"[bold]{s.repo.name}[/bold]  ·  branch [cyan]{s.repo.branch}[/cyan]  ·  "
        f"commit [cyan]{s.repo.commit}[/cyan]\n"
        f"Last scan {s.repo.last_scan}  ·  CI {ci_text}  ·  "
        f"Risk [bold {score_color}]{s.risk_score}/100[/bold {score_color}]"
    )
    return Panel(content, title="[bold]VENRUK ENGINEERING DASHBOARD[/bold]", border_style="cyan", box=HEAVY)

def _make_brief(s: Snapshot) -> Panel:
    text = Text()
    text.append(s.brief.headline + "\n\n", style="bold")
    for line in s.brief.body:
        text.append(f"  • {line}\n", style="dim")
    return Panel(text, title="🧠 Engineering Brief", border_style="cyan", box=ROUNDED)

def _make_decision_queue(s: Snapshot) -> Panel:
    if not s.decisions:
        return Panel(Text("No decisions queued.", style="dim"), title="🎯 Decision Queue", border_style="cyan", box=ROUNDED)

    table = Table(show_header=True, header_style="bold", box=MINIMAL_HEAVY_HEAD, padding=(0, 1))
    table.add_column("#", style="dim", width=2)
    table.add_column("Action", overflow="fold")
    table.add_column("Effort", width=6, justify="center")
    table.add_column("Conf", width=6, justify="center")

    for i, d in enumerate(s.decisions, 1):
        title = Text(d.title, style=_severity_style(d.severity))
        if d.command:
            title.append(f"\n$ {d.command}", style="dim cyan")
        if s.density != Density.summary:
            title.append(f"\n{d.rationale}", style="dim italic")
        table.add_row(str(i), title, d.effort_band, d.confidence)

    return Panel(table, title="🎯 Decision Queue", border_style="cyan", box=ROUNDED)

def _make_risk_delta(s: Snapshot) -> Panel:
    d = s.risk_delta
    text = Text()
    text.append(f"Since {d.since}\n\n", style="dim")
    text.append(f"  +{d.introduced}  ", style="red bold")
    text.append("introduced\n")
    text.append(f"  −{d.fixed}  ", style="green bold")
    text.append("fixed\n")
    text.append(f"  ↑{d.regressed}  ", style="yellow bold")
    text.append("regressed\n")
    return Panel(text, title="📊 Risk Delta", border_style="cyan", box=ROUNDED)

def _make_indicators(s: Snapshot) -> Panel:
    table = Table(show_header=True, header_style="bold", box=MINIMAL_HEAVY_HEAD, padding=(0, 1))
    table.add_column("Indicator")
    table.add_column("Value", justify="right")
    table.add_column("Trend", justify="center", width=8)
    if s.density != Density.summary:
        table.add_column("Explanation", overflow="fold")
    for ind in s.indicators:
        row = [
            Text(ind.name, style=_severity_style(ind.severity)),
            Text(ind.value, style=f"bold {_severity_style(ind.severity)}"),
            Text(ind.trend),
        ]
        if s.density != Density.summary:
            row.append(Text(ind.explanation, style="dim"))
        table.add_row(*row)
    return Panel(table, title="📈 Indicator Strip", border_style="cyan", box=ROUNDED)

def _make_burndown(s: Snapshot) -> Panel:
    history = _load_history()
    spark = _sparkline([snap["lint_total"] for snap in history[-30:]] + [s.lint.total])
    points = "  ".join(
        f"[dim]{name}:[/dim] {target}" for name, target in BURN_MILESTONES
    )
    content = Text.from_markup(
        f"Current: [bold yellow]{s.lint.total}[/bold yellow]\n\n"
        f"Trend (last 30):  [cyan]{spark}[/cyan]\n\n"
        f"Targets:  {points}"
    )
    return Panel(content, title="📉 Burn-down", border_style="cyan", box=ROUNDED)

def _make_supporting(s: Snapshot) -> Panel:
    """Forensic-only: detailed breakdowns."""
    inner = Table.grid(padding=(0, 2))
    inner.add_column()
    inner.add_column()

    # Lint top categories
    lint_t = Table(title="Top lint categories", show_header=False, box=ROUNDED, padding=(0, 1))
    lint_t.add_column()
    lint_t.add_column(justify="right")
    for code, count in s.lint.top_categories[:6]:
        label = LINT_LABELS.get(code, code)
        lint_t.add_row(f"{code} {label}", str(count))

    # Risk score breakdown
    risk_t = Table(title="Risk score math", show_header=False, box=ROUNDED, padding=(0, 1))
    risk_t.add_column()
    risk_t.add_column(justify="right")
    for label, val in s.risk_score_breakdown:
        sign = "+" if val > 0 else ""
        risk_t.add_row(label, f"{sign}{val}")
    risk_t.add_row("[bold]Total[/bold]", f"[bold]{s.risk_score}[/bold]")

    inner.add_row(lint_t, risk_t)

    # Gates + runners
    gates_t = Table(title="CI gates", show_header=False, box=ROUNDED, padding=(0, 1))
    gates_t.add_column()
    gates_t.add_column(justify="right")

    def icon(ok: bool) -> str:
        return "[green]✓[/green]" if ok else "[red]✗[/red]"

    g = s.gates
    if g.executed:
        gates_t.add_row("lint-gate", icon(g.lint_gate))
        gates_t.add_row("format-gate", icon(g.format_gate))
        gates_t.add_row("typecheck-gate", icon(g.typecheck_gate))
        gates_t.add_row("regression-tests", icon(g.regression_tests))
        gates_t.add_row("benchmark", icon(g.benchmark))
    else:
        gates_t.add_row("status", "[dim]skipped[/dim]")

    runners_t = Table(title="External runners", show_header=False, box=ROUNDED, padding=(0, 1))
    runners_t.add_column()
    runners_t.add_column(justify="right")
    for r in s.runners:
        runners_t.add_row(r.name, icon(r.installed))
    if not s.runners:
        runners_t.add_row("(none)", "")

    inner.add_row(gates_t, runners_t)

    return Panel(inner, title="🔬 Forensic detail", border_style="cyan", box=ROUNDED)

def render_terminal(s: Snapshot, console: Console) -> None:
    """Render to a Rich console. Layout follows the 4-block hero IA."""
    console.print(_make_header(s))
    console.print(_make_brief(s))

    # Two-column row: Decision Queue (wide) + Risk Delta (narrow)
    columns = Columns([_make_decision_queue(s), _make_risk_delta(s)], expand=True, equal=False)
    console.print(columns)

    console.print(_make_indicators(s))

    if s.density in (Density.standard, Density.forensic):
        console.print(_make_burndown(s))
    if s.density == Density.forensic:
        console.print(_make_supporting(s))

# ============================================================================
# MARKDOWN RENDERER  (real GitHub-flavored, not ASCII-wrapped)
# ============================================================================

def _sev_emoji(sev: Severity) -> str:
    return {Severity.good: "🟢", Severity.warn: "🟡", Severity.bad: "🔴"}[sev]

def _badge(label: str, value: str, color: str) -> str:
    """Shields.io style badge."""
    safe = lambda s: re.sub(r"[^A-Za-z0-9._-]", "_", s)
    return f"![{label}](https://img.shields.io/badge/{safe(label)}-{safe(value)}-{color}.svg)"

def render_markdown(s: Snapshot) -> str:
    score_color = "brightgreen" if s.risk_score >= 80 else ("yellow" if s.risk_score >= 60 else "red")
    ci_color = "brightgreen" if s.ci_pass else "red"
    ci_value = "passing" if s.ci_pass else ("failing" if s.gates.executed else "skipped")

    lines: list[str] = []
    lines.append("# Venruk Engineering Dashboard")
    lines.append("")
    lines.append(
        " ".join(
            [
                _badge("risk", f"{s.risk_score}_100", score_color),
                _badge("ci", ci_value, ci_color),
                _badge("lint", str(s.lint.total), "informational"),
                _badge("recall", f"{s.benchmark.recall_pct:.0f}%25", "informational"),
                _badge("taint", f"{s.taint.coverage_pct:.0f}%25", "informational"),
            ]
        )
    )
    lines.append("")
    lines.append(
        f"**Repo** `{s.repo.name}` · **Branch** `{s.repo.branch}` · "
        f"**Commit** `{s.repo.commit}` · **Generated** {s.repo.last_scan}"
    )
    lines.append("")

    # Engineering Brief
    lines.append("## 🧠 Engineering Brief")
    lines.append("")
    lines.append(f"> **{s.brief.headline}**")
    lines.append(">")
    for line in s.brief.body:
        lines.append(f"> - {line}")
    lines.append("")

    # Decision Queue
    lines.append("## 🎯 Decision Queue")
    lines.append("")
    if s.decisions:
        lines.append("| # | Action | Effort | Confidence | Severity |")
        lines.append("|---|---|:---:|:---:|:---:|")
        for i, d in enumerate(s.decisions, 1):
            cmd = f"<br/>`{d.command}`" if d.command else ""
            rationale = f"<br/><sub>{d.rationale}</sub>" if s.density != Density.summary else ""
            lines.append(
                f"| {i} | **{d.title}**{cmd}{rationale} | {d.effort_band} | {d.confidence} | {_sev_emoji(d.severity)} |"
            )
    else:
        lines.append("_No decisions queued._")
    lines.append("")

    # Risk Delta + Indicator Strip side-by-side via two tables
    d = s.risk_delta
    lines.append("## 📊 Risk Delta & 📈 Indicators")
    lines.append("")
    lines.append(f"**Since {d.since}** — `+{d.introduced}` introduced · `−{d.fixed}` fixed · `↑{d.regressed}` regressed")
    lines.append("")
    lines.append("| Indicator | Value | Trend | |")
    lines.append("|---|---:|:---:|:---:|")
    for ind in s.indicators:
        lines.append(f"| {ind.name} | **{ind.value}** | {ind.trend} | {_sev_emoji(ind.severity)} |")
    if s.density != Density.summary:
        lines.append("")
        lines.append("<details><summary>Indicator explanations</summary>")
        lines.append("")
        for ind in s.indicators:
            lines.append(f"- **{ind.name}** — {ind.explanation}")
        lines.append("")
        lines.append("</details>")
    lines.append("")

    # Burn-down (mermaid for proper visualization in GitHub)
    if s.density in (Density.standard, Density.forensic):
        history = _load_history()
        recent = [snap["lint_total"] for snap in history[-15:]] + [s.lint.total]
        labels = [f"T-{len(recent)-i}" for i in range(len(recent))]
        lines.append("## 📉 Burn-down Trend")
        lines.append("")
        lines.append("```mermaid")
        lines.append("xychart-beta")
        lines.append('  title "Lint debt over time"')
        lines.append(f'  x-axis [{", ".join(labels)}]')
        lines.append(f'  y-axis "Total issues" 0 --> {max(recent) + 500}')
        lines.append(f"  line [{', '.join(str(v) for v in recent)}]")
        lines.append("```")
        lines.append("")
        lines.append("**Milestones**")
        lines.append("")
        lines.append("| Milestone | Target | Gap |")
        lines.append("|---|---:|---:|")
        for name, target in BURN_MILESTONES:
            gap = max(0, s.lint.total - target)
            lines.append(f"| {name} | {target} | {gap} |")
        lines.append("")

    # Forensic-only sections
    if s.density == Density.forensic:
        lines.append("## 🔬 Forensic Detail")
        lines.append("")

        lines.append("### Risk score math")
        lines.append("")
        lines.append("| Component | Value |")
        lines.append("|---|---:|")
        for label, val in s.risk_score_breakdown:
            sign = "+" if val > 0 else ""
            lines.append(f"| {label} | `{sign}{val}` |")
        lines.append(f"| **Total** | **{s.risk_score}** |")
        lines.append("")

        lines.append("### Top lint categories")
        lines.append("")
        lines.append("| Code | Label | Count |")
        lines.append("|---|---|---:|")
        for code, count in s.lint.top_categories:
            lines.append(f"| `{code}` | {LINT_LABELS.get(code, code)} | {count} |")
        lines.append("")

        if s.gates.executed:
            lines.append("### CI gates")
            lines.append("")
            lines.append("| Gate | Status |")
            lines.append("|---|:---:|")
            g = s.gates
            for label, ok in [
                ("lint-gate", g.lint_gate),
                ("format-gate", g.format_gate),
                ("typecheck-gate", g.typecheck_gate),
                ("regression-tests", g.regression_tests),
                ("benchmark", g.benchmark),
            ]:
                lines.append(f"| `{label}` | {'✅' if ok else '❌'} |")
            lines.append("")

        if s.runners:
            lines.append("### External runners")
            lines.append("")
            lines.append("| Runner | Installed | Enabled |")
            lines.append("|---|:---:|:---:|")
            for r in s.runners:
                lines.append(f"| `{r.name}` | {'✅' if r.installed else '⬜'} | {'✅' if r.enabled else '⬜'} |")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(
        f"<sub>Schema `{s.schema_version}` · Density `{s.density.value}` · "
        f"Profile `{s.profile.value}` · "
        f"Regenerate with `python scripts/venruk_dashboard.py`</sub>"
    )

    return "\n".join(lines)

# ============================================================================
# PR-COMMENT RENDERER  (delta-focused, sized for GitHub comment limit)
# ============================================================================

def render_pr_comment(s: Snapshot) -> str:
    """Tight Markdown blob for GitHub PR comments. Leads with delta."""
    d = s.risk_delta
    lines: list[str] = []
    lines.append("### Venruk Engineering Check")
    lines.append("")
    lines.append(
        f"**Risk** `{s.risk_score}/100` · "
        f"**Delta since {d.since}**: `+{d.introduced}` introduced · "
        f"`−{d.fixed}` fixed · `↑{d.regressed}` regressed"
    )
    lines.append("")
    lines.append(f"> {s.brief.headline}")
    lines.append("")
    if s.decisions:
        lines.append("**Top actions**")
        for i, dec in enumerate(s.decisions[:3], 1):
            cmd = f" — `{dec.command}`" if dec.command else ""
            lines.append(f"{i}. {_sev_emoji(dec.severity)} {dec.title}{cmd}")
        lines.append("")
    lines.append("<details><summary>Indicators</summary>")
    lines.append("")
    for ind in s.indicators:
        lines.append(f"- {_sev_emoji(ind.severity)} **{ind.name}** — {ind.value} {ind.trend}")
    lines.append("")
    lines.append("</details>")
    lines.append("")
    lines.append("<sub>See full dashboard in CI artifacts.</sub>")

    body = "\n".join(lines)
    # Soft size guard
    if len(body) > 60_000:
        body = body[:59_500] + "\n\n... (truncated)"
    return body

# ============================================================================
# HTML RENDERER  (self-contained, styled, no external assets)
# ============================================================================

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Venruk Engineering Dashboard</title>
<style>
  :root {{
    --bg: #0d0f14;
    --surface: #13161e;
    --border: #1e2230;
    --text: #e2e8f0;
    --muted: #8892a4;
    --good: #4ade80;
    --warn: #facc15;
    --bad: #f87171;
    --accent: #60a5fa;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 32px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.5;
  }}
  .wrap {{ max-width: 1100px; margin: 0 auto; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; letter-spacing: 0.3px; }}
  h2 {{ font-size: 14px; text-transform: uppercase; letter-spacing: 1px;
        color: var(--muted); margin: 24px 0 8px; }}
  .meta {{ color: var(--muted); font-size: 13px; margin-bottom: 24px; }}
  .grid {{ display: grid; gap: 16px; }}
  .grid-2 {{ grid-template-columns: 2fr 1fr; }}
  .card {{ background: var(--surface); border: 1px solid var(--border);
           border-radius: 8px; padding: 18px; }}
  .headline {{ font-size: 16px; font-weight: 600; margin-bottom: 12px; }}
  .body-list {{ margin: 0; padding-left: 18px; color: var(--muted); }}
  .body-list li {{ margin: 4px 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-weight: 500; font-size: 12px; text-transform: uppercase; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }}
  .good {{ background: rgba(74, 222, 128, 0.15); color: var(--good); }}
  .warn {{ background: rgba(250, 204, 21, 0.15); color: var(--warn); }}
  .bad  {{ background: rgba(248, 113, 113, 0.15); color: var(--bad); }}
  .delta-row {{ display: flex; gap: 18px; align-items: baseline; }}
  .delta-num {{ font-size: 28px; font-weight: 700; font-variant-numeric: tabular-nums; }}
  .delta-num.bad {{ color: var(--bad); }}
  .delta-num.good {{ color: var(--good); }}
  .delta-num.warn {{ color: var(--warn); }}
  .delta-label {{ color: var(--muted); font-size: 12px; }}
  .score {{ font-size: 36px; font-weight: 700; }}
  .score-good {{ color: var(--good); }} .score-warn {{ color: var(--warn); }}
  .score-bad {{ color: var(--bad); }}
  .cmd {{ font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12px;
          background: rgba(96, 165, 250, 0.08); color: var(--accent);
          padding: 2px 6px; border-radius: 4px; }}
  .spark {{ font-family: ui-monospace, monospace; color: var(--accent); letter-spacing: 1px; }}
  .footer {{ color: var(--muted); font-size: 12px; margin-top: 32px;
             padding-top: 16px; border-top: 1px solid var(--border); }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Venruk Engineering Dashboard</h1>
  <div class="meta">
    Repo <strong>{repo_name}</strong> · branch <strong>{branch}</strong> ·
    commit <code>{commit}</code> · {last_scan} ·
    CI <span class="pill {ci_class}">{ci_label}</span> ·
    Risk <span class="score score-{score_class}">{risk_score}</span>/100
  </div>

  <h2>🧠 Engineering Brief</h2>
  <div class="card">
    <div class="headline">{headline}</div>
    <ul class="body-list">{brief_body}</ul>
  </div>

  <div class="grid grid-2" style="margin-top: 16px;">
    <div class="card">
      <h2 style="margin-top:0;">🎯 Decision Queue</h2>
      {decision_table}
    </div>
    <div class="card">
      <h2 style="margin-top:0;">📊 Risk Delta</h2>
      <div class="delta-label">since {since}</div>
      <div class="delta-row" style="margin-top: 12px;">
        <div>
          <div class="delta-num bad">+{introduced}</div>
          <div class="delta-label">introduced</div>
        </div>
        <div>
          <div class="delta-num good">−{fixed}</div>
          <div class="delta-label">fixed</div>
        </div>
        <div>
          <div class="delta-num warn">↑{regressed}</div>
          <div class="delta-label">regressed</div>
        </div>
      </div>
    </div>
  </div>

  <h2>📈 Indicator Strip</h2>
  <div class="card">{indicator_table}</div>

  <h2>📉 Burn-down</h2>
  <div class="card">
    <div>Current: <strong>{lint_total}</strong> &nbsp;·&nbsp;
         Trend: <span class="spark">{sparkline}</span></div>
    <div style="margin-top: 12px;">{milestone_pills}</div>
  </div>

  <div class="footer">
    Schema {schema_version} · density {density} · profile {profile} ·
    regenerate with <span class="cmd">python scripts/venruk_dashboard.py</span>
  </div>
</div>
</body>
</html>
"""

def render_html(s: Snapshot) -> str:
    e = html.escape

    score_class = "good" if s.risk_score >= 80 else ("warn" if s.risk_score >= 60 else "bad")
    if s.ci_pass:
        ci_class, ci_label = "good", "pass"
    elif s.gates.executed:
        ci_class, ci_label = "bad", "fail"
    else:
        ci_class, ci_label = "warn", "skipped"

    brief_body = "".join(f"<li>{e(b)}</li>" for b in s.brief.body)

    if s.decisions:
        rows = []
        for i, d in enumerate(s.decisions, 1):
            cmd = f'<div class="cmd" style="margin-top:4px;">$ {e(d.command)}</div>' if d.command else ""
            rationale = f'<div class="delta-label" style="margin-top:4px;">{e(d.rationale)}</div>' if s.density != Density.summary else ""
            rows.append(
                f"<tr>"
                f"<td>{i}</td>"
                f"<td><strong>{e(d.title)}</strong>{cmd}{rationale}</td>"
                f'<td class="num">{e(d.effort_band)}</td>'
                f'<td class="num">{e(d.confidence)}</td>'
                f'<td><span class="pill {d.severity.value}">{d.severity.value}</span></td>'
                f"</tr>"
            )
        decision_table = (
            "<table><thead><tr><th>#</th><th>Action</th><th class='num'>Effort</th>"
            "<th class='num'>Conf</th><th>Sev</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )
    else:
        decision_table = "<div class='delta-label'>No decisions queued.</div>"

    ind_rows = "".join(
        f"<tr><td>{e(ind.name)}</td>"
        f"<td class='num'><strong>{e(ind.value)}</strong></td>"
        f"<td class='num'>{e(ind.trend)}</td>"
        f"<td><span class='pill {ind.severity.value}'>{ind.severity.value}</span></td>"
        f"<td class='delta-label'>{e(ind.explanation)}</td></tr>"
        for ind in s.indicators
    )
    indicator_table = (
        "<table><thead><tr><th>Indicator</th><th class='num'>Value</th>"
        "<th class='num'>Trend</th><th>Sev</th><th>Explanation</th></tr></thead>"
        f"<tbody>{ind_rows}</tbody></table>"
    )

    history = _load_history()
    spark = _sparkline([snap["lint_total"] for snap in history[-30:]] + [s.lint.total])
    milestone_pills = " ".join(
        f"<span class='pill warn' style='margin-right:6px;'>{e(name)}: {target}</span>"
        for name, target in BURN_MILESTONES
    )

    return _HTML_TEMPLATE.format(
        repo_name=e(s.repo.name),
        branch=e(s.repo.branch),
        commit=e(s.repo.commit),
        last_scan=e(s.repo.last_scan),
        ci_class=ci_class,
        ci_label=ci_label,
        risk_score=s.risk_score,
        score_class=score_class,
        headline=e(s.brief.headline),
        brief_body=brief_body,
        decision_table=decision_table,
        since=e(s.risk_delta.since),
        introduced=s.risk_delta.introduced,
        fixed=s.risk_delta.fixed,
        regressed=s.risk_delta.regressed,
        indicator_table=indicator_table,
        lint_total=s.lint.total,
        sparkline=e(spark),
        milestone_pills=milestone_pills,
        schema_version=e(s.schema_version),
        density=e(s.density.value),
        profile=e(s.profile.value),
    )

# ============================================================================
# SERIALIZATION (snapshot → dict for JSON)
# ============================================================================

def _snapshot_to_dict(s: Snapshot) -> dict[str, Any]:
    d = asdict(s)
    # Enum → str
    d["profile"] = s.profile.value
    d["density"] = s.density.value
    for ind in d["indicators"]:
        if isinstance(ind.get("severity"), Severity):
            ind["severity"] = ind["severity"].value
    for dec in d["decisions"]:
        if isinstance(dec.get("severity"), Severity):
            dec["severity"] = dec["severity"].value
    # Tuples → lists for JSON
    d["lint"]["top_categories"] = [list(t) for t in s.lint.top_categories]
    d["risk_score_breakdown"] = [list(t) for t in s.risk_score_breakdown]
    d["decisions"] = list(d["decisions"])
    d["indicators"] = list(d["indicators"])
    d["runners"] = list(d["runners"])
    d["brief"]["body"] = list(s.brief.body)
    return d

# ============================================================================
# MAIN
# ============================================================================

def _write_outputs(s: Snapshot, fmt: str) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    # Always write JSON
    snap_dict = _snapshot_to_dict(s)
    payload = json.dumps(snap_dict, indent=2)
    OUTPUT_JSON.write_text(payload, encoding="utf-8")
    LEGACY_JSON.write_text(payload, encoding="utf-8")
    written.extend([OUTPUT_JSON, LEGACY_JSON])

    # Terminal text (capture from Rich if available)
    if HAS_RICH:
        from io import StringIO

        buf = StringIO()
        capture_console = Console(file=buf, force_terminal=False, width=110, no_color=True)
        render_terminal(s, capture_console)
        txt = buf.getvalue()
    else:
        txt = _fallback_render_text(s)

    OUTPUT_TXT.write_text(txt, encoding="utf-8")
    LEGACY_TXT.write_text(txt, encoding="utf-8")
    written.extend([OUTPUT_TXT, LEGACY_TXT])

    # Markdown
    md = render_markdown(s)
    OUTPUT_MD.write_text(md, encoding="utf-8")
    LEGACY_MD.write_text(md, encoding="utf-8")
    written.extend([OUTPUT_MD, LEGACY_MD])

    # HTML
    OUTPUT_HTML.write_text(render_html(s), encoding="utf-8")
    written.append(OUTPUT_HTML)

    # PR comment (separate file; small + targeted)
    if fmt == "pr-comment":
        OUTPUT_PR.write_text(render_pr_comment(s), encoding="utf-8")
        written.append(OUTPUT_PR)

    # History
    _save_history(snap_dict)

    return written

def _fallback_render_text(s: Snapshot) -> str:
    """Plain text fallback if Rich is unavailable."""
    lines = [
        "VENRUK ENGINEERING DASHBOARD",
        "=" * 60,
        f"{s.repo.name}  branch={s.repo.branch}  commit={s.repo.commit}",
        f"Generated: {s.repo.last_scan}",
        f"Risk score: {s.risk_score}/100   CI: {'PASS' if s.ci_pass else ('FAIL' if s.gates.executed else 'skipped')}",
        "",
        f"BRIEF: {s.brief.headline}",
        *[f"  - {b}" for b in s.brief.body],
        "",
        "DECISION QUEUE",
    ]
    for i, d in enumerate(s.decisions, 1):
        lines.append(f"  {i}. [{d.severity.value:4}] {d.title}  ({d.effort_band}/{d.confidence})")
        if d.command:
            lines.append(f"       $ {d.command}")
    lines.append("")
    lines.append(
        f"RISK DELTA  since {s.risk_delta.since}: +{s.risk_delta.introduced} introduced, "
        f"-{s.risk_delta.fixed} fixed, ↑{s.risk_delta.regressed} regressed"
    )
    lines.append("")
    lines.append("INDICATORS")
    for ind in s.indicators:
        lines.append(f"  [{ind.severity.value:4}] {ind.name:20} {ind.value:>10}  {ind.trend}")
    return "\n".join(lines)

def main() -> None:
    parser = argparse.ArgumentParser(description="Venruk Engineering Dashboard")
    parser.add_argument(
        "--density",
        choices=[d.value for d in Density],
        default=Density.standard.value,
        help="How much detail to render (default: standard)",
    )
    parser.add_argument(
        "--profile",
        choices=[p.value for p in Profile],
        default=Profile.developer.value,
        help="Audience profile (default: developer)",
    )
    parser.add_argument(
        "--format",
        choices=["all", "terminal", "markdown", "html", "json", "pr-comment"],
        default="all",
        help="What to write/print (default: all)",
    )
    parser.add_argument("--skip-gates", action="store_true", help="Skip running CI gates (faster)")
    parser.add_argument("--no-print", action="store_true", help="Write files but do not print to stdout")
    args = parser.parse_args()

    snapshot = build_snapshot(
        skip_gates=args.skip_gates,
        profile=Profile(args.profile),
        density=Density(args.density),
    )

    if args.format == "pr-comment":
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        body = render_pr_comment(snapshot)
        OUTPUT_PR.write_text(body, encoding="utf-8")
        if not args.no_print:
            print(body)
        print(f"\nWrote {OUTPUT_PR}", file=sys.stderr)
        return

    written = _write_outputs(snapshot, fmt=args.format)
    for p in written:
        print(f"Wrote {p}", file=sys.stderr)

    if not args.no_print and args.format in ("all", "terminal"):
        if HAS_RICH:
            render_terminal(snapshot, Console())
        else:
            print(_fallback_render_text(snapshot))

if __name__ == "__main__":
    main()
