"""
RepositoryDNACapability — GA-5C.

The Repository DNA Engine.  Produces a RepositoryDNA profile — the
canonical repository identity consumed by all future Engineering
Intelligence capabilities.

Platform invariant enforced
----------------------------
"No intelligence engine is allowed to perform repository traversal
if the Repository Query Engine already exposes the required knowledge."

This capability never:
- accesses the filesystem
- parses AST
- traverses the code graph
- makes network calls
- copies Finding objects

All analysis is O(N) over knowledge.all_findings() using dict/Counter ops.

DNA dimensions computed
-----------------------
1. Language detection      — file extensions in finding.file_path
2. Framework indicators    — path segment patterns (O(N))
3. Repository size         — counts from indexed data
4. Module structure        — top-level directories from file paths
5. Ownership distribution  — finding.owner Counter
6. Architectural style     — directory name patterns
7. Testing maturity        — fraction of findings in test files
8. Security maturity       — fraction of security-category findings
9. Documentation maturity  — fraction of doc-path findings
10. AI usage indicators    — ai/llm/prompt path patterns
11. Dependency patterns    — dependency path patterns
12. Repository health      — composite weighted score (0.0-10.0)

Every dimension is backed by DNACharacteristic + DNAEvidence.

Performance Review
------------------
Time:   O(N) — single pass over findings; O(D) characteristic construction.
Memory: O(F) counters + O(D) characteristics. No Finding copies.
Disk:   0 reads, 0 writes.
CPU:    string operations, Counter, dict. No regex in hot path.
"""
from __future__ import annotations

import time
from collections import Counter
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.dna import (
    ArchitecturalStyleCandidate,
    DNACharacteristic,
    DNAConfidence,
    DNAEvidence,
    MaturityScore,
    OwnershipShare,
    RepositoryDNA,
    RepositorySizeProfile,
)
from venruk.intelligence.repository.models import (
    ObservationKind,
    RepositoryObservation,
)

if TYPE_CHECKING:
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge


# ── Language map: extension -> canonical name ──────────────────────────────────
_EXT_LANGUAGE: dict[str, str] = {
    ".py": "python", ".pyw": "python",
    ".ts": "typescript", ".tsx": "typescript",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".kt": "kotlin", ".kts": "kotlin",
    ".swift": "swift",
    ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".c++": "cpp",
    ".c": "c", ".h": "c",
    ".scala": "scala",
    ".ex": "elixir", ".exs": "elixir",
    ".hs": "haskell",
    ".clj": "clojure",
    ".tf": "terraform",
    ".yaml": "yaml", ".yml": "yaml",
    ".json": "json",
    ".sh": "shell", ".bash": "shell",
    ".sql": "sql",
    ".md": "markdown", ".rst": "restructuredtext",
}

# Framework/library indicators: path substring -> framework name
_FRAMEWORK_PATTERNS: dict[str, str] = {
    "django": "django", "flask": "flask", "fastapi": "fastapi",
    "starlette": "starlette", "tornado": "tornado", "aiohttp": "aiohttp",
    "react": "react", "angular": "angular", "vue": "vue", "svelte": "svelte",
    "next": "nextjs", "nuxt": "nuxtjs",
    "spring": "spring", "hibernate": "hibernate",
    "rails": "rails", "sinatra": "sinatra",
    "express": "expressjs", "nestjs": "nestjs", "koa": "koa",
    "pytest": "pytest", "jest": "jest", "rspec": "rspec",
    "celery": "celery", "kafka": "kafka", "rabbitmq": "rabbitmq",
    "sqlalchemy": "sqlalchemy", "prisma": "prisma",
    "alembic": "alembic", "flyway": "flyway",
    "docker": "docker", "kubernetes": "kubernetes", "k8s": "k8s",
}

# Architecture style detection: path patterns -> style
_ARCH_PATTERNS: dict[str, list[str]] = {
    "mvc": ["controller", "controllers", "view", "views", "model", "models"],
    "layered": ["api", "service", "services", "repository", "repositories",
                "repo", "data", "domain", "presentation"],
    "hexagonal": ["domain", "adapter", "adapters", "port", "ports",
                  "infrastructure", "application"],
    "microservices": ["gateway", "sidecar", "service", "services"],
    "event_driven": ["event", "events", "handler", "handlers",
                     "publisher", "subscriber", "consumer", "producer"],
}

