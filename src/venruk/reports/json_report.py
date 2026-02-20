"""
JSON report generator.

Produces a structured JSON report from a ScanResult.
The schema is stable and machine-readable for CI/CD integrations.
"""
from __future__ import annotations

import json
from pathlib import Path

from venruk.core.models import ScanResult
from venruk.reports._write import atomic_write_text


def generate_json_report(result: ScanResult, output_path: Path | None = None) -> str:
    """
    Serialize a ScanResult to a JSON string.

    Args:
        result: The completed scan result.
        output_path: If provided, write the report to this file path atomically.

    Returns:
        The JSON string representation of the result.
    """
    data = result.to_dict()
    json_str = json.dumps(data, indent=2, default=str)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(output_path, json_str)

    return json_str
