"""GA-7.2A Platform Core — RED characterization tests.

These tests define the contract for the Platform Core BEFORE implementation.
They will all fail initially (RED phase) and pass after implementation (GREEN).

The Platform Core provides:
  - PlatformArtifact: base for all result, metrics, diagnostics objects
  - PlatformVersion: canonical version info carrier
  - PlatformProvenance: provenance metadata in a single object
  - PlatformConfidence: normalized confidence with breakdown
  - PlatformResult: base for all engine result objects
  - PlatformLifecycle: produced_at, version, status protocol
  - PlatformError: unified error hierarchy
  - EngineMetrics: base for all per-engine metrics
  - EngineDiagnostics: base for all per-engine diagnostics
  - generate_id(): deterministic ID generation
  - Clock: injectable clock for deterministic replay
"""
from __future__ import annotations

import hashlib
from datetime import datetime, UTC, timedelta
from typing import Any

import pytest


# ══════════════════════════════════════════════════════════════════════════════
# RED-R1: Package exists and is importable
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R1_PackageExists:
    def test_package_importable(self):
        try:
            import venruk.platform
        except ImportError:
            pytest.fail("GA-7.2A-R1: venruk.platform package missing")

    def test_init_exports(self):
        from venruk import platform
        assert hasattr(platform, "PlatformArtifact")
        assert hasattr(platform, "PlatformResult")
        assert hasattr(platform, "PlatformMetrics")
        assert hasattr(platform, "PlatformDiagnostics")
        assert hasattr(platform, "PlatformVersion")
        assert hasattr(platform, "PlatformProvenance")
        assert hasattr(platform, "PlatformConfidence")
        assert hasattr(platform, "PlatformLifecycle")
        assert hasattr(platform, "PlatformError")
        assert hasattr(platform, "generate_id")
        assert hasattr(platform, "Clock")


# ══════════════════════════════════════════════════════════════════════════════
# RED-R2: PlatformArtifact — the common base for all platform objects
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R2_Artifact:
    def test_artifact_is_frozen(self):
        from venruk.platform import PlatformArtifact
        assert PlatformArtifact.__dataclass_params__.frozen

    def test_artifact_carries_version(self):
        from venruk.platform import PlatformArtifact
        from venruk.platform import PlatformVersion
        a = PlatformArtifact()
        assert isinstance(a.version, PlatformVersion)

    def test_artifact_carries_provenance(self):
        from venruk.platform import PlatformArtifact
        from venruk.platform import PlatformProvenance
        a = PlatformArtifact()
        assert isinstance(a.provenance, PlatformProvenance)

    def test_artifact_carries_identity(self):
        from venruk.platform import PlatformArtifact
        assert hasattr(PlatformArtifact(), "identity")

    def test_artifact_is_immutable(self):
        from venruk.platform import PlatformArtifact
        a = PlatformArtifact()
        with pytest.raises(Exception):
            a.version = None


