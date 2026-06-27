"""GA-7.2A GREEN — Platform Core contract tests.

Validates that every Platform Core contract is correct, immutable,
and usable as designed.
"""
from __future__ import annotations

from datetime import datetime, UTC
import hashlib

import pytest

from venruk.platform import (
    PLATFORM_CORE_VERSION,
    Clock,
    PlatformArtifact,
    PlatformConfidence,
    PlatformDiagnostics,
    PlatformLifecycle,
    PlatformMetrics,
    PlatformProvenance,
    PlatformResult,
    PlatformVersion,
    PlatformError,
    EngineFailureError,
    ConfigurationError,
    DataIntegrityError,
    generate_id,
)


# ══ Artifact hierarchy ═══════════════════════════════════════════════

class TestHierarchy:
    def test_result_inherits_artifact(self):
        r = PlatformResult()
        assert isinstance(r, PlatformArtifact)

    def test_metrics_inherits_artifact(self):
        m = PlatformMetrics()
        assert isinstance(m, PlatformArtifact)

    def test_diagnostics_inherits_artifact(self):
        d = PlatformDiagnostics()
        assert isinstance(d, PlatformArtifact)

    def test_artifact_has_version(self):
        a = PlatformArtifact()
        assert isinstance(a.version, PlatformVersion)

    def test_artifact_has_provenance(self):
        a = PlatformArtifact()
        assert isinstance(a.provenance, PlatformProvenance)

    def test_artifact_has_lifecycle(self):
        a = PlatformArtifact()
        assert isinstance(a.lifecycle, PlatformLifecycle)

    def test_artifact_has_confidence(self):
        a = PlatformArtifact()
        assert isinstance(a.confidence, PlatformConfidence)


# ══ Immutability ══════════════════════════════════════════════════════

class TestImmutability:
    def test_artifact_immutable(self):
        a = PlatformArtifact()
        with pytest.raises(Exception):
            a.identity = "changed"

    def test_version_immutable(self):
        v = PlatformVersion(platform_api_version="x", engine_version="y")
        with pytest.raises(Exception):
            v.platform_api_version = "changed"

    def test_provenance_immutable(self):
        p = PlatformProvenance(engine_name="e", engine_version="v")
        with pytest.raises(Exception):
            p.engine_name = "changed"

    def test_metrics_immutable(self):
        m = PlatformMetrics()
        with pytest.raises(Exception):
            m.total_time_ms = 999

    def test_diagnostics_immutable(self):
        d = PlatformDiagnostics()
        with pytest.raises(Exception):
            d.warnings = ("new",)

    def test_result_immutable(self):
        r = PlatformResult()
        with pytest.raises(Exception):
            r.scan_id = "new"


# ══ Version ═══════════════════════════════════════════════════════════

class TestVersion:
    def test_defaults_empty(self):
        v = PlatformVersion(platform_api_version="api/1.0", engine_version="engine/1.0")
        assert v.knowledge_version == ""
        assert v.memory_version == ""

    def test_full_init(self):
        v = PlatformVersion(
            platform_api_version="api/2.0",
            engine_version="engine/3.0",
            knowledge_version="knowledge/1.0",
            memory_version="memory/1.0",
            reasoning_version="reasoning/1.0",
            correlation_version="correlation/1.0",
            evolution_version="evolution/1.0",
            capability_version="capability/1.0",
        )
        assert v.platform_api_version == "api/2.0"
        assert v.knowledge_version == "knowledge/1.0"

    def test_roundtrip(self):
        v1 = PlatformVersion(
            platform_api_version="api/1.0",
            engine_version="engine/1.0",
            memory_version="memory/1.0",
        )
        d = v1.to_dict()
        v2 = PlatformVersion.from_dict(d)
        assert v2.platform_api_version == "api/1.0"
        assert v2.memory_version == "memory/1.0"
        # Fields not in dict default to ""
        assert v2.correlation_version == ""


# ══ Confidence ════════════════════════════════════════════════════════

class TestConfidence:
    def test_high_confidence(self):
        c = PlatformConfidence(score=0.9, source="reasoning", explanation="strong evidence")
        assert c.is_high
        assert not c.is_low

    def test_low_confidence(self):
        c = PlatformConfidence(score=0.1)
        assert not c.is_high
        assert c.is_low

    def test_default_neutral(self):
        c = PlatformConfidence()
        assert not c.is_high
        assert c.is_low


# ══ Clock ═════════════════════════════════════════════════════════════

