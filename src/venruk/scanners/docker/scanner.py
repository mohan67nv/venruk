import re

from venruk.core.models import ConfidenceLevel, Severity
from venruk.plugins.base import BaseScannerPlugin
from venruk.scanners.infra.cc_infra import infra_finding


class DockerScanner(BaseScannerPlugin):
    """Scans Dockerfiles for security and best practice issues."""

    _name = "docker"
    _version = "1.1.0"
    _description = "Scans Dockerfiles for security issues (CC-INFRA-*)"
    _categories = ["security", "configuration"]
    _supported_languages = ["dockerfile"]

    _SECRET_ENV = re.compile(
        r"ENV\s+(?:.*(?:PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY).*=)",
        re.IGNORECASE,
    )

    def scan(self, context):
        findings = []
        dockerfiles = [
            path
            for path in context.manifest.source_files
            if path.endswith("Dockerfile") or "Dockerfile" in path.split("/")[-1]
        ]
        for file_path in dockerfiles:
            try:
                with open(file_path, encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_dockerfile(file_path, content))
            except OSError:
                pass
        return findings

    def _scan_dockerfile(self, file_path: str, content: str) -> list:
        findings = []
        lines = content.splitlines()
        has_user = False

        for i, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            upper = stripped.upper()
            if upper.startswith("FROM "):
                if ":" not in stripped or ":latest" in stripped.lower():
                    findings.append(
                        infra_finding(
                            "CC-INFRA-001",
                            "Unpinned Docker base image",
                            "Using 'latest' or untagged base images leads to non-reproducible builds.",
                            Severity.LOW,
                            file_path,
                            self.name,
                            start_line=i,
                            snippet=stripped,
                            legacy_rule_id="DOCKER-001",
                        )
                    )

            if upper.startswith("USER "):
                user_val = stripped[5:].strip()
                if user_val and user_val.lower() not in {"root", "0"}:
                    has_user = True

            if upper.startswith("EXPOSE ") and (" 22" in stripped or "22/tcp" in stripped):
                findings.append(
                    infra_finding(
                        "CC-INFRA-004",
                        "SSH port exposed in container",
                        "Containers should not run SSH; use orchestrator exec instead.",
                        Severity.MEDIUM,
                        file_path,
                        self.name,
                        start_line=i,
                        snippet=stripped,
                        legacy_rule_id="DOCKER-002",
                    )
                )

            if self._SECRET_ENV.search(stripped):
                findings.append(
                    infra_finding(
                        "CC-INFRA-003",
                        "Secret material in Dockerfile ENV",
                        "Environment variables with secrets are visible in image layers.",
                        Severity.HIGH,
                        file_path,
                        self.name,
                        start_line=i,
                        snippet=stripped,
                    )
                )

            if upper.startswith("RUN ") and "--cap-add" in stripped.lower():
                if any(cap in stripped.lower() for cap in ("sys_admin", "net_admin", "all")):
                    findings.append(
                        infra_finding(
                            "CC-INFRA-005",
                            "Dangerous Linux capability added",
                            "Adding privileged capabilities increases container breakout risk.",
                            Severity.HIGH,
                            file_path,
                            self.name,
                            start_line=i,
                            snippet=stripped,
                        )
                    )

        if not has_user:
            findings.append(
                infra_finding(
                    "CC-INFRA-002",
                    "Container runs as root",
                    "No non-root USER directive found in Dockerfile.",
                    Severity.HIGH,
                    file_path,
                    self.name,
                    start_line=1,
                    end_line=len(lines) or 1,
                    legacy_rule_id="DOCKER-003",
                    confidence=ConfidenceLevel.MEDIUM,
                )
            )
        return findings


def register() -> DockerScanner:
    return DockerScanner()
