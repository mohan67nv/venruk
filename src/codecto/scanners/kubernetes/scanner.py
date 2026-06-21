from typing import Any, ClassVar
import yaml

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from codecto.plugins.base import BaseScannerPlugin


class KubernetesScanner(BaseScannerPlugin):
    """
    Scans Kubernetes YAML manifests for security misconfigurations.
    """

    _name = "kubernetes"
    _version = "1.0.0"
    _description = "Scans k8s manifests for security misconfigurations"
    _categories = ["security", "configuration"]
    _supported_languages = ["yaml"]

    def scan(self, context: ScanContext) -> list[Finding]:
        findings = []

        k8s_files = [
            path
            for path in context.manifest.source_files
            if path.endswith(".yaml") or path.endswith(".yml")
        ]

        for file_path in k8s_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_manifest(file_path, content))
            except Exception:
                pass

        return findings

    def _scan_manifest(self, file_path: str, content: str) -> list[Finding]:
        findings = []
        
        try:
            # A single file might contain multiple YAML documents
            documents = yaml.safe_load_all(content)
            for doc in documents:
                if not doc or not isinstance(doc, dict):
                    continue
                
                kind = doc.get("kind", "")
                if kind in ("Deployment", "Pod", "DaemonSet", "StatefulSet", "Job"):
                    findings.extend(self._check_workload(file_path, doc))
        except yaml.YAMLError:
            # Not a valid YAML file, skip
            pass

        return findings

    def _check_workload(self, file_path: str, doc: dict) -> list[Finding]:
        findings = []
        
        # Traverse to the pod spec
        spec = doc.get("spec", {})
        if doc.get("kind") != "Pod":
            # For Deployments etc, the pod spec is under template.spec
            spec = spec.get("template", {}).get("spec", {})
            
        containers = spec.get("containers", [])
        
        for container in containers:
            container_name = container.get("name", "unknown")
            
            # 1. Check for privileged container
            security_context = container.get("securityContext", {})
            if security_context.get("privileged") is True:
                findings.append(
                    Finding(
                        id="K8S-001",
                        title="Privileged Container Allowed",
                        description=f"Container '{container_name}' is running as privileged, which can lead to host compromise.",
                        severity=Severity.CRITICAL,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(file_path=file_path),
                        rule_id="K8S-001",
                        scanner=self.name,
                    )
                )

            # 2. Check for missing resource limits
            resources = container.get("resources", {})
            limits = resources.get("limits", {})
            if "cpu" not in limits or "memory" not in limits:
                findings.append(
                    Finding(
                        id="K8S-002",
                        title="Missing Resource Limits",
                        description=f"Container '{container_name}' is missing CPU/Memory limits, which can lead to Resource Exhaustion (DoS).",
                        severity=Severity.MEDIUM,
                        category=FindingCategory.CONFIG,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(file_path=file_path),
                        rule_id="K8S-002",
                        scanner=self.name,
                    )
                )

            # 3. Check allowPrivilegeEscalation
            if security_context.get("allowPrivilegeEscalation") is not False:
                findings.append(
                    Finding(
                        id="K8S-003",
                        title="Privilege Escalation Allowed",
                        description=f"Container '{container_name}' should set 'allowPrivilegeEscalation: false'.",
                        severity=Severity.HIGH,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(file_path=file_path),
                        rule_id="K8S-003",
                        scanner=self.name,
                    )
                )

        return findings

def register() -> KubernetesScanner:
    return KubernetesScanner()
