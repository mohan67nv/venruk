"""
Configuration management for Venruk.

Loads configuration from `.venruk.yml` with sensible defaults.
Supports environment variable overrides via VENRUK_ prefix.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from venruk.core.constants import (
    CONFIG_FILE_NAME,
    DEFAULT_EXCLUDES,
    SCAN_PROFILES,
    normalize_scanner_modules,
)
from venruk.core.exceptions import ConfigError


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
    with_runners: list[str] = Field(default_factory=list)


class ReportConfig(BaseModel):
    """Report generation configuration."""

    format: str = "console"  # console | json | sarif | html | markdown
    output_dir: str = ".venruk-results"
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
    block_reachable_critical: bool = True


class ReachabilityConfig(BaseModel):
    """GA-3A reachability guardrails (configurable for large monorepos)."""

    max_total_attack_paths: int = 10_000
    max_paths_per_finding: int = 20
    max_entrypoints_bfs: int = 200


class FleetScaleConfig(BaseModel):
    """Fleet-scale orchestration settings (P6-3)."""

    parallel_workers: int = Field(default=8, ge=1, le=64)
    analyze_budget_seconds: int = Field(default=60, ge=1)
    staleness_warn_seconds: int = Field(default=3600, ge=60)
    staleness_error_seconds: int = Field(default=86_400, ge=3600)


class ReviewAgentConfig(BaseModel):
    """PR review noise budget — INTEL-B2-6 / P-08."""

    max_comments: int = Field(default=3, ge=1, le=20)
    max_comments_per_file: int = Field(default=1, ge=1, le=10)
    min_confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    strictness: str = "balanced"
    suppress_style: bool = True
    suppress_docs_only_nitpicks: bool = True


class DeploymentConfig(BaseModel):
    """Deployment profile and orchestration settings (ADR-003)."""

    profile: str = "solo"
    store_path: str | None = None
    fleet_registry_path: str | None = None
    organization_id: str = "default"
    enable_scheduled_snapshots: bool = False
    outcomes_webhooks: dict[str, Any] = Field(default_factory=dict)

    @property
    def deployment_profile(self):
        from venruk.app.deployment_profile import DeploymentProfile

        return DeploymentProfile.from_string(self.profile)


class VenrukConfig(BaseModel):
    """
    Root configuration for Venruk.

    Loaded from `.venruk.yml` or created with defaults.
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
    reachability: ReachabilityConfig = Field(default_factory=ReachabilityConfig)
    deployment: DeploymentConfig = Field(default_factory=DeploymentConfig)
    fleet: FleetScaleConfig = Field(default_factory=FleetScaleConfig)
    review_agent: ReviewAgentConfig = Field(default_factory=ReviewAgentConfig)

    @property
    def profile(self):
        """Deployment profile enum for orchestrator."""
        return self.deployment.deployment_profile


def load_config(project_root: Path | None = None) -> VenrukConfig:
    """
    Load configuration from `.venruk.yml` in the project root.

    Falls back to defaults if no config file is found.
    Applies environment variable overrides (VENRUK_ prefix).

    Args:
        project_root: Project root directory. Uses CWD if None.

    Returns:
        Fully resolved VenrukConfig instance.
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
                hint="Check your .venruk.yml for syntax errors.",
            ) from e
        except OSError as e:
            raise ConfigError(f"Cannot read {config_path}: {e}") from e

    # Apply environment variable overrides
    _apply_env_overrides(config_data)

    try:
        return VenrukConfig(**config_data)
    except Exception as e:
        raise ConfigError(
            f"Invalid configuration: {e}",
            hint="See docs/configuration.md for valid options.",
        ) from e


def generate_default_config() -> str:
    """Generate a default `.venruk.yml` configuration as a YAML string."""
    config = VenrukConfig()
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
    return normalize_scanner_modules(SCAN_PROFILES[profile]) or []


def _apply_env_overrides(config_data: dict[str, Any]) -> None:
    """Apply VENRUK_ environment variable overrides to config."""
    env_mappings = {
        "VENRUK_LOG_LEVEL": ("scan", "log_level"),
        "VENRUK_AI_PROVIDER": ("ai", "provider"),
        "VENRUK_AI_MODEL": ("ai", "model"),
        "VENRUK_OLLAMA_HOST": ("ai", "ollama_host"),
        "VENRUK_OPENAI_API_KEY": ("ai", "openai_api_key"),
        "VENRUK_ANTHROPIC_API_KEY": ("ai", "anthropic_api_key"),
    }

    for env_var, (section, key) in env_mappings.items():
        value = os.environ.get(env_var)
        if value is not None:
            config_data.setdefault(section, {})[key] = value
