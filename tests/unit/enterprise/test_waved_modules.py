"""Unit tests — Wave D enterprise modules."""
from __future__ import annotations

from datetime import UTC, datetime

from venruk.integrations.github_app.auth import GitHubAppAuth
from venruk.integrations.http_client import HttpPublisherClient
from venruk.platform.capability_inventory import build_capability_inventory
from venruk.platform.decision_candidates import DecisionCandidateRegistry
from venruk.sbom.license_policy import SBOMLicensePolicyEngine
from venruk.sbom.models import SBOMComponent, SBOMDocument, SBOMMetadata


def test_http_client_retry_on_500(monkeypatch) -> None:
    client = HttpPublisherClient(max_retries=1)

    class FakeResp:
        status_code = 500
        headers = {}
        text = "error"

        @property
        def is_success(self):
            return False

        def json(self):
            return {}

    monkeypatch.setattr(
        "venruk.integrations.http_client.httpx.Client",
        lambda **kw: type("C", (), {"__enter__": lambda s: s, "__exit__": lambda *a: None, "request": lambda *a, **k: FakeResp()})(),
    )
    resp = client.request("GET", "https://example.com")
    assert resp.ok is False


def test_github_manifest_structure() -> None:
    m = GitHubAppAuth(app_id="1", private_key="-----BEGIN RSA PRIVATE KEY-----\nMIIB\n-----END RSA PRIVATE KEY-----")
    manifest = m.generate_manifest(name="Test")
    assert "hook_attributes" in manifest


def test_capability_inventory_no_ids() -> None:
    entries = build_capability_inventory()
    for e in entries:
        # Names use dot-notation categories (e.g. "security.sast") — no stable numeric IDs
        assert "capability." not in e.name
        assert not e.name.startswith("cap-")
        assert e.name  # non-empty
        # status must be a known value
        assert e.status in ("active", "scaffold", "deprecated")


def test_decision_candidate_schema() -> None:
    reg = DecisionCandidateRegistry()
    export = reg.export()
    assert export["schema"] == "decision-candidate/1.0"


def test_sbom_license_deny() -> None:
    doc = SBOMDocument(
        metadata=SBOMMetadata(
            project_name="x",
            serial_number="urn:uuid:test",
            timestamp=datetime.now(UTC),
        ),
        components=(SBOMComponent(name="a", version="1", licenses=("AGPL-3.0",)),),
    )
    v = SBOMLicensePolicyEngine().evaluate_component(doc.components[0])
    assert v.verdict == "deny"