# ══════════════════════════════════════════════════════════════════════════════
# RED-R3: PlatformVersion — canonical version information
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R3_Version:
    def test_version_is_frozen(self):
        from venruk.platform import PlatformVersion
        assert PlatformVersion.__dataclass_params__.frozen

    def test_version_carries_all_required_fields(self):
        from venruk.platform import PlatformVersion
        v = PlatformVersion(
            platform_api_version="platform-api/1.0",
            engine_version="engine/1.0",
        )
        assert v.platform_api_version == "platform-api/1.0"
        assert v.engine_version == "engine/1.0"
        assert v.knowledge_version == ""
        assert v.memory_version == ""
        assert v.reasoning_version == ""
        assert v.correlation_version == ""
        assert v.evolution_version == ""
        assert v.capability_version == ""
        assert v.config_hash == ""
        assert v.policy_version == ""

    def test_version_serializable(self):
        from venruk.platform import PlatformVersion
        import json
        v = PlatformVersion(platform_api_version="platform-api/1.0", engine_version="test/1.0")
        d = v.to_dict()
        assert d["platform_api_version"] == "platform-api/1.0"
        # Round-trip
        v2 = PlatformVersion.from_dict(d)
        assert v2.platform_api_version == "platform-api/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# RED-R4: PlatformProvenance — unified provenance carrier
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R4_Provenance:
    def test_provenance_is_frozen(self):
        from venruk.platform import PlatformProvenance
        assert PlatformProvenance.__dataclass_params__.frozen

    def test_provenance_tracks_consumed_versions(self):
        from venruk.platform import PlatformProvenance
        p = PlatformProvenance(
            engine_name="test-engine",
            engine_version="test/1.0",
        )
        # Empty version consumption by default
        assert p.consumed_versions == {}

    def test_provenance_with_dependencies(self):
        from venruk.platform import PlatformProvenance
        p = PlatformProvenance(
            engine_name="reasoning",
            engine_version="reasoning/1.0",
            consumed_versions={
                "knowledge": "knowledge/1.0",
                "memory": "memory/1.0",
            },
        )
        assert p.consumed_versions["knowledge"] == "knowledge/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# RED-R5: PlatformMetrics — common engine metrics base
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R5_Metrics:
    def test_metrics_is_frozen(self):
        from venruk.platform import PlatformMetrics
        assert PlatformMetrics.__dataclass_params__.frozen

    def test_metrics_has_timing(self):
        from venruk.platform import PlatformMetrics
        m = PlatformMetrics(total_time_ms=150.0)
        assert m.total_time_ms == 150.0
        assert m.compilation_time_ms == 0.0
        assert m.lookup_time_ms == 0.0

    def test_metrics_has_resource_tracking(self):
        from venruk.platform import PlatformMetrics
        m = PlatformMetrics(peak_memory_bytes=1024)
        assert m.peak_memory_bytes == 1024

    def test_metrics_inherits_from_artifact(self):
        from venruk.platform import PlatformMetrics, PlatformArtifact
        assert issubclass(PlatformMetrics, PlatformArtifact)


# ══════════════════════════════════════════════════════════════════════════════
# RED-R6: PlatformDiagnostics — common diagnostics base
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R6_Diagnostics:
    def test_diagnostics_is_frozen(self):
        from venruk.platform import PlatformDiagnostics
        assert PlatformDiagnostics.__dataclass_params__.frozen

    def test_diagnostics_has_errors_warnings(self):
        from venruk.platform import PlatformDiagnostics
        d = PlatformDiagnostics(
            warnings=("engine A failed: timeout",),
            errors=(),
        )
        assert len(d.warnings) == 1
        assert len(d.errors) == 0

    def test_diagnostics_is_healthy(self):
        from venruk.platform import PlatformDiagnostics
        d = PlatformDiagnostics()
        assert d.is_healthy

    def test_diagnostics_not_healthy_with_errors(self):
        from venruk.platform import PlatformDiagnostics
        d = PlatformDiagnostics(errors=("catastrophic failure",))
        assert not d.is_healthy

    def test_diagnostics_inherits_from_artifact(self):
        from venruk.platform import PlatformDiagnostics, PlatformArtifact
        assert issubclass(PlatformDiagnostics, PlatformArtifact)