# Test file indicators
_TEST_PATTERNS: tuple[str, ...] = (
    "/test/", "/tests/", "/spec/", "test_", "_test", ".test.", ".spec.",
    "/__tests__/",
)

# Security finding rule prefixes/substrings
_SECURITY_RULE_PATTERNS: tuple[str, ...] = (
    "security", "sql_injection", "xss", "csrf", "injection",
    "auth", "crypto", "cipher", "hash", "secret", "token",
    "sanitize", "validate", "escape", "overflow", "traversal",
)

# Documentation path indicators
_DOC_PATTERNS: tuple[str, ...] = (
    "/docs/", "/doc/", "/documentation/", "readme", ".md",
    "changelog", "contributing", "license",
)

# AI/LLM usage indicators
_AI_PATTERNS: tuple[str, ...] = (
    "ai/", "/ai/", "llm", "openai", "anthropic", "claude", "gpt",
    "langchain", "llamaindex", "copilot", "prompt", "embedding",
    "vector", "rag/", "/rag/",
)

# Dependency management indicators
_DEP_PATTERNS: tuple[str, ...] = (
    "requirements", "package.json", "pom.xml", "build.gradle",
    "cargo.toml", "go.mod", "gemfile", "composer.json",
    "pyproject.toml", "setup.py", "pipfile",
)


def _char_id(scan_id: str, dimension: str) -> str:
    return f"dna.{abs(hash(scan_id + dimension)) % 10**10}"


