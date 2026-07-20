"""Gen10 guard — ENG-0900–0907 must remain missing (OLP program §23)."""
from __future__ import annotations

from venruk.platform.eng_capability_catalog import full_catalog
from venruk.product.learning.readiness import GEN10_CAPABILITY_IDS


def test_gen10_capabilities_remain_missing() -> None:
    catalog = full_catalog()
    violations: list[str] = []
    for eng_id in GEN10_CAPABILITY_IDS:
        record = catalog.get(eng_id)
        if record is None:
            violations.append(f"{eng_id} not in catalog")
            continue
        if record.status != "missing":
            violations.append(f"{eng_id} status={record.status} (expected missing)")
        if record.layer != "future_evolution":
            violations.append(f"{eng_id} layer={record.layer}")
    assert not violations, "Gen10 guard failures:\n" + "\n".join(violations)


def test_gen10_readiness_report_asserts_guard() -> None:
    from venruk.product.learning.readiness import build_gen10_readiness_report

    report = build_gen10_readiness_report(".")
    assert report["gen10_implemented"] is False
    assert report["gen10_guard_pass"] is True
    assert len(report["gen10_capabilities"]) == len(GEN10_CAPABILITY_IDS)
