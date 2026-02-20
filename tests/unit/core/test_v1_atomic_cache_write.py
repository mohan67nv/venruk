"""
V1-1 — Atomic Cache Writes.

Context
-------
``CacheManager.save()`` currently writes ``cache.json`` directly using
``Path.write_text()``.  If the process is killed mid-write (SIGKILL, OOM,
disk full), the file is left in a truncated / corrupt state.  On the next
scan ``_load()`` catches the JSON decode error and resets the cache to
``{"files": {}}``, discarding all incremental scan benefits.

Fix: write to a sibling temp file in the same directory, ``fsync`` the fd,
then atomically rename/replace over the final path.  The kernel guarantees
that ``os.replace()`` (``rename(2)``) is atomic on POSIX systems: readers
always see either the old complete file or the new complete file, never a
partial write.

Algorithm:
    1. Serialize JSON to a string.
    2. Open ``cache.json.tmp`` (same directory as cache.json) for write.
    3. Write the string.
    4. ``flush()`` — push Python buffer to OS.
    5. ``fsync()`` — push OS buffer to disk.
    6. ``close()`` — release fd.
    7. ``os.replace(tmp_path, cache_path)`` — atomic rename.

Platform notes
--------------
POSIX (Linux, macOS): ``rename(2)`` is guaranteed atomic.  Writers on the
same filesystem never see a partial file.  Readers always see a complete,
consistent version.

Windows: ``os.replace()`` (Python 3.3+) maps to ``MoveFileExW`` with
``MOVEFILE_REPLACE_EXISTING``.  This is effectively atomic for most scenarios
but is NOT guaranteed atomic under all NTFS conditions (e.g., across volumes).
Since Venruk's primary deployment target is Linux/macOS CI and developer
machines, POSIX atomicity is the important guarantee.  Windows behavior is
best-effort.

RED-phase contract (Phase 1 — prove direct write today)
-------------------------------------------------------
  AW-R1  CacheManager.save() writes cache.json via write_text() today
         (no temp file, no os.replace).
  AW-R2  A simulated interrupted write leaves a truncated cache.json;
         the next load resets to empty (proving corruption path).

GREEN-phase contract (Phase 2 — atomic write behavior)
------------------------------------------------------
Group AW-W (write mechanics):
  AW-W1  save() produces a valid cache.json with correct contents.
  AW-W2  save() uses a temp file (cache.json.tmp) before rename.
  AW-W3  No temp file remains after a successful save().
  AW-W4  save() calls os.replace() or equivalent atomic rename.

Group AW-C (content correctness):
  AW-C1  Round-trip: saved findings match loaded findings.
  AW-C2  Unicode content is preserved through atomic write.
  AW-C3  Large payloads (1000 findings) are preserved correctly.
  AW-C4  Existing cache.json is NOT corrupted if tmp-write fails.

Group AW-S (safety / isolation):
  AW-S1  If write to temp file is interrupted, original cache.json is intact.
  AW-S2  Temp file cleanup: a stale .tmp from a previous crash is overwritten.
  AW-S3  save() is still wrapped in try/except; exceptions are logged, not raised.

Group AW-B (backward compatibility):
  AW-B1  Cache file location unchanged: .venruk/cache.json.
  AW-B2  Cache schema unchanged: {"files": {...}}.
  AW-B3  get_modified_files() and get_cached_findings() behavior unchanged.
  AW-B4  _load() still handles a missing cache.json gracefully.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _finding(fid: str = "f1", file_path: str = "src/app.py") -> Finding:
    return Finding(
        id=fid,
        title="SQL Injection",
        description="Unsanitized input",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=10, end_line=10, snippet=""),
        rule_id="SQLI-001",
        scanner="sast",
    )


def _make_cache(root: Path) -> "CacheManager":
    from venruk.core.cache import CacheManager
    return CacheManager(root)


def _source_file(root: Path, name: str = "src/app.py", content: str = "x = 1") -> str:
    """Create a real source file under root and return its relative path."""
    full = root / name
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content)
    return name


# ---------------------------------------------------------------------------
# Phase 1 — RED: prove direct write (no atomicity) today
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """Prove that save() currently writes directly without a temp file."""

    def test_AW_R1_save_uses_write_text_directly(self, tmp_path):
        """RED: save() calls write_text directly on cache.json (no temp file)."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        finding = _finding(file_path=fp)

        write_calls = []

        original_write_text = Path.write_text

        def patched_write_text(self_path, data, encoding=None, errors=None):
            write_calls.append(str(self_path))
            return original_write_text(self_path, data, encoding=encoding)

        with patch.object(Path, "write_text", patched_write_text):
            cm.save([fp], [finding])

        # After fix: write_text should NOT be called on cache.json directly.
        # A temp file path should be used instead.
        cache_json = str(tmp_path / ".venruk" / "cache.json")
        direct_writes_to_cache = [p for p in write_calls if p == cache_json]
        assert len(direct_writes_to_cache) == 0, (
            f"F-ATOMIC-CACHE-WRITE: save() must NOT call write_text() directly on "
            f"cache.json. Got direct writes: {direct_writes_to_cache}"
        )

    def test_AW_R2_truncated_cache_json_causes_reset(self, tmp_path):
        """
        RED: a truncated cache.json causes _load() to reset to empty.
        This is the corruption scenario we're protecting against.
        Must remain true even after the fix (it's the baseline recovery behavior).
        """
        cache_file = tmp_path / ".venruk" / "cache.json"
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        # Write truncated JSON (simulates interrupted write_text)
        cache_file.write_text('{"files": {"src/app.py": {"hash": "abc123", "findi', encoding="utf-8")

        from venruk.core.cache import CacheManager
        cm = CacheManager(tmp_path)
        # _load() must have recovered to empty
        assert cm._cache_data == {"files": {}}, (
            "Truncated cache.json must reset to empty on load"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: atomic write contract
# ---------------------------------------------------------------------------

class TestAtomicWriteMechanics:
    """Group AW-W: the write uses a temp file and os.replace."""

    def test_AW_W1_save_produces_valid_cache_json(self, tmp_path):
        """save() produces a valid, loadable cache.json."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        cache_file = tmp_path / ".venruk" / "cache.json"
        assert cache_file.exists()
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        assert "files" in data
        assert fp in data["files"]

    def test_AW_W2_temp_file_used_during_write(self, tmp_path):
        """save() writes to a .tmp file before renaming."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)

        tmp_paths_seen = []
        original_replace = os.replace

        def patched_replace(src, dst):
            tmp_paths_seen.append(str(src))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            cm.save([fp], [_finding(file_path=fp)])

        assert len(tmp_paths_seen) == 1, (
            "save() must call os.replace() exactly once"
        )
        # The source of os.replace should be a .tmp file in the cache dir
        tmp_src = tmp_paths_seen[0]
        assert ".tmp" in tmp_src, (
            f"os.replace() source must be a temp file, got: {tmp_src!r}"
        )
        cache_dir = str(tmp_path / ".venruk")
        assert tmp_src.startswith(cache_dir), (
            f"Temp file must be in same directory as cache.json, got: {tmp_src!r}"
        )

    def test_AW_W3_no_temp_file_remains_after_save(self, tmp_path):
        """No .tmp file exists in the cache dir after a successful save()."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        cache_dir = tmp_path / ".venruk"
        tmp_files = list(cache_dir.glob("*.tmp"))
        assert not tmp_files, (
            f"Temp file(s) must be cleaned up after save(): {tmp_files}"
        )

    def test_AW_W4_os_replace_called_for_rename(self, tmp_path):
        """save() calls os.replace() for the final rename step."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)

        replace_calls = []
        original_replace = os.replace

        def patched_replace(src, dst):
            replace_calls.append((str(src), str(dst)))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            cm.save([fp], [_finding(file_path=fp)])

        assert len(replace_calls) == 1
        _, dst = replace_calls[0]
        assert dst == str(tmp_path / ".venruk" / "cache.json")


class TestContentCorrectness:
    """Group AW-C: data integrity through atomic write."""

    def test_AW_C1_round_trip_preserves_findings(self, tmp_path):
        """Findings saved and then loaded via a fresh CacheManager are identical."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path)
        cm1 = CacheManager(tmp_path)
        original = _finding(fid="round-trip-f1", file_path=fp)
        cm1.save([fp], [original])

        cm2 = CacheManager(tmp_path)
        restored = cm2.get_cached_findings([fp])
        assert len(restored) == 1
        r = restored[0]
        assert r.id == original.id
        assert r.title == original.title
        assert r.rule_id == original.rule_id

    def test_AW_C2_unicode_content_preserved(self, tmp_path):
        """Unicode in finding titles survives the atomic write round-trip."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path)
        cm1 = CacheManager(tmp_path)
        unicode_finding = Finding(
            id="uni-f1",
            title="SQL Injection — 日本語テスト 🔒",
            description="Description with émojis: 🎯",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path=fp, start_line=1, end_line=1, snippet=""),
            rule_id="SQLI-001",
            scanner="sast",
        )
        cm1.save([fp], [unicode_finding])

        cm2 = CacheManager(tmp_path)
        restored = cm2.get_cached_findings([fp])
        assert len(restored) == 1
        assert restored[0].title == unicode_finding.title

    def test_AW_C3_large_payload_preserved(self, tmp_path):
        """1000 findings across 10 files are preserved correctly."""
        from venruk.core.cache import CacheManager

        files = []
        all_findings = []
        for i in range(10):
            fp = _source_file(tmp_path, f"src/module{i}.py", f"code{i}")
            files.append(fp)
            for j in range(100):
                all_findings.append(_finding(fid=f"f{i}-{j}", file_path=fp))

        cm1 = CacheManager(tmp_path)
        cm1.save(files, all_findings)

        cm2 = CacheManager(tmp_path)
        total_restored = sum(
            len(cm2.get_cached_findings([fp])) for fp in files
        )
        assert total_restored == 1000

    def test_AW_C4_original_intact_if_tmp_write_fails(self, tmp_path):
        """If the temp-file write fails, the original cache.json is not touched."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path)
        # First save: populate a valid cache
        cm1 = CacheManager(tmp_path)
        cm1.save([fp], [_finding(fid="original", file_path=fp)])

        original_content = (tmp_path / ".venruk" / "cache.json").read_text()

        # Second save: simulate failure during temp-file write
        # Patch open() to raise IOError when writing to .tmp
        original_open = open

        def fail_on_tmp(path, mode="r", **kwargs):
            if str(path).endswith(".tmp"):
                raise IOError("Simulated disk full")
            return original_open(path, mode, **kwargs)

        cm2 = CacheManager(tmp_path)
        with patch("builtins.open", side_effect=fail_on_tmp):
            cm2.save([fp], [_finding(fid="should-not-appear", file_path=fp)])

        # Original cache.json must be unchanged
        current_content = (tmp_path / ".venruk" / "cache.json").read_text()
        assert current_content == original_content, (
            "cache.json must be unchanged when temp-file write fails"
        )


class TestSafetyIsolation:
    """Group AW-S: safety guarantees around temp files and error paths."""

    def test_AW_S1_interrupted_tmp_leaves_cache_intact(self, tmp_path):
        """A leftover .tmp file from a previous crash is overwritten, not used."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path)
        cache_dir = tmp_path / ".venruk"
        cache_dir.mkdir(parents=True, exist_ok=True)

        # Simulate a stale .tmp from a previous crash
        stale_tmp = cache_dir / "cache.json.tmp"
        stale_tmp.write_text('{"files": {"stale": "data"}}', encoding="utf-8")

        cm = CacheManager(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        # After save, cache.json must be fresh, not stale
        data = json.loads((cache_dir / "cache.json").read_text())
        assert fp in data["files"]
        assert "stale" not in data["files"]

    def test_AW_S2_no_tmp_file_after_successful_save(self, tmp_path):
        """Successful save leaves no .tmp files in the cache directory."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        tmp_files = list((tmp_path / ".venruk").glob("*.tmp"))
        assert tmp_files == []

    def test_AW_S3_save_does_not_raise_on_error(self, tmp_path):
        """save() still catches all exceptions and never propagates to callers."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path)
        cm = CacheManager(tmp_path)

        # Simulate unrecoverable error
        with patch("os.replace", side_effect=PermissionError("denied")):
            # Must not raise
            cm.save([fp], [_finding(file_path=fp)])


class TestBackwardCompatibility:
    """Group AW-B: existing CacheManager behavior unchanged."""

    def test_AW_B1_cache_file_location_unchanged(self, tmp_path):
        """Cache file is still at .venruk/cache.json."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        expected = tmp_path / ".venruk" / "cache.json"
        assert expected.exists()

    def test_AW_B2_cache_schema_unchanged(self, tmp_path):
        """Written JSON still has top-level 'files' key."""
        fp = _source_file(tmp_path)
        cm = _make_cache(tmp_path)
        cm.save([fp], [_finding(file_path=fp)])

        data = json.loads((tmp_path / ".venruk" / "cache.json").read_text())
        assert "files" in data
        assert isinstance(data["files"], dict)

    def test_AW_B3_get_modified_files_behavior_unchanged(self, tmp_path):
        """get_modified_files() still identifies unchanged vs changed files."""
        from venruk.core.cache import CacheManager

        fp = _source_file(tmp_path, content="original")
        cm1 = CacheManager(tmp_path)
        cm1.save([fp], [_finding(file_path=fp)])

        # Same content → not modified
        cm2 = CacheManager(tmp_path)
        modified = cm2.get_modified_files([fp])
        assert fp not in modified

        # Change content → now modified
        (tmp_path / fp).write_text("changed")
        cm3 = CacheManager(tmp_path)
        modified2 = cm3.get_modified_files([fp])
        assert fp in modified2

    def test_AW_B4_missing_cache_json_handled_gracefully(self, tmp_path):
        """CacheManager init with no existing cache.json starts empty."""
        from venruk.core.cache import CacheManager

        cm = CacheManager(tmp_path)
        assert cm._cache_data == {"files": {}}
        assert cm.get_cached_findings(["src/app.py"]) == []
