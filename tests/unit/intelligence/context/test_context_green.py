"""
GA-4C Intelligence Context Layer — GREEN tests.
Covers: IntelligenceContext, IntelligenceContextProvider, StoreFactory,
        ContextLoadResult, attack-path migration.
"""
from __future__ import annotations

import dataclasses
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.core.models import (
    ConfidenceLevel, Finding, FindingCategory, Grade, Location,
    ScanMode, ScanResult, ScoreCard, Severity,
)
from venruk.intelligence.context import (
    ContextLoadResult,
    ContextLoadStatus,
    IntelligenceContext,
    IntelligenceContextProvider,
)
from venruk.store import (
    FilesystemStore,
    ScanManifest,
    StoreFactory,
    StoreIndex,
)
from venruk.store.exceptions import (
    ScanNotFoundError,
    StoreCorruptedError,
    StoreNotInitializedError,
)


# ─── helpers ──────────────────────────────────────────────────────────────────

def _loc() -> Location:
    return Location(file_path="src/app.py", start_line=10, end_line=13)


def _finding(fid="f-001", *, reachable=True) -> Finding:
    reach = {"status": "REACHABLE" if reachable else "UNREACHABLE",
             "confidence": "HIGH", "entrypoint_ids": ["ep1"],
             "attack_path_ids": ["ap1"] if reachable else [],
             "unresolved_call_count": 0, "analysis_version": "reachability.v2"}
    return Finding(
        id=fid, title="SQL Injection", description="desc",
        severity=Severity.CRITICAL, category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH, location=_loc(),
        rule_id="CC-SEC-001", scanner="sast",
        metadata={"reachability": reach},
        tags=["sql"],
    )


def _scan(scan_id="s-001", *, n_findings=1) -> ScanResult:
    return ScanResult(
        scan_id=scan_id, project_name="repo",
        scan_mode=ScanMode.FULL, files_scanned=50,
        lines_scanned=2000, duration_seconds=5.0,
        scanners_run=["sast"],
        scores=ScoreCard(security_score=80.0, overall_score=85.0),
        findings=[_finding(f"f-{i:03d}") for i in range(n_findings)],
        metadata={
            "attack_paths": {
                "schema_version": "attack_paths.v1",
                "entrypoints": [{"id": "ep1", "node_id": "api.view", "kind": "api",
                                 "confidence": "HIGH", "evidence": "route",
                                 "source": "framework"}],
                "attack_paths": [{"id": "ap1", "finding_id": "f-000",
                                  "entrypoint_id": "ep1", "path": ["api.view", "db.run"],
                                  "edges": [], "confidence": "HIGH", "explain": "direct",
                                  "unresolved_calls_near_path": []}],
                "finding_meta": {
                    "f-000": {"status": "reachable", "confidence": "HIGH",
                              "entrypoint_ids": ["ep1"], "attack_path_ids": ["ap1"],
                              "unresolved_call_count": 0, "analysis_version": "reachability.v2"}
                },
                "stats": {"entrypoints": 1, "attack_paths": 1, "findings_reachable": 1},
                "node_locations": {},
                "limits_hit": {},
                "finding_diagnostics": {},
                "analysis_complete": True,
            }
        },
        scan_completed_at=datetime(2026, 6, 25, tzinfo=UTC),
    )


def _manifest(scan_id="s-001") -> ScanManifest:
    return ScanManifest(
        scan_id=scan_id, grade="B",
        git_branch="main", git_commit="deadbeef",
        timestamp=datetime(2026, 6, 25, tzinfo=UTC),
    )


# ─── Mock store ───────────────────────────────────────────────────────────────

class MockStore:
    """Minimal IntelligenceStore mock for provider tests."""

    def __init__(self, scans=None, raise_on_load=None):
        self._scans = {r.scan_id: r for r in (scans or [])}
        self._raise_on_load = raise_on_load
        self._index = StoreIndex()
        for r in (scans or []):
            self._index.add(_manifest(r.scan_id))

    def latest_scan(self):
        if self._raise_on_load:
            raise self._raise_on_load
        if not self._scans:
            return None
        return next(iter(self._scans.values()))

    def load_scan(self, scan_id):
        if self._raise_on_load:
            raise self._raise_on_load
        if scan_id not in self._scans:
            raise ScanNotFoundError(scan_id)
        return self._scans[scan_id]

    def has_scan(self, scan_id):
        return scan_id in self._scans

    def list_scans(self):
        return self._index.entries

    def read_index(self):
        return self._index


