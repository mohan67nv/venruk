"""Custom exceptions for Venruk."""

from __future__ import annotations


class VenrukError(Exception):
    """Base exception for all Venruk errors."""

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        self.hint = hint
        super().__init__(message)


class ConfigError(VenrukError):
    """Configuration file is invalid or missing."""


class PluginError(VenrukError):
    """Plugin loading, registration, or execution failed."""


class ScanError(VenrukError):
    """A scanner encountered an unrecoverable error during execution."""


class DiscoveryError(VenrukError):
    """Project discovery (language/framework detection) failed."""


class GitError(VenrukError):
    """Git operation failed (e.g., diff, log, blame)."""


class ReportError(VenrukError):
    """Report generation failed."""


class CacheError(VenrukError):
    """Cache read/write operation failed."""


class AIProviderError(VenrukError):
    """AI provider (LLM) communication failed."""


class GateFailure(VenrukError):
    """CI/CD gate condition was not met (e.g., critical findings exist)."""

    def __init__(self, message: str, *, exit_code: int = 1) -> None:
        self.exit_code = exit_code
        super().__init__(message)
