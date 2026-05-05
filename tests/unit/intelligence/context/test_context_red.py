"""
GA-4C Intelligence Context Layer — RED characterization tests.

Each test MUST FAIL before implementation.

Gaps proven:
  RED-C1  IntelligenceContext does not exist
  RED-C2  IntelligenceContextProvider does not exist
  RED-C3  StoreFactory does not exist
  RED-C4  attack-path command rebuilds graph on every call (rescan)
  RED-C5  attack-path command has no --scan-id parameter
  RED-C6  No provider load_latest() / load_by_id() public contract
"""
from __future__ import annotations
import pytest


class TestRed_C1_IntelligenceContextMissing:
    def test_context_importable(self):
        try:
            from venruk.intelligence.context import IntelligenceContext  # noqa: F401
        except ImportError:
            pytest.fail("RED-C1: venruk.intelligence.context.IntelligenceContext does not exist")

    def test_context_has_scan_result(self):
        try:
            from venruk.intelligence.context import IntelligenceContext
            import dataclasses
            fields = {f.name for f in dataclasses.fields(IntelligenceContext)}
            assert "scan_result" in fields, "IntelligenceContext missing 'scan_result'"
        except ImportError:
            pytest.fail("RED-C1b")

    def test_context_has_attack_paths_block(self):
        try:
            from venruk.intelligence.context import IntelligenceContext
            import dataclasses
            fields = {f.name for f in dataclasses.fields(IntelligenceContext)}
            assert "attack_paths_block" in fields, "missing 'attack_paths_block'"
        except ImportError:
            pytest.fail("RED-C1c")

    def test_context_has_scan_manifest(self):
        try:
            from venruk.intelligence.context import IntelligenceContext
            import dataclasses
            fields = {f.name for f in dataclasses.fields(IntelligenceContext)}
            assert "scan_manifest" in fields, "missing 'scan_manifest'"
        except ImportError:
            pytest.fail("RED-C1d")

    def test_context_is_frozen(self):
        try:
            from venruk.intelligence.context import IntelligenceContext
            import dataclasses
            assert IntelligenceContext.__dataclass_params__.frozen is True, \
                "IntelligenceContext must be frozen (immutable)"
        except ImportError:
            pytest.fail("RED-C1e")


class TestRed_C2_ProviderMissing:
    def test_provider_importable(self):
        try:
            from venruk.intelligence.context import IntelligenceContextProvider  # noqa: F401
        except ImportError:
            pytest.fail("RED-C2: IntelligenceContextProvider does not exist")

    def test_provider_has_load_latest(self):
        try:
            from venruk.intelligence.context import IntelligenceContextProvider
            assert hasattr(IntelligenceContextProvider, "load_latest")
        except ImportError:
            pytest.fail("RED-C2b: load_latest() missing")

    def test_provider_has_load_by_id(self):
        try:
            from venruk.intelligence.context import IntelligenceContextProvider
            assert hasattr(IntelligenceContextProvider, "load_by_id")
        except ImportError:
            pytest.fail("RED-C2c: load_by_id() missing")

    def test_provider_has_list_scans(self):
        try:
            from venruk.intelligence.context import IntelligenceContextProvider
            assert hasattr(IntelligenceContextProvider, "list_scans")
        except ImportError:
            pytest.fail("RED-C2d: list_scans() missing")


class TestRed_C3_FactoryMissing:
    def test_store_factory_importable(self):
        try:
            from venruk.store import StoreFactory  # noqa: F401
        except ImportError:
            pytest.fail("RED-C3: venruk.store.StoreFactory does not exist")

    def test_store_factory_has_create(self):
        try:
            from venruk.store import StoreFactory
            assert hasattr(StoreFactory, "create"), "StoreFactory.create() missing"
        except ImportError:
            pytest.fail("RED-C3b")

    def test_store_factory_has_resolve(self):
        try:
            from venruk.store import StoreFactory
            assert hasattr(StoreFactory, "resolve"), "StoreFactory.resolve() missing"
        except ImportError:
            pytest.fail("RED-C3c")


class TestRed_C4_AttackPathRescansProblem:
    def test_attack_path_does_not_import_scan_service(self):
        """attack_path.py currently imports ScanService — proving it rescans."""
        import ast, pathlib
        src = pathlib.Path(
            "src/venruk/cli/commands/attack_path.py"
        ).read_text()
        tree = ast.parse(src)
        scan_service_imports = [
            n for n in ast.walk(tree)
            if isinstance(n, (ast.Import, ast.ImportFrom))
            and any(
                ("scan_service" in getattr(a, "name", "") or
                 "scan_service" in (getattr(n, "module", "") or ""))
                for a in getattr(n, "names", [])
            )
        ]
        assert len(scan_service_imports) == 0, (
            "RED-C4: attack_path.py imports ScanService — it rebuilds the graph "
            "on every call instead of reading from the store."
        )


class TestRed_C5_NoScanIdParam:
    def test_attack_path_has_scan_id_param(self):
        """attack_path.py currently has no --scan-id parameter."""
        import ast, pathlib
        src = pathlib.Path(
            "src/venruk/cli/commands/attack_path.py"
        ).read_text()
        assert "scan_id" in src, (
            "RED-C5: attack_path.py has no --scan-id / scan_id parameter. "
            "GA-4C requires support for loading a specific scan by ID."
        )
