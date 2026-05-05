"""Structured output specifications (GA-10 Part 10)."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.copilot.models import OutputFormat


@dataclass(frozen=True)
class StructuredOutputSpec:
    format: OutputFormat
    schema_version: str = "1.0"
    template_id: str = "default"