class TestClock:
    def test_frozen_always_same(self):
        frozen = datetime(2024, 1, 1, tzinfo=UTC)
        c = Clock(frozen=frozen)
        assert c.now() == frozen
        assert c.now() == frozen

    def test_live_within_tolerance(self):
        c = Clock()
        now = c.now()
        assert (datetime.now(UTC) - now).total_seconds() < 5

    def test_offset_past(self):
        c = Clock(offset=__import__("datetime").timedelta(days=-7))
        now = c.now()
        week_ago = datetime.now(UTC) + __import__("datetime").timedelta(days=-7)
        assert abs((week_ago - now).total_seconds()) < 5

    def test_offset_future(self):
        c = Clock(offset=__import__("datetime").timedelta(hours=2))
        now = c.now()
        two_hrs = datetime.now(UTC) + __import__("datetime").timedelta(hours=2)
        assert abs((two_hrs - now).total_seconds()) < 5


# ══ IDs ═══════════════════════════════════════════════════════════════

class TestIds:
    def test_deterministic_across_calls(self):
        id1 = generate_id("ent", "module", "AuthService")
        id2 = generate_id("ent", "module", "AuthService")
        id3 = generate_id("ent", "module", "AuthService")
        assert id1 == id2 == id3

    def test_unique_for_different_inputs(self):
        ids = {generate_id("ent", "module", f"Service_{i}") for i in range(100)}
        assert len(ids) == 100

    def test_prefix_present(self):
        for prefix in ("ent", "dec", "cor", "ini", "imp", "sim"):
            id_val = generate_id(prefix, "test")
            assert id_val.startswith(f"{prefix}.")

    def test_format_stable(self):
        id_val = generate_id("test", "a", "b")
        assert "." in id_val
        assert len(id_val) == len("test.") + 16  # prefix + 16 hex chars

    def test_no_hash_used(self):
        """Verify we use hashlib, not Python's hash()."""
        id_val = generate_id("dec", "consolidation", "auth")
        expected = f"dec.{hashlib.sha256('consolidation::auth'.encode()).hexdigest()[:16]}"
        assert id_val == expected


# ══ Errors ════════════════════════════════════════════════════════════

class TestErrors:
    def test_engine_failure(self):
        e = EngineFailureError("BOOM", engine_name="correlation")
        assert str(e) == "[correlation] BOOM"
        assert e.engine_name == "correlation"
        assert isinstance(e, PlatformError)

    def test_config_error(self):
        e = ConfigurationError("missing config key")
        assert isinstance(e, PlatformError)

    def test_data_integrity_error(self):
        e = DataIntegrityError("schema mismatch")
        assert isinstance(e, PlatformError)

    def test_custom_engine_error(self):
        class MyEngineError(EngineFailureError):
            pass
        e = MyEngineError("custom", engine_name="my-engine")
        assert isinstance(e, PlatformError)


# ══ Result ════════════════════════════════════════════════════════════

class TestResult:
    def test_default_is_empty(self):
        r = PlatformResult()
        assert r.is_empty

    def test_with_payload_not_empty(self):
        r = PlatformResult(payload="some data")
        assert not r.is_empty

    def test_carries_timing(self):
        r = PlatformResult(
            scan_id="s1",
            repo_id="r1",
            produced_at=datetime(2024, 1, 1, tzinfo=UTC),
        )
        assert r.scan_id == "s1"
        assert r.repo_id == "r1"
        assert r.produced_at == datetime(2024, 1, 1, tzinfo=UTC)

    def test_can_subclass_with_generic_payload(self):
        from dataclasses import dataclass

        @dataclass(frozen=True)
        class MyResult(PlatformResult):
            engine_data: dict | None = None

        r = MyResult(
            scan_id="s1",
            payload={"findings": 42},
        )
        assert r.scan_id == "s1"
        assert r.payload["findings"] == 42
        assert not r.is_empty


# ══ Provenance ════════════════════════════════════════════════════════

class TestProvenance:
    def test_with_deps(self):
        p = PlatformProvenance(
            engine_name="reasoning",
            engine_version="reasoning/1.0",
            consumed_versions={"memory": "memory/1.0", "knowledge": "knowledge/1.0"},
        )
        assert p.engine_name == "reasoning"
        assert p.consumed_versions["memory"] == "memory/1.0"

    def test_empty_deps(self):
        p = PlatformProvenance(engine_name="test", engine_version="v1")
        assert p.consumed_versions == {}

    def test_with_timestamp(self):
        ts = datetime(2024, 6, 1, tzinfo=UTC)
        p = PlatformProvenance(
            engine_name="test",
            engine_version="v1",
            produced_at=ts,
        )
        assert p.produced_at == ts


# ══ Lifecycle ═════════════════════════════════════════════════════════

class TestLifecycle:
    def test_defaults(self):
        l = PlatformLifecycle()
        assert l.core_version == PLATFORM_CORE_VERSION
        assert l.produced_at is None

    def test_with_timestamp(self):
        ts = datetime(2024, 1, 1, tzinfo=UTC)
        l = PlatformLifecycle(produced_at=ts)
        assert l.produced_at == ts