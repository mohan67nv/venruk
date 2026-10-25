"""Patch Candidate Generator (E3) — multi-candidate generation.

REUSES:
  * ``fixes.engine.FixEngine`` deterministic rules — via ``finding.fix_diff``
    already produced on findings (deterministic candidate, no LLM)
  * ModelRouter (ENG-0111, ``venruk.ai.router``) — the ONLY LLM path
    (program section 10.5: closes the direct-provider bypasses in
    ``fixes/agent_fix.py`` and ``intelligence/fixer.py``)

NEVER imports ``venruk.ai.providers`` — enforced by the execution import law
architecture test.
"""
from __future__ import annotations

import asyncio
import difflib
import hashlib
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.execution.models import PatchCandidate

if TYPE_CHECKING:
    from venruk.ai.router import ModelRouter
    from venruk.product.execution.models import FixPlan

DEFAULT_MAX_CANDIDATES = 5

_CODE_BLOCK_RE = re.compile(
    r"```(?:python|javascript|typescript|ts|js)?\n(.*?)```", re.DOTALL
)


def _patch_id(fix_plan_id: str, diff: str) -> str:
    digest = hashlib.sha256(f"{fix_plan_id}|{diff}".encode()).hexdigest()[:12]
    return f"exp.{digest}"


def _complexity_of(diff: str) -> str:
    changed = sum(1 for line in diff.splitlines() if line[:1] in "+-")
    if changed <= 10:
        return "low"
    if changed <= 50:
        return "medium"
    return "high"


class PatchCandidateGenerator:
    """Generate 1..max_candidates PatchCandidates per FixPlan (section 7.7)."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        model_router: ModelRouter | None = None,
        max_candidates: int = DEFAULT_MAX_CANDIDATES,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._router = model_router
        self._max = max(1, max_candidates)

    def generate(self, plan: FixPlan, findings: list[Any] | tuple[Any, ...]) -> list[PatchCandidate]:
        """Deterministic candidates first, then ModelRouter candidates."""
        candidates: list[PatchCandidate] = []
        seen_diffs: set[str] = set()

        for finding in findings:
            if len(candidates) >= self._max:
                break
            diff = str(getattr(finding, "fix_diff", "") or "")
            if diff and diff not in seen_diffs:
                seen_diffs.add(diff)
                candidates.append(
                    PatchCandidate(
                        patch_id=_patch_id(plan.fix_plan_id, diff),
                        fix_plan_id=plan.fix_plan_id,
                        rank=len(candidates) + 1,
                        diff=diff,
                        complexity=_complexity_of(diff),
                        security_impact="positive" if plan.repair_strategy == "security_patch" else "neutral",
                        generation_confidence=0.85,  # deterministic rule-derived
                    )
                )

        if self._router is not None and len(candidates) < self._max:
            for finding in findings:
                if len(candidates) >= self._max:
                    break
                candidate = self._llm_candidate(plan, finding)
                if candidate is not None and candidate.diff not in seen_diffs:
                    seen_diffs.add(candidate.diff)
                    candidates.append(candidate)

        # Normalize ranks 1..n in generation order (ranking refined by CandidateRanker).
        return [
            PatchCandidate(
                patch_id=c.patch_id,
                fix_plan_id=c.fix_plan_id,
                rank=i + 1,
                diff=c.diff,
                complexity=c.complexity,
                performance_impact=c.performance_impact,
                architecture_impact=c.architecture_impact,
                security_impact=c.security_impact,
                generation_confidence=c.generation_confidence,
            )
            for i, c in enumerate(candidates)
        ]

    # ── ModelRouter path (ENG-0111 — the only LLM seam) ──────────────────────

    def _llm_candidate(self, plan: FixPlan, finding: Any) -> PatchCandidate | None:
        location = getattr(finding, "location", None)
        file_path = str(getattr(location, "file_path", "") or "")
        if not file_path:
            return None
        target = self._root / file_path
        if not target.exists():
            return None
        try:
            original = target.read_text(encoding="utf-8")
        except OSError:
            return None

        prompt = self._build_prompt(plan, finding, original)
        try:
            from venruk.ai.router import TaskType

            response = asyncio.run(
                self._router.invoke(TaskType.CODE_GENERATION, prompt, complexity="high")
            )
            content = response.content
        except Exception:
            return None

        match = _CODE_BLOCK_RE.search(content)
        if not match:
            return None
        patched = match.group(1).strip() + "\n"
        diff = "".join(
            difflib.unified_diff(
                original.splitlines(keepends=True),
                patched.splitlines(keepends=True),
                fromfile=f"a/{file_path}",
                tofile=f"b/{file_path}",
                n=3,
            )
        )
        if not diff.strip():
            return None
        return PatchCandidate(
            patch_id=_patch_id(plan.fix_plan_id, diff),
            fix_plan_id=plan.fix_plan_id,
            rank=0,  # assigned by caller
            diff=diff,
            complexity=_complexity_of(diff),
            security_impact="positive" if plan.repair_strategy == "security_patch" else "neutral",
            generation_confidence=0.6,  # LLM-derived, pre-validation
        )

    @staticmethod
    def _build_prompt(plan: FixPlan, finding: Any, original: str) -> str:
        title = str(getattr(finding, "title", "") or "issue")
        description = str(getattr(finding, "description", "") or "")
        return (
            "You are a senior engineer. Repair the issue below without changing "
            "behavior; keep imports, functions, and logic intact.\n\n"
            f"Repair strategy: {plan.repair_strategy}\n"
            f"Issue: {title}\n"
            f"Details: {description}\n\n"
            "Output the FULL modified file content inside a markdown code block.\n\n"
            f"Original file content:\n```python\n{original}\n```\n"
        )
