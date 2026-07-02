"""P6-8 — custom rule SDK v1."""
from __future__ import annotations

from venruk.core.models import ProjectManifest, ScanContext
from venruk.scanners.rulepack.sdk import CustomRuleSDK, CustomRuleSpec


def test_custom_rule_sdk_compiles_and_matches(tmp_path) -> None:
    py_file = tmp_path / "bad.py"
    py_file.write_text("result = eval(user_input)\n")

    spec = CustomRuleSpec.from_dict(
        {
            "rule_id": "CC-CUSTOM-001",
            "title": "Dangerous eval",
            "pattern": r"eval\s*\(",
            "language": "python",
            "severity": "high",
            "category": "injection",
        }
    )
    sdk = CustomRuleSDK()
    assert sdk.validate_spec(spec) == []
    rule = sdk.compile(spec)

    context = ScanContext(
        manifest=ProjectManifest(root_path=str(tmp_path), source_files=["bad.py"], languages=["python"]),
        config=None,
    )
    findings = rule.execute(context, "bad.py", py_file.read_text())
    assert findings
    assert findings[0].rule_id == "CC-CUSTOM-001"
