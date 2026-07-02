"""Run infrastructure scanners on single-file benchmark / corpus paths."""

from __future__ import annotations

from pathlib import Path

from venruk.core.models import ProjectManifest, ScanContext
from venruk.scanners.config_audit import ConfigAuditScanner
from venruk.scanners.docker.scanner import DockerScanner
from venruk.scanners.iac.scanner import TerraformScanner
from venruk.scanners.kubernetes.scanner import KubernetesScanner

_INFRA_EXTENSIONS = {".yaml", ".yml", ".tf", ".conf"}


def is_infra_corpus_path(path: Path | str) -> bool:
    p = Path(path)
    name = p.name.lower()
    return "dockerfile" in name or p.suffix.lower() in _INFRA_EXTENSIONS


def _scan_context_for(path: Path) -> ScanContext:
    return ScanContext(
        manifest=ProjectManifest(
            root_path=str(path.parent),
            source_files=[str(path)],
            config_files=[path.name] if path.suffix in {".env", ".conf"} else [],
        ),
    )


def rule_ids_for_infra_path(path: Path | str) -> set[str]:
    """Return CC-INFRA rule IDs triggered for a Dockerfile, K8s, TF, or web config file."""
    p = Path(path)
    ctx = _scan_context_for(p)
    findings = []
    name = p.name.lower()
    if "dockerfile" in name:
        content = p.read_text(encoding="utf-8")
        findings.extend(DockerScanner()._scan_dockerfile(str(p), content))
    elif name.endswith((".yaml", ".yml")):
        findings.extend(KubernetesScanner().scan(ctx))
    elif name.endswith(".tf"):
        findings.extend(TerraformScanner().scan(ctx))
    elif name.endswith((".conf", ".env")) or "nginx" in name:
        findings.extend(ConfigAuditScanner().scan(ctx))
    return {f.rule_id for f in findings if (f.rule_id or "").startswith("CC-INFRA")}
