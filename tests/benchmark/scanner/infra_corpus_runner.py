"""Run infrastructure scanners on benchmark corpus files."""

from __future__ import annotations

from pathlib import Path

from venruk.core.models import ProjectManifest, ScanContext
from venruk.scanners.config_audit import ConfigAuditScanner
from venruk.scanners.docker.scanner import DockerScanner
from venruk.scanners.iac.scanner import TerraformScanner
from venruk.scanners.kubernetes.scanner import KubernetesScanner


def _manifest_for(path: Path) -> ScanContext:
    root = path.parent
    rel = path.name
    return ScanContext(
        manifest=ProjectManifest(
            root_path=str(path.parent),
            source_files=[str(path)],
            config_files=[path.name] if path.suffix in {".env", ".conf"} else [],
        ),
    )


def rule_ids_for_infra_file(path: Path) -> set[str]:
    """Return CC-INFRA rule IDs triggered for a corpus file."""
    ctx = _manifest_for(path)
    findings = []
    name = path.name.lower()
    if "dockerfile" in name:
        content = path.read_text(encoding="utf-8")
        findings.extend(DockerScanner()._scan_dockerfile(str(path), content))
    elif name.endswith((".yaml", ".yml")):
        findings.extend(KubernetesScanner().scan(ctx))
    elif name.endswith(".tf"):
        findings.extend(TerraformScanner().scan(ctx))
    elif name.endswith((".conf", ".env")) or "nginx" in name:
        findings.extend(ConfigAuditScanner().scan(ctx))
    return {f.rule_id for f in findings if (f.rule_id or "").startswith("CC-INFRA")}
