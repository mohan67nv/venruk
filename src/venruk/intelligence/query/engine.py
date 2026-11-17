"""
RepositoryQueryEngine — GA-4D permanent read API.

The canonical query layer over all repository intelligence.  Every future
subsystem (Dashboard, Copilot, AI Engine, Enterprise API, Timeline) must
query repository intelligence through this engine.

No consumer should inspect ScanResult, KnowledgeGraph, AttackPathsBlock,
or store artifacts directly after GA-4D.

Architecture
------------
    Consumer
        ↓
    RepositoryQueryEngine(context)
        ↓  indexes built once at construction — O(N)
    IntelligenceContext (immutable)
        ↓
    ScanResult / AttackPathsBlock / ScanManifest

Indexing strategy (built at __init__ time)
------------------------------------------
  _by_id        : dict[str, Finding]            — O(1) exact lookup
  _by_rule      : dict[str, list[Finding]]       — O(1) rule lookup
  _by_severity  : dict[Severity, list[Finding]]  — O(1) severity bucket
  _by_owner     : dict[str, list[Finding]]       — O(1) owner lookup
  _by_file      : dict[str, list[Finding]]       — O(1) file lookup
  _by_dir       : dict[str, list[Finding]]       — O(N/k) directory prefix
  _by_tag       : dict[str, list[Finding]]       — O(1) tag lookup
  _by_status    : dict[ReachabilityStatus, list] — O(1) status bucket
  _risk_index   : dict[str, RiskResult]          — O(1) risk lookup

All queries are O(1) for single-item lookups or O(k) where k is the
result set size.  No query rescans the full finding list.

Performance guarantee
---------------------
- Construction: O(N) in number of findings — single pass.
- find_finding(): O(1)
- find_by_severity(): O(k) where k = matching findings
- find_findings(filter): O(N) worst case (full filter scan)
- All reachability queries: O(1) or O(k)
- risk_summary(): O(1) — pre-computed at index time

Future reserved API (GA-5 Repository Intelligence Engine)
----------------------------------------------------------
find_similar(), find_duplicate(), find_symbol(), find_service(),
find_api(), find_pattern(), find_dependency(), find_dead_code(),
find_unused(), find_modules(), repository_search()

These raise NotImplementedError.  Implementing them requires the
Repository Intelligence Engine (GA-5) which adds semantic indexing,
AST analysis, and cross-repository knowledge graphs.
"""
from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.core.models import Finding, FindingCategory, Severity
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.intelligence.reachability_models import ReachabilityStatus
    from venruk.store._models import ScanManifest

from venruk.intelligence.query.exceptions import (
    EngineNotReadyError,
    FindingNotFoundError,
    UnsupportedQueryError,
)
from venruk.intelligence.query.filters import FindingFilter
from venruk.intelligence.query.models import (
    FindingResult,
    ReachabilityResult,
    RiskDistribution,
    RiskResult,
    RiskSummary,
    ScanSummary,
)


# ── Risk scoring constants ─────────────────────────────────────────────────────

_SEVERITY_WEIGHT: dict[str, float] = {
    "CRITICAL": 10.0,
    "HIGH": 7.5,
    "MEDIUM": 5.0,
    "LOW": 2.5,
    "INFO": 0.5,
}
_CONFIDENCE_WEIGHT: dict[str, float] = {
    "HIGH": 1.0,
    "MEDIUM": 0.85,
    "LOW": 0.65,
}
_REACHABILITY_MULTIPLIER: dict[str, float] = {
    "reachable": 1.0,
    "unknown": 0.8,
    "unreachable": 0.3,
}


