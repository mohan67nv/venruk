"""
Intelligence Context Layer — GA-4C.

This package provides the permanent read architecture for Venruk intelligence
consumers (CLI commands, Dashboard, AI Copilot, Enterprise APIs).

Public API
----------
IntelligenceContext
    Immutable domain object.  Contains everything a consumer needs to answer
    intelligence queries: the full ScanResult, the parsed attack-path block,
    scan metadata, and analysis observability.  Never requires re-scanning.

IntelligenceContextProvider
    Service that loads from any IntelligenceStore backend and reconstructs
    an IntelligenceContext.  Consumers depend only on this provider;
    they never see FilesystemStore, JSON paths, or schema versions.

ContextLoadResult
    Typed result wrapper returned by provider load methods.  Carries either
    a fully constructed context or a typed error — never raises on expected
    failure modes (missing scan, empty store, corrupt artifact).

Design contract
---------------
Consumers receive an IntelligenceContext and must not:
  - call ScanResult.from_dict() or json.load() directly
  - construct filesystem paths
  - know which store backend is in use
  - know which schema version the artifact was written in

The provider is the sole point where storage concerns meet domain concerns.
"""
from venruk.intelligence.context._context import IntelligenceContext
from venruk.intelligence.context._provider import (
    IntelligenceContextProvider,
    ContextLoadResult,
    ContextLoadStatus,
)

__all__ = [
    "IntelligenceContext",
    "IntelligenceContextProvider",
    "ContextLoadResult",
    "ContextLoadStatus",
]
