"""Custom exceptions for CodeCTO."""

from __future__ import annotations


class CodeCTOError(Exception):
    """Base exception for all CodeCTO errors."""

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        self.hint = hint
        super().__init__(message)


class ConfigError(CodeCTOError):
    """Configuration file is invalid or missing."""


class PluginError(CodeCTOError):
    """Plugin loading, registration, or execution failed."""


class ScanError(CodeCTOError):
    """A scanner encountered an unrecoverable error during execution."""


class DiscoveryError(CodeCTOError):
    """Project discovery (language/framework detection) failed."""


class GitError(CodeCTOError):
    """Git operation failed (e.g., diff, log, blame)."""


class ReportError(CodeCTOError):
    """Report generation failed."""


class CacheError(CodeCTOError):
    """Cache read/write operation failed."""


class AIProviderError(CodeCTOError):
    """AI provider (LLM) communication failed."""


class GateFailure(CodeCTOError):
    """CI/CD gate condition was not met (e.g., critical findings exist)."""

    def __init__(self, message: str, *, exit_code: int = 1) -> None:
        self.exit_code = exit_code
        super().__init__(message)