# ─── IntelligenceContext tests ────────────────────────────────────────────────

class TestIntelligenceContext:
    def _ctx(self, scan_id="s-001") -> IntelligenceContext:
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        r = _scan(scan_id)
        block = load_attack_paths_block(r.metadata)
        m = _manifest(scan_id)
        return IntelligenceContext(
            scan_result=r, attack_paths_block=block,
            scan_manifest=m, store_backend="MockStore"
        )

    def test_is_frozen_dataclass(self):
        assert IntelligenceContext.__dataclass_params__.frozen is True

    def test_cannot_mutate_scan_result(self):
        ctx = self._ctx()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError, TypeError)):
            ctx.scan_result = None  # type: ignore[misc]

    def test_scan_id_property(self):
        assert self._ctx("abc123").scan_id == "abc123"

    def test_findings_property(self):
        assert len(self._ctx().findings) == 1

    def test_analysis_complete_from_block(self):
        ctx = self._ctx()
        assert ctx.analysis_complete is True

    def test_analysis_complete_from_metadata_fallback(self):
        r = _scan()
        r.metadata["attack_paths"]["analysis_complete"] = False
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        block = load_attack_paths_block(r.metadata)
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=block,
                                  scan_manifest=None)
        assert ctx.analysis_complete is False

    def test_limits_hit_empty_when_no_limits(self):
        assert self._ctx().limits_hit == {}

    def test_has_attack_paths_true(self):
        assert self._ctx().has_attack_paths is True

    def test_has_attack_paths_false_for_empty_block(self):
        r = ScanResult(scan_id="x")
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None,
                                  scan_manifest=None)
        assert ctx.has_attack_paths is False

    def test_attack_paths_for_finding_returns_paths(self):
        ctx = self._ctx()
        paths = ctx.attack_paths_for_finding("f-000")
        assert len(paths) == 1
        assert paths[0].finding_id == "f-000"

    def test_attack_paths_for_finding_unknown_id_empty(self):
        assert self._ctx().attack_paths_for_finding("no-such") == []

    def test_attack_paths_for_finding_no_block_empty(self):
        r = ScanResult(scan_id="x")
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None,
                                  scan_manifest=None)
        assert ctx.attack_paths_for_finding("any") == []

    def test_reachability_meta_for_returns_meta(self):
        ctx = self._ctx()
        from venruk.intelligence.reachability_models import ReachabilityStatus
        meta = ctx.reachability_meta_for("f-000")
        assert meta is not None
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_reachability_meta_for_missing_returns_none(self):
        assert self._ctx().reachability_meta_for("no-such") is None

    def test_reachability_meta_for_no_block_returns_none(self):
        r = ScanResult(scan_id="x")
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None,
                                  scan_manifest=None)
        assert ctx.reachability_meta_for("any") is None

    def test_grade_from_manifest(self):
        assert self._ctx().grade == "B"

    def test_grade_from_scorecard_when_no_manifest(self):
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        r = _scan()
        block = load_attack_paths_block(r.metadata)
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=block,
                                  scan_manifest=None)
        assert ctx.grade == r.scores.grade.value

    def test_store_backend_recorded(self):
        assert self._ctx().store_backend == "MockStore"

    def test_scan_manifest_accessible(self):
        ctx = self._ctx()
        assert ctx.scan_manifest.git_branch == "main"

    def test_no_block_limits_hit_empty(self):
        r = ScanResult(scan_id="x")
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None,
                                  scan_manifest=None)
        assert ctx.limits_hit == {}


# ─── ContextLoadResult tests ──────────────────────────────────────────────────

