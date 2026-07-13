"""NE-6 — CC-INFRA-* infrastructure rules and corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.benchmark.scanner.infra_corpus_runner import rule_ids_for_infra_file
from tests.benchmark.scanner.metrics import infra_corpus_recall, infra_fp_panel_summary
from venruk.scanners.infra.cc_infra import infra_rule_ids

CORPUS = Path("tests/benchmark/scanner/vulnerable_samples")
MANIFEST = Path("tests/benchmark/scanner/infra_manifest.json")


def test_infra_rule_count_at_least_fifteen() -> None:
    assert len(infra_rule_ids()) >= 15


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("infra/docker_unpinned/Dockerfile", "CC-INFRA-001"),
        ("infra/docker_secret/Dockerfile", "CC-INFRA-003"),
        ("infra/docker_ssh/Dockerfile", "CC-INFRA-004"),
        ("infra/docker_cap/Dockerfile", "CC-INFRA-005"),
        ("infra/k8s_privileged.yaml", "CC-INFRA-006"),
        ("infra/k8s_hostpath.yaml", "CC-INFRA-007"),
        ("infra/k8s_internal_lb.yaml", "CC-INFRA-018"),
        ("infra/tf_open_sg.tf", "CC-INFRA-011"),
        ("infra/tf_unencrypted_s3.tf", "CC-INFRA-012"),
        ("infra/tf_hardcoded_key.tf", "CC-INFRA-013"),
        ("infra/tf_iam_wildcard.tf", "CC-INFRA-014"),
        ("infra/tf_public_rds.tf", "CC-INFRA-015"),
        ("infra/nginx_no_csp.conf", "CC-INFRA-016"),
        ("infra/nginx_no_frame.conf", "CC-INFRA-017"),
    ],
)
def test_infra_samples_trigger_expected_rule(sample: str, expected: str) -> None:
    found = rule_ids_for_infra_file(CORPUS / sample)
    assert expected in found, f"{sample}: expected {expected}, found {found}"


def test_infra_corpus_recall_meets_ne6_gate() -> None:
    report = infra_corpus_recall()
    assert report["samples"] >= 15
    assert report["recall_pct"] >= report["min_recall_pct"]


def test_infra_fp_panel_quiet() -> None:
    fp = infra_fp_panel_summary()
    assert fp["fp_rate_pct"] <= fp["max_fp_panel_pct"]


@pytest.mark.parametrize(
    "file_name",
    [s["file"] for s in json.loads(MANIFEST.read_text())["samples"]],
    ids=lambda s: s,
)
def test_infra_manifest_samples(file_name: str) -> None:
    manifest = json.loads(MANIFEST.read_text())
    entry = next(s for s in manifest["samples"] if s["file"] == file_name)
    path = CORPUS / entry["file"]
    found = rule_ids_for_infra_file(path)
    expected = set(entry["expected_rule_ids"])
    if entry.get("fp_safe"):
        assert not {r for r in found if r.startswith("CC-INFRA")}
        return
    assert found & expected, f"{entry['file']}: expected {expected}, found {found}"
