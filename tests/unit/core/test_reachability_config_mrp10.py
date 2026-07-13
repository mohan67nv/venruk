"""Reachability guardrail config — MRP-10 CI dogfooding."""
from __future__ import annotations

from pathlib import Path

import yaml

from venruk.core.config import ReachabilityConfig, VenrukConfig, load_config


def test_reachability_config_defaults() -> None:
    cfg = VenrukConfig()
    assert cfg.reachability.max_paths_per_finding == 20
    assert cfg.reachability.max_entrypoints_bfs == 200


def test_reachability_config_loads_from_yaml(tmp_path: Path) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    (project / ".venruk.yml").write_text(
        yaml.dump(
            {
                "reachability": {
                    "max_paths_per_finding": 128,
                    "max_entrypoints_bfs": 400,
                }
            }
        ),
        encoding="utf-8",
    )
    cfg = load_config(project)
    assert cfg.reachability.max_paths_per_finding == 128
    assert cfg.reachability.max_entrypoints_bfs == 400


def test_reachability_config_model() -> None:
    rc = ReachabilityConfig(max_paths_per_finding=256)
    assert rc.max_total_attack_paths == 10_000
