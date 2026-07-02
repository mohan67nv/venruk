"""NE-7 — Sonar matrix row regression (each row maps to a gate)."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_gates import verify_native_engine_gates


def test_sonar_row_deterministic_verification_maps_to_ne_g34() -> None:
    gates = {g.gate_id: g for g in verify_native_engine_gates(repo_root=Path("."))}
    assert gates["NE-G34"].passed


def test_sonar_row_low_fp_maps_to_ne_g35() -> None:
    gates = {g.gate_id: g for g in verify_native_engine_gates(repo_root=Path("."))}
    assert gates["NE-G35"].passed


def test_sonar_row_reachability_maps_to_ne_g36() -> None:
    gates = {g.gate_id: g for g in verify_native_engine_gates(repo_root=Path("."))}
    assert gates["NE-G36"].passed


def test_sonar_row_js_depth_maps_to_ne_g37_or_scorecard() -> None:
    gates = {g.gate_id: g for g in verify_native_engine_gates(repo_root=Path("."))}
    assert gates["NE-G37"].passed
    assert gates["NE-G38"].passed
