"""
Architecture Scanner — Phase 3.

Analyses the codebase structure for:
1. Circular module dependencies (Tarjan's SCC algorithm)
2. High coupling (efferent/afferent, instability metric)
3. God objects (classes with too many methods/attributes)
4. SRP violations (classes mixing multiple concern groups)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from codecto.plugins.base import BaseScannerPlugin
from codecto.scanners.architecture.coupling import (
    GOD_CLASS_ATTR_THRESHOLD,
    GOD_CLASS_METHOD_THRESHOLD,
    SRP_CONCERN_THRESHOLD,
    analyse_class_metrics,
    analyse_module_metrics,
)
from codecto.scanners.architecture.import_graph import build_import_graph
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

# Thresholds for coupling findings
_HIGH_COUPLING_CE_THRESHOLD = 10   # Module importing from 10+ internal modules
_HIGH_INSTABILITY_THRESHOLD = 0.9  # 90%+ unstable (leaf nodes excluded)
_MIN_COUPLING_NODES = 3            # Skip projects with < 3 modules (too small)


class ArchitectureScanner(BaseScannerPlugin):
    """Analyzes codebase architecture for coupling, SOLID violations, and anti-patterns."""

    _name = "architecture"
    _version = "0.2.0"
    _description = "Detects circular deps, coupling issues, god objects, and SRP violations"
    _categories = ["architecture"]
    _supported_languages = ["python"]

    def scan(self, context: ScanContext) -> list[Finding]:
        """Run architecture analysis on the project."""
        findings: list[Finding] = []

        python_files = [
            f for f in context.manifest.source_files if f.endswith(".py")
        ]

        if len(python_files) < _MIN_COUPLING_NODES:
            logger.debug("architecture_scan_too_small", files=len(python_files))
            return findings

        root = context.manifest.root_path

        logger.info("architecture_scan_start", files=len(python_files))

        # ── 1. Build import graph & detect cycles ──────────────────────────
        graph = build_import_graph(python_files, root)
        cycles = graph.find_cycles()

        for cycle in cycles:
            cycle_str = " → ".join(cycle) + f" → {cycle[0]}"
            findings.append(Finding(
                id="ARCH-CYCLE-001",
                title="Circular module dependency",
                description=(
                    f"A circular import cycle was detected:\n{cycle_str}\n\n"
                    "Circular dependencies make code harder to test, refactor, and "
                    "can cause import errors at runtime. Consider using dependency "
                    "inversion or a shared abstractions module."
                ),
                severity=Severity.MEDIUM,
                category=FindingCategory.ARCHITECTURE,
                confidence=ConfidenceLevel.HIGH,
                location=Location(
                    file_path=(graph.nodes.get(cycle[0], None) and graph.nodes[cycle[0]].file_path) or "unknown",
                    start_line=1,
                    end_line=1,
                    snippet=cycle_str[:120],
                ),
                rule_id="ARCH-CYCLE-001",
                scanner=self.name,
                fix_suggestion=(
                    "Extract shared types/interfaces into a separate module with no "
                    "dependencies on other project modules, then import from there."
                ),
                tags=["circular-dependency", "coupling"],
                metadata={"cycle": cycle},
            ))

        # ── 2. High coupling detection ─────────────────────────────────────
        for module_name, node in graph.nodes.items():
            if node.efferent_coupling >= _HIGH_COUPLING_CE_THRESHOLD:
                findings.append(Finding(
                    id="ARCH-COUPLE-001",
                    title=f"High efferent coupling: {module_name}",
                    description=(
                        f"Module '{module_name}' imports from "
                        f"{node.efferent_coupling} other internal modules (Ce={node.efferent_coupling}). "
                        f"Instability index: {node.instability:.2f}/1.0\n\n"
                        "High coupling makes the module fragile — changes in its dependencies "
                        "will frequently require changes here too."
                    ),
                    severity=Severity.LOW,
                    category=FindingCategory.ARCHITECTURE,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(
                        file_path=node.file_path,
                        start_line=1,
                        end_line=1,
                        snippet=f"Ce={node.efferent_coupling}, Ca={node.afferent_coupling}",
                    ),
                    rule_id="ARCH-COUPLE-001",
                    scanner=self.name,
                    fix_suggestion=(
                        "Apply the Dependency Inversion Principle: depend on abstractions, "
                        "not concrete modules. Consider splitting this module's responsibilities."
                    ),
                    tags=["coupling", "instability"],
                    metadata={
                        "efferent": node.efferent_coupling,
                        "afferent": node.afferent_coupling,
                        "instability": round(node.instability, 3),
                        "imports": list(node.imports),
                    },
                ))

        # ── 3. God objects & SRP violations ───────────────────────────────
        for file_path in python_files:
            try:
                source = Path(file_path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            class_metrics_list = analyse_class_metrics(source, file_path)
            mod_metrics = analyse_module_metrics(source, file_path)

            # God module
            if mod_metrics.is_god_module:
                findings.append(Finding(
                    id="ARCH-GOD-MODULE-001",
                    title=f"God module: {mod_metrics.name}",
                    description=(
                        f"Module '{mod_metrics.name}' has {mod_metrics.public_def_count} "
                        f"public definitions (threshold: {30}). "
                        "A module with too many responsibilities violates the Single Responsibility Principle."
                    ),
                    severity=Severity.LOW,
                    category=FindingCategory.ARCHITECTURE,
                    confidence=ConfidenceLevel.MEDIUM,
                    location=Location(
                        file_path=file_path,
                        start_line=1,
                        end_line=1,
                    ),
                    rule_id="ARCH-GOD-001",
                    scanner=self.name,
                    fix_suggestion=(
                        f"Split '{mod_metrics.name}' into focused sub-modules, "
                        "each responsible for a single cohesive concern."
                    ),
                    tags=["god-module", "srp"],
                ))

            for cm in class_metrics_list:
                # God class
                if cm.is_god_class:
                    reason = []
                    if cm.public_method_count >= GOD_CLASS_METHOD_THRESHOLD:
                        reason.append(f"{cm.public_method_count} public methods (threshold: {GOD_CLASS_METHOD_THRESHOLD})")
                    if cm.instance_attr_count >= GOD_CLASS_ATTR_THRESHOLD:
                        reason.append(f"{cm.instance_attr_count} instance attributes (threshold: {GOD_CLASS_ATTR_THRESHOLD})")

                    findings.append(Finding(
                        id="ARCH-GOD-CLASS-001",
                        title=f"God class: {cm.name}",
                        description=(
                            f"Class '{cm.name}' has {', '.join(reason)}. "
                            "God classes know too much and do too much — they are the "
                            "anti-pattern most strongly correlated with high defect density."
                        ),
                        severity=Severity.MEDIUM,
                        category=FindingCategory.ARCHITECTURE,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(
                            file_path=file_path,
                            start_line=cm.start_line,
                            end_line=cm.end_line,
                            snippet=f"class {cm.name}",
                        ),
                        rule_id="ARCH-GOD-001",
                        scanner=self.name,
                        fix_suggestion=(
                            f"Decompose '{cm.name}' using the Extract Class refactoring. "
                            "Each extracted class should handle one cohesive concern."
                        ),
                        tags=["god-class", "srp"],
                        metadata={
                            "methods": cm.public_method_count,
                            "attributes": cm.instance_attr_count,
                        },
                    ))

                # SRP violation
                elif cm.has_srp_violation and not cm.is_god_class:
                    groups = ", ".join(cm.concern_groups[:8])
                    findings.append(Finding(
                        id="ARCH-SRP-001",
                        title=f"Possible SRP violation: {cm.name}",
                        description=(
                            f"Class '{cm.name}' appears to handle multiple concerns "
                            f"based on method naming groups: [{groups}]. "
                            "A class should have only one reason to change."
                        ),
                        severity=Severity.LOW,
                        category=FindingCategory.ARCHITECTURE,
                        confidence=ConfidenceLevel.LOW,
                        location=Location(
                            file_path=file_path,
                            start_line=cm.start_line,
                            end_line=cm.end_line,
                            snippet=f"class {cm.name}",
                        ),
                        rule_id="ARCH-SRP-001",
                        scanner=self.name,
                        fix_suggestion=(
                            f"Consider splitting '{cm.name}' along concern boundaries: "
                            f"{groups}. Each concern should be its own class."
                        ),
                        tags=["srp", "solid"],
                        metadata={"concern_groups": cm.concern_groups},
                    ))

        logger.info("architecture_scan_complete", findings=len(findings), cycles=len(cycles))
        return findings