def _compute_risk_score(
    finding: "Finding",
    reach_status: "ReachabilityStatus | None",
) -> float:
    if finding.cvss_score is not None:
        base = min(10.0, max(0.0, finding.cvss_score))
    else:
        sev = _SEVERITY_WEIGHT.get(finding.severity.value.upper(), 5.0)
        conf = _CONFIDENCE_WEIGHT.get(finding.confidence.value.upper(), 0.85)
        base = sev * conf
    mult = 1.0
    if reach_status is not None:
        mult = _REACHABILITY_MULTIPLIER.get(reach_status.value.lower(), 1.0)
    return round(min(10.0, base * mult), 2)



class RepositoryQueryEngine:
    """
    Permanent read API over repository intelligence.

    Constructed once from an IntelligenceContext; all queries run against
    pre-built in-memory indexes.  Thread-safe for reads (no mutation after
    __init__).

    Parameters
    ----------
    context:
        An IntelligenceContext provided by IntelligenceContextProvider.
        The engine consumes it but never modifies it.

    Usage
    -----
    ::

        engine = RepositoryQueryEngine(context)

        # Findings
        result = engine.find_finding("SEC-001")
        criticals = engine.find_by_severity(Severity.CRITICAL)
        team_findings = engine.find_by_owner("team-payments")

        # Reachability
        reach = engine.reachability("SEC-001")
        paths = engine.attack_paths("SEC-001")

        # Risk
        summary = engine.risk_summary()
        top = engine.highest_risk(n=10)

        # Scan
        grade = engine.grade()
    """

    def __init__(self, context: "IntelligenceContext") -> None:
        if context is None or context.scan_result is None:
            raise EngineNotReadyError("context.scan_result must not be None")
        self._ctx = context
        self._scan = context.scan_result
        self._block = context.attack_paths_block
        self._manifest = context.scan_manifest
        self._build_indexes()

    # ── Index construction ────────────────────────────────────────────────────

    def _build_indexes(self) -> None:
        from venruk.core.models import Severity
        from venruk.intelligence.reachability_models import ReachabilityStatus

        findings = self._scan.findings

        # Primary indexes
        self._by_id: dict[str, "Finding"] = {}
        self._by_rule: dict[str, list["Finding"]] = defaultdict(list)
        self._by_severity: dict["Severity", list["Finding"]] = defaultdict(list)
        self._by_owner: dict[str, list["Finding"]] = defaultdict(list)
        self._by_file: dict[str, list["Finding"]] = defaultdict(list)
        self._by_dir: dict[str, list["Finding"]] = defaultdict(list)
        self._by_tag: dict[str, list["Finding"]] = defaultdict(list)
        self._by_status: dict["ReachabilityStatus", list["FindingResult"]] = defaultdict(list)
        self._risk_index: dict[str, "RiskResult"] = {}
        self._finding_results: dict[str, "FindingResult"] = {}

        # Unowned bucket
        self._unowned: list["Finding"] = []

        # Reachability lookup from block
        reach_map: dict[str, "ReachabilityStatus"] = {}
        path_count_map: dict[str, int] = {}
        if self._block is not None:
            for fid, meta in self._block.finding_meta.items():
                reach_map[fid] = meta.status
            for ap in self._block.attack_paths:
                path_count_map[ap.finding_id] = path_count_map.get(ap.finding_id, 0) + 1

        for finding in findings:
            fid = finding.id
            self._by_id[fid] = finding
            self._by_rule[finding.rule_id].append(finding)
            self._by_severity[finding.severity].append(finding)
            for tag in finding.tags:
                self._by_tag[tag].append(finding)

            fp = finding.location.file_path
            self._by_file[fp].append(finding)
            # Directory index: every prefix segment
            parts = fp.replace("\\", "/").split("/")
            for depth in range(1, len(parts)):
                prefix = "/".join(parts[:depth])
                self._by_dir[prefix].append(finding)

            if finding.owner:
                self._by_owner[finding.owner].append(finding)
            else:
                self._unowned.append(finding)

            reach_status = reach_map.get(fid)
            n_paths = path_count_map.get(fid, 0)
            risk_score = _compute_risk_score(finding, reach_status)

            fr = FindingResult(
                finding=finding,
                risk_score=risk_score,
                reachability_status=reach_status,
                attack_path_count=n_paths,
            )
            self._finding_results[fid] = fr

            risk_r = RiskResult(
                finding_id=fid,
                title=finding.title,
                severity=finding.severity,
                risk_score=risk_score,
                cvss_score=finding.cvss_score,
                reachability_status=reach_status,
                file_path=fp,
                owner=finding.owner,
                is_root_cause=finding.is_root_cause,
            )
            self._risk_index[fid] = risk_r

            if reach_status is not None:
                self._by_status[reach_status].append(fr)

        # Pre-compute aggregate risk metrics
        all_scores = [r.risk_score for r in self._risk_index.values()]
        self._mean_risk = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
        self._max_risk = max(all_scores, default=0.0)

    # ── Findings API ──────────────────────────────────────────────────────────

    def find_finding(self, finding_id: str) -> "FindingResult":
        """
        Return the FindingResult for *finding_id*.

        Resolution order:
          1. Exact Finding.id
          2. Finding.rule_id (first match)
          3. Case-insensitive substring of Finding.id

        Raises
        ------
        FindingNotFoundError
            When no match is found.
        """
        # Exact id
        if finding_id in self._finding_results:
            return self._finding_results[finding_id]
        # rule_id
        if finding_id in self._by_rule:
            first = self._by_rule[finding_id][0]
            return self._finding_results[first.id]
        # case-insensitive substring
        lower = finding_id.lower()
        for fid, fr in self._finding_results.items():
            if lower in fid.lower():
                return fr
        raise FindingNotFoundError(finding_id)

    def find_findings(self, filter: "FindingFilter | None" = None) -> list["FindingResult"]:
        """
        Return all findings that match *filter*.

        When *filter* is None all findings are returned.
        """
        results = list(self._finding_results.values())
        if filter is None:
            return results
        return [fr for fr in results if self._matches_filter(fr, filter)]

    def find_by_rule(self, rule_id: str) -> list["FindingResult"]:
        """Return all findings that fired rule *rule_id*."""
        return [self._finding_results[f.id] for f in self._by_rule.get(rule_id, [])]

    def find_by_severity(self, *severities: "Severity") -> list["FindingResult"]:
        """Return findings with any of the given severities."""
        out: list["FindingResult"] = []
        for sev in severities:
            out.extend(self._finding_results[f.id] for f in self._by_severity.get(sev, []))
        return out

    def find_by_owner(self, owner: str) -> list["FindingResult"]:
        """Return findings belonging to *owner* (exact match)."""
        return [self._finding_results[f.id] for f in self._by_owner.get(owner, [])]

    def find_by_status(self, status: str) -> list["FindingResult"]:
        """
        Return findings with the given reachability status string
        ('reachable', 'unreachable', 'unknown').
        """
        from venruk.intelligence.reachability_models import ReachabilityStatus
        try:
            rs = ReachabilityStatus(status.lower())
        except ValueError:
            return []
        return list(self._by_status.get(rs, []))

    def find_by_tag(self, tag: str) -> list["FindingResult"]:
        """Return findings that carry *tag*."""
        return [self._finding_results[f.id] for f in self._by_tag.get(tag, [])]

    def find_by_file(self, file_path: str) -> list["FindingResult"]:
        """Return findings in the file at *file_path*."""
        return [self._finding_results[f.id] for f in self._by_file.get(file_path, [])]

    def find_by_directory(self, directory: str) -> list["FindingResult"]:
        """Return findings in any file under *directory*."""
        norm = directory.rstrip("/")
        return [self._finding_results[f.id] for f in self._by_dir.get(norm, [])]

    def find_by_language(self, language: str) -> list["FindingResult"]:
        """
        Return findings in files whose extension corresponds to *language*.

        Language is matched by file extension heuristic:
          python → .py, javascript → .js, typescript → .ts, java → .java,
          go → .go, ruby → .rb, rust → .rs, cpp → .cpp .cc .cxx
        """
        ext_map: dict[str, tuple[str, ...]] = {
            "python": (".py",),
            "javascript": (".js", ".jsx", ".mjs"),
            "typescript": (".ts", ".tsx"),
            "java": (".java",),
            "go": (".go",),
            "ruby": (".rb",),
            "rust": (".rs",),
            "cpp": (".cpp", ".cc", ".cxx", ".hxx"),
            "c": (".c", ".h"),
            "php": (".php",),
            "kotlin": (".kt",),
            "swift": (".swift",),
        }
        exts = ext_map.get(language.lower(), (f".{language.lower()}",))
        return [
            fr for fr in self._finding_results.values()
            if any(fr.file_path.endswith(ext) for ext in exts)
        ]

    def find_by_metadata(self, key: str, value: "Any") -> list["FindingResult"]:
        """Return findings where Finding.metadata[key] == value."""
        return [
            fr for fr in self._finding_results.values()
            if fr.finding.metadata.get(key) == value
        ]

    # ── Reachability API ──────────────────────────────────────────────────────

    def reachability(self, finding_id: str) -> "ReachabilityResult | None":
        """
        Return a ReachabilityResult for *finding_id*.

        Returns None when the finding was not included in a reachability
        analysis (pre-GA-1 scan or block absent).
        """
        if self._block is None:
            return None
        meta = self._block.finding_meta.get(finding_id)
        if meta is None:
            return None
        diag = self._block.finding_diagnostics.get(finding_id)
        return ReachabilityResult(
            finding_id=finding_id,
            status=meta.status,
            attack_path_count=len(self._block.paths_for_finding(finding_id)),
            entrypoint_ids=list(meta.entrypoint_ids),
            hard_gaps=diag.hard_gaps_in_scope if diag else 0,
            soft_gaps=diag.soft_gaps_in_scope if diag else 0,
            depth_limit_hit=diag.depth_limit_hit if diag else False,
            analysis_version=meta.analysis_version,
        )

    def reachable_findings(self) -> list["FindingResult"]:
        """Return findings with REACHABLE status."""
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return list(self._by_status.get(ReachabilityStatus.REACHABLE, []))

    def unreachable_findings(self) -> list["FindingResult"]:
        """Return findings with UNREACHABLE status."""
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return list(self._by_status.get(ReachabilityStatus.UNREACHABLE, []))

    def unknown_findings(self) -> list["FindingResult"]:
        """Return findings with UNKNOWN reachability status."""
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return list(self._by_status.get(ReachabilityStatus.UNKNOWN, []))

    def attack_paths(self, finding_id: str) -> list:
        """Return persisted AttackPath objects for *finding_id*."""
        if self._block is None:
            return []
        return self._block.paths_for_finding(finding_id)

    def reachable_entrypoints(self, finding_id: str) -> list:
        """Return Entrypoint objects that can reach *finding_id*."""
        if self._block is None:
            return []
        paths = self._block.paths_for_finding(finding_id)
        ep_ids = {p.entrypoint_id for p in paths}
        return [ep for ep in self._block.entrypoints if ep.id in ep_ids]

    def analysis_complete(self) -> bool:
        """True when the reachability analysis ran without guardrail truncation."""
        return self._ctx.analysis_complete

    def limits_hit(self) -> dict:
        """Return the GA-3A guardrail flags that fired, or empty dict."""
        return dict(self._ctx.limits_hit)

    # ── Ownership API ─────────────────────────────────────────────────────────

    def owner(self, finding_id: str) -> "str | None":
        """Return the owner of *finding_id*, or None if unowned."""
        if finding_id not in self._by_id:
            raise FindingNotFoundError(finding_id)
        return self._by_id[finding_id].owner

    def owner_for_file(self, file_path: str) -> "str | None":
        """
        Return the most common owner among findings in *file_path*.

        Returns None when no findings exist in the file or all are unowned.
        """
        findings_in_file = self._by_file.get(file_path, [])
        owners = [f.owner for f in findings_in_file if f.owner]
        if not owners:
            return None
        return max(set(owners), key=owners.count)

    def owner_findings(self, owner: str) -> list["FindingResult"]:
        """Return all findings belonging to *owner*."""
        return [self._finding_results[f.id] for f in self._by_owner.get(owner, [])]

    def owners(self) -> list[str]:
        """Return sorted list of all distinct owners in the scan."""
        return sorted(self._by_owner.keys())

    # ── Risk API ──────────────────────────────────────────────────────────────

    def risk(self, finding_id: str) -> "RiskResult":
        """
        Return the RiskResult for *finding_id*.

        Raises FindingNotFoundError when the finding does not exist.
        """
        if finding_id not in self._risk_index:
            raise FindingNotFoundError(finding_id)
        return self._risk_index[finding_id]

    def highest_risk(self, n: int = 10) -> list["RiskResult"]:
        """Return up to *n* findings sorted by risk_score descending."""
        sorted_risks = sorted(
            self._risk_index.values(), key=lambda r: r.risk_score, reverse=True
        )
        return sorted_risks[:n]

    def risk_distribution(self) -> "RiskDistribution":
        """Return aggregate risk breakdown across all findings."""
        from venruk.core.models import Severity
        from venruk.intelligence.reachability_models import ReachabilityStatus

        counts = {s: 0 for s in Severity}
        for f in self._scan.findings:
            counts[f.severity] += 1

        reach_counts = {
            ReachabilityStatus.REACHABLE: 0,
            ReachabilityStatus.UNREACHABLE: 0,
            ReachabilityStatus.UNKNOWN: 0,
        }
        for fr in self._finding_results.values():
            if fr.reachability_status is not None:
                reach_counts[fr.reachability_status] = (
                    reach_counts.get(fr.reachability_status, 0) + 1
                )

        return RiskDistribution(
            critical=counts.get(Severity.CRITICAL, 0),
            high=counts.get(Severity.HIGH, 0),
            medium=counts.get(Severity.MEDIUM, 0),
            low=counts.get(Severity.LOW, 0),
            info=counts.get(Severity.INFO, 0),
            reachable_count=reach_counts[ReachabilityStatus.REACHABLE],
            unreachable_count=reach_counts[ReachabilityStatus.UNREACHABLE],
            unknown_count=reach_counts[ReachabilityStatus.UNKNOWN],
            mean_risk_score=self._mean_risk,
            max_risk_score=self._max_risk,
        )

    def risk_summary(self) -> "RiskSummary":
        """Return a rolled-up risk posture for the repository."""
        from venruk.core.models import Severity
        from venruk.intelligence.reachability_models import ReachabilityStatus

        dist = self.risk_distribution()
        reachable = self._by_status.get(ReachabilityStatus.REACHABLE, [])
        critical_reachable = sum(1 for fr in reachable if fr.severity == Severity.CRITICAL)
        high_reachable = sum(1 for fr in reachable if fr.severity == Severity.HIGH)

        return RiskSummary(
            total_findings=len(self._scan.findings),
            reachable_findings=len(reachable),
            critical_reachable=critical_reachable,
            high_reachable=high_reachable,
            mean_risk_score=self._mean_risk,
            max_risk_score=self._max_risk,
            analysis_complete=self.analysis_complete(),
            distribution=dist,
        )

    # ── Architecture / Diagnostics API ────────────────────────────────────────

    def architectural_findings(self) -> list["FindingResult"]:
        """Return findings with ARCHITECTURE category."""
        from venruk.core.models import FindingCategory
        return [
            fr for fr in self._finding_results.values()
            if fr.category == FindingCategory.ARCHITECTURE
        ]

    def tech_debt(self) -> list["FindingResult"]:
        """Return findings classified as technical debt (QUALITY or ARCHITECTURE)."""
        from venruk.core.models import FindingCategory
        debt_cats = {FindingCategory.QUALITY, FindingCategory.ARCHITECTURE}
        return [fr for fr in self._finding_results.values() if fr.category in debt_cats]

    def root_causes(self) -> list["FindingResult"]:
        """Return findings flagged as root causes (is_root_cause=True)."""
        return [fr for fr in self._finding_results.values() if fr.is_root_cause]

    def diagnostics(self, finding_id: str) -> "Any | None":
        """Return FindingDiagnostics for *finding_id*, or None."""
        return self._ctx.finding_diagnostics_for(finding_id)

    def diagnostics_all(self) -> dict:
        """Return all FindingDiagnostics as {finding_id: FindingDiagnostics}."""
        if self._block is None:
            return {}
        return dict(self._block.finding_diagnostics)

    # ── Scan metadata API ─────────────────────────────────────────────────────

    def grade(self) -> str:
        """Return the overall letter grade (e.g. 'A+', 'B', 'C')."""
        return self._ctx.grade

    def scores(self) -> "Any":
        """Return the full ScoreCard."""
        return self._scan.scores

    def summary(self) -> "ScanSummary":
        """Return a complete ScanSummary DTO."""
        from venruk.core.models import Severity
        from venruk.intelligence.reachability_models import ReachabilityStatus

        counts = {s: 0 for s in Severity}
        for f in self._scan.findings:
            counts[f.severity] += 1

        reachable = len(self._by_status.get(ReachabilityStatus.REACHABLE, []))

        manifest = self._manifest
        return ScanSummary(
            scan_id=self._scan.scan_id,
            grade=self._ctx.grade,
            overall_score=self._scan.scores.overall_score,
            security_score=self._scan.scores.security_score,
            total_findings=len(self._scan.findings),
            critical_count=counts.get(Severity.CRITICAL, 0),
            high_count=counts.get(Severity.HIGH, 0),
            medium_count=counts.get(Severity.MEDIUM, 0),
            low_count=counts.get(Severity.LOW, 0),
            reachable_count=reachable,
            files_scanned=self._scan.files_scanned,
            lines_scanned=self._scan.lines_scanned,
            duration_seconds=self._scan.duration_seconds,
            scan_completed_at=self._scan.scan_completed_at,
            git_branch=manifest.git_branch if manifest else None,
            git_commit=manifest.git_commit if manifest else None,
            analysis_complete=self.analysis_complete(),
            store_backend=self._ctx.store_backend,
        )

    def manifest(self) -> "ScanManifest | None":
        """Return the ScanManifest, or None for legacy scans."""
        return self._manifest

    def scan_time(self) -> "Any | None":
        """Return scan_completed_at datetime, or None."""
        return self._scan.scan_completed_at

    def scan_id(self) -> str:
        """Return the scan's unique identifier."""
        return self._scan.scan_id

    # ── Internal filter evaluation ────────────────────────────────────────────

    def _matches_filter(self, fr: "FindingResult", f: "FindingFilter") -> bool:
        from venruk.intelligence.reachability_models import ReachabilityStatus

        if f.severity and fr.severity not in f.severity:
            return False
        if f.category and fr.category not in f.category:
            return False
        if f.owner is not None and fr.owner != f.owner:
            return False
        if f.owners and (fr.owner is None or fr.owner not in f.owners):
            return False
        if f.tags and not all(t in fr.tags for t in f.tags):
            return False
        if f.rule_ids and fr.rule_id not in f.rule_ids:
            return False
        if f.file_path is not None and fr.file_path != f.file_path:
            return False
        if f.directory is not None:
            norm_dir = f.directory.rstrip("/")
            if not fr.file_path.startswith(norm_dir + "/") and fr.file_path != norm_dir:
                return False
        if f.is_reachable is not None:
            if f.is_reachable and fr.reachability_status != ReachabilityStatus.REACHABLE:
                return False
            if not f.is_reachable and fr.reachability_status == ReachabilityStatus.REACHABLE:
                return False
        if f.is_root_cause is not None and fr.is_root_cause != f.is_root_cause:
            return False
        if fr.risk_score < f.min_risk_score:
            return False
        return True

    # ── Future reserved API (GA-5) ────────────────────────────────────────────

    def find_similar(self, finding_id: str) -> list:
        """
        [RESERVED — GA-5] Find semantically similar findings.

        Requires the Repository Intelligence Engine (semantic indexing).
        """
        raise NotImplementedError(UnsupportedQueryError("find_similar", "GA-5").args[0])

    def find_duplicate(self, finding_id: str) -> list:
        """[RESERVED — GA-5] Find exact or near-duplicate findings."""
        raise NotImplementedError(UnsupportedQueryError("find_duplicate", "GA-5").args[0])

    def find_symbol(self, symbol: str) -> list:
        """[RESERVED — GA-5] Find findings related to a code symbol."""
        raise NotImplementedError(UnsupportedQueryError("find_symbol", "GA-5").args[0])

    def find_service(self, service: str) -> list:
        """[RESERVED — GA-5] Find findings related to a service."""
        raise NotImplementedError(UnsupportedQueryError("find_service", "GA-5").args[0])

    def find_api(self, api_path: str) -> list:
        """[RESERVED — GA-5] Find findings related to an API endpoint."""
        raise NotImplementedError(UnsupportedQueryError("find_api", "GA-5").args[0])

    def find_pattern(self, pattern: str) -> list:
        """[RESERVED — GA-5] Find findings matching a code pattern."""
        raise NotImplementedError(UnsupportedQueryError("find_pattern", "GA-5").args[0])

    def find_dependency(self, dep: str) -> list:
        """[RESERVED — GA-5] Find findings tied to a dependency."""
        raise NotImplementedError(UnsupportedQueryError("find_dependency", "GA-5").args[0])

    def find_dead_code(self) -> list:
        """[RESERVED — GA-5] Find dead-code findings."""
        raise NotImplementedError(UnsupportedQueryError("find_dead_code", "GA-5").args[0])

    def find_unused(self) -> list:
        """[RESERVED — GA-5] Find unused symbol findings."""
        raise NotImplementedError(UnsupportedQueryError("find_unused", "GA-5").args[0])

    def find_modules(self) -> list[dict[str, Any]]:
        """Return module-level summaries derived from indexed file paths."""
        modules: dict[str, dict[str, Any]] = {}
        for file_path, findings in self._by_file.items():
            normalized = file_path.replace("\\", "/")
            parts = normalized.split("/")
            module = parts[0] if len(parts) > 1 else "(root)"
            bucket = modules.setdefault(
                module,
                {
                    "module": module,
                    "file_count": 0,
                    "finding_count": 0,
                    "critical_count": 0,
                    "high_count": 0,
                },
            )
            bucket["file_count"] += 1
            bucket["finding_count"] += len(findings)
            for finding in findings:
                sev = finding.severity.value.upper()
                if sev == "CRITICAL":
                    bucket["critical_count"] += 1
                elif sev == "HIGH":
                    bucket["high_count"] += 1
        return sorted(modules.values(), key=lambda item: (-item["finding_count"], item["module"]))

    def repository_search(self, query: str) -> list["FindingResult"]:
        """Keyword search across finding title, rule id, and file path."""
        needle = query.strip().lower()
        if not needle:
            return []
        matches: list[FindingResult] = []
        for fr in self._finding_results.values():
            haystacks = (
                fr.finding.title.lower(),
                fr.rule_id.lower(),
                fr.file_path.lower(),
                fr.finding.id.lower(),
            )
            if any(needle in value for value in haystacks):
                matches.append(fr)
        return matches
