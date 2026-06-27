# Platform Core Usage Guide

**Document:** Implementation Guide for Platform Core v1
**Version:** 1.0
**Status:** Active
**Target Audience:** Engine authors, platform contributors

---

## Purpose

This guide explains how to build an intelligence engine on top of the Venruk Platform Core. It covers inheritance patterns, trust metadata propagation, metrics collection, diagnostics reporting, and ID generation.

Every engine must follow these patterns to ensure architectural consistency across the platform.

---

## Quick Start: Building a New Engine

### 1. Import Platform Core

```python
from venruk.platform import (
    PlatformResult,
    PlatformMetrics,
    PlatformDiagnostics,
    PlatformVersion,
    PlatformProvenance,
    PlatformConfidence,
    PlatformTimer,
    platform_version_for,
    generate_id,
)
```

### 2. Define engine result (inherits PlatformResult)

```python
@dataclass(frozen=True)
class MyEngineResult(PlatformResult):
    """My engine's top-level output."""
    findings: tuple[str, ...] = ()
    entity_count: int = 0

    @classmethod
    def build(
        cls,
        scan_id: str = "",
        findings: tuple[str, ...] = (),
        timer: PlatformTimer | None = None,
    ) -> "MyEngineResult":
        vers = platform_version_for("my-engine", "my-engine/1.0")
        prov = PlatformProvenance(
            engine_name="my-engine",
            engine_version="my-engine/1.0",
        )
        return cls(
            identity=generate_id("mye", scan_id or "default"),
            version=vers,
            provenance=prov,
            confidence=PlatformConfidence(score=0.8, source="my-engine"),
            metrics=PlatformMetrics(
                total_time_ms=timer.elapsed_ms if timer else 0.0,
            ),
            scan_id=scan_id,
            findings=findings,
            entity_count=len(findings),
        )
```

### 3. Define engine metrics (inherits PlatformMetrics)

```python
@dataclass(frozen=True)
class MyEngineMetrics(PlatformMetrics):
    """Engine-specific metrics extending PlatformMetrics."""
    entities_processed: int = 0
    rules_fired: int = 0
```

### 4. Define engine diagnostics (inherits PlatformDiagnostics)

```python
@dataclass(frozen=True)
class MyEngineDiagnostics(PlatformDiagnostics):
    """Engine-specific diagnostics."""
    rules_skipped: int = 0
    rules_errored: int = 0
```

### 5. Run the engine

```python
def run_my_engine(...) -> MyEngineResult:
    timer = PlatformTimer.start()
    errors: list[str] = []
    warnings: list[str] = []

    try:
        # ... engine intelligence work ...
        findings = compute_findings()
    except Exception as exc:
        errors.append(f"Engine failed: {exc}")
        findings = ()

    diag = MyEngineDiagnostics(
        warnings=tuple(warnings),
        errors=tuple(errors),
    )
    result = MyEngineResult.build(
        findings=findings,
        timer=timer,
    )
    # Attach diagnostics
    return dataclasses.replace(result, diagnostics=diag)
```

---

## Platform Core Contracts Reference

### Inheritance Hierarchy

```
PlatformArtifact          ←─ base for ALL objects
  ├── PlatformMetrics     ←─ engine metrics
  ├── PlatformDiagnostics ←─ engine diagnostics
  └── PlatformResult      ←─ engine results
```

### When to Inherit What

| Your class | Inherit from | Example |
|---|---|---|
| Engine top-level output | `PlatformResult` | `ImpactAnalysis`, `CorrelationResult` |
| Engine metrics | `PlatformMetrics` | `KnowledgeMetrics`, `ReasoningMetrics` |
| Engine diagnostics | `PlatformDiagnostics` | `OrchestratorDiagnostics` |
| Any engine object | `PlatformArtifact` | `DecisionEvidence`, `RootCause` |
| Pure-value objects | Direct `@dataclass` | `BlastRadius` (no identity needed) |

### Trust Metadata — Auto-Propagated

Every `PlatformArtifact` subclass automatically carries:

- `identity`: SHA-256 deterministic ID (never `hash()`)
- `version`: `PlatformVersion` with all engine versions
- `provenance`: `PlatformProvenance` with engine name + consumed versions
- `lifecycle`: `PlatformLifecycle` with `produced_at` + `core_version`
- `confidence`: `PlatformConfidence` with score 0.0–1.0 + source
- `tenant_id`: multi-tenant isolation (future)

### Version Constants — One Source of Truth

Use `platform_version_for(engine_name, engine_version)` instead of defining `_VERSION` constants:

```python
# OLD (avoid):
KNOWLEDGE_VERSION = "knowledge/1.0"

# NEW (use):
vers = platform_version_for("knowledge", KNOWLEDGE_VERSION)
```

### ID Generation — SHA-256, Never hash()

```python
# CORRECT (deterministic across Python restarts):
entity_id = generate_id("ent", entity_type, entity_name)

# WRONG (non-deterministic across Python restarts):
entity_id = f"ent.{abs(hash(name)) % 10**10}"
```

### Timing — PlatformTimer

```python
timer = PlatformTimer.start()
# ... engine work ...
result = MyResult.build(timer=timer)
result.metrics.total_time_ms  # auto-populated from timer
```

---

## Backward Compatibility

When migrating an existing engine, add backward-compatible aliases:

```python
@dataclass(frozen=True)
class ImpactAnalysisV2(PlatformResult):
    # ... new fields ...

    @property
    def impact_id(self) -> str:
        """Backward-compatible alias for identity."""
        return self.identity

    @property
    def memory_version(self) -> str:
        """Backward-compatible alias."""
        return self.version.memory_version
```

Existing consumers calling `analysis.impact_id` continue to work while internally the object is now a `PlatformResult`.

---

## Platform Invariants

Every engine must obey these invariants:

1. **All public models are frozen dataclasses** — no mutable state
2. **IDs use `generate_id()`** — never `hash()` or `abs(hash(...))`
3. **Versions propagate via `PlatformVersion`** — no standalone `_VERSION` constants
4. **Timing uses `PlatformTimer`** — no manual `monotonic() - t0`
5. **Diagnostics carry warnings + errors** — no swallowed exceptions
6. **Confidence is normalized 0.0–1.0** — no raw/unbounded scores
7. **Trust metadata is never discarded** — version, provenance, confidence, lifecycle, tenant_id all present
8. **Consumers talk only to `EngineeringIntelligencePlatform`** — no direct engine access

---

## Migration Checklist

When migrating an existing engine:

- [ ] Replace `_VERSION` constant with `platform_version_for()`
- [ ] Replace `abs(hash(...))` with `generate_id()`
- [ ] Replace manual timing with `PlatformTimer`
- [ ] Inherit from `PlatformResult`/`PlatformMetrics`/`PlatformDiagnostics`
- [ ] Add backward-compatible aliases for renamed fields
- [ ] Run full test suite — 0 new regressions
- [ ] Remove migration wrapper after stabilization

---

## Examples

See the migration wrappers for concrete examples:

- `src/venruk/intelligence/impact/migration.py` — ImpactAnalysisV2
- `src/venruk/intelligence/knowledge/migration.py` — KnowledgeContextV2
- `src/venruk/intelligence/reasoning/migration.py` — EngineeringDecisionV2