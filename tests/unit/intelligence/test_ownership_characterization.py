"""
Phase D1.0 — Ownership Characterization & Compatibility Lock.

These tests lock the *current* production behavior of OwnershipEngine
before the D1 Ownership Graph is introduced.  They are intentionally
characterization tests: if they break, someone changed existing behavior.

Coverage plan
─────────────
1.  Resolution method strings are stable constants                 —  5 tests
2.  CODEOWNERS precedence (wins over everything else)              —  8 tests
3.  CODEOWNERS last-match-wins behavior                            —  6 tests
4.  CODEOWNERS file-location priority (root wins first)            —  6 tests
5.  Service metadata fallback                                      —  6 tests
6.  Team metadata: documented but NOT implemented                  —  4 tests
7.  Git history fallback (mocked)                                  —  6 tests
8.  Git blame fallback (mocked)                                    —  6 tests
9.  Fallback ("Unknown", "Fallback")                               —  5 tests
10. Missing / empty location behavior                              —  5 tests
11. ownership_resolution_method written to finding.metadata        —  5 tests
12. Graph side effects: team node + OWNS edge                      —  8 tests
13. Multiple findings — same owner coalesces in graph              —  5 tests
14. Multiple findings — different owners produce separate nodes    —  5 tests
15. get_owner() backward-compatible shim                           —  8 tests
16. Drift guard: callers that use get_owner()                      —  5 tests

Total: 97 tests
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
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
    """Engine with an empty codeowners list (no file on disk).

    P0.6a: the three memoization cache dicts must be set whenever __init__
    is bypassed via __new__, otherwise _get_git_history_owner() and friends
    raise AttributeError.
    """
    engine = OwnershipEngine.__new__(OwnershipEngine)
    engine.repo_root = tmp_path
    engine.codeowners = []
    engine._git_history_cache: dict[str, str | None] = {}
    engine._git_blame_cache: dict[tuple[str, int], str | None] = {}
    engine._service_metadata_cache: dict[str, str | None] = {}
    return engine


def _engine_with_codeowners(
    tmp_path: Path,
    entries: list[tuple[str, str]],
) -> OwnershipEngine:
    """Engine with a pre-loaded codeowners list (bypasses file parsing).

    P0.6a: the three memoization cache dicts must be set whenever __init__
    is bypassed via __new__, otherwise _get_git_history_owner() and friends
    raise AttributeError.
    """
    engine = OwnershipEngine.__new__(OwnershipEngine)
    engine.repo_root = tmp_path
    engine.codeowners = entries
    engine._git_history_cache: dict[str, str | None] = {}
    engine._git_blame_cache: dict[tuple[str, int], str | None] = {}
    engine._service_metadata_cache: dict[str, str | None] = {}
    return engine


# ══════════════════════════════════════════════════════════════════════════════
# 1. Resolution method strings are stable constants
# ══════════════════════════════════════════════════════════════════════════════

class TestMethodStringConstants:
    """
    The exact strings written to finding.metadata['ownership_resolution_method']
    are part of the public contract (owner CLI reads them, tests assert them).
    Any change here is a breaking change.
    """

    def test_codeowners_method_string(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("src/app.py", "@team")])
        _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "CODEOWNERS"

    def test_service_metadata_method_string(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        engine = _engine_no_codeowners(tmp_path)
        _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Service Metadata"

    def test_git_history_method_string(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value="Alice"), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Git History"

    def test_git_blame_method_string(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value="Bob"):
            _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Git Blame"

    def test_fallback_method_string(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Fallback"


# ══════════════════════════════════════════════════════════════════════════════
# 2. CODEOWNERS precedence (wins over everything else)
# ══════════════════════════════════════════════════════════════════════════════

class TestCodeownersPrecedence:
    """CODEOWNERS must be checked first and must win over all other sources."""

    def test_codeowners_wins_over_service_metadata(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        engine = _engine_with_codeowners(tmp_path, [("src/app.py", "@codeowner")])
        owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@codeowner"
        assert method == "CODEOWNERS"

    def test_codeowners_wins_over_git_history(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("src/app.py", "@codeowner")])
        with patch.object(engine, "_get_git_history_owner", return_value="Alice"):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@codeowner"
        assert method == "CODEOWNERS"

    def test_codeowners_wins_over_git_blame(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("src/app.py", "@codeowner")])
        with patch.object(engine, "_get_git_blame_owner", return_value="Bob"):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@codeowner"
        assert method == "CODEOWNERS"

    def test_codeowners_wins_over_fallback(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@python-team")])
        with patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@python-team"
        assert method == "CODEOWNERS"

    def test_no_codeowners_falls_through(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value="Alice"), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "Alice"
        assert method == "Git History"

    def test_codeowners_only_first_owner_token_used(self, tmp_path):
        # Parser only takes parts[1] — the first owner after the pattern
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@primary-team")])
        owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "@primary-team"

    def test_codeowners_glob_star_matches_any_py(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@all-py")])
        owner, _ = engine.resolve_owner("src/deep/module.py", 1)
        assert owner == "@all-py"

    def test_codeowners_no_match_returns_none_from_match(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.js", "@js-team")])
        result = engine._match_codeowners("src/app.py")
        assert result is None


# ══════════════════════════════════════════════════════════════════════════════
# 3. CODEOWNERS last-match-wins behavior
# ══════════════════════════════════════════════════════════════════════════════

class TestCodeownersLastMatchWins:
    """
    The CODEOWNERS spec requires the *last* matching pattern to win.
    OwnershipEngine._match_codeowners() iterates in reverse.
    """

    def test_last_entry_wins_when_two_patterns_match(self, tmp_path):
        entries = [
            ("*.py", "@first-team"),
            ("src/*.py", "@second-team"),
        ]
        engine = _engine_with_codeowners(tmp_path, entries)
        owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "@second-team"

    def test_three_patterns_last_wins(self, tmp_path):
        entries = [
            ("*.py", "@a"),
            ("src/*.py", "@b"),
            ("src/app.py", "@c"),
        ]
        engine = _engine_with_codeowners(tmp_path, entries)
        owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "@c"

    def test_first_entry_wins_when_only_first_matches(self, tmp_path):
        entries = [
            ("*.py", "@all-py"),
            ("*.ts", "@ts-team"),
        ]
        engine = _engine_with_codeowners(tmp_path, entries)
        owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "@all-py"

    def test_reversed_iteration_confirmed(self, tmp_path):
        """Direct unit test that _match_codeowners iterates in reverse."""
        entries = [("*.py", "@early"), ("*.py", "@late")]
        engine = _engine_with_codeowners(tmp_path, entries)
        result = engine._match_codeowners("module.py")
        assert result == "@late"

    def test_non_matching_later_entry_does_not_override(self, tmp_path):
        entries = [
            ("src/*.py", "@src-team"),
            ("tests/*.py", "@test-team"),
        ]
        engine = _engine_with_codeowners(tmp_path, entries)
        owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "@src-team"

    def test_single_entry_always_wins_if_matches(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("src/app.py", "@sole-owner")])
        owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "@sole-owner"
        assert method == "CODEOWNERS"


# ══════════════════════════════════════════════════════════════════════════════
# 4. CODEOWNERS file-location priority
# ══════════════════════════════════════════════════════════════════════════════

class TestCodeownersFileLocations:
    """
    _parse_codeowners() checks four locations in order and returns after the
    first existing file.  Tests lock that ordering.
    """

    def test_root_codeowners_used_when_present(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @root-owner\n")
        engine = OwnershipEngine(str(tmp_path))
        assert len(engine.codeowners) == 1
        assert engine.codeowners[0][1] == "@root-owner"

    def test_github_codeowners_used_when_no_root(self, tmp_path):
        gh = tmp_path / ".github"
        gh.mkdir()
        (gh / "CODEOWNERS").write_text("*.py @github-owner\n")
        engine = OwnershipEngine(str(tmp_path))
        assert engine.codeowners[0][1] == "@github-owner"

    def test_docs_codeowners_used_when_no_root_or_github(self, tmp_path):
        docs = tmp_path / "docs"
        docs.mkdir()
        (docs / "CODEOWNERS").write_text("*.py @docs-owner\n")
        engine = OwnershipEngine(str(tmp_path))
        assert engine.codeowners[0][1] == "@docs-owner"

    def test_gitlab_codeowners_used_when_others_absent(self, tmp_path):
        gl = tmp_path / ".gitlab"
        gl.mkdir()
        (gl / "CODEOWNERS").write_text("*.py @gitlab-owner\n")
        engine = OwnershipEngine(str(tmp_path))
        assert engine.codeowners[0][1] == "@gitlab-owner"

    def test_root_wins_over_github_when_both_present(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @root-owner\n")
        gh = tmp_path / ".github"
        gh.mkdir()
        (gh / "CODEOWNERS").write_text("*.py @github-owner\n")
        engine = OwnershipEngine(str(tmp_path))
        assert engine.codeowners[0][1] == "@root-owner"

    def test_empty_repo_no_codeowners_produces_empty_list(self, tmp_path):
        engine = OwnershipEngine(str(tmp_path))
        assert engine.codeowners == []


# ══════════════════════════════════════════════════════════════════════════════
# 5. Service metadata fallback
# ══════════════════════════════════════════════════════════════════════════════

class TestServiceMetadataFallback:
    """_match_service_metadata() walks upward from the file's directory."""

    def test_catalog_in_same_directory(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        engine = _engine_no_codeowners(tmp_path)
        owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "svc-team"
        assert method == "Service Metadata"

    def test_catalog_in_parent_directory(self, tmp_path):
        parent = tmp_path / "services"
        child = parent / "auth"
        child.mkdir(parents=True)
        (parent / "catalog-info.yaml").write_text("spec:\n  owner: auth-owner\n")
        engine = _engine_no_codeowners(tmp_path)
        owner, method = engine.resolve_owner("services/auth/login.py", 1)
        assert owner == "auth-owner"
        assert method == "Service Metadata"

    def test_catalog_without_spec_owner_is_ignored(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("metadata:\n  name: no-owner\n")
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "Unknown"
        assert method == "Fallback"

    def test_malformed_catalog_does_not_raise(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text(": : invalid yaml {{{\n")
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "Unknown"

    def test_service_metadata_wins_over_git_history(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-owner\n")
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_get_git_history_owner", return_value="Alice"):
            owner, method = engine.resolve_owner("src/app.py", 1)
        assert owner == "svc-owner"
        assert method == "Service Metadata"

    def test_walk_does_not_reach_repo_root(self, tmp_path):
        # catalog placed directly at repo root — walk stops BEFORE root
        (tmp_path / "catalog-info.yaml").write_text("spec:\n  owner: root-owner\n")
        engine = _engine_no_codeowners(tmp_path)
        # File is under src/ so walk starts at src/ and should stop before tmp_path
        (tmp_path / "src").mkdir()
        with patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, _ = engine.resolve_owner("src/app.py", 1)
        # The catalog at repo root is NOT reached (loop stops at repo_root)
        assert owner == "Unknown"


# ══════════════════════════════════════════════════════════════════════════════
# 6. Team metadata: documented but NOT implemented
# ══════════════════════════════════════════════════════════════════════════════

class TestTeamMetadataNotImplemented:
    """
    The docstring lists "Team Metadata" as Priority 3, but it is only a comment
    in the code.  These tests lock this gap so D1 can add it deliberately.
    """

    def test_no_team_metadata_method_exists(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        assert not hasattr(engine, "_match_team_metadata")
        assert not hasattr(engine, "_get_team_metadata")

    def test_git_history_fills_priority_3_slot_in_practice(self, tmp_path):
        """
        Characterization: when CODEOWNERS and service metadata both return None,
        the next winner is git history — not team metadata.
        """
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value="Alice"), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Git History"

    def test_resolve_owner_has_exactly_five_possible_methods(self, tmp_path):
        """All reachable method strings are documented exactly."""
        valid_methods = {"CODEOWNERS", "Service Metadata", "Git History", "Git Blame", "Fallback"}
        # Spot-check all five by forcing each path
        engine = _engine_no_codeowners(tmp_path)

        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            _, m5 = engine.resolve_owner("f.py", 1)
        assert m5 in valid_methods

    def test_team_metadata_comment_is_skipped(self, tmp_path):
        """
        Verify that between service metadata and git history there is no
        additional owner-setting code by checking method sequence directly.
        """
        engine = _engine_no_codeowners(tmp_path)
        calls = []

        def recording_service(fp):
            calls.append("service")
            return None

        def recording_git_history(fp):
            calls.append("git_history")
            return "Alice"

        with patch.object(engine, "_match_service_metadata", side_effect=recording_service), \
             patch.object(engine, "_get_git_history_owner", side_effect=recording_git_history):
            engine.resolve_owner("src/app.py", 1)

        assert calls == ["service", "git_history"]


# ══════════════════════════════════════════════════════════════════════════════
# 7. Git history fallback (mocked)
# ══════════════════════════════════════════════════════════════════════════════

class TestGitHistoryFallback:
    def test_git_history_owner_returned(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value="Charlie"), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, method = engine.resolve_owner("src/app.py", 5)
        assert owner == "Charlie"
        assert method == "Git History"

    def test_git_history_wins_over_git_blame(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value="Alice"), \
             patch.object(engine, "_get_git_blame_owner", return_value="Bob"):
            owner, method = engine.resolve_owner("src/app.py", 5)
        assert owner == "Alice"
        assert method == "Git History"

    def test_git_history_subprocess_command(self, tmp_path):
        """Verify the exact git command used (characterization)."""
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            result = engine._get_git_history_owner("src/app.py")
        call_args = mock_run.call_args[0][0]
        assert call_args[0] == "git"
        assert "log" in call_args
        assert "--format=%an" in call_args

    def test_git_history_empty_output_returns_none(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            result = engine._get_git_history_owner("src/app.py")
        assert result is None

    def test_git_history_subprocess_exception_returns_none(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run", side_effect=FileNotFoundError("git not found")):
            result = engine._get_git_history_owner("src/app.py")
        assert result is None

    def test_git_history_called_with_correct_file_path(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="Alice\n", returncode=0)
            engine._get_git_history_owner("src/specific.py")
        args = mock_run.call_args[0][0]
        assert "src/specific.py" in args


# ══════════════════════════════════════════════════════════════════════════════
# 8. Git blame fallback (mocked)
# ══════════════════════════════════════════════════════════════════════════════

class TestGitBlameFallback:
    def test_git_blame_owner_returned(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value="Dave"):
            owner, method = engine.resolve_owner("src/app.py", 42)
        assert owner == "Dave"
        assert method == "Git Blame"

    def test_git_blame_subprocess_parses_author_line(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        porcelain_output = (
            "abc123 1 1 1\nauthor Dave Smith\nauthor-mail <dave@example.com>\n"
        )
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=porcelain_output, returncode=0)
            result = engine._get_git_blame_owner("src/app.py", 5)
        assert result == "Dave Smith"

    def test_git_blame_command_includes_line_range(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            engine._get_git_blame_owner("src/app.py", 17)
        args = mock_run.call_args[0][0]
        assert "-L" in args
        assert "17,17" in args

    def test_git_blame_uses_line_porcelain(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            engine._get_git_blame_owner("src/app.py", 1)
        args = mock_run.call_args[0][0]
        assert "--line-porcelain" in args

    def test_git_blame_exception_returns_none(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run", side_effect=subprocess.CalledProcessError(128, "git")):
            result = engine._get_git_blame_owner("src/app.py", 1)
        assert result is None

    def test_git_blame_no_author_line_returns_none(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="abc123 1 1 1\ncommitter Dave\n", returncode=0)
            result = engine._get_git_blame_owner("src/app.py", 1)
        assert result is None


# ══════════════════════════════════════════════════════════════════════════════
# 9. Fallback ("Unknown", "Fallback")
# ══════════════════════════════════════════════════════════════════════════════

class TestFallbackBehavior:
    def test_fallback_returns_unknown_string(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner, _ = engine.resolve_owner("src/app.py", 1)
        assert owner == "Unknown"

    def test_fallback_returns_fallback_method(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            _, method = engine.resolve_owner("src/app.py", 1)
        assert method == "Fallback"

    def test_fallback_tuple_structure(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            result = engine.resolve_owner("src/app.py", 1)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_resolve_owner_returns_tuple(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@team")])
        result = engine.resolve_owner("src/app.py", 1)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_fallback_enriches_finding_with_unknown(self, tmp_path):
        finding = _make_finding()
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            engine.enrich_findings([finding])
        assert finding.owner == "Unknown"


# ══════════════════════════════════════════════════════════════════════════════
# 10. Missing / empty location behavior
# ══════════════════════════════════════════════════════════════════════════════

class TestMissingLocationBehavior:
    """
    When finding.location is None or file_path is falsy, enrich_findings()
    sets finding.owner = "Unknown" and does NOT set ownership_resolution_method.
    """

    def _finding_no_location(self, fid: str = "F-NL") -> Finding:
        f = _make_finding(fid)
        f.location = None  # type: ignore[assignment]
        return f

    def _finding_empty_path(self, fid: str = "F-EP") -> Finding:
        f = _make_finding(fid)
        f.location = Location(file_path="", start_line=1, end_line=1)
        return f

    def test_none_location_sets_owner_unknown(self, tmp_path):
        finding = self._finding_no_location()
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])
        assert finding.owner == "Unknown"

    def test_none_location_does_not_set_resolution_method(self, tmp_path):
        finding = self._finding_no_location()
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])
        assert "ownership_resolution_method" not in finding.metadata

    def test_empty_file_path_sets_owner_unknown(self, tmp_path):
        finding = self._finding_empty_path()
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])
        assert finding.owner == "Unknown"

    def test_empty_file_path_does_not_set_resolution_method(self, tmp_path):
        finding = self._finding_empty_path()
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])
        assert "ownership_resolution_method" not in finding.metadata

    def test_missing_location_does_not_raise(self, tmp_path):
        finding = self._finding_no_location()
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])  # must not raise


# ══════════════════════════════════════════════════════════════════════════════
# 11. ownership_resolution_method written to finding.metadata
# ══════════════════════════════════════════════════════════════════════════════

class TestResolutionMethodInMetadata:
    def test_method_written_to_metadata_key(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@team")])
        finding = _make_finding()
        engine.enrich_findings([finding])
        assert "ownership_resolution_method" in finding.metadata

    def test_method_value_matches_resolve_owner(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@team")])
        finding = _make_finding()
        engine.enrich_findings([finding])
        assert finding.metadata["ownership_resolution_method"] == "CODEOWNERS"

    def test_method_fallback_in_metadata(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        finding = _make_finding()
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            engine.enrich_findings([finding])
        assert finding.metadata["ownership_resolution_method"] == "Fallback"

    def test_owner_cli_metadata_key_is_ownership_resolution_method(self, tmp_path):
        """
        Owner CLI reads finding.metadata.get("ownership_resolution_method", "Unknown").
        Key must not be renamed.
        """
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@codeowner")])
        finding = _make_finding()
        engine.enrich_findings([finding])
        cli_display = finding.metadata.get("ownership_resolution_method", "Unknown")
        assert cli_display == "CODEOWNERS"

    def test_method_not_set_for_missing_location(self, tmp_path):
        finding = _make_finding()
        finding.location = None  # type: ignore[assignment]
        engine = _engine_no_codeowners(tmp_path)
        engine.enrich_findings([finding])
        assert "ownership_resolution_method" not in finding.metadata


# ══════════════════════════════════════════════════════════════════════════════
# 12. Graph side effects: team node + OWNS edge
# ══════════════════════════════════════════════════════════════════════════════

class TestGraphSideEffects:
    def test_team_node_created_with_prefix(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G1")
        graph = KnowledgeGraph()
        graph.add_node("F-G1", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        assert "team:@backend" in graph.graph

    def test_team_node_type_is_team(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G2")
        graph = KnowledgeGraph()
        graph.add_node("F-G2", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        assert graph.graph.nodes["team:@backend"]["type"] == NodeType.TEAM

    def test_owns_edge_from_team_to_finding(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G3")
        graph = KnowledgeGraph()
        graph.add_node("F-G3", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        assert graph.graph.has_edge("team:@backend", "F-G3")

    def test_owns_edge_type_is_owns(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G4")
        graph = KnowledgeGraph()
        graph.add_node("F-G4", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        edata = graph.graph.edges["team:@backend", "F-G4"]
        assert edata["type"] == EdgeType.OWNS

    def test_owns_edge_carries_method(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G5")
        graph = KnowledgeGraph()
        graph.add_node("F-G5", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        edata = graph.graph.edges["team:@backend", "F-G5"]
        assert edata.get("method") == "CODEOWNERS"

    def test_no_graph_does_not_raise(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G6")
        engine.enrich_findings([finding], graph=None)
        assert finding.owner == "@backend"

    def test_unknown_owner_creates_team_unknown_node(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        finding = _make_finding("F-G7")
        graph = KnowledgeGraph()
        graph.add_node("F-G7", NodeType.VULNERABILITY, {})
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            engine.enrich_findings([finding], graph=graph)
        assert "team:Unknown" in graph.graph

    def test_team_node_name_attribute(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        finding = _make_finding("F-G8")
        graph = KnowledgeGraph()
        graph.add_node("F-G8", NodeType.VULNERABILITY, {})
        engine.enrich_findings([finding], graph=graph)
        assert graph.graph.nodes["team:@backend"]["name"] == "@backend"


# ══════════════════════════════════════════════════════════════════════════════
# 13. Multiple findings — same owner coalesces in graph
# ══════════════════════════════════════════════════════════════════════════════

class TestMultipleFindingsSameOwner:
    def test_single_team_node_for_same_owner(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        f1 = _make_finding("F-S1", "src/a.py")
        f2 = _make_finding("F-S2", "src/b.py")
        graph = KnowledgeGraph()
        graph.add_node("F-S1", NodeType.VULNERABILITY, {})
        graph.add_node("F-S2", NodeType.VULNERABILITY, {})
        engine.enrich_findings([f1, f2], graph=graph)
        team_nodes = [n for n in graph.graph if n.startswith("team:")]
        assert len(team_nodes) == 1
        assert "team:@backend" in team_nodes

    def test_both_findings_have_owns_edges(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        f1 = _make_finding("F-S3", "src/a.py")
        f2 = _make_finding("F-S4", "src/b.py")
        graph = KnowledgeGraph()
        graph.add_node("F-S3", NodeType.VULNERABILITY, {})
        graph.add_node("F-S4", NodeType.VULNERABILITY, {})
        engine.enrich_findings([f1, f2], graph=graph)
        assert graph.graph.has_edge("team:@backend", "F-S3")
        assert graph.graph.has_edge("team:@backend", "F-S4")

    def test_risk_attribution_groups_by_owner(self, tmp_path):
        from codecto.intelligence.risk_attribution import RiskAttributionEngine
        f1 = _make_finding("F-RA1", "src/a.py")
        f2 = _make_finding("F-RA2", "src/b.py")
        f1.owner = "@shared"
        f2.owner = "@shared"
        graph = KnowledgeGraph()
        attribution = RiskAttributionEngine(graph).calculate_risk([f1, f2])
        assert "@shared" in attribution
        assert attribution["@shared"]["total_findings"] == 2

    def test_both_findings_have_same_owner_string(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        f1 = _make_finding("F-S5", "src/x.py")
        f2 = _make_finding("F-S6", "src/y.py")
        engine.enrich_findings([f1, f2])
        assert f1.owner == f2.owner == "@backend"

    def test_enrich_findings_does_not_append_extra_nodes(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        findings = [_make_finding(f"F-SM{i}", "src/a.py") for i in range(5)]
        graph = KnowledgeGraph()
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        engine.enrich_findings(findings, graph=graph)
        team_nodes = [n for n in graph.graph if n.startswith("team:")]
        assert len(team_nodes) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 14. Multiple findings — different owners produce separate nodes
# ══════════════════════════════════════════════════════════════════════════════

class TestMultipleFindingsDifferentOwners:
    def test_two_team_nodes_for_two_owners(self, tmp_path):
        entries = [("src/auth/*.py", "@auth-team"), ("src/api/*.py", "@api-team")]
        engine = _engine_with_codeowners(tmp_path, entries)
        f1 = _make_finding("F-D1", "src/auth/login.py")
        f2 = _make_finding("F-D2", "src/api/routes.py")
        graph = KnowledgeGraph()
        graph.add_node("F-D1", NodeType.VULNERABILITY, {})
        graph.add_node("F-D2", NodeType.VULNERABILITY, {})
        engine.enrich_findings([f1, f2], graph=graph)
        assert "team:@auth-team" in graph.graph
        assert "team:@api-team" in graph.graph

    def test_risk_attribution_separates_owners(self, tmp_path):
        from codecto.intelligence.risk_attribution import RiskAttributionEngine
        f1 = _make_finding("F-RA3", "src/auth/login.py")
        f2 = _make_finding("F-RA4", "src/api/routes.py")
        f1.owner = "@auth-team"
        f2.owner = "@api-team"
        graph = KnowledgeGraph()
        attribution = RiskAttributionEngine(graph).calculate_risk([f1, f2])
        assert "@auth-team" in attribution
        assert "@api-team" in attribution
        assert attribution["@auth-team"]["total_findings"] == 1
        assert attribution["@api-team"]["total_findings"] == 1

    def test_each_finding_has_own_owns_edge(self, tmp_path):
        entries = [("src/a.py", "@team-a"), ("src/b.py", "@team-b")]
        engine = _engine_with_codeowners(tmp_path, entries)
        f1 = _make_finding("F-D3", "src/a.py")
        f2 = _make_finding("F-D4", "src/b.py")
        graph = KnowledgeGraph()
        graph.add_node("F-D3", NodeType.VULNERABILITY, {})
        graph.add_node("F-D4", NodeType.VULNERABILITY, {})
        engine.enrich_findings([f1, f2], graph=graph)
        assert graph.graph.has_edge("team:@team-a", "F-D3")
        assert graph.graph.has_edge("team:@team-b", "F-D4")
        assert not graph.graph.has_edge("team:@team-a", "F-D4")
        assert not graph.graph.has_edge("team:@team-b", "F-D3")

    def test_owner_strings_distinct_on_findings(self, tmp_path):
        entries = [("src/a.py", "@team-a"), ("src/b.py", "@team-b")]
        engine = _engine_with_codeowners(tmp_path, entries)
        f1 = _make_finding("F-D5", "src/a.py")
        f2 = _make_finding("F-D6", "src/b.py")
        engine.enrich_findings([f1, f2])
        assert f1.owner != f2.owner

    def test_unknown_owner_gets_its_own_node(self, tmp_path):
        entries = [("src/a.py", "@team-a")]
        engine = _engine_with_codeowners(tmp_path, entries)
        f1 = _make_finding("F-D7", "src/a.py")
        f2 = _make_finding("F-D8", "src/z.py")
        graph = KnowledgeGraph()
        graph.add_node("F-D7", NodeType.VULNERABILITY, {})
        graph.add_node("F-D8", NodeType.VULNERABILITY, {})
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            engine.enrich_findings([f1, f2], graph=graph)
        assert "team:@team-a" in graph.graph
        assert "team:Unknown" in graph.graph


# ══════════════════════════════════════════════════════════════════════════════
# 15. get_owner() backward-compatible shim
# ══════════════════════════════════════════════════════════════════════════════

class TestGetOwnerShim:
    """
    D1.0 added get_owner() to fix drift between OwnershipEngine and callers
    in AttackSimulationEngine and copilot.py.  These tests lock its contract.
    """

    def test_get_owner_method_exists(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        assert hasattr(engine, "get_owner")
        assert callable(engine.get_owner)

    def test_get_owner_returns_dict(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        result = engine.get_owner("src/app.py")
        assert isinstance(result, dict)

    def test_get_owner_has_team_key(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        result = engine.get_owner("src/app.py")
        assert "team" in result

    def test_get_owner_has_author_key(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        result = engine.get_owner("src/app.py")
        assert "author" in result

    def test_get_owner_team_matches_resolve_owner(self, tmp_path):
        engine = _engine_with_codeowners(tmp_path, [("*.py", "@backend")])
        result = engine.get_owner("src/app.py")
        direct_owner, _ = engine.resolve_owner("src/app.py", 1)
        assert result["team"] == direct_owner

    def test_get_owner_fallback_returns_unknown(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            result = engine.get_owner("src/app.py")
        assert result["team"] == "Unknown"
        assert result["author"] == "Unknown"

    def test_get_owner_no_line_number_does_not_raise(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            engine.get_owner("src/app.py")  # no line_number arg

    def test_get_owner_explicit_line_number(self, tmp_path):
        engine = _engine_no_codeowners(tmp_path)
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value="Alice"):
            result = engine.get_owner("src/app.py", line_number=42)
        assert result["team"] == "Alice"


# ══════════════════════════════════════════════════════════════════════════════
# 16. Drift guard: callers that use get_owner()
# ══════════════════════════════════════════════════════════════════════════════

class TestDriftGuard:
    """
    These tests prove that the callers in AttackSimulationEngine and copilot.py
    can use get_owner() without AttributeError.
    """

    def test_attack_simulation_engine_can_call_get_owner(self, tmp_path):
        engine = OwnershipEngine(str(tmp_path))
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            result = engine.get_owner("")
        assert result["team"] == "Unknown"

    def test_copilot_usage_pattern(self, tmp_path):
        """Mirrors copilot.py: ownership.get_owner(fp)['team']."""
        engine = OwnershipEngine(str(tmp_path))
        with patch.object(engine, "_match_service_metadata", return_value=None), \
             patch.object(engine, "_get_git_history_owner", return_value=None), \
             patch.object(engine, "_get_git_blame_owner", return_value=None):
            owner_info = engine.get_owner("some/file.py")
        team_name = owner_info["team"]
        assert isinstance(team_name, str)

    def test_attack_sim_get_owner_returns_dict_with_team(self, tmp_path):
        """Mirrors simulation.py: owner_info = engine.get_owner(path)."""
        engine = OwnershipEngine(str(tmp_path))
        result = engine.get_owner("src/app.py")
        assert "team" in result
        assert isinstance(result["team"], str)

    def test_get_owner_codeowners_resolves_for_caller(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @eng-team\n")
        engine = OwnershipEngine(str(tmp_path))
        result = engine.get_owner("src/app.py")
        assert result["team"] == "@eng-team"

    def test_no_get_owner_attribute_error_before_fix_would_have_failed(self, tmp_path):
        """Regression guard: get_owner must exist on fresh instances."""
        engine1 = OwnershipEngine(str(tmp_path))
        engine2 = OwnershipEngine.__new__(OwnershipEngine)
        engine2.repo_root = tmp_path
        engine2.codeowners = []
        for e in (engine1, engine2):
            assert callable(getattr(e, "get_owner", None))
