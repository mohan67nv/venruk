import os
from pathlib import Path
from typing import List

from codecto.ai.providers.base import BaseProvider
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    Severity,
)
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class ArchitectureReviewer:
    """
    Agent that analyzes the entire repository structure to detect 
    architectural anti-patterns, God Objects, and tight coupling.
    """

    def __init__(self, provider: BaseProvider):
        self.provider = provider
        self.system_prompt = (
            "You are an elite Software Architect. Analyze the provided directory structure "
            "and project metadata to identify severe architectural anti-patterns.\n\n"
            "Look for:\n"
            "1. God Objects or massive utility files.\n"
            "2. Tight coupling (e.g. mixed frontend/backend code without boundaries).\n"
            "3. Missing standard directories (e.g. no tests/ folder).\n\n"
            "Reply with exactly 1 or 2 major architectural findings. Format your response "
            "as a markdown list where each item is:\n"
            "**[Title]** Description"
        )

    def review_architecture(self, manifest: ProjectManifest) -> List[Finding]:
        logger.info("arch_reviewer_start", path=manifest.root_path)
        
        tree_str = self._generate_tree(Path(manifest.root_path))
        
        prompt = (
            f"Project Primary Language: {manifest.primary_language}\n"
            f"Frameworks: {', '.join(manifest.frameworks)}\n"
            f"Total Files: {manifest.file_count}\n\n"
            f"Directory Structure (max 3 levels deep):\n```\n{tree_str}\n```\n"
        )
        
        try:
            response_text = self.provider.generate(prompt, system_prompt=self.system_prompt)
            return self._parse_findings(response_text)
        except Exception as e:
            logger.error("arch_reviewer_error", error=str(e))
            return []

    def _generate_tree(self, root_dir: Path, max_depth: int = 3) -> str:
        tree = []
        ignore_dirs = {".git", ".venv", "node_modules", "__pycache__", ".codecto", "dist", "build"}
        
        def walk(dir_path: Path, prefix: str = "", current_depth: int = 0):
            if current_depth > max_depth:
                return
                
            try:
                entries = sorted(list(dir_path.iterdir()), key=lambda e: (e.is_file(), e.name))
            except PermissionError:
                return
                
            entries = [e for e in entries if e.name not in ignore_dirs]
            
            for i, entry in enumerate(entries):
                is_last = (i == len(entries) - 1)
                connector = "└── " if is_last else "├── "
                tree.append(f"{prefix}{connector}{entry.name}")
                
                if entry.is_dir():
                    new_prefix = prefix + ("    " if is_last else "│   ")
                    walk(entry, new_prefix, current_depth + 1)
                    
        tree.append(root_dir.name + "/")
        walk(root_dir)
        return "\n".join(tree)

    def _parse_findings(self, text: str) -> List[Finding]:
        findings = []
        import uuid
        
        # Super simple parser for **[Title]** Description
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith("- **") or line.startswith("* **"):
                parts = line.split("**")
                if len(parts) >= 3:
                    title = parts[1].strip("[]")
                    desc = parts[2].strip()
                    
                    findings.append(Finding(
                        id=str(uuid.uuid4())[:8],
                        title=f"AI Arch: {title}",
                        description=desc,
                        severity=Severity.HIGH,
                        category=FindingCategory.ARCHITECTURE,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(file_path="Repository Structure", start_line=1, end_line=1),
                        rule_id="ai-architecture-review",
                        scanner="ai-reviewer"
                    ))
        return findings
