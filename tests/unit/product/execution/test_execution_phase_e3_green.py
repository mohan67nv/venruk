"""EEP Phase E3 gate — Fix Planner, Patch Generator (router-only), Ranker."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pytest

from venruk.product.execution import (
    CandidateRanker,
    FixPlanner,
    PatchCandidateGenerator,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.models import ImpactAnalysis, PatchCandidate, RootCause

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    yield
    reset_execution_service()


def _root_cause(category: str = "security", severity: str = "high") -> RootCause:
    return RootCause.build(
        session_id="s1",
        title=f"{category} concentration in src/auth",
        folded_finding_ids=("f1", "f2"),
        category=category,
        confidence=0.8,
        severity=severity,
    )


# ── FixPlanner ─────────────────────────────────────────────────────────────────

def test_planner_maps_categories_to_allowed_strategies() -> None:
    planner = FixPlanner()
    assert planner.plan(_root_cause("security")).repair_strategy == "security_patch"
    assert planner.plan(_root_cause("dependency")).repair_strategy == "dependency_upgrade"
    assert planner.plan(_root_cause("configuration")).repair_strategy == "config_fix"
    assert planner.plan(_root_cause("quality")).repair_strategy == "lint_fix"


def test_planner_respects_strategy_allowlist() -> None:
    planner = FixPlanner(allowed_strategies=("security_patch",))
    assert planner.plan(_root_cause("security")) is not None
    assert planner.plan(_root_cause("quality")) is None


def test_planner_risk_from_severity_and_blast_radius() -> None:
    planner = FixPlanner()
    rc = _root_cause("security", severity="critical")
    assert planner.plan(rc).risk == "high"
    rc2 = _root_cause("quality", severity="low")
    impact = ImpactAnalysis(root_cause_id=rc2.root_cause_id, blast_radius_score=0.6)
    assert planner.plan(rc2, impact).risk == "high"
    assert planner.plan(rc2).risk == "low"


def test_planner_orders_plans_by_priority() -> None:
    planner = FixPlanner()
    plans = planner.plan_all(
        [_root_cause("quality", "low"), _root_cause("security", "critical")]
    )
    assert plans[0].priority == "critical"
    assert plans[0].repair_strategy == "security_patch"


# ── PatchCandidateGenerator ────────────────────────────────────────────────────

@dataclass
class _Location:
    file_path: str = ""
    start_line: int = 1


@dataclass
class _Finding:
    id: str
    title: str = "Hardcoded secret"
    description: str = "secret in source"
    severity: str = "high"
    category: str = "security"
    confidence: str = "high"
    fix_diff: str = ""
    location: _Location = field(default_factory=_Location)
    metadata: dict[str, Any] = field(default_factory=dict)


_DIFF = """--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-password = "x"
+password = os.getenv("SECRET_KEY")
"""


def test_generator_uses_deterministic_fix_diff_first(tmp_path: Path) -> None:
    planner = FixPlanner()
    plan = planner.plan(_root_cause("security"))
    generator = PatchCandidateGenerator(tmp_path, model_router=None)
    candidates = generator.generate(plan, [_Finding(id="f1", fix_diff=_DIFF)])
    assert len(candidates) == 1
    assert candidates[0].generation_confidence == 0.85
    assert candidates[0].diff == _DIFF
    assert candidates[0].security_impact == "positive"
    assert candidates[0].patch_id.startswith("exp.")


def test_generator_deduplicates_identical_diffs(tmp_path: Path) -> None:
    plan = FixPlanner().plan(_root_cause("security"))
    generator = PatchCandidateGenerator(tmp_path, model_router=None)
    candidates = generator.generate(
        plan,
        [_Finding(id="f1", fix_diff=_DIFF), _Finding(id="f2", fix_diff=_DIFF)],
    )
    assert len(candidates) == 1


def test_generator_respects_max_candidates(tmp_path: Path) -> None:
    plan = FixPlanner().plan(_root_cause("security"))
    generator = PatchCandidateGenerator(tmp_path, model_router=None, max_candidates=2)
    findings = [
        _Finding(id=f"f{i}", fix_diff=_DIFF.replace('"x"', f'"x{i}"')) for i in range(5)
    ]
    assert len(generator.generate(plan, findings)) == 2


def test_generator_router_path_survives_provider_outage(tmp_path: Path) -> None:
    """LLM outage degrades to deterministic-only (program §18)."""

    class _BrokenRouter:
        async def invoke(self, *a: Any, **kw: Any) -> Any:
            raise RuntimeError("provider down")

    (tmp_path / "app.py").write_text('password = "x"\n')
    plan = FixPlanner().plan(_root_cause("security"))
    generator = PatchCandidateGenerator(tmp_path, model_router=_BrokenRouter())
    finding = _Finding(id="f1", location=_Location("app.py"))
    assert generator.generate(plan, [finding]) == []


def test_generator_llm_candidate_diffs_via_router(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')

    class _StubResponse:
        content = '```python\npassword = os.getenv("SECRET_KEY")\n```'

    class _StubRouter:
        def __init__(self) -> None:
            self.calls: list[str] = []

        async def invoke(self, task: Any, prompt: str, **kw: Any) -> Any:
            self.calls.append(prompt)
            return _StubResponse()

    plan = FixPlanner().plan(_root_cause("security"))
    generator = PatchCandidateGenerator(tmp_path, model_router=_StubRouter())
    candidates = generator.generate(plan, [_Finding(id="f1", location=_Location("app.py"))])
    assert len(candidates) == 1
    assert "SECRET_KEY" in candidates[0].diff
    assert candidates[0].generation_confidence == 0.6


# ── CandidateRanker ────────────────────────────────────────────────────────────

def _candidate(pid: str, confidence: float, complexity: str = "low",
               security: str = "neutral") -> PatchCandidate:
    return PatchCandidate(
        patch_id=pid, fix_plan_id="fp1", rank=0, diff="d",
        complexity=complexity, security_impact=security,
        generation_confidence=confidence,
    )


def test_ranker_orders_by_score_and_assigns_ranks() -> None:
    ranker = CandidateRanker()
    ranked = ranker.rank([
        _candidate("exp.b", 0.6, complexity="high"),
        _candidate("exp.a", 0.85, complexity="low", security="positive"),
    ])
    assert [c.patch_id for c in ranked] == ["exp.a", "exp.b"]
    assert [c.rank for c in ranked] == [1, 2]


def test_ranker_deterministic_tie_break() -> None:
    ranker = CandidateRanker()
    ranked = ranker.rank([_candidate("exp.z", 0.7), _candidate("exp.a", 0.7)])
    assert [c.patch_id for c in ranked] == ["exp.a", "exp.z"]


def test_ranker_score_bounded() -> None:
    ranker = CandidateRanker()
    assert 0.0 <= ranker.score(_candidate("exp.a", 0.1, "high", "negative")) <= 1.0
    assert 0.0 <= ranker.score(_candidate("exp.a", 1.0, "low", "positive")) <= 1.0


# ── Facade end-to-end (E3) ─────────────────────────────────────────────────────

def test_facade_generate_patches_full_flow(tmp_path: Path) -> None:
    from venruk.workspace import create_workspace

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\neval(os.environ['X'])\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    service = get_execution_service(project_root=root)
    session = service.open_session(repository="acme/repo", workspace=ws)
    service.plan_session(session.session_id, ws)

    result = service.generate_patches(session.session_id, ws, use_model_router=False)
    assert result["session"]["status"] == "patching"
    assert isinstance(result["fix_plans"], list)
    assert set(result["patch_candidates"]) == {
        p["fix_plan_id"] for p in result["fix_plans"]
    }
    for candidates in result["patch_candidates"].values():
        ranks = [c["rank"] for c in candidates]
        assert ranks == sorted(ranks)


def test_plan_session_now_returns_fix_plans(tmp_path: Path) -> None:
    from venruk.workspace import create_workspace

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\neval(os.environ['X'])\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    service = get_execution_service(project_root=root)
    session = service.open_session(repository="acme/repo", workspace=ws)
    result = service.plan_session(session.session_id, ws)
    assert "fix_plans" in result
    for plan in result["fix_plans"]:
        assert plan["version"] == "fix-plan/1.0"
        assert plan["repair_strategy"] in (
            "dependency_upgrade", "config_fix", "lint_fix", "security_patch"
        )
