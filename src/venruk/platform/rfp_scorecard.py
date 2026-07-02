"""P6-14 — procurement RFP scorecard automation vs retired specialist stack."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

RFP_TARGET_PCT = 95.0

# North-star retired stack fragments (PHASE6 blueprint G6).
RETIRED_STACK_TOOLS = (
    "SonarQube",
    "Sourcegraph",
    "Backstage",
    "LinearB",
    "CodeRabbit",
    "Vanta",
)


@dataclass(frozen=True)
class RfpCategoryScore:
    category_id: str
    label: str
    retired_tool: str
    weight: float
    score_pct: float
    venruk_capability: str
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "category_id": self.category_id,
            "label": self.label,
            "retired_tool": self.retired_tool,
            "weight": self.weight,
            "score_pct": self.score_pct,
            "venruk_capability": self.venruk_capability,
            "evidence": self.evidence,
        }


def _score(*checks: bool) -> float:
    if not checks:
        return 0.0
    return round(sum(1 for item in checks if item) / len(checks) * 100.0, 1)


def compute_rfp_scorecard(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Score Venruk vs retired stack for procurement RFP automation."""
    root = Path(repo_root or ".")
    docs = root / "docs"
    src = root / "src" / "venruk"

    categories: list[RfpCategoryScore] = [
        RfpCategoryScore(
            category_id="quality_security",
            label="Unified quality + security scanning",
            retired_tool="SonarQube",
            weight=0.20,
            score_pct=_score(
                (src / "scanners").is_dir(),
                (docs / "enterprise" / "sales" / "COMPOSE_NOT_REPLACE.md").is_file(),
                (docs / "architecture" / "03-integration" / "phase6" / "P6-2_EVIDENCE.md").is_file(),
            ),
            venruk_capability="Native scanners + OSS composition + PR intelligence gate",
            evidence="P6-2 incremental scan + compose-not-replace",
        ),
        RfpCategoryScore(
            category_id="code_search",
            label="Repository intelligence + search",
            retired_tool="Sourcegraph",
            weight=0.15,
            score_pct=_score(
                (src / "intelligence" / "repository").is_dir(),
                (src / "search").is_dir(),
            ),
            venruk_capability="Repository intelligence domain + search foundation",
            evidence="Y34 repository domain (Enterprise tier)",
        ),
        RfpCategoryScore(
            category_id="developer_portal",
            label="Developer portal + scorecards",
            retired_tool="Backstage",
            weight=0.15,
            score_pct=_score(
                (src / "ecosystem" / "registry.py").is_file(),
                (docs / "enterprise" / "PARTNER_CHANNEL_DEPLOY_GUIDE.md").is_file(),
            ),
            venruk_capability="Marketplace connectors + backstage certified plugin",
            evidence="P6-7/P6-8 marketplace GA",
        ),
        RfpCategoryScore(
            category_id="engineering_metrics",
            label="Engineering metrics + fleet health",
            retired_tool="LinearB",
            weight=0.15,
            score_pct=_score(
                (src / "fleet").is_dir(),
                (docs / "architecture" / "03-integration" / "phase6" / "P6-3_EVIDENCE.md").is_file(),
                (docs / "architecture" / "03-integration" / "phase6" / "P6-5_SCALE_PROOF.md").is_file(),
            ),
            venruk_capability="Fleet materialization + outcome benchmark (P6-9)",
            evidence="P6-3 fleet parallel + P6-5 scale proof",
        ),
        RfpCategoryScore(
            category_id="pr_ai_review",
            label="PR intelligence + copilot explain",
            retired_tool="CodeRabbit",
            weight=0.15,
            score_pct=_score(
                (src / "copilot").is_dir(),
                (src / "reasoning" / "explainability.py").is_file(),
                (docs / "architecture" / "03-integration" / "phase6" / "P6-11_EVIDENCE.md").is_file(),
            ),
            venruk_capability="Copilot MCP + explainability gate + injection retest",
            evidence="P6-11 copilot security cycle",
        ),
        RfpCategoryScore(
            category_id="compliance_governance",
            label="Compliance evidence + trust center",
            retired_tool="Vanta",
            weight=0.20,
            score_pct=_score(
                (docs / "compliance" / "SOC2_OBSERVATION_PROGRESS.md").is_file(),
                (docs / "enterprise" / "TRUST_CENTER.md").is_file(),
                (docs / "compliance" / "ISO27001_GAP_ASSESSMENT.md").is_file(),
                (docs / "architecture" / "03-integration" / "phase6" / "P6-10_EVIDENCE.md").is_file(),
            ),
            venruk_capability="SOC2 observation + ISO gap + SLA/IR runbooks",
            evidence="P6-10 GTM trust engineering",
        ),
    ]

    weighted = round(
        sum(item.weight * item.score_pct for item in categories) / sum(item.weight for item in categories),
        2,
    )
    return {
        "schema": "rfp-scorecard/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-14",
        "retired_stack_tools": list(RETIRED_STACK_TOOLS),
        "target_pct": RFP_TARGET_PCT,
        "weighted_score_pct": weighted,
        "passed": weighted >= RFP_TARGET_PCT,
        "categories": [item.to_dict() for item in categories],
    }
