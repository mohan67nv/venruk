"""EEP Phase E2 gate — Root Cause folding + Impact Analysis facades."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

import pytest

from venruk.product.execution import get_execution_service, reset_execution_service
from venruk.product.execution.impact import ImpactAnalysisService
from venruk.product.execution.root_cause import RootCauseService


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    yield
    reset_execution_service()


@dataclass
class _Location:
    file_path: str = ""
    start_line: int = 1


@dataclass
class _Finding:
    id: str
    title: str = "finding"
    severity: str = "high"
    category: str = "security"
    confidence: str = "high"
    location: _Location = field(default_factory=_Location)
    metadata: dict[str, Any] = field(default_factory=dict)


def test_root_causes_fold_same_category_and_component() -> None:
    findings = [
        _Finding(id="f1", location=_Location("src/auth/login.py")),
        _Finding(id="f2", location=_Location("src/auth/token.py")),
        _Finding(id="f3", category="quality", location=_Location("src/auth/login.py")),
    ]
    root_causes = RootCauseService().identify("s1", findings)
    assert len(root_causes) == 2
    security = next(rc for rc in root_causes if rc.category == "security")
    assert set(security.folded_finding_ids) == {"f1", "f2"}
    assert security.evidence_refs == ("findings.f1", "findings.f2")
    assert 0.0 < security.confidence <= 1.0
    assert security.session_id == "s1"


def test_root_cause_ids_are_deterministic() -> None:
    findings = [_Finding(id="f1", location=_Location("src/auth/login.py"))]
    a = RootCauseService().identify("s1", findings)
    b = RootCauseService().identify("s1", findings)
    assert a[0].root_cause_id == b[0].root_cause_id


def test_root_causes_sorted_by_severity_then_confidence() -> None:
    findings = [
        _Finding(id="f1", severity="low", category="quality",
                 location=_Location("src/a/x.py")),
        _Finding(id="f2", severity="critical", category="security",
                 location=_Location("src/b/y.py")),
    ]
    root_causes = RootCauseService().identify("s1", findings)
    assert root_causes[0].category == "security"
    assert root_causes[0].severity == "critical"


def test_impact_analysis_collects_components_and_reachability() -> None:
    findings = [
        _Finding(id="f1", location=_Location("src/auth/login.py"),
                 metadata={"reachability": "reachable", "attack_paths": 2}),
        _Finding(id="f2", location=_Location("src/auth/token.py")),
    ]
    root_cause = RootCauseService().identify("s1", findings)[0]
    impact = ImpactAnalysisService().analyze(root_cause, findings=findings)
    assert impact.root_cause_id == root_cause.root_cause_id
    assert impact.affected_components == ("src/auth/login.py", "src/auth/token.py")
    assert impact.reachability == "reachable"
    assert impact.attack_paths_n == 2
    assert 0.0 < impact.blast_radius_score <= 1.0


def test_impact_unknown_without_graph_or_verdicts() -> None:
    findings = [_Finding(id="f1", location=_Location("src/a/x.py"))]
    root_cause = RootCauseService().identify("s1", findings)[0]
    impact = ImpactAnalysisService().analyze(root_cause, findings=findings)
    assert impact.reachability == "unknown"


def test_facade_plan_session_full_diagnosis(tmp_path: Path) -> None:
    """End-to-end E2: real workspace → intelligence → root causes → impacts."""
    from venruk.workspace import create_workspace

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\neval(os.environ['X'])\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    service = get_execution_service(project_root=root)
    session = service.open_session(repository="acme/repo", workspace=ws)
    assert session.workspace_snapshot_id == ws.snapshot_id  # ENG-0005 pinning

    result = service.plan_session(session.session_id, ws)
    assert result["session"]["status"] == "planning"
    assert isinstance(result["root_causes"], list)
    assert len(result["impacts"]) == len(result["root_causes"])
    for rc in result["root_causes"]:
        assert rc["version"] == "root-cause/1.0"
        assert rc["session_id"] == session.session_id

    events = service.session_store.events_path.read_text()
    if result["root_causes"]:
        assert "execution.root_cause.identified" in events
