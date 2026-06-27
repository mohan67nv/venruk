"""
SAST Benchmark Runner — Precision and Recall measurement.

Usage:
    uv run python tests/benchmark/run_benchmark.py

    # or via venruk (future):
    venruk scan tests/benchmark/vulnerable_samples/ --module sast --benchmark

Output:
    Per-rule precision/recall table
    Overall recall and precision
    List of missed expected findings (tells you what to build next)
    List of unexpected findings (tells you what is a false positive)
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Ensure src/ is on the path when running directly
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from venruk.parsers.python_ast import PythonAstParser
from venruk.scanners.sast.rules.hardcoded import (
    check_hardcoded_credentials,
    check_weak_cryptography,
)
from venruk.scanners.sast.rules.injection import (
    check_command_injection,
    check_insecure_deserialization,
    check_open_redirect,
    check_path_traversal,
    check_sql_injection,
    check_ssrf,
    check_xxe,
)
from venruk.scanners.sast.taint import check_taint_flows

# ── All rule checkers ──────────────────────────────────────────────────────

ALL_RULES = [
    check_sql_injection,
    check_command_injection,
    check_path_traversal,
    check_ssrf,
    check_insecure_deserialization,
    check_xxe,
    check_open_redirect,
    check_hardcoded_credentials,
    check_weak_cryptography,
    check_taint_flows,
]

# ── Expected findings registry ─────────────────────────────────────────────
# Each entry: (file, function_or_line_hint, expected_rule_ids)
# We extract these from EXPECT: comments in the benchmark files.

SCANNER_NAME = "benchmark"


@dataclass
class BenchmarkResult:
    file: str
    function_name: str
    line: int
    expected_rule_ids: list[str]
    found_rule_ids: list[str] = field(default_factory=list)

    @property
    def is_safe(self) -> bool:
        return not self.expected_rule_ids

    @property
    def true_positives(self) -> list[str]:
        return [r for r in self.expected_rule_ids if r in self.found_rule_ids]

    @property
    def false_negatives(self) -> list[str]:
        """Expected but not found — recall gaps."""
        return [r for r in self.expected_rule_ids if r not in self.found_rule_ids]

    @property
    def false_positives(self) -> list[str]:
        """Found but not expected — precision gaps."""
        if self.is_safe:
            return list(self.found_rule_ids)
        return [r for r in self.found_rule_ids if r not in self.expected_rule_ids]


def _parse_expected_from_source(source: str, file_path: str) -> list[BenchmarkResult]:
    """
    Parse EXPECT: and SAFE comments from source code.
    Looks for comments immediately before or on the same line as function defs.
    """
    results: list[BenchmarkResult] = []
    lines = source.splitlines()

    tree = ast.parse(source, filename=file_path)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        func_line = node.lineno
        # Look at the line immediately before the def for a comment
        search_lines = range(max(0, func_line - 3), func_line + 1)
        expect_ids: list[str] = []
        is_safe = False

        for li in search_lines:
            if li < 1 or li > len(lines):
                continue
            raw = lines[li - 1].strip()
            if "# EXPECT:" in raw:
                after = raw.split("# EXPECT:")[1].strip()
                ids = [r.strip() for r in after.split(",") if r.strip()]
                expect_ids.extend(ids)
            elif "# SAFE" in raw:
                is_safe = True

        if expect_ids or is_safe:
            results.append(BenchmarkResult(
                file=file_path,
                function_name=node.name,
                line=func_line,
                expected_rule_ids=expect_ids,
            ))

    # Also scan module-level assignments for EXPECT comments
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        line = getattr(node, "lineno", 0)
        if line < 1 or line > len(lines):
            continue
        raw = lines[line - 1]
        if "# EXPECT:" in raw:
            after = raw.split("# EXPECT:")[1].strip()
            ids = [r.strip().rstrip(")") for r in after.split(",") if r.strip()]
            name = ""
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        name = t.id
                        break
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                name = node.target.id
            if ids:
                results.append(BenchmarkResult(
                    file=file_path,
                    function_name=f"assignment:{name}",
                    line=line,
                    expected_rule_ids=ids,
                ))

    return results


def run_all_rules(source: str, file_path: str) -> list[str]:
    """Run every SAST rule on the given source, return list of fired rule IDs."""
    parser = PythonAstParser()
    root = parser.parse(source, file_path)
    all_findings = []
    for rule_fn in ALL_RULES:
        all_findings.extend(rule_fn(parser, root, file_path, SCANNER_NAME))
    return [f.rule_id for f in all_findings]


def _findings_near_line(all_rule_ids_by_line: dict[int, list[str]], target_line: int, window: int = 3) -> list[str]:
    """Return rule IDs found within `window` lines of target_line."""
    result = []
    for line, ids in all_rule_ids_by_line.items():
        if abs(line - target_line) <= window:
            result.extend(ids)
    return result


def run_benchmark(benchmark_dir: Path) -> None:
    sample_files = list(benchmark_dir.rglob("*.py"))
    if not sample_files:
        print(f"No Python files found in {benchmark_dir}")
        sys.exit(1)

    all_results: list[BenchmarkResult] = []

    for sample_file in sorted(sample_files):
        source = sample_file.read_text(encoding="utf-8")
        file_str = str(sample_file)

        # Parse expected findings
        expected = _parse_expected_from_source(source, file_str)

        # Run all rules and collect per-line findings
        parser = PythonAstParser()
        root = parser.parse(source, file_str)
        findings_by_line: dict[int, list[str]] = {}
        for rule_fn in ALL_RULES:
            for f in rule_fn(parser, root, file_str, SCANNER_NAME):
                findings_by_line.setdefault(f.location.start_line, []).append(f.rule_id)

        # Match findings to expected
        for bench in expected:
            near = _findings_near_line(findings_by_line, bench.line)
            bench.found_rule_ids = near
            all_results.append(bench)

    # ── Report ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  Venruk SAST Benchmark Report")
    print("=" * 70)

    total_expected = sum(len(r.expected_rule_ids) for r in all_results if not r.is_safe)
    total_tp = sum(len(r.true_positives) for r in all_results)
    total_fn = sum(len(r.false_negatives) for r in all_results)
    total_fp = sum(len(r.false_positives) for r in all_results)
    safe_cases = sum(1 for r in all_results if r.is_safe)
    safe_fp = sum(1 for r in all_results if r.is_safe and r.found_rule_ids)

    recall = total_tp / total_expected if total_expected else 0.0
    precision_denom = total_tp + total_fp
    precision = total_tp / precision_denom if precision_denom else 1.0

    print(f"\n{'Metric':<35} {'Value':>10}")
    print("-" * 47)
    print(f"{'Total expected findings':<35} {total_expected:>10}")
    print(f"{'True positives (found)':<35} {total_tp:>10}")
    print(f"{'False negatives (missed)':<35} {total_fn:>10}")
    print(f"{'False positives (extra)':<35} {total_fp:>10}")
    print(f"{'Safe cases (should be quiet)':<35} {safe_cases:>10}")
    print(f"{'Safe cases with FP':<35} {safe_fp:>10}")
    print("-" * 47)
    print(f"{'Recall  (TP / expected)':<35} {recall:>9.1%}")
    print(f"{'Precision (TP / (TP+FP))':<35} {precision:>9.1%}")

    # Taint coverage (T1 corpus)
    try:
        from venruk.scanners.sast.taint import collect_taint_coverage

        taint_dir = benchmark_dir.parent / "scanner" / "vulnerable_samples"
        taint_files = (
            "taint_sql_via_replace.py",
            "taint_cmd_via_alias.py",
            "taint_path_via_alias.py",
        )
        sources = sinks = reachable = covered = 0
        for name in taint_files:
            p = taint_dir / name
            if not p.exists():
                continue
            rep = collect_taint_coverage(p.read_text(encoding="utf-8"), name)
            sources += rep.sources_discovered
            sinks += rep.sinks_discovered
            reachable += rep.reachable_paths
            covered += rep.covered_paths
        if reachable:
            print(f"\n{'Taint sources':<35} {sources:>10}")
            print(f"{'Taint sinks':<35} {sinks:>10}")
            print(f"{'Taint reachable paths':<35} {reachable:>10}")
            print(f"{'Taint covered paths':<35} {covered:>10}")
            print(f"{'Taint coverage':<35} {covered/reachable:>9.1%}")
    except ImportError:
        pass

    # Per-rule breakdown
    rule_stats: dict[str, dict[str, int]] = {}
    for r in all_results:
        for rid in r.expected_rule_ids:
            rule_stats.setdefault(rid, {"tp": 0, "fn": 0, "fp": 0})
            if rid in r.found_rule_ids:
                rule_stats[rid]["tp"] += 1
            else:
                rule_stats[rid]["fn"] += 1
        for rid in r.false_positives:
            rule_stats.setdefault(rid, {"tp": 0, "fn": 0, "fp": 0})
            rule_stats[rid]["fp"] += 1

    print(f"\n\n{'Rule ID':<25} {'TP':>4} {'FN':>4} {'FP':>4}  {'Recall':>8}  {'Note'}")
    print("-" * 70)
    for rule_id in sorted(rule_stats):
        s = rule_stats[rule_id]
        tp, fn, fp = s["tp"], s["fn"], s["fp"]
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        note = "✓" if fn == 0 else f"MISSING {fn} case(s)"
        if fp:
            note += f" | {fp} FP"
        print(f"{rule_id:<25} {tp:>4} {fn:>4} {fp:>4}  {rec:>7.1%}  {note}")

    # Missed findings detail
    if total_fn:
        print(f"\n\n{'MISSED FINDINGS (False Negatives — build these rules next)':}")
        print("-" * 70)
        for r in all_results:
            for missed in r.false_negatives:
                print(f"  {r.file.split('/')[-1]}:{r.line}  {r.function_name}()  expected={missed}")

    if safe_fp:
        print(f"\n\n{'FALSE POSITIVES ON SAFE CODE':}")
        print("-" * 70)
        for r in all_results:
            if r.is_safe and r.found_rule_ids:
                print(f"  {r.file.split('/')[-1]}:{r.line}  {r.function_name}()  fired={r.found_rule_ids}")

    print("\n" + "=" * 70)
    recall_pct = int(recall * 100)
    print(f"  Overall Recall: {recall_pct}%   Precision: {int(precision * 100)}%")
    if recall_pct < 60:
        print("  ⚠  Recall below 60%. Priority: add more SAST rules.")
    elif recall_pct < 80:
        print("  ↑  Recall 60-80%. Good progress. Consider taint tracking for the next jump.")
    else:
        print("  ✓  Recall above 80%. Focus on reducing false positives and expanding languages.")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    benchmark_dir = Path(__file__).parent / "vulnerable_samples"
    if len(sys.argv) > 1:
        benchmark_dir = Path(sys.argv[1])
    run_benchmark(benchmark_dir)
