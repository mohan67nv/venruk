"""IR S4 — Devtools correctness: _find_finding() short-ID guard (R-B-V1-2)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from venruk.devtools.api import _find_finding
from venruk.workspace.models import EngineeringWorkspace


@dataclass
class _FakeFinding:
    """Minimal dataclass with to_dict() for _as_dict()."""
    id: str = ""
    title: str = ""
    finding_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "title": self.title}


@pytest.fixture
def ws() -> Any:
    class _WS:
        findings = [
            _FakeFinding(id="SAST-001", title="SQL Injection in login.py"),
            _FakeFinding(id="SAST-002", title="Hardcoded AWS Secret in config.py"),
            _FakeFinding(id="SAST-003", title="SSRF in gateway.py"),
            _FakeFinding(id="SAST-004", title="SAST-001-123 legacy"),
        ]
    return _WS()


def test_exact_id_match(ws: Any) -> None:
    assert _find_finding(ws, "SAST-001") is not None


def test_single_char_rejected(ws: Any) -> None:
    assert _find_finding(ws, "a") is None


def test_numeric_only_rejected(ws: Any) -> None:
    assert _find_finding(ws, "001") is None


def test_word_boundary_match(ws: Any) -> None:
    # "Hardcoded AWS Secret" in config.py needs all words in query to match as words
    assert _find_finding(ws, "Hardcoded AWS Secret") is not None


def test_exact_title_match(ws: Any) -> None:
    assert _find_finding(ws, "SSRF in gateway.py") is not None


def test_no_match_returns_none(ws: Any) -> None:
    assert _find_finding(ws, "zzz") is None