import re

from venruk.core.models import Severity
from venruk.plugins.base import BaseScannerPlugin
from venruk.scanners.infra.cc_infra import infra_finding


class TerraformScanner(BaseScannerPlugin):
    """Scans Terraform (.tf) files for security misconfigurations."""

    _name = "terraform"
    _version = "1.1.0"
    _description = "Scans Terraform files for cloud misconfigurations (CC-INFRA-*)"
    _categories = ["security", "configuration"]
    _supported_languages = ["terraform", "hcl"]

    def scan(self, context):
        findings = []
        tf_files = [path for path in context.manifest.source_files if path.endswith(".tf")]
        for file_path in tf_files:
            try:
                with open(file_path, encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_terraform(file_path, content))
            except OSError:
                pass
        return findings

    def _scan_terraform(self, file_path: str, content: str) -> list:
        findings = []
        lines = content.splitlines()
        in_sg_ingress = False
        in_s3_bucket = False
        s3_has_encryption = False
        s3_start_line = 0

        for i, line in enumerate(lines, start=1):
            stripped = line.strip()

            if "ingress {" in stripped or "ingress=" in stripped.replace(" ", ""):
                in_sg_ingress = True
            if in_sg_ingress and "}" in stripped:
                in_sg_ingress = False
            if in_sg_ingress and "0.0.0.0/0" in stripped:
                findings.append(
                    infra_finding(
                        "CC-INFRA-011",
                        "Open security group ingress",
                        "Security group allows ingress from 0.0.0.0/0.",
                        Severity.HIGH,
                        file_path,
                        self.name,
                        start_line=i,
                        snippet=stripped,
                        legacy_rule_id="IAC-TF-001",
                    )
                )

            if stripped.startswith('resource "aws_s3_bucket"'):
                if in_s3_bucket and not s3_has_encryption:
                    findings.append(self._s3_finding(file_path, s3_start_line))
                in_s3_bucket = True
                s3_has_encryption = False
                s3_start_line = i
            if in_s3_bucket and "server_side_encryption_configuration" in stripped:
                s3_has_encryption = True
            if in_s3_bucket and stripped == "}":
                if not s3_has_encryption:
                    findings.append(self._s3_finding(file_path, s3_start_line))
                in_s3_bucket = False

            if "access_key" in stripped and re.search(r'access_key\s*=\s*"[^"]+"', stripped):
                findings.append(
                    infra_finding(
                        "CC-INFRA-013",
                        "Hardcoded AWS access key in Terraform",
                        "Provider access keys should not be hardcoded.",
                        Severity.CRITICAL,
                        file_path,
                        self.name,
                        start_line=i,
                        snippet=stripped,
                        legacy_rule_id="IAC-TF-003",
                    )
                )

            if re.search(r'Action\s*=\s*"\*"', content) and re.search(r"Effect\s*=\s*\"Allow\"", content):
                if "CC-INFRA-014" not in {f.rule_id for f in findings}:
                    findings.append(
                        infra_finding(
                            "CC-INFRA-014",
                            "IAM policy wildcard action",
                            "IAM policy grants Action=* which is overly permissive.",
                            Severity.HIGH,
                            file_path,
                            self.name,
                            start_line=i,
                            snippet=stripped,
                        )
                    )

            if "aws_db_instance" in content and re.search(
                r"publicly_accessible\s*=\s*true", content, re.IGNORECASE
            ):
                if re.search(r"publicly_accessible\s*=\s*true", stripped, re.IGNORECASE):
                    findings.append(
                        infra_finding(
                            "CC-INFRA-015",
                            "Publicly accessible RDS instance",
                            "RDS instances should not be publicly accessible.",
                            Severity.CRITICAL,
                            file_path,
                            self.name,
                            start_line=i,
                            snippet=stripped,
                        )
                    )

        if in_s3_bucket and not s3_has_encryption:
            findings.append(self._s3_finding(file_path, s3_start_line))
        return findings

    def _s3_finding(self, file_path: str, line: int):
        return infra_finding(
            "CC-INFRA-012",
            "Unencrypted S3 bucket",
            "AWS S3 bucket missing server_side_encryption_configuration.",
            Severity.HIGH,
            file_path,
            self.name,
            start_line=line,
            legacy_rule_id="IAC-TF-002",
        )


def register() -> TerraformScanner:
    return TerraformScanner()
