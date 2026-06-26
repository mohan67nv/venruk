"""
Scan caching layer.

Speeds up subsequent scans by caching findings for unchanged files.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from venruk.core.models import Finding, Severity, FindingCategory, ConfidenceLevel, Location
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

CACHE_DIR_NAME = ".venruk"
CACHE_FILE_NAME = "cache.json"


class CacheManager:
    """
    Manages caching of scan findings based on file content hashes.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.cache_dir = self.root_path / CACHE_DIR_NAME
        self.cache_file = self.cache_dir / CACHE_FILE_NAME
        self._cache_data: dict[str, Any] = {"files": {}}
        self._load()

    def _load(self) -> None:
        if self.cache_file.exists():
            try:
                data = json.loads(self.cache_file.read_text(encoding="utf-8"))
                self._cache_data = data
            except Exception as e:
                logger.warning("cache_load_failed", error=str(e))
                self._cache_data = {"files": {}}

    def save(self, source_files: list[str], findings: list[Finding]) -> None:
        """
        Save the current state of files and their findings to the cache.
        """
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Group findings by file path
            findings_by_file: dict[str, list[dict[str, Any]]] = {f: [] for f in source_files}
            for finding in findings:
                # Some findings (like architecture) might not be tied to a single file,
                # but most are. We map based on location.file_path.
                fp = finding.location.file_path
                if fp in findings_by_file:
                    # Serialize the finding to dict manually or use a helper
                    findings_by_file[fp].append(self._finding_to_dict(finding))
            
            # Update cache data with new hashes and findings
            new_files_cache = {}
            for fp in source_files:
                full_path = self.root_path / fp
                if full_path.exists():
                    file_hash = self._compute_hash(full_path)
                    new_files_cache[fp] = {
                        "hash": file_hash,
                        "findings": findings_by_file[fp]
                    }
            
            self._cache_data["files"] = new_files_cache

            # V1-1: atomic write — write to sibling .tmp, fsync, then os.replace().
            # On POSIX (Linux/macOS) rename(2) is atomic: readers always see either
            # the old complete file or the new complete file, never a partial write.
            # On Windows, os.replace() maps to MoveFileExW with MOVEFILE_REPLACE_EXISTING
            # which is effectively atomic for same-volume operations.
            self._persist()

            logger.debug("cache_saved", file_count=len(new_files_cache))
            
        except Exception as e:
            logger.warning("cache_save_failed", error=str(e))

    def _persist(self) -> None:
        """Write current cache payload atomically."""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(self._cache_data, indent=2)
            tmp_path = self.cache_file.with_suffix(".json.tmp")
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_path, self.cache_file)
        except Exception as e:
            logger.warning("cache_persist_failed", error=str(e))

    def get_modified_files(self, current_files: list[str]) -> list[str]:
        """
        Return a list of files that have changed since the last cached run.
        """
        modified = []
        cached_files = self._cache_data.get("files", {})
        
        for fp in current_files:
            full_path = self.root_path / fp
            if not full_path.exists():
                continue
            
            current_hash = self._compute_hash(full_path)
            cached_info = cached_files.get(fp)
            
            if not cached_info or cached_info.get("hash") != current_hash:
                modified.append(fp)
                
        return modified

    def get_cached_findings(self, unchanged_files: list[str]) -> list[Finding]:
        """
        Retrieve findings for files that haven't changed.
        """
        cached_files = self._cache_data.get("files", {})
        findings = []
        
        for fp in unchanged_files:
            cached_info = cached_files.get(fp)
            if cached_info and "findings" in cached_info:
                for f_dict in cached_info["findings"]:
                    try:
                        findings.append(self._dict_to_finding(f_dict))
                    except Exception as e:
                        logger.debug("failed_to_restore_cached_finding", error=str(e))
                        
        return findings

    def record_git_commit(self, commit: str | None) -> None:
        """Persist the git commit SHA that this cache snapshot belongs to (ADR-017)."""
        if commit:
            self._cache_data["git_commit"] = commit
            self._persist()

    def cached_git_commit(self) -> str | None:
        value = self._cache_data.get("git_commit")
        return str(value) if value else None

    def invalidate_if_commit_changed(self, current_commit: str | None) -> bool:
        """
        Clear file cache when HEAD commit changes.

        Returns True if cache was invalidated.
        """
        if not current_commit:
            return False
        previous = self.cached_git_commit()
        if previous is None:
            self.record_git_commit(current_commit)
            return False
        if previous == current_commit:
            return False
        self._cache_data["files"] = {}
        self.record_git_commit(current_commit)
        logger.info("cache_invalidated_commit_change", previous=previous, current=current_commit)
        return True

    def clear(self) -> None:
        """Drop all cached file entries."""
        self._cache_data["files"] = {}

    def _compute_hash(self, path: Path) -> str:
        """Compute SHA256 hash of a file."""
        hasher = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def _finding_to_dict(self, f: Finding) -> dict[str, Any]:
        """Serialize a Finding object to a primitive dict."""
        return {
            "id": f.id,
            "title": f.title,
            "description": f.description,
            "severity": f.severity.value,
            "category": f.category.value,
            "confidence": f.confidence.value,
            "location": {
                "file_path": f.location.file_path,
                "start_line": f.location.start_line,
                "end_line": f.location.end_line,
                "start_col": f.location.start_col,
                "end_col": f.location.end_col,
                "snippet": f.location.snippet,
            },
            "rule_id": f.rule_id,
            "scanner": f.scanner,
            "cwe_id": f.cwe_id,
            "owasp_id": f.owasp_id,
            "cvss_score": f.cvss_score,
            "fix_suggestion": f.fix_suggestion,
            "fix_diff": f.fix_diff,
            "effort_minutes": f.effort_minutes,
            "references": f.references,
            "tags": f.tags,
            "metadata": f.metadata,
            "fingerprint": f.fingerprint,
        }

    def _dict_to_finding(self, d: dict[str, Any]) -> Finding:
        """Deserialize a dict back to a Finding object."""
        loc_d = d["location"]
        loc = Location(
            file_path=loc_d["file_path"],
            start_line=loc_d["start_line"],
            end_line=loc_d["end_line"],
            start_col=loc_d.get("start_col"),
            end_col=loc_d.get("end_col"),
            snippet=loc_d.get("snippet"),
        )
        return Finding(
            id=d["id"],
            title=d["title"],
            description=d["description"],
            severity=Severity(d["severity"]),
            category=FindingCategory(d["category"]),
            confidence=ConfidenceLevel(d["confidence"]),
            location=loc,
            rule_id=d["rule_id"],
            scanner=d["scanner"],
            cwe_id=d.get("cwe_id"),
            owasp_id=d.get("owasp_id"),
            cvss_score=d.get("cvss_score"),
            fix_suggestion=d.get("fix_suggestion"),
            fix_diff=d.get("fix_diff"),
            effort_minutes=d.get("effort_minutes"),
            references=d.get("references", []),
            tags=d.get("tags", []),
            metadata=d.get("metadata", {}),
            fingerprint=d.get("fingerprint"),
        )
