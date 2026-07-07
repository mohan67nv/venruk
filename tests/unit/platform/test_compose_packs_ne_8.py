"""NE-8 — compose pack and launch doc regression."""

from __future__ import annotations

from pathlib import Path


def test_compose_packs_exist() -> None:
    root = Path("docs/enterprise/compose-packs")
    assert (root / "README.md").is_file()
    assert (root / "semgrep-native-gap.yaml").is_file()
    assert (root / "test-gap-coverage.yaml").is_file()


def test_codeql_compose_workflow_exists() -> None:
    assert Path(".github/workflows/venruk-with-codeql.yml").is_file()


def test_launch_signoff_score() -> None:
    text = Path(
        "docs/architecture/03-integration/native_engine/NATIVE_ENGINE_LAUNCH_SIGNOFF.md"
    ).read_text(encoding="utf-8")
    assert "8.5/10" in text
    assert "PASS" in text


def test_scanner_comparison_v2_exists() -> None:
    assert Path("docs/enterprise/benchmarks/SCANNER_COMPARISON_v2.md").is_file()
