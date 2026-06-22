"""
Ownership Engine.

Resolves the true enterprise owner for a finding using a 5-tier priority system:
1. CODEOWNERS
2. Service Ownership Metadata (e.g. catalog-info.yaml)
3. Team Metadata  ← documented, NOT YET IMPLEMENTED (placeholder only)
4. Git History (last commit to modify the file)
5. Git Blame (who wrote the exact line - Absolute fallback)

Resolution method strings (canonical, must not change without a migration):
  "CODEOWNERS"        — matched via CODEOWNERS file
  "Service Metadata"  — matched via catalog-info.yaml spec.owner
  "Git History"       — matched via git log -1 author name
  "Git Blame"         — matched via git blame line author name
  "Fallback"          — no source matched, returns "Unknown"

D1.0 note (Phase D1):
  ``get_owner(file_path)`` is a backward-compatible shim that wraps
  ``resolve_owner()`` for callers that predate ``enrich_findings()``.
  It returns ``{"team": owner, "author": owner}`` so that
  ``AttackSimulationEngine`` and ``copilot._build_context()`` continue
  to work without modification.
"""

import os
import subprocess
from pathlib import Path

from codecto.core.models import Finding
from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

class OwnershipEngine:
    def __init__(self, repo_root: str):
        self.repo_root = Path(repo_root)
        self.codeowners: list[tuple[str, str]] = self._parse_codeowners()

    def _parse_codeowners(self) -> list[tuple[str, str]]:
        """Parse CODEOWNERS from standard locations."""
        locations = [
            self.repo_root / "CODEOWNERS",
            self.repo_root / ".github" / "CODEOWNERS",
            self.repo_root / "docs" / "CODEOWNERS",
            self.repo_root / ".gitlab" / "CODEOWNERS",
        ]
        
        for loc in locations:
            if loc.exists():
                try:
                    entries = []
                    for line in loc.read_text().splitlines():
                        line = line.strip()
                        if line and not line.startswith("#"):
                            parts = line.split()
                            if len(parts) >= 2:
                                pattern = parts[0]
                                owner = parts[1]
                                entries.append((pattern, owner))
                    return entries
                except Exception as e:
                    logger.debug(f"Failed to parse CODEOWNERS at {loc}: {e}")
        return []

    def _match_codeowners(self, file_path: str) -> str | None:
        """Simple glob-like match against parsed CODEOWNERS."""
        import fnmatch
        
        # Traverse in reverse so last match wins (as per CODEOWNERS spec)
        for pattern, owner in reversed(self.codeowners):
            # Simplistic match for MVP
            if fnmatch.fnmatch(file_path, pattern) or fnmatch.fnmatch(file_path, f"*{pattern}*"):
                return owner
        return None

    def _match_service_metadata(self, file_path: str) -> str | None:
        """
        Check for service metadata like catalog-info.yaml in the directory hierarchy.
        Backstage format often defines spec.owner.
        """
        import yaml
        
        current = self.repo_root / file_path
        if current.is_file():
            current = current.parent
            
        while current != self.repo_root and current != current.parent:
            catalog = current / "catalog-info.yaml"
            if catalog.exists():
                try:
                    data = yaml.safe_load(catalog.read_text())
                    if data and "spec" in data and "owner" in data["spec"]:
                        return str(data["spec"]["owner"])
                except Exception:
                    pass
            current = current.parent
            
        return None

    def _get_git_history_owner(self, file_path: str) -> str | None:
        """Get the author of the last commit that modified this file."""
        try:
            result = subprocess.run(
                ["git", "log", "-1", "--format=%an", "--", file_path],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                check=True
            )
            out = result.stdout.strip()
            if out:
                return out
        except Exception:
            pass
        return None

    def _get_git_blame_owner(self, file_path: str, line_number: int) -> str | None:
        """Absolute fallback: get the author of the specific line."""
        try:
            result = subprocess.run(
                ["git", "blame", "-L", f"{line_number},{line_number}", "--line-porcelain", "--", file_path],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                check=True
            )
            for line in result.stdout.splitlines():
                if line.startswith("author "):
                    return line[7:].strip()
        except Exception:
            pass
        return None

    def resolve_owner(self, file_path: str, line_number: int) -> tuple[str, str]:
        """
        Resolve the owner using the priority hierarchy.
        Returns: (owner_name, resolution_method)
        """
        # Priority 1: CODEOWNERS
        owner = self._match_codeowners(file_path)
        if owner:
            return owner, "CODEOWNERS"
            
        # Priority 2: Service Metadata
        owner = self._match_service_metadata(file_path)
        if owner:
            return owner, "Service Metadata"
            
        # Priority 3: Team Metadata (Placeholder for future API lookups)
        
        # Priority 4: Git History
        owner = self._get_git_history_owner(file_path)
        if owner:
            return owner, "Git History"
            
        # Priority 5: Git Blame
        owner = self._get_git_blame_owner(file_path, line_number)
        if owner:
            return owner, "Git Blame"
            
        return "Unknown", "Fallback"

    def get_owner(self, file_path: str, line_number: int = 1) -> dict[str, str]:
        """
        Backward-compatible shim for callers that predate ``enrich_findings()``.

        ``AttackSimulationEngine`` and ``copilot._build_context()`` call this
        method and use the returned dict's ``"team"`` key.  Both callers pass
        only a file path with no line number, so ``line_number`` defaults to 1.

        Returns a dict with the same structure both callers expect::

            {"team": "<owner>", "author": "<owner>"}

        The ``"author"`` value is identical to ``"team"``; it reflects the
        resolved owner string from ``resolve_owner()``.

        D1.0: This method must not be removed or renamed before a migration that
        updates all callers.
        """
        owner, _method = self.resolve_owner(file_path, line_number)
        return {"team": owner, "author": owner}

    def enrich_findings(self, findings: list[Finding], graph: KnowledgeGraph | None = None) -> None:
        """Enrich findings with their calculated owners and update the graph."""
        logger.info(f"Resolving ownership for {len(findings)} findings...")
        for finding in findings:
            if not finding.location or not finding.location.file_path:
                finding.owner = "Unknown"
                continue
                
            owner, method = self.resolve_owner(finding.location.file_path, finding.location.start_line)
            finding.owner = owner
            finding.metadata["ownership_resolution_method"] = method
            
            # Update Graph
            if graph:
                team_node_id = GraphIdResolver.format_team_id(owner)
                graph.add_node(team_node_id, NodeType.TEAM, {"name": owner})
                graph.add_edge(team_node_id, finding.id, EdgeType.OWNS, {"method": method})
