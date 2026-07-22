"""P-08 Wave 3 — INTEL B2-3 passport v2 + B2-6 noise budget."""

from __future__ import annotations

from types import SimpleNamespace

from venruk.core.config import ReviewAgentConfig, VenrukConfig, load_config
from venruk.product.knowledge.models import EngineeringPassport
from venruk.projections.builder import Density, ProjectionBuilder


def test_review_agent_defaults_to_three_comments() -> None:
    config = VenrukConfig()
    assert config.review_agent.max_comments == 3
    assert config.review_agent.max_comments_per_file == 1


def test_passport_serializes_provenance_and_policy_evidence() -> None:
    passport = EngineeringPassport.build(
        repo_id="repo-1",
        identity={"repo_id": "repo-1"},
        source_snapshot_id="snap-1",
        content_hash="sha256:abc",
        provenance={"schema": "passport-provenance/1.0", "verification": {"status": "unsigned"}},
        policy_evidence=(
            {
                "schema": "policy-evidence/1.0",
                "policy_pack_id": "soc2-baseline",
                "verdict": "pass",
            },
        ),
    )
    payload = passport.to_dict()
    assert payload["content_hash"] == "sha256:abc"
    assert payload["provenance"]["schema"] == "passport-provenance/1.0"
    assert payload["policy_evidence"][0]["policy_pack_id"] == "soc2-baseline"


def test_pull_request_projection_respects_noise_budget(monkeypatch) -> None:
    monkeypatch.setattr(
        "venruk.core.config.load_config",
        lambda project_root=None: VenrukConfig(review_agent=ReviewAgentConfig(max_comments=2)),
    )
    ws = SimpleNamespace(
        recommendations=tuple(
            SimpleNamespace(title=f"Rec {idx}", finding_id=f"f-{idx}") for idx in range(5)
        )
    )
    intel = SimpleNamespace(risk=SimpleNamespace(top_risks=[]))
    view = ProjectionBuilder()._pull_request(ws, intel, density=Density.STANDARD)
    widget = view.widgets[0].data
    assert widget["max_comments"] == 2
    assert len(widget["items"]) == 2


def test_load_config_includes_review_agent_section(tmp_path, monkeypatch) -> None:
    (tmp_path / ".venruk.yml").write_text(
        "review_agent:\n  max_comments: 5\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    config = load_config(tmp_path)
    assert config.review_agent.max_comments == 5
