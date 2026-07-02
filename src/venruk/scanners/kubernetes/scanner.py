import re

import yaml

from venruk.core.models import Severity
from venruk.plugins.base import BaseScannerPlugin
from venruk.scanners.infra.cc_infra import infra_finding


class KubernetesScanner(BaseScannerPlugin):
    """Scans Kubernetes YAML manifests for security misconfigurations."""

    _name = "kubernetes"
    _version = "1.1.0"
    _description = "Scans k8s manifests for security misconfigurations (CC-INFRA-*)"
    _categories = ["security", "configuration"]
    _supported_languages = ["yaml"]

    def scan(self, context):
        findings = []
        k8s_files = [
            path
            for path in context.manifest.source_files
            if path.endswith(".yaml") or path.endswith(".yml")
        ]
        for file_path in k8s_files:
            try:
                with open(file_path, encoding="utf-8") as f:
                    content = f.read()
                findings.extend(self._scan_manifest(file_path, content))
            except OSError:
                pass
        return findings

    def _scan_manifest(self, file_path: str, content: str) -> list:
        findings = []
        has_network_policy = False
        try:
            for doc in yaml.safe_load_all(content):
                if not doc or not isinstance(doc, dict):
                    continue
                kind = doc.get("kind", "")
                if kind == "NetworkPolicy":
                    has_network_policy = True
                if kind in ("Deployment", "Pod", "DaemonSet", "StatefulSet", "Job"):
                    findings.extend(self._check_workload(file_path, doc, has_network_policy))
                if kind == "Service":
                    findings.extend(self._check_service(file_path, doc))
                spec = doc.get("spec", {})
                if doc.get("kind") != "Pod":
                    spec = spec.get("template", {}).get("spec", spec)
                if spec.get("automountServiceAccountToken") is not False:
                    if kind in ("Deployment", "Pod", "DaemonSet", "StatefulSet"):
                        findings.append(
                            infra_finding(
                                "CC-INFRA-008",
                                "Service account token automount enabled",
                                "Set automountServiceAccountToken: false unless required.",
                                Severity.MEDIUM,
                                file_path,
                                self.name,
                                legacy_rule_id="K8S-002",
                            )
                        )
        except yaml.YAMLError:
            pass
        return findings

    def _check_service(self, file_path: str, doc: dict) -> list:
        findings = []
        spec = doc.get("spec", {})
        if spec.get("type") == "LoadBalancer":
            name = doc.get("metadata", {}).get("name", "service")
            if any(k in name.lower() for k in ("internal", "admin", "db", "redis", "postgres")):
                findings.append(
                    infra_finding(
                        "CC-INFRA-018",
                        "Internal service exposed via LoadBalancer",
                        f"Service `{name}` should use ClusterIP for internal workloads.",
                        Severity.HIGH,
                        file_path,
                        self.name,
                    )
                )
        return findings

    def _check_workload(self, file_path: str, doc: dict, has_network_policy: bool) -> list:
        findings = []
        spec = doc.get("spec", {})
        if doc.get("kind") != "Pod":
            spec = spec.get("template", {}).get("spec", {})

        if not has_network_policy and doc.get("kind") in ("Deployment", "Pod"):
            findings.append(
                infra_finding(
                    "CC-INFRA-009",
                    "Workload without NetworkPolicy in manifest",
                    "No NetworkPolicy accompanies this workload in the same file.",
                    Severity.MEDIUM,
                    file_path,
                    self.name,
                )
            )

        for volume in spec.get("volumes", []):
            if "hostPath" in volume:
                findings.append(
                    infra_finding(
                        "CC-INFRA-007",
                        "hostPath volume mount",
                        "hostPath mounts expose host filesystem to pods.",
                        Severity.HIGH,
                        file_path,
                        self.name,
                    )
                )

        for container in spec.get("containers", []):
            name = container.get("name", "unknown")
            security_context = container.get("securityContext", {})
            if security_context.get("privileged") is True:
                findings.append(
                    infra_finding(
                        "CC-INFRA-006",
                        "Privileged container allowed",
                        f"Container `{name}` runs privileged.",
                        Severity.CRITICAL,
                        file_path,
                        self.name,
                        legacy_rule_id="K8S-001",
                    )
                )
            if security_context.get("allowPrivilegeEscalation") is not False:
                findings.append(
                    infra_finding(
                        "CC-INFRA-010",
                        "Privilege escalation allowed",
                        f"Container `{name}` should set allowPrivilegeEscalation: false.",
                        Severity.HIGH,
                        file_path,
                        self.name,
                        legacy_rule_id="K8S-003",
                    )
                )
        return findings


def register() -> KubernetesScanner:
    return KubernetesScanner()