class TestContextLoadResult:
    def test_ok_is_true_on_success(self):
        ctx = IntelligenceContext(
            scan_result=ScanResult(scan_id="x"),
            attack_paths_block=None, scan_manifest=None
        )
        r = ContextLoadResult.success(ctx)
        assert r.ok is True
        assert r.status == ContextLoadStatus.OK

    def test_success_has_context(self):
        ctx = IntelligenceContext(scan_result=ScanResult(scan_id="x"),
                                  attack_paths_block=None, scan_manifest=None)
        r = ContextLoadResult.success(ctx)
        assert r.context is ctx

    def test_not_initialized(self):
        r = ContextLoadResult.not_initialized("no store")
        assert not r.ok
        assert r.status == ContextLoadStatus.STORE_NOT_INITIALIZED
        assert r.message == "no store"

    def test_not_found(self):
        r = ContextLoadResult.not_found("scan-xyz")
        assert not r.ok
        assert r.status == ContextLoadStatus.SCAN_NOT_FOUND
        assert r.scan_id == "scan-xyz"

    def test_empty(self):
        r = ContextLoadResult.empty()
        assert not r.ok
        assert r.status == ContextLoadStatus.STORE_EMPTY

    def test_corrupt(self):
        r = ContextLoadResult.corrupt("bad json")
        assert not r.ok
        assert r.status == ContextLoadStatus.CORRUPT

    def test_unsupported_version(self):
        r = ContextLoadResult.unsupported_version("v99 not supported")
        assert not r.ok
        assert r.status == ContextLoadStatus.UNSUPPORTED_VERSION

    def test_context_none_on_failure(self):
        assert ContextLoadResult.empty().context is None
        assert ContextLoadResult.not_initialized().context is None
        assert ContextLoadResult.not_found("x").context is None


# ─── IntelligenceContextProvider tests ───────────────────────────────────────

class TestIntelligenceContextProvider:
    def test_load_latest_ok(self):
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.ok
        assert result.context.scan_id == "s1"

    def test_load_latest_empty_store(self):
        provider = IntelligenceContextProvider(MockStore())
        result = provider.load_latest()
        assert not result.ok
        assert result.status == ContextLoadStatus.STORE_EMPTY

    def test_load_latest_store_not_initialized(self):
        store = MockStore(raise_on_load=StoreNotInitializedError("not init"))
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.status == ContextLoadStatus.STORE_NOT_INITIALIZED

    def test_load_latest_corrupt_artifact(self):
        store = MockStore(raise_on_load=StoreCorruptedError("bad data"))
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.status == ContextLoadStatus.CORRUPT

    def test_load_by_id_ok(self):
        store = MockStore(scans=[_scan("target")])
        provider = IntelligenceContextProvider(store)
        result = provider.load_by_id("target")
        assert result.ok
        assert result.context.scan_id == "target"

    def test_load_by_id_not_found(self):
        provider = IntelligenceContextProvider(MockStore())
        result = provider.load_by_id("missing")
        assert result.status == ContextLoadStatus.SCAN_NOT_FOUND
        assert result.scan_id == "missing"

    def test_load_by_id_store_not_initialized(self):
        store = MockStore(raise_on_load=StoreNotInitializedError("uninit"))
        provider = IntelligenceContextProvider(store)
        result = provider.load_by_id("x")
        assert result.status == ContextLoadStatus.STORE_NOT_INITIALIZED

    def test_attack_paths_block_reconstructed(self):
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.ok
        assert result.context.attack_paths_block is not None
        assert result.context.has_attack_paths is True

    def test_attack_paths_for_finding_via_context(self):
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        paths = ctx.attack_paths_for_finding("f-000")
        assert len(paths) == 1

    def test_scan_manifest_populated_from_index(self):
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        assert ctx.scan_manifest is not None
        assert ctx.scan_manifest.scan_id == "s1"

    def test_store_backend_name_recorded(self):
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        assert "MockStore" in ctx.store_backend

    def test_list_scans_returns_manifests(self):
        store = MockStore(scans=[_scan("a"), _scan("b")])
        provider = IntelligenceContextProvider(store)
        scans = provider.list_scans()
        assert len(scans) == 2

    def test_list_scans_empty(self):
        provider = IntelligenceContextProvider(MockStore())
        assert provider.list_scans() == []

    def test_has_scan_true(self):
        store = MockStore(scans=[_scan("found")])
        provider = IntelligenceContextProvider(store)
        assert provider.has_scan("found") is True

    def test_has_scan_false(self):
        provider = IntelligenceContextProvider(MockStore())
        assert provider.has_scan("missing") is False

    def test_no_scan_service_called(self):
        """Provider must never call ScanService."""
        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        with patch("venruk.app.scan_service.ScanService") as mock_svc:
            provider.load_latest()
            mock_svc.assert_not_called()

    def test_legacy_scan_no_attack_paths_block(self):
        """Pre-GA-1 scan (no attack_paths metadata) should load without error."""
        r = ScanResult(scan_id="legacy", metadata={})
        store = MockStore(scans=[r])
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.ok
        assert result.context.attack_paths_block is None
        assert result.context.has_attack_paths is False


