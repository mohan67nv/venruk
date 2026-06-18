"""IR S4 — Devtools confidence: per-operation dynamic scores (R-B-L-5)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from venruk.devtools.api import explain_finding, analyze_impact, reachability_summary


@dataclass
class _FakeFinding:
    id: str = ""
    title: str = ""
    severity: str = "LOW"
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "severity": self.severity,
            "metadata": self.metadata or {},
        }


@dataclass
class _FakeRec:
    title: str
    finding_ids: str = ""

    @property
    def recommendation_id(self) -> str:
        return self.title

    def to_dict(self) -> dict[str, Any]:
        return {"title": self.title, "finding_ids": self.finding_ids}


@dataclass
class _FakeHealth:
    blocked_recommendations: bool = False
    risk_classification: str = "medium"


@dataclass
class _FakeReview:
    review_id: str = "rev-1"
    status: Any = None


@dataclass
class _FakeFleet:
    repository_count: int = 1


@pytest.fixture
def ws_all_known() -> Any:
    ws = type("", (), {})()
    ws.findings = [
        _FakeFinding(id="F-1", metadata={"reachability": {"status": "reachable"}}),
        _FakeFinding(id="F-2", metadata={"reachability": {"status": "unreachable"}}),
    ]
    ws.workspace_id = "ws-1"
    ws.content_hash = "abc"
    ws.health = _FakeHealth()
    ws.review = _FakeReview()
    ws.scan_id = "scan-1"
    ws.recommendations = []
    ws.policy_results = []
    ws.fleet = _FakeFleet()
    return ws


@pytest.fixture
def ws_with_unknowns() -> Any:
    ws = type("", (), {})()
    ws.findings = [
        _FakeFinding(id="F-1", metadata={"reachability": {"status": "reachable"}}),
        _FakeFinding(id="F-3"),  # no metadata → unknown
    ]
    ws.workspace_id = "ws-2"
    ws.content_hash = "def"
    ws.health = _FakeHealth()
    ws.review = _FakeReview()
    ws.scan_id = "scan-2"
    ws.recommendations = []
    ws.policy_results = []
    ws.fleet = _FakeFleet()
    return ws


@pytest.fixture
def ws_empty() -> Any:
    ws = type("", (), {})()
    ws.findings = []
    ws.workspace_id = "ws-3"
    ws.content_hash = "ghi"
    ws.health = _FakeHealth()
    ws.review = _FakeReview()
    ws.scan_id = "scan-3"
    ws.recommendations = []
    ws.policy_results = []
    ws.fleet = _FakeFleet()
    return ws


@pytest.fixture
def ws_with_rec() -> Any:
    ws = type("", (), {})()
    ws.findings = [
        _FakeFinding(id="F-1", severity="HIGH"),
        _FakeFinding(id="F-2", severity="LOW"),
    ]
    ws.workspace_id = "ws-4"
    ws.content_hash = "jkl"
    ws.health = _FakeHealth()
    ws.review = _FakeReview()
    ws.scan_id = "scan-4"
    ws.recommendations = [
        _FakeRec(title="Fix SQLi", finding_ids="F-1"),
    ]
    ws.policy_results = []
    ws.fleet = _FakeFleet()
    return ws


def test_reachability_confident_when_known(ws_all_known: Any) -> None:
    result = reachability_summary(workspace=ws_all_known)
    assert result["confidence"]["score"] == 0.90


def test_reachability_lower_with_unknowns(ws_with_unknowns: Any) -> None:
    result = reachability_summary(workspace=ws_with_unknowns)
    assert result["confidence"]["score"] == 0.60


def test_reachability_empty_fallback(ws_empty: Any) -> None:
    result = reachability_summary(workspace=ws_empty)
    assert result["confidence"]["score"] == 0.50


def test_impact_confidence_with_recs(ws_with_rec: Any) -> None:
    result = analyze_impact(workspace=ws_with_rec, finding_id="F-1")
    assert result["confidence"]["score"] == 0.85


def test_impact_confidence_without_recs(ws_with_rec: Any) -> None:
    result = analyze_impact(workspace=ws_with_rec, finding_id="F-2")
    assert result["confidence"]["score"] == 0.60