"""
Intelligence Store — exception hierarchy.

All store-layer exceptions descend from ``StoreError`` so callers can
catch the entire family with a single ``except StoreError`` clause while
still distinguishing specific failure modes when needed.
"""
from __future__ import annotations


class StoreError(Exception):
    """Base class for all Intelligence Store errors."""


class StoreNotInitializedError(StoreError):
    """Raised when a store operation is attempted on an uninitialised store."""


class StoreCorruptedError(StoreError):
    """Raised when a store artefact fails structural validation."""


class ScanNotFoundError(StoreError):
    """Raised when a requested scan_id does not exist in the store."""

    def __init__(self, scan_id: str) -> None:
        super().__init__(f"Scan '{scan_id}' not found in store")
        self.scan_id = scan_id


class ScanAlreadyExistsError(StoreError):
    """Raised when saving a scan whose scan_id already exists in the store."""

    def __init__(self, scan_id: str) -> None:
        super().__init__(f"Scan '{scan_id}' already exists in store")
        self.scan_id = scan_id


class UnsupportedStoreVersionError(StoreError):
    """Raised when the store's schema version is not readable by the current code."""

    def __init__(self, found: str, supported: frozenset[str]) -> None:
        super().__init__(
            f"Store schema version '{found}' is not supported. "
            f"Supported versions: {sorted(supported)}"
        )
        self.found = found
        self.supported = supported


class StoreWriteError(StoreError):
    """Raised when an atomic write to the store fails."""


class ManifestError(StoreError):
    """Raised when a manifest is missing, corrupt, or fails validation."""


class StoreAccessDeniedError(StoreError):
    """Raised when RBAC or tenant isolation denies a store operation."""

    def __init__(self, message: str = "Store access denied") -> None:
        super().__init__(message)


class DataResidencyViolationError(StoreError):
    """Raised when snapshot residency violates org or store policy (FND2)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
