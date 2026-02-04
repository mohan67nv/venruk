"""
P0.6a — OwnershipEngine Memoization characterization tests.

TDD approach: these tests are written BEFORE the implementation.
They demonstrate RED (failure) against the un-cached implementation,
then turn GREEN once caching is added to OwnershipEngine.

Groups
------
1.  Cache prevents redundant subprocess calls                   —  6 tests
2.  None results are cached (no retries)                        —  3 tests
3.  Cache correctness — same output as without cache            —  5 tests
4.  Cache isolation — instance-level, not class-level           —  3 tests
5.  Subprocess timeout protection                               —  4 tests
6.  Service metadata directory-level cache                      —  3 tests
7.  Cache attributes exist on fresh instances                   —  2 tests

Total: 26 tests
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.ownership import OwnershipEngine


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F-001",
    file_path: str = "src/app.py",
    line: int = 10,
) -> Finding:
    return Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )


def _engine_no_codeowners(tmp_path: Path) -> OwnershipEngine:
    """Bypass __init__; simulates a freshly initialised engine with no CODEOWNERS.

    NOTE (P0.6a): all three cache dicts must be set here so that tests work
    whether they run before or after the caching implementation lands.
    """
    engine = OwnershipEngine.__new__(OwnershipEngine)
    engine.repo_root = tmp_path
    engine.codeowners = []
    engine._git_history_cache: dict[str, str | None] = {}
    engine._git_blame_cache: dict[tuple[str, int], str | None] = {}
    engine._service_metadata_cache: dict[str, str | None] = {}
    return engine


# ══════════════════════════════════════════════════════════════════════════════
# 1. Cache prevents redundant subprocess calls
# ══════════════════════════════════════════════════════════════════════════════

class TestCachePreventsRedundantSubprocessCalls:
    """
    After P0.6a, calling the same method twice with the same arguments must
    result in exactly ONE subprocess invocation — not two.
    """

    def test_git_history_same_file_calls_subprocess_once(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine._get_git_history_owner("src/app.py")
            engine._get_git_history_owner("src/app.py")  # second call — must use cache
        assert mock_run.call_count == 1, (
            f"Expected 1 subprocess call, got {mock_run.call_count}. "
            "Cache is not working."
        )

    def test_git_history_different_files_calls_subprocess_each(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine._get_git_history_owner("src/a.py")
            engine._get_git_history_owner("src/b.py")  # different file — must call subprocess
        assert mock_run.call_count == 2, (
            f"Expected 2 subprocess calls for 2 different files, got {mock_run.call_count}."
        )

    def test_git_blame_same_file_and_line_calls_subprocess_once(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        porcelain = "abc123 1 1 1\nauthor Bob\n"
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=porcelain, returncode=0)
            engine._get_git_blame_owner("src/app.py", 42)
            engine._get_git_blame_owner("src/app.py", 42)  # identical — must cache
        assert mock_run.call_count == 1, (
            f"Expected 1 subprocess call for same (file, line), got {mock_run.call_count}."
        )

    def test_git_blame_different_lines_same_file_calls_subprocess_twice(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        porcelain = "abc123 1 1 1\nauthor Bob\n"
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=porcelain, returncode=0)
            engine._get_git_blame_owner("src/app.py", 10)
            engine._get_git_blame_owner("src/app.py", 20)  # different line
        assert mock_run.call_count == 2

    def test_git_blame_different_files_calls_subprocess_each(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        porcelain = "abc123 1 1 1\nauthor Bob\n"
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=porcelain, returncode=0)
            engine._get_git_blame_owner("src/a.py", 5)
            engine._get_git_blame_owner("src/b.py", 5)
        assert mock_run.call_count == 2

    def test_enrich_findings_same_file_many_findings_one_subprocess(self, tmp_path) -> None:
        """10 findings in 1 file must trigger only 1 git log subprocess call."""
        engine = _engine_no_codeowners(tmp_path)
        findings = [_make_finding(f"F-{i:03d}", "src/app.py", i) for i in range(1, 11)]
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch("subprocess.run") as mock_subprocess:
            mock_subprocess.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine.enrich_findings(findings)
        # git log should be called once for the file, blame not called (history wins)
        assert mock_subprocess.call_count == 1, (
            f"Expected 1 subprocess for 10 findings in one file, got {mock_subprocess.call_count}."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 2. None results are cached (no retries)
# ══════════════════════════════════════════════════════════════════════════════

class TestNoneResultsAreCached:
    """
    When a subprocess returns no result (e.g. file not in git), the None result
    must be cached so subsequent calls for the same key do NOT re-invoke the
    subprocess.
    """

    def test_git_history_none_result_is_cached(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            result1 = engine._get_git_history_owner("src/app.py")
            result2 = engine._get_git_history_owner("src/app.py")
        assert result1 is None
        assert result2 is None
        assert mock_run.call_count == 1, (
            "None result was not cached: subprocess called more than once."
        )

    def test_git_blame_none_result_is_cached(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            # Output with no 'author ' line → returns None
            mock_run.return_value = MagicMock(stdout="abc123 1 1 1\n", returncode=0)
            result1 = engine._get_git_blame_owner("src/app.py", 5)
            result2 = engine._get_git_blame_owner("src/app.py", 5)
        assert result1 is None
        assert result2 is None
        assert mock_run.call_count == 1, (
            "None blame result was not cached."
        )

    def test_git_history_exception_result_is_cached(self, tmp_path) -> None:
        """A CalledProcessError counts as None and must be cached too."""
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run",
                   side_effect=subprocess.CalledProcessError(128, "git")) as mock_run:
            result1 = engine._get_git_history_owner("src/app.py")
            result2 = engine._get_git_history_owner("src/app.py")
        assert result1 is None
        assert result2 is None
        assert mock_run.call_count == 1


# ══════════════════════════════════════════════════════════════════════════════
# 3. Cache correctness — output identical to uncached implementation
# ══════════════════════════════════════════════════════════════════════════════

class TestCacheCorrectness:
    """
    The cached result must be exactly equal to what the uncached method returns.
    Caching must not alter ownership precedence, method strings, or owner names.
    """

    def test_cached_history_result_equals_direct_result(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Carol\n", returncode=0)
            first = engine._get_git_history_owner("src/x.py")
            second = engine._get_git_history_owner("src/x.py")  # from cache
        assert first == "Carol"
        assert second == "Carol"

    def test_cached_blame_result_equals_direct_result(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        porcelain = "abc123 1 1 1\nauthor Dave Smith\n"
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=porcelain, returncode=0)
            first = engine._get_git_blame_owner("src/x.py", 7)
            second = engine._get_git_blame_owner("src/x.py", 7)
        assert first == "Dave Smith"
        assert second == "Dave Smith"

    def test_cache_does_not_change_priority_order(self, tmp_path) -> None:
        """
        CODEOWNERS must still win even when git history is pre-populated in cache.
        """
        engine = OwnershipEngine.__new__(OwnershipEngine)
        engine.repo_root = tmp_path
        engine.codeowners = [("*.py", "@codeowner")]
        engine._git_history_cache = {"src/app.py": "Alice"}  # pre-warmed
        engine._git_blame_cache = {}
        engine._service_metadata_cache = {}

        owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@codeowner"
        assert method == "CODEOWNERS"

    def test_cache_does_not_change_method_string(self, tmp_path) -> None:
        """Method string in finding.metadata must be identical whether cached or not."""
        engine = _engine_no_codeowners(tmp_path)
        f1 = _make_finding("F-C1", "src/app.py", 5)
        f2 = _make_finding("F-C2", "src/app.py", 5)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            with patch.object(engine, "_match_service_metadata", return_value=None):
                engine.enrich_findings([f1])  # first — computes and caches
                engine.enrich_findings([f2])  # second — from cache
        assert f1.metadata["ownership_resolution_method"] == "Git History"
        assert f2.metadata["ownership_resolution_method"] == "Git History"

    def test_enrich_findings_owner_value_unchanged_by_caching(self, tmp_path) -> None:
        """finding.owner must be identical whether the result comes from subprocess or cache."""
        engine = _engine_no_codeowners(tmp_path)
        f1 = _make_finding("F-C3", "src/app.py", 5)
        f2 = _make_finding("F-C4", "src/app.py", 5)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Eve\n", returncode=0)
            with patch.object(engine, "_match_service_metadata", return_value=None):
                engine.enrich_findings([f1, f2])
        assert f1.owner == "Eve"
        assert f2.owner == "Eve"


# ══════════════════════════════════════════════════════════════════════════════
# 4. Cache isolation — instance-level, not class-level
# ══════════════════════════════════════════════════════════════════════════════

class TestCacheIsolation:
    """
    Each OwnershipEngine instance must have its own independent cache.
    Two separate instances must NOT share cached results.
    """

    def test_cache_is_instance_level_not_class_level(self, tmp_path) -> None:
        engine1 = OwnershipEngine(str(tmp_path))
        engine2 = OwnershipEngine(str(tmp_path))
        # Pre-warm engine1's cache manually
        engine1._git_history_cache["src/app.py"] = "Alice"
        # engine2 must not see engine1's cache
        assert "src/app.py" not in engine2._git_history_cache

    def test_cache_empty_on_fresh_instance(self, tmp_path) -> None:
        engine = OwnershipEngine(str(tmp_path))
        assert engine._git_history_cache == {}
        assert engine._git_blame_cache == {}
        assert engine._service_metadata_cache == {}

    def test_new_instance_does_not_inherit_prior_cache(self, tmp_path) -> None:
        engine1 = OwnershipEngine(str(tmp_path))
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            with patch.object(engine1, "_match_service_metadata", return_value=None):
                engine1._get_git_history_owner("src/app.py")

        # New instance — fresh cache, must fork subprocess again
        engine2 = OwnershipEngine(str(tmp_path))
        with patch("subprocess.run") as mock_run2:
            mock_run2.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine2._get_git_history_owner("src/app.py")
        assert mock_run2.call_count == 1  # NOT 0 — must actually call subprocess


# ══════════════════════════════════════════════════════════════════════════════
# 5. Subprocess timeout protection
# ══════════════════════════════════════════════════════════════════════════════

class TestSubprocessTimeoutProtection:
    """
    P0.6a adds timeout= to subprocess.run calls.
    TimeoutExpired must return None gracefully and be cached.
    """

    def test_git_history_timeout_returns_none(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run",
                   side_effect=subprocess.TimeoutExpired(cmd="git", timeout=10)):
            result = engine._get_git_history_owner("src/app.py")
        assert result is None

    def test_git_blame_timeout_returns_none(self, tmp_path) -> None:
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run",
                   side_effect=subprocess.TimeoutExpired(cmd="git", timeout=15)):
            result = engine._get_git_blame_owner("src/app.py", 1)
        assert result is None

    def test_git_history_timeout_result_is_cached(self, tmp_path) -> None:
        """After a timeout, the second call must NOT re-invoke subprocess."""
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run",
                   side_effect=subprocess.TimeoutExpired(cmd="git", timeout=10)) as mock_run:
            engine._get_git_history_owner("src/app.py")
            engine._get_git_history_owner("src/app.py")
        assert mock_run.call_count == 1, (
            "Timeout result was not cached — subprocess called twice."
        )

    def test_subprocess_run_receives_timeout_kwarg(self, tmp_path) -> None:
        """Characterization: subprocess.run must be called with a timeout= parameter."""
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine._get_git_history_owner("src/unique_file_for_timeout_check.py")
        assert mock_run.called
        _, kwargs = mock_run.call_args
        assert "timeout" in kwargs, (
            "subprocess.run was not called with a timeout= keyword argument. "
            "Timeout protection is not in place."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 6. Service metadata directory-level cache
# ══════════════════════════════════════════════════════════════════════════════

class TestServiceMetadataCache:
    """
    _match_service_metadata() walks the directory hierarchy.
    After P0.6a, sibling files in the same directory must not trigger
    repeated YAML parsing.
    """

    def test_sibling_files_same_dir_yaml_parsed_once(self, tmp_path) -> None:
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        engine = _engine_no_codeowners(tmp_path)

        yaml_read_count = 0
        original_read_text = Path.read_text

        def counting_read_text(self_path, *args, **kwargs):
            nonlocal yaml_read_count
            if self_path.name == "catalog-info.yaml":
                yaml_read_count += 1
            return original_read_text(self_path, *args, **kwargs)

        with patch.object(Path, "read_text", counting_read_text):
            r1 = engine._match_service_metadata("src/handler.py")
            r2 = engine._match_service_metadata("src/service.py")  # sibling

        assert r1 == "svc-team"
        assert r2 == "svc-team"
        assert yaml_read_count == 1, (
            f"catalog-info.yaml was parsed {yaml_read_count} times for sibling files. "
            "Expected 1 (service metadata cache not working)."
        )

    def test_service_metadata_same_file_twice_parsed_once(self, tmp_path) -> None:
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        engine = _engine_no_codeowners(tmp_path)

        yaml_read_count = 0
        original_read_text = Path.read_text

        def counting_read_text(self_path, *args, **kwargs):
            nonlocal yaml_read_count
            if self_path.name == "catalog-info.yaml":
                yaml_read_count += 1
            return original_read_text(self_path, *args, **kwargs)

        with patch.object(Path, "read_text", counting_read_text):
            engine._match_service_metadata("src/handler.py")
            engine._match_service_metadata("src/handler.py")  # exact repeat

        assert yaml_read_count == 1

    def test_service_metadata_none_result_cached_per_directory(self, tmp_path) -> None:
        """When no catalog-info.yaml exists, the None result per directory is cached."""
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        engine = _engine_no_codeowners(tmp_path)

        stat_count = 0
        original_exists = Path.exists

        def counting_exists(self_path):
            nonlocal stat_count
            if self_path.name == "catalog-info.yaml":
                stat_count += 1
            return original_exists(self_path)

        with patch.object(Path, "exists", counting_exists):
            engine._match_service_metadata("src/a.py")
            engine._match_service_metadata("src/b.py")  # sibling — catalog absence already known

        # src/ has no catalog-info.yaml — after the cache is populated for src/
        # on the first call, the second sibling file must not re-check the same directory.
        assert stat_count <= 1, (
            f"catalog-info.yaml existence checked {stat_count} times for "
            "sibling files with no catalog. The service metadata cache is not "
            "reducing disk I/O for repeated directories."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 7. Cache attributes exist on fresh instances
# ══════════════════════════════════════════════════════════════════════════════

class TestCacheAttributesExist:
    """
    After P0.6a, all three cache dicts must be present on freshly
    constructed OwnershipEngine instances.
    """

    def test_git_history_cache_attribute_exists(self, tmp_path) -> None:
        engine = OwnershipEngine(str(tmp_path))
        assert hasattr(engine, "_git_history_cache"), (
            "OwnershipEngine is missing _git_history_cache. "
            "P0.6a caching implementation is not in place."
        )

    def test_all_three_cache_dicts_are_empty_dicts_on_init(self, tmp_path) -> None:
        engine = OwnershipEngine(str(tmp_path))
        assert isinstance(engine._git_history_cache, dict)
        assert isinstance(engine._git_blame_cache, dict)
        assert isinstance(engine._service_metadata_cache, dict)
        assert len(engine._git_history_cache) == 0
        assert len(engine._git_blame_cache) == 0
        assert len(engine._service_metadata_cache) == 0
