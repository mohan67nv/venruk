"""Execution Validation Runtime (E4) — extends FixValidationPipeline.

REUSES ``intelligence.fix_validation.FixValidationPipeline`` as the ONLY
validation entry (program section 10.2). Adds architecture-rules and
benchmark stages on top of the existing 4-level pipeline (compile, tests,
security rescan, regression) without introducing a parallel validator.

Architecture stage: added import lines must not violate product import-law
prefixes (scanner internals, direct LLM providers).

Benchmark stage: diff size must stay within configured line budget (proxy for
regression risk until fleet benchmarks wire in).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from venruk.intelligence.fix_validation import FixValidationPipeline
from venruk.product.execution.models import PatchCandidate, ValidationResult

# Mirrors tests/architecture/test_execution_import_law.py — kept inline so
# product code never imports from tests.
_FORBIDDEN_IMPORT_PREFIXES: tuple[str, ...] = (
    "venruk.scanners",
    "venruk.stages",
    "venruk.pipeline",
    "openai",
    "anthropic",
    "google.generativeai",
    "litellm",
)

_ADDED_LINE_RE = re.compile(r"^\+(?!\+\+)(.*)")
_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([\w.]+)")

DEFAULT_MAX_DIFF_LINES = 200


def _apply_unified_diff(original: str, diff: str) -> str | None:
    """Apply a single-file unified diff; returns patched content or None."""
    if not diff.strip():
        return None
    lines = original.splitlines(keepends=True)
    if not lines and not original.endswith("\n"):
        lines = [original] if original else [""]

    out: list[str] = []
    src_idx = 0
    in_hunk = False

    for raw in diff.splitlines():
        if raw.startswith("@@"):
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw.startswith("---") or raw.startswith("+++"):
            continue
        if raw.startswith(" "):
            if src_idx >= len(lines):
                return None
            out.append(lines[src_idx])
            src_idx += 1
        elif raw.startswith("-"):
            src_idx += 1
        elif raw.startswith("+"):
            out.append(raw[1:] + ("\n" if not raw[1:].endswith("\n") else ""))

    # Append any trailing unchanged lines after last hunk.
    while src_idx < len(lines):
        out.append(lines[src_idx])
        src_idx += 1

    patched = "".join(out)
    return patched if patched else None


class ExecutionValidationRuntime:
    """EEP validation facade — FixValidationPipeline + arch/bench stages."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        max_diff_lines: int = DEFAULT_MAX_DIFF_LINES,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._pipeline = FixValidationPipeline(self._root)
        self._max_diff_lines = max_diff_lines

    def validate(self, candidate: PatchCandidate, finding: Any) -> ValidationResult:
        """Run full validation matrix for one Patch Candidate (program 7.8)."""
        location = getattr(finding, "location", None)
        file_path = str(getattr(location, "file_path", "") or "")
        target = self._root / file_path if file_path else None

        arch_ok, arch_detail = self._check_architecture_rules(candidate.diff)
        bench_ok, bench_detail = self._check_benchmarks(candidate.diff)

        compile_ok = tests_ok = security_ok = regression_ok = False
        pipeline_detail: dict[str, Any] = {}

        if target is not None and target.exists():
            try:
                original = target.read_text(encoding="utf-8")
            except OSError:
                original = ""
            patched = _apply_unified_diff(original, candidate.diff)
            if patched is not None:
                fix_result = self._pipeline.validate(finding, patched)
                compile_ok = fix_result.level1_pass
                tests_ok = fix_result.level2_pass
                security_ok = fix_result.level3_pass
                regression_ok = fix_result.level4_pass
                pipeline_detail = {
                    "pipeline_status": fix_result.status,
                    "pipeline_confidence_score": fix_result.confidence_score,
                }

        quality_gates = all(
            (compile_ok, tests_ok, security_ok, arch_ok, bench_ok, regression_ok)
        )
        passed = quality_gates

        return ValidationResult(
            patch_id=candidate.patch_id,
            compile=compile_ok,
            tests=tests_ok,
            security=security_ok,
            architecture=arch_ok,
            benchmarks=bench_ok,
            regression=regression_ok,
            quality_gates=quality_gates,
            passed=passed,
            details={
                "architecture": arch_detail,
                "benchmarks": bench_detail,
                **pipeline_detail,
            },
        )

    def _check_architecture_rules(self, diff: str) -> tuple[bool, str]:
        violations: list[str] = []
        for line in diff.splitlines():
            m = _ADDED_LINE_RE.match(line)
            if not m:
                continue
            imp = _IMPORT_RE.match(m.group(1))
            if not imp:
                continue
            module = imp.group(1)
            for prefix in _FORBIDDEN_IMPORT_PREFIXES:
                if module == prefix or module.startswith(prefix + "."):
                    violations.append(module)
        if violations:
            return False, f"forbidden imports: {', '.join(sorted(set(violations)))}"
        return True, "no forbidden imports in added lines"

    def _check_benchmarks(self, diff: str) -> tuple[bool, str]:
        changed = sum(1 for line in diff.splitlines() if line[:1] in "+-")
        if changed > self._max_diff_lines:
            return False, f"diff too large: {changed} lines (max {self._max_diff_lines})"
        return True, f"diff within budget: {changed} lines"
