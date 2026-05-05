"""Collect evidence refs from platform results — no new evidence created."""
from __future__ import annotations

from typing import Any


class EvidenceCollector:
    def collect(self, platform_result: Any | None, context_summary: dict[str, Any]) -> tuple[str, ...]:
        refs: list[str] = []
        if platform_result is not None:
            scan_id = getattr(platform_result, "scan_id", "")
            if scan_id:
                refs.append(str(scan_id))
        refs.extend(str(k) for k in context_summary.keys() if k.endswith("_id"))
        return tuple(dict.fromkeys(refs))
