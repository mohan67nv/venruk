"""
Configuration management for CodeCTO.

Loads configuration from `.codecto.yml` with sensible defaults.
Supports environment variable overrides via CODECTO_ prefix.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from codecto.core.constants import (
    CONFIG_FILE_NAME,
    DEFAULT_EXCLUDES,
    QUICK_SCAN_MODULES,
    SCAN_PROFILES,
)
from codecto.core.exceptions import ConfigError


class SecretsConfig(BaseModel):
    """Configuration for the Secrets scanner."""

    enabled: bool = True
    scan_git_history: bool = False
    max_history_depth: int = 50
    allow_patterns: list[str] = Field(default_factory=list)
    entropy_threshold: float = 4.5
    verify_live: bool = False


class QualityConfig(BaseModel):
    """Configuration for the Quality analyzer."""

    enabled: bool = True
    complexity_threshold: int = 15
    cognitive_complexity_threshold: int = 20
    max_function_length: int = 50
    max_file_length: int = 500
    max_class_length: int = 300
    check_dead_code: bool = True
    check_duplication: bool = True
    min_duplication_tokens: int = 50


class SASTConfig(BaseModel):
    """Configuration for the SAST engine."""

    enabled: bool = True
    severity_threshold: str = "medium"
    enable_taint_tracking: bool = True
    owasp_top_10: bool = True


class DependencyConfig(BaseModel):
    """Configuration for the Dependency scanner."""

    enabled: bool = True
    check_licenses: bool = True
    allowed_licenses: list[str] = Field(
        default_factory=lambda: [
            "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
            "ISC", "0BSD", "Unlicense", "CC0-1.0",
        ]
    )
    check_abandoned: bool = True
    abandoned_threshold_days: int = 730  # 2 years
    generate_sbom: bool = False


class ArchitectureConfig(BaseModel):
    """Configuration for the Architecture analyzer."""

    enabled: bool = True
    max_coupling: float = 0.8
    detect_circular_deps: bool = True
    detect_god_objects: bool = True
    god_object_threshold: int = 20  # methods per class


class ScanConfig(BaseModel):
    """Top-level scan configuration."""

    default_profile: str = "developer"
    exclude: list[str] = Field(default_factory=lambda: list(DEFAULT_EXCLUDES))
    include: list[str] = Field(default_factory=list)
    max_file_size_kb: int = 1024  # Skip files larger than 1MB
    parallel_workers: int = Field(default=4)
    cache_enabled: bool = True
    cache_ttl_seconds: int = 3600


class ReportConfig(BaseModel):
    """Report generation configuration."""

    format: str = "console"  # console | json | sarif | html | markdown
    output_dir: str = ".codecto-results"
    include_snippets: bool = True
    max_snippet_lines: int = 5


class AIConfig(BaseModel):
    """AI provider configuration."""

    enabled: bool = False
    provider: str = "ollama"  # ollama | openai | anthropic
    model: str = "deepseek-r1"
    ollama_host: str = "http://localhost:11434"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    max_tokens: int = 2048
    temperature: float = 0.1


class GateConfig(BaseModel):
    """CI/CD gate configuration."""

    block_on_critical: bool = True
    block_on_high: bool = False
    min_overall_score: float | None = None
    min_security_score: float | None = None
    max_findings: int | None = None


class CodeCTOConfig(BaseModel):
    """
    Root configuration for CodeCTO.

    Loaded from `.codecto.yml` or created with defaults.
    """

    version: str = "1"
    scan: ScanConfig = Field(default_factory=ScanConfig)
    secrets: SecretsConfig = Field(default_factory=SecretsConfig)
    quality: QualityConfig = Field(default_factory=QualityConfig)
    sast: SASTConfig = Field(default_factory=SASTConfig)
    dependencies: DependencyConfig = Field(default_factory=DependencyConfig)
    architecture: ArchitectureConfig = Field(default_factory=ArchitectureConfig)
    report: ReportConfig = Field(default_factory=ReportConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    gate: GateConfig = Field(default_factory=GateConfig)


def load_config(project_root: Path | None = None) -> CodeCTOConfig:
    """
    Load configuration from `.codecto.yml` in the project root.

    Falls back to defaults if no config file is found.
    Applies environment variable overrides (CODECTO_ prefix).

    Args:
        project_root: Project root directory. Uses CWD if None.

    Returns:
        Fully resolved CodeCTOConfig instance.
    """
    if project_root is None:
        project_root = Path.cwd()

    config_path = project_root / CONFIG_FILE_NAME
    config_data: dict[str, Any] = {}

    if config_path.exists():
        try:
            with open(config_path) as f:
                raw = yaml.safe_load(f)
                if isinstance(raw, dict):
                    config_data = raw
        except yaml.YAMLError as e:
            raise ConfigError(
                f"Invalid YAML in {config_path}: {e}",
                hint="Check your .codecto.yml for syntax errors.",
            ) from e
        except OSError as e:
            raise ConfigError(f"Cannot read {config_path}: {e}") from e

    # Apply environment variable overrides
    _apply_env_overrides(config_data)

    try:
        return CodeCTOConfig(**config_data)
    except Exception as e:
        raise ConfigError(
            f"Invalid configuration: {e}",
            hint="See docs/configuration.md for valid options.",
        ) from e


def generate_default_config() -> str:
    """Generate a default `.codecto.yml` configuration as a YAML string."""
    config = CodeCTOConfig()
    config_dict = config.model_dump(exclude_defaults=False)
    return yaml.dump(config_dict, default_flow_style=False, sort_keys=False, indent=2)


def get_profile_modules(profile: str) -> list[str]:
    """
    Get the list of scanner modules for a scan profile.

    Args:
        profile: Profile name (developer, security, devops, compliance, enterprise).

    Returns:
        List of scanner module names to run.

    Raises:
        ConfigError: If profile name is unknown.
    """
    if profile not in SCAN_PROFILES:
        available = ", ".join(SCAN_PROFILES.keys())
        raise ConfigError(
            f"Unknown profile '{profile}'. Available: {available}",
            hint=f"Use one of: {available}",
        )
    return SCAN_PROFILES[profile]


def _apply_env_overrides(config_data: dict[str, Any]) -> None:
    """Apply CODECTO_ environment variable overrides to config."""
    env_mappings = {
        "CODECTO_LOG_LEVEL": ("scan", "log_level"),
        "CODECTO_AI_PROVIDER": ("ai", "provider"),
        "CODECTO_AI_MODEL": ("ai", "model"),
        "CODECTO_OLLAMA_HOST": ("ai", "ollama_host"),
        "CODECTO_OPENAI_API_KEY": ("ai", "openai_api_key"),
        "CODECTO_ANTHROPIC_API_KEY": ("ai", "anthropic_api_key"),
    }

    for env_var, (section, key) in env_mappings.items():
        value = os.environ.get(env_var)
        if value is not None:
            config_data.setdefault(section, {})[key] = value