# ══════════════════════════════════════════════════════════════════════════════
# RED-R7: PlatformResult — base for engine results
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R7_Result:
    def test_result_is_frozen(self):
        from venruk.platform import PlatformResult
        assert PlatformResult.__dataclass_params__.frozen

    def test_result_carries_scan_info(self):
        from venruk.platform import PlatformResult
        r = PlatformResult(scan_id="scan-123", repo_id="repo-456")
        assert r.scan_id == "scan-123"
        assert r.repo_id == "repo-456"

    def test_result_carries_diagnostics_and_metrics(self):
        from venruk.platform import PlatformResult
        r = PlatformResult()
        assert r.diagnostics is not None
        assert r.metrics is not None

    def test_result_is_empty(self):
        from venruk.platform import PlatformResult
        r = PlatformResult()
        assert r.is_empty

    def test_result_inherits_from_artifact(self):
        from venruk.platform import PlatformResult, PlatformArtifact
        assert issubclass(PlatformResult, PlatformArtifact)

    def test_result_supports_custom_data(self):
        """Engines can attach their custom data via a typed payload slot."""
        from venruk.platform import PlatformResult
        from dataclasses import dataclass
        @dataclass(frozen=True)
        class MyData:
            value: int = 42
        r = PlatformResult(payload=MyData(value=99))
        assert r.payload is not None
        # Payload is Any by default, but engines can type-narrow in subclasses


# ══════════════════════════════════════════════════════════════════════════════
# RED-R8: generate_id — deterministic ID generation
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R8_GenerateId:
    def test_id_is_deterministic(self):
        from venruk.platform import generate_id
        id1 = generate_id("ent", "module", "AuthService")
        id2 = generate_id("ent", "module", "AuthService")
        assert id1 == id2

    def test_id_changes_with_different_inputs(self):
        from venruk.platform import generate_id
        id1 = generate_id("ent", "module", "AuthService")
        id2 = generate_id("ent", "module", "PaymentService")
        assert id1 != id2

    def test_id_starts_with_prefix(self):
        from venruk.platform import generate_id
        id_val = generate_id("dec", "decision", "rule-1")
        assert id_val.startswith("dec.")

    def test_id_uses_sha256_not_hash(self):
        """IDs must be deterministic across Python process restarts."""
        from venruk.platform import generate_id
        id_val = generate_id("test", "a", "b", "c")
        # SHA-256 hex produces 64 hex chars, we truncate to 16
        expected_base = hashlib.sha256("a::b::c".encode()).hexdigest()[:16]
        assert id_val == f"test.{expected_base}"


# ══════════════════════════════════════════════════════════════════════════════
# RED-R9: Clock — injectable clock for deterministic replay
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R9_Clock:
    def test_clock_default_is_utc_now(self):
        from venruk.platform import Clock
        c = Clock()
        now = c.now()
        assert isinstance(now, datetime)
        # Should be close to actual UTC now
        assert (datetime.now(UTC) - now).total_seconds() < 5

    def test_clock_frozen_for_replay(self):
        from venruk.platform import Clock
        frozen_time = datetime(2024, 1, 15, tzinfo=UTC)
        c = Clock(frozen=frozen_time)
        assert c.now() == frozen_time
        assert c.now() == frozen_time  # always the same

    def test_clock_offset(self):
        from venruk.platform import Clock
        c = Clock(offset=timedelta(days=-30))
        now = c.now()
        expected = datetime.now(UTC) + timedelta(days=-30)
        # Within 5 seconds tolerance
        assert abs((expected - now).total_seconds()) < 5


# ══════════════════════════════════════════════════════════════════════════════
# RED-R10: PlatformError — unified error hierarchy
# ══════════════════════════════════════════════════════════════════════════════

class TestRed_R10_Error:
    def test_error_base_class(self):
        from venruk.platform import PlatformError
        assert issubclass(PlatformError, Exception)

    def test_error_types_exist(self):
        from venruk.platform import (
            PlatformError,
            EngineFailureError,
            ConfigurationError,
            DataIntegrityError,
        )
        assert issubclass(EngineFailureError, PlatformError)
        assert issubclass(ConfigurationError, PlatformError)
        assert issubclass(DataIntegrityError, PlatformError)

    def test_error_carries_engine_name(self):
        from venruk.platform import EngineFailureError
        e = EngineFailureError("KABOOM", engine_name="reasoning")
        assert e.engine_name == "reasoning"
        assert str(e) == "[reasoning] KABOOM"