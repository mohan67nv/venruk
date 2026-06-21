import difflib
import os
import re
from pathlib import Path
from typing import Any

from codecto.core.models import Finding, ScanResult
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class FixEngine:
    """
    Automated Remediation Engine.
    
    Maps known rule IDs to safe, deterministic text replacements.
    Generates unified diffs and can apply fixes directly to files.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        
        # Simple regex-based replacement rules for safe auto-fixes
        self.FIX_RULES = {
            "CONF-SEC-CRITICAL": [
                (re.compile(r'(?i)(ssl_enabled\s*[:=]\s*)false'), r'\1true'),
                (re.compile(r'(?i)(verify_ssl\s*[:=]\s*)false'), r'\1true'),
            ],
            "CONF-SEC-HIGH": [
                (re.compile(r'(?i)(debug\s*[:=]\s*)true'), r'\1false'),
                (re.compile(r'(?i)(cors_allowed_origins\s*[:=]\s*)\*'), r'\1""'),
            ],
            "SAST-HARDCODED-001": [
                (re.compile(r'(?i)(password|secret|key)\s*=\s*["\'].*["\']'), r'\1 = os.getenv("SECRET_KEY")')
            ],
        }

    def process(self, result: ScanResult, auto_fix: bool = False) -> list[Finding]:
        """
        Iterate through findings and attempt to generate fixes.
        If auto_fix is True, write the patched files to disk.
        """
        files_to_patch: dict[str, list[str]] = {}
        fixed_count = 0

        for finding in result.findings:
            if finding.rule_id not in self.FIX_RULES:
                continue
                
            file_path = finding.location.file_path
            abs_path = os.path.join(self.root_path, file_path)
            
            if not os.path.exists(abs_path):
                continue

            # Lazy load file content
            if file_path not in files_to_patch:
                with open(abs_path, "r", encoding="utf-8") as f:
                    files_to_patch[file_path] = f.read().splitlines()

            lines = files_to_patch[file_path]
            line_idx = finding.location.start_line - 1
            
            if line_idx < 0 or line_idx >= len(lines):
                continue
                
            original_line = lines[line_idx]
            new_line = original_line
            
            # Apply regex replacements
            for pattern, repl in self.FIX_RULES[finding.rule_id]:
                new_line = pattern.sub(repl, new_line)
                
            if new_line != original_line:
                # We found a fix!
                
                # Generate diff
                original_lines = lines.copy()
                patched_lines = lines.copy()
                patched_lines[line_idx] = new_line
                
                diff = "\n".join(difflib.unified_diff(
                    [l + "\n" for l in original_lines],
                    [l + "\n" for l in patched_lines],
                    fromfile=f"a/{file_path}",
                    tofile=f"b/{file_path}",
                    n=3,
                ))
                
                finding.fix_diff = diff
                finding.fix_suggestion = f"Change `{original_line.strip()}` to `{new_line.strip()}`"
                
                # If auto-fixing, update the buffer
                if auto_fix:
                    files_to_patch[file_path] = patched_lines
                    fixed_count += 1
                    
        # Write files if auto_fix is enabled
        if auto_fix and fixed_count > 0:
            for file_path, lines in files_to_patch.items():
                # Only write if we actually modified the file
                # (Simple optimization: just write everything we loaded)
                abs_path = os.path.join(self.root_path, file_path)
                with open(abs_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
            
            logger.info("auto_fix_applied", files=len(files_to_patch), total_fixes=fixed_count)

        return result.findings
