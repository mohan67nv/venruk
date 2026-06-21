from typing import Any, ClassVar
import re

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from codecto.plugins.base import BaseScannerPlugin


class DockerScanner(BaseScannerPlugin):
    """
    Scans Dockerfiles for security and best practice issues.
    """

    _name = "docker"
    _version = "1.0.0"
    _description = "Scans Dockerfiles for security issues"
    _categories = ["security", "configuration"]
    _supported_languages = ["dockerfile"]

    def scan(self, context: ScanContext) -> list[Finding]:
        findings = []

        # Find all Dockerfiles (typically named Dockerfile or ending in .Dockerfile)
        dockerfiles = [
            path
            for path in context.manifest.source_files
            if path.endswith("Dockerfile") or "Dockerfile" in path.split("/")[-1]
        ]

        for file_path in dockerfiles:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_dockerfile(file_path, content))
            except Exception:
                pass

        return findings

    def _scan_dockerfile(self, file_path: str, content: str) -> list[Finding]:
        findings = []
        lines = content.splitlines()
        has_user = False
        
        for i, line in enumerate(lines, start=1):
            stripped_line = line.strip()
            if not stripped_line or stripped_line.startswith("#"):
                continue
                
            # Check for latest tags
            if stripped_line.upper().startswith("FROM "):
                if ":" not in stripped_line or ":latest" in stripped_line:
                    findings.append(
                        Finding(
                            id="DOCKER-001",
                            title="Unpinned Docker Base Image",
                            description="Using 'latest' or untagged base images can lead to non-reproducible builds and unexpected vulnerabilities.",
                            severity=Severity.LOW,
                            category=FindingCategory.CONFIG,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=file_path,
                                start_line=i,
                                end_line=i,
                                snippet=stripped_line,
                            ),
                            rule_id="DOCKER-001",
                            scanner=self.name,
                        )
                    )
            
            # Track if USER is ever switched
            if stripped_line.upper().startswith("USER "):
                user_val = stripped_line[5:].strip()
                if user_val and user_val.lower() != "root" and user_val != "0":
                    has_user = True
                    
            # Check for dangerous exposed ports (e.g. 22 for SSH)
            if stripped_line.upper().startswith("EXPOSE "):
                if " 22" in stripped_line or "22/tcp" in stripped_line:
                    findings.append(
                        Finding(
                            id="DOCKER-002",
                            title="SSH Port Exposed in Container",
                            description="Containers should not run SSH. Use `docker exec` to access containers instead.",
                            severity=Severity.MEDIUM,
                            category=FindingCategory.SECURITY,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=file_path,
                                start_line=i,
                                end_line=i,
                                snippet=stripped_line,
                            ),
                            rule_id="DOCKER-002",
                            scanner=self.name,
                        )
                    )

        # If no non-root USER instruction was found, flag it
        if not has_user:
            findings.append(
                Finding(
                    id="DOCKER-003",
                    title="Container Runs as Root",
                    description="No non-root USER directive was found. Running containers as root poses a privilege escalation risk.",
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(
                        file_path=file_path,
                        start_line=1,
                        end_line=len(lines),
                    ),
                    rule_id="DOCKER-003",
                    scanner=self.name,
                )
            )

        return findings

def register() -> DockerScanner:
    return DockerScanner()