# ─── StoreFactory tests ───────────────────────────────────────────────────────

class TestStoreFactory:
    def test_create_returns_intelligence_store(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        from venruk.store import IntelligenceStore
        store = StoreFactory.create(p)
        assert isinstance(store, IntelligenceStore)

    def test_create_filesystem_default(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        store = StoreFactory.create(p, backend="filesystem")
        assert type(store).__name__ == "FilesystemStore"

    def test_create_unknown_backend_raises(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        with pytest.raises(ValueError, match="Unknown store backend"):
            StoreFactory.create(p, backend="oracle_db")

    def test_resolve_existing_store(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        StoreFactory.create(p)
        store = StoreFactory.resolve(p)
        assert store is not None

    def test_resolve_not_initialized_raises(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        with pytest.raises(StoreNotInitializedError):
            StoreFactory.resolve(p)

    def test_registered_backends_contains_filesystem(self):
        assert "filesystem" in StoreFactory.registered_backends()

    def test_env_override_store_path(self, tmp_path, monkeypatch):
        custom = tmp_path / "custom"
        custom.mkdir()
        monkeypatch.setenv("VENRUK_STORE_PATH", str(custom))
        store = StoreFactory.create(tmp_path / "irrelevant")
        assert store is not None
        monkeypatch.delenv("VENRUK_STORE_PATH", raising=False)


# ─── Full integration: store → provider → context ─────────────────────────────

class TestEndToEndIntegration:
    @pytest.fixture
    def populated_store(self, tmp_path):
        p = tmp_path / "proj"
        p.mkdir()
        store = FilesystemStore.init(p)
        store.save_scan(_scan("scan-001", n_findings=2))
        store.save_scan(_scan("scan-002", n_findings=3))
        return store, p

    def test_end_to_end_load_latest(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.ok
        assert result.context.findings  # has findings

    def test_end_to_end_load_by_id(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        result = provider.load_by_id("scan-001")
        assert result.ok
        assert result.context.scan_id == "scan-001"
        assert len(result.context.findings) == 2

    def test_end_to_end_attack_paths_accessible(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        paths = ctx.attack_paths_for_finding("f-000")
        assert len(paths) == 1

    def test_end_to_end_reachability_meta(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        meta = ctx.reachability_meta_for("f-000")
        assert meta is not None

    def test_end_to_end_grade_from_manifest(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        ctx = provider.load_latest().context
        assert ctx.grade in ("A+", "A", "B", "C", "D", "F")

    def test_no_scan_service_in_end_to_end(self, populated_store):
        store, _ = populated_store
        provider = IntelligenceContextProvider(store)
        with patch("venruk.app.scan_service.ScanService") as mock_svc:
            provider.load_latest()
            mock_svc.assert_not_called()

    def test_factory_to_provider_pipeline(self, populated_store):
        _, project_root = populated_store
        store = StoreFactory.resolve(project_root)
        provider = IntelligenceContextProvider(store)
        result = provider.load_latest()
        assert result.ok
        assert result.context is not None


# ─── Attack-path CLI migration ────────────────────────────────────────────────

class TestAttackPathMigration:
    def test_attack_path_does_not_import_scan_service(self):
        import ast
        from pathlib import Path
        src = Path("src/venruk/cli/commands/attack_path.py").read_text()
        tree = ast.parse(src)
        scan_svc_imports = [
            n for n in ast.walk(tree)
            if isinstance(n, (ast.Import, ast.ImportFrom))
            and any(
                "scan_service" in (getattr(a, "name", "") or "")
                or "scan_service" in (getattr(n, "module", "") or "")
                for a in getattr(n, "names", [])
            )
        ]
        assert len(scan_svc_imports) == 0, \
            "attack_path.py must not import ScanService after GA-4C migration"

    def test_attack_path_imports_context_provider(self):
        import ast
        from pathlib import Path
        src = Path("src/venruk/cli/commands/attack_path.py").read_text()
        assert "IntelligenceContextProvider" in src

    def test_attack_path_imports_store_factory(self):
        from pathlib import Path
        src = Path("src/venruk/cli/commands/attack_path.py").read_text()
        assert "StoreFactory" in src

    def test_attack_path_has_scan_id_option(self):
        from pathlib import Path
        src = Path("src/venruk/cli/commands/attack_path.py").read_text()
        assert "scan_id" in src
        assert "--scan-id" in src

    def test_attack_path_cli_no_rescan_when_store_exists(self, tmp_path):
        """attack-path must not call ScanService.scan() when store has data."""
        from typer.testing import CliRunner
        from venruk.cli.commands.attack_path import app, _provider_for

        # Build a real populated store
        proj = tmp_path / "proj"
        proj.mkdir()
        store = FilesystemStore.init(proj)
        scan = _scan("s-001", n_findings=1)
        store.save_scan(scan)

        runner = CliRunner()
        scan_called = []

        with patch("venruk.cli.commands.attack_path._provider_for") as mock_pf:
            provider = IntelligenceContextProvider(store)
            mock_pf.return_value = (provider, store)
            with patch("venruk.app.scan_service.ScanService.scan",
                       side_effect=lambda *a, **kw: scan_called.append(1)):
                result = runner.invoke(app, ["f-000"])
        assert len(scan_called) == 0, "ScanService.scan() must NOT be called"

    def test_attack_path_cli_store_not_initialized_exits_1(self, tmp_path):
        from typer.testing import CliRunner
        from venruk.cli.commands.attack_path import app

        runner = CliRunner()
        with patch("venruk.cli.commands.attack_path._provider_for", return_value=(None, None)):
            result = runner.invoke(app, ["any-finding"])
        assert result.exit_code == 1

    def test_attack_path_cli_empty_store_exits_1(self, tmp_path):
        from typer.testing import CliRunner
        from venruk.cli.commands.attack_path import app

        store = MockStore()
        provider = IntelligenceContextProvider(store)
        runner = CliRunner()
        with patch("venruk.cli.commands.attack_path._provider_for",
                   return_value=(provider, store)):
            result = runner.invoke(app, ["any-finding"])
        assert result.exit_code == 1

    def test_attack_path_cli_finding_not_found_exits_1(self, tmp_path):
        from typer.testing import CliRunner
        from venruk.cli.commands.attack_path import app

        store = MockStore(scans=[_scan("s1")])
        provider = IntelligenceContextProvider(store)
        runner = CliRunner()
        with patch("venruk.cli.commands.attack_path._provider_for",
                   return_value=(provider, store)):
            result = runner.invoke(app, ["definitely-not-a-finding-id"])
        assert result.exit_code == 1

    def test_attack_path_cli_scan_id_param_used(self, tmp_path):
        from typer.testing import CliRunner
        from venruk.cli.commands.attack_path import app

        store = MockStore(scans=[_scan("specific-scan")])
        provider = IntelligenceContextProvider(store)
        runner = CliRunner()
        loaded = []
        original_load_by_id = provider.load_by_id

        def tracking_load_by_id(sid):
            loaded.append(sid)
            return original_load_by_id(sid)

        provider.load_by_id = tracking_load_by_id  # type: ignore[method-assign]
        with patch("venruk.cli.commands.attack_path._provider_for",
                   return_value=(provider, store)):
            runner.invoke(app, ["any-finding", "--scan-id", "specific-scan"])
        assert "specific-scan" in loaded