class RepositoryDNACapability(RepositoryCapability):
    """
    Repository DNA Engine.

    Produces a RepositoryDNA profile — the canonical repository identity.
    All analysis is O(N) over indexed finding data.  No traversal. No I/O.
    """

    capability_id: str = "capability.repository_dna"
    description: str = (
        "Repository DNA Engine. Produces the canonical repository profile: "
        "languages, frameworks, architectural style, maturity scores, "
        "ownership distribution, health score. "
        "O(N) over indexed findings. No filesystem access."
    )
    version: str = "1.0.0"
    requires_findings: bool = True
    requires_attack_paths: bool = False

    # DNA version — bump when computation logic changes
    DNA_VERSION: str = "dna/1.0"

    def run(
        self, knowledge: "RepositoryKnowledge"
    ) -> list:
        """
        Generate RepositoryDNA and emit observations.

        Returns a single RepositoryObservation wrapping the DNA profile
        in its metadata.  Future consumers retrieve DNA via:
            obs.metadata["repository_dna"]

        Complexity: O(N) over findings. O(D) for D=12 characteristics.
        """
        start = time.monotonic()
        findings = knowledge.all_findings()
        if not findings:
            return []

        total = len(findings)
        dna = self._compute_dna(knowledge.scan_id, findings, total)
        duration_ms = (time.monotonic() - start) * 1000.0

        avg_confidence = (
            sum(c.confidence.score for c in dna.characteristics) / len(dna.characteristics)
            if dna.characteristics else 0.0
        )

        obs = RepositoryObservation(
            observation_id=f"dna.obs.{abs(hash(knowledge.scan_id)) % 10**10}",
            capability_id=self.capability_id,
            kind=ObservationKind.KNOWLEDGE,
            title=f"Repository DNA: {knowledge.scan_id[:16]}",
            description=(
                f"Repository profile generated. "
                f"Languages: {', '.join(dna.detected_languages[:3]) or 'unknown'}. "
                f"Style: {dna.primary_architectural_style or 'unknown'}. "
                f"Health: {dna.repository_health_score:.1f}/10.0 (Grade {dna.health_grade()}). "
                f"Testing: {dna.testing_maturity.level}, "
                f"Security: {dna.security_maturity.level}, "
                f"Docs: {dna.documentation_maturity.level}."
            ),
            severity="info",
            confidence=avg_confidence,
            metadata={
                "repository_dna": dna,
                "dna_version": self.DNA_VERSION,
                "dna_generation_time_ms": round(duration_ms, 2),
                "dna_characteristics_count": len(dna.characteristics),
                "dna_confidence_score": round(avg_confidence, 3),
            },
        )
        return [obs]

    def _compute_dna(
        self, scan_id: str, findings: list, total: int
    ) -> RepositoryDNA:
        """Compute all DNA dimensions. O(N) total."""
        characteristics: list[DNACharacteristic] = []

        # ── Language detection ────────────────────────────────────────────────
        lang_counts: Counter[str] = Counter()
        for fr in findings:
            fp = fr.file_path.lower()
            ext = "." + fp.rsplit(".", 1)[-1] if "." in fp.rsplit("/", 1)[-1] else ""
            lang = _EXT_LANGUAGE.get(ext)
            if lang:
                lang_counts[lang] += 1

        detected_languages = tuple(
            lang for lang, _ in lang_counts.most_common(10)
        )
        lang_evidence = tuple(
            DNAEvidence("file_extension", f".{lang}", count=cnt, confidence=1.0)
            for lang, cnt in lang_counts.most_common(5)
        )
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "detected_languages"),
            dimension="detected_languages",
            name="Detected Languages",
            value=detected_languages,
            confidence=DNAConfidence.from_score(
                min(1.0, len(lang_counts) / 3.0) if lang_counts else 0.0,
                evidence_count=len(lang_evidence),
            ),
            evidence=lang_evidence,
            metadata={"language_counts": dict(lang_counts.most_common(10))},
        ))

        # ── Framework detection ────────────────────────────────────────────────
        framework_counts: Counter[str] = Counter()
        for fr in findings:
            fp_lower = fr.file_path.lower().replace("\\", "/")
            for pattern, framework in _FRAMEWORK_PATTERNS.items():
                if pattern in fp_lower:
                    framework_counts[framework] += 1
                    break
        framework_indicators = tuple(
            fw for fw, _ in framework_counts.most_common(8)
        )
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "framework_indicators"),
            dimension="framework_indicators",
            name="Framework Indicators",
            value=framework_indicators,
            confidence=DNAConfidence.from_score(
                min(1.0, len(framework_counts) / 2.0) if framework_counts else 0.0,
                evidence_count=sum(framework_counts.values()),
                notes="Detected from file path patterns only.",
            ),
            evidence=tuple(
                DNAEvidence("path_pattern", fw, count=cnt)
                for fw, cnt in framework_counts.most_common(5)
            ),
        ))

        # ── Repository size ────────────────────────────────────────────────────
        file_set: set[str] = set()
        rule_set: set[str] = set()
        owner_set: set[str] = set()
        top_dirs: set[str] = set()
        for fr in findings:
            fp = fr.file_path.replace("\\", "/")
            file_set.add(fp)
            rule_set.add(fr.rule_id)
            if fr.owner:
                owner_set.add(fr.owner)
            parts = fp.lstrip("/").split("/")
            if len(parts) >= 2:
                top_dirs.add(parts[0])

        size = RepositorySizeProfile(
            total_findings=total,
            distinct_files=len(file_set),
            distinct_rules=len(rule_set),
            distinct_owners=len(owner_set),
            top_level_modules=len(top_dirs),
        )
        module_count = len(top_dirs)
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "repository_size"),
            dimension="repository_size",
            name="Repository Size",
            value={"files": len(file_set), "rules": len(rule_set), "owners": len(owner_set)},
            confidence=DNAConfidence.from_score(1.0, evidence_count=total),
            evidence=(
                DNAEvidence("finding_count", "total_findings", count=total),
                DNAEvidence("file_count", "distinct_files", count=len(file_set)),
            ),
        ))

        # ── Ownership distribution ─────────────────────────────────────────────
        owner_counts: Counter[str] = Counter(
            fr.owner for fr in findings if fr.owner
        )
        ownership_distribution = tuple(
            OwnershipShare(
                owner=owner,
                finding_count=cnt,
                fraction=cnt / total,
            )
            for owner, cnt in owner_counts.most_common(10)
        )
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "ownership_distribution"),
            dimension="ownership_distribution",
            name="Ownership Distribution",
            value={"distinct_owners": len(owner_counts), "assigned_fraction": sum(owner_counts.values()) / total},
            confidence=DNAConfidence.from_score(
                min(1.0, len(owner_counts) / max(1, module_count)),
                evidence_count=sum(owner_counts.values()),
            ),
            evidence=tuple(
                DNAEvidence("owner_assignment", o, count=c)
                for o, c in owner_counts.most_common(5)
            ),
        ))

        # ── Architectural style ────────────────────────────────────────────────
        style_scores: dict[str, int] = {s: 0 for s in _ARCH_PATTERNS}
        for fr in findings:
            fp_lower = fr.file_path.lower().replace("\\", "/")
            for style, patterns in _ARCH_PATTERNS.items():
                for pat in patterns:
                    if f"/{pat}/" in fp_lower or fp_lower.startswith(pat + "/"):
                        style_scores[style] += 1
                        break

        arch_candidates = sorted(
            [
                ArchitecturalStyleCandidate(
                    style=style,
                    confidence=min(1.0, cnt / max(1, total) * 10),
                    evidence_paths=(),
                )
                for style, cnt in style_scores.items()
                if cnt > 0
            ],
            key=lambda c: -c.confidence,
        )
        architectural_style_candidates = tuple(arch_candidates[:5])
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "architectural_style"),
            dimension="architectural_style",
            name="Architectural Style",
            value=architectural_style_candidates[0].style if architectural_style_candidates else "unknown",
            confidence=DNAConfidence.from_score(
                architectural_style_candidates[0].confidence
                if architectural_style_candidates else 0.0,
                evidence_count=sum(style_scores.values()),
                notes="Detected from directory name patterns in file paths.",
            ),
            evidence=tuple(
                DNAEvidence("path_pattern", style, count=cnt)
                for style, cnt in style_scores.items() if cnt > 0
            )[:5],
        ))

        # ── Testing maturity ───────────────────────────────────────────────────
        test_count = sum(
            1 for fr in findings
            if any(p in fr.file_path.lower() for p in _TEST_PATTERNS)
        )
        testing_maturity = MaturityScore.from_fraction(test_count / total, evidence_count=test_count)
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "testing_maturity"),
            dimension="testing_maturity",
            name="Testing Maturity",
            value=testing_maturity.score,
            confidence=DNAConfidence.from_score(
                testing_maturity.confidence,
                evidence_count=test_count,
            ),
            evidence=(DNAEvidence("path_pattern", "test_files", count=test_count, confidence=1.0),),
        ))

        # ── Security maturity ──────────────────────────────────────────────────
        security_count = sum(
            1 for fr in findings
            if any(p in fr.rule_id.lower() for p in _SECURITY_RULE_PATTERNS)
        )
        # Paradox: more security findings = lower maturity (more vulnerabilities)
        # We invert: fraction present but LOW is worse than none *only if total is high*.
        # Use: if security findings exist -> team is aware of security (moderate maturity)
        # vs. if 0 -> unknown/no scanning.
        sec_fraction = security_count / total
        if sec_fraction >= 0.20:
            sec_score = 0.3   # high density = many issues = low maturity
        elif sec_fraction >= 0.05:
            sec_score = 0.6   # moderate density = some awareness
        elif security_count > 0:
            sec_score = 0.8   # few security findings = high maturity
        else:
            sec_score = 0.0   # no data
        security_maturity = MaturityScore(
            score=sec_score,
            level="high" if sec_score >= 0.6 else ("moderate" if sec_score >= 0.4 else
                   ("minimal" if sec_score > 0 else "none")),
            evidence_count=security_count,
        )
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "security_maturity"),
            dimension="security_maturity",
            name="Security Maturity",
            value=security_maturity.score,
            confidence=DNAConfidence.from_score(
                min(1.0, security_count / max(1, total / 10)),
                evidence_count=security_count,
                notes="Fewer security findings indicates higher maturity.",
            ),
            evidence=(DNAEvidence("rule_category", "security_findings", count=security_count),),
        ))

        # ── Documentation maturity ─────────────────────────────────────────────
        doc_count = sum(
            1 for fr in findings
            if any(p in fr.file_path.lower() for p in _DOC_PATTERNS)
        )
        documentation_maturity = MaturityScore.from_fraction(doc_count / total, evidence_count=doc_count)
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "documentation_maturity"),
            dimension="documentation_maturity",
            name="Documentation Maturity",
            value=documentation_maturity.score,
            confidence=DNAConfidence.from_score(
                documentation_maturity.confidence, evidence_count=doc_count
            ),
            evidence=(DNAEvidence("path_pattern", "doc_files", count=doc_count),),
        ))

        # ── AI usage indicators ────────────────────────────────────────────────
        ai_found: set[str] = set()
        for fr in findings:
            fp_lower = fr.file_path.lower()
            for pattern in _AI_PATTERNS:
                if pattern in fp_lower:
                    ai_found.add(pattern.strip("/"))
        ai_usage_indicators = tuple(sorted(ai_found))
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "ai_usage"),
            dimension="ai_usage",
            name="AI Usage Indicators",
            value=ai_usage_indicators,
            confidence=DNAConfidence.from_score(
                min(1.0, len(ai_found) / 3.0) if ai_found else 0.0,
                evidence_count=len(ai_found),
            ),
            evidence=tuple(DNAEvidence("path_pattern", p, count=1) for p in sorted(ai_found)[:5]),
        ))

        # ── Dependency characteristics ────────────────────────────────────────
        dep_found: set[str] = set()
        for fr in findings:
            fp_lower = fr.file_path.lower()
            for pattern in _DEP_PATTERNS:
                if pattern in fp_lower:
                    dep_found.add(pattern)
        dependency_characteristics = tuple(sorted(dep_found))
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "dependency_characteristics"),
            dimension="dependency_characteristics",
            name="Dependency Characteristics",
            value=dependency_characteristics,
            confidence=DNAConfidence.from_score(
                min(1.0, len(dep_found) / 2.0) if dep_found else 0.0,
                evidence_count=len(dep_found),
            ),
            evidence=tuple(DNAEvidence("path_pattern", p, count=1) for p in sorted(dep_found)[:5]),
        ))

        # ── Repository health score (0.0-10.0) ────────────────────────────────
        # Weights: testing 20%, security 30%, docs 10%, owner diversity 20%, density 20%
        owner_diversity = min(1.0, len(owner_counts) / max(1, module_count)) if module_count else 0.0
        finding_density_score = max(0.0, 1.0 - total / 1000.0)  # penalize >1000 findings
        health_raw = (
            testing_maturity.score * 0.20 +
            security_maturity.score * 0.30 +
            documentation_maturity.score * 0.10 +
            owner_diversity * 0.20 +
            finding_density_score * 0.20
        )
        health_score = round(min(10.0, health_raw * 10.0), 2)
        characteristics.append(DNACharacteristic(
            characteristic_id=_char_id(scan_id, "repository_health"),
            dimension="repository_health",
            name="Repository Health Score",
            value=health_score,
            confidence=DNAConfidence.from_score(0.9, evidence_count=total,
                notes="Weighted composite: testing 20%, security 30%, docs 10%, owners 20%, density 20%."),
            evidence=(
                DNAEvidence("composite", "health_formula", count=total, confidence=1.0),
            ),
        ))

        return RepositoryDNA(
            scan_id=scan_id,
            detected_languages=detected_languages,
            framework_indicators=framework_indicators,
            size=size,
            module_count=module_count,
            ownership_distribution=ownership_distribution,
            architectural_style_candidates=architectural_style_candidates,
            testing_maturity=testing_maturity,
            security_maturity=security_maturity,
            documentation_maturity=documentation_maturity,
            ai_usage_indicators=ai_usage_indicators,
            dependency_characteristics=dependency_characteristics,
            repository_health_score=health_score,
            characteristics=tuple(characteristics),
            dna_version=self.DNA_VERSION,
            produced_at=datetime.now(UTC),
        )
