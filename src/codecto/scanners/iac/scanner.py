import re
from typing import Any, ClassVar

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from codecto.plugins.base import BaseScannerPlugin


class TerraformScanner(BaseScannerPlugin):
    """
    Scans Terraform (.tf) files for security misconfigurations.
    """

    _name = "terraform"
    _version = "1.0.0"
    _description = "Scans Terraform files for cloud misconfigurations"
    _categories = ["security", "configuration"]
    _supported_languages = ["terraform", "hcl"]

    def scan(self, context: ScanContext) -> list[Finding]:
        findings = []

        tf_files = [
            path
            for path in context.manifest.source_files
            if path.endswith(".tf")
        ]

        for file_path in tf_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_terraform(file_path, content))
            except Exception:
                pass

        return findings

    def _scan_terraform(self, file_path: str, content: str) -> list[Finding]:
        findings = []
        lines = content.splitlines()

        in_sg_ingress = False
        in_s3_bucket = False
        s3_has_encryption = False
        s3_start_line = 0

        for i, line in enumerate(lines, start=1):
            stripped_line = line.strip()

            # 1. Check for open security groups (0.0.0.0/0)
            if "ingress {" in stripped_line or "ingress=" in stripped_line.replace(" ", ""):
                in_sg_ingress = True
            if in_sg_ingress and "}" in stripped_line:
                in_sg_ingress = False

            if in_sg_ingress and "0.0.0.0/0" in stripped_line:
                findings.append(
                    Finding(
                        id="IAC-TF-001",
                        title="Open Security Group Ingress",
                        description="Security group allows ingress from 0.0.0.0/0, which exposes the resource to the entire internet.",
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(
                            file_path=file_path,
                            start_line=i,
                            end_line=i,
                            snippet=stripped_line,
                        ),
                        rule_id="IAC-TF-001",
                        scanner=self.name,
                    )
                )

            # 2. Check for S3 Buckets without encryption
            if stripped_line.startswith("resource \"aws_s3_bucket\""):
                # If we were tracking a previous bucket, check it
                if in_s3_bucket and not s3_has_encryption:
                    findings.append(self._create_s3_finding(file_path, s3_start_line))
                
                in_s3_bucket = True
                s3_has_encryption = False
                s3_start_line = i

            if in_s3_bucket and "server_side_encryption_configuration" in stripped_line:
                s3_has_encryption = True

            # Basic block end tracking for S3
            if in_s3_bucket and stripped_line == "}":
                if not s3_has_encryption:
                    findings.append(self._create_s3_finding(file_path, s3_start_line))
                in_s3_bucket = False

            # 3. Hardcoded provider credentials
            if "access_key" in stripped_line and "=" in stripped_line:
                # Very naive check
                if re.search(r'access_key\s*=\s*"[^"]+"', stripped_line):
                    findings.append(
                        Finding(
                            id="IAC-TF-003",
                            title="Hardcoded AWS Access Key in Terraform",
                            description="Provider access keys should not be hardcoded in Terraform files.",
                            severity=Severity.CRITICAL,
                            category=FindingCategory.SECURITY,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=file_path,
                                start_line=i,
                                end_line=i,
                                snippet=stripped_line,
                            ),
                            rule_id="IAC-TF-003",
                            scanner=self.name,
                        )
                    )

        # Check trailing open S3 block
        if in_s3_bucket and not s3_has_encryption:
            findings.append(self._create_s3_finding(file_path, s3_start_line))

        return findings

    def _create_s3_finding(self, file_path: str, line: int) -> Finding:
        return Finding(
            id="IAC-TF-002",
            title="Unencrypted S3 Bucket",
            description="AWS S3 bucket is missing server_side_encryption_configuration.",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.MEDIUM,
            location=Location(
                file_path=file_path,
                start_line=line,
                end_line=line,
            ),
            rule_id="IAC-TF-002",
            scanner=self.name,
        )

def register() -> TerraformScanner:
    return TerraformScanner()
