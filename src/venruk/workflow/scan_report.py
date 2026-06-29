"""ScanReport-based workflow renderers — public contract for PR surfaces."""
from __future__ import annotations

import re
from typing import Any

from venruk.contracts.scan_report.v1 import ScanReport
from venruk.intelligence.services.serialization import recommendation_action_item
from venruk.projections.personas import PersonaKind
from venruk.workspace.diff import PR_COMMENT_BYTE_LIMIT, DiffResult, DiffEngine

_UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)
_ISO_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}")


def _coerce_diff(diff: DiffResult | dict[str, Any] | None) -> DiffResult | None:
    if diff is None:
        return None
    if isinstance(diff, DiffResult):
        return diff
    if isinstance(diff, dict) and "introduced" in diff:
        return DiffResult(
            base_snapshot_id=diff.get("base_snapshot_id") or diff.get("snapshot_id_before"),
            head_snapshot_id=diff.get("head_snapshot_id") or diff.get("snapshot_id_after", ""),
            introduced=int(diff.get("introduced", 0)),
            fixed=int(diff.get("fixed", 0)),
            regressed=int(diff.get("regressed", 0)),
            finding_count_delta=int(diff.get("finding_count_delta", 0)),
            critical_delta=int(diff.get("critical_delta", 0)),
            high_delta=int(diff.get("high_delta", 0)),
            score_delta=float(diff.get("score_delta", 0.0)),
            health_status_changed=bool(diff.get("health_status_changed", False)),
            auto_fixable=int(diff.get("auto_fixable", 0)),
            summary=dict(diff.get("summary", {})),
        )
    return None


def _decision_items(view: dict[str, Any] | None, report: ScanReport) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if view:
        for widget in view.get("widgets", []):
            wtype = widget.get("type", "")
            if wtype in {"decision_queue", "recommendation"}:
                raw = widget.get("items") or widget.get("data", {}).get("items", [])
                for item in raw:
                    if isinstance(item, dict) and item.get("title") and "GovernedRecommendation(" not in str(
                        item.get("title", "")
                    ):
                        items.append(item)
                    elif not isinstance(item, dict):
                        items.append(recommendation_action_item(item))
                    else:
                        items.append(recommendation_action_item(item))
    if not items:
        queue = report.intelligence.get("recommendations", {}).get("decision_queue", {})
        raw = queue.get("items", [])
        for item in raw:
            items.append(item if isinstance(item, dict) else recommendation_action_item(item))
    normalized: list[dict[str, Any]] = []
    for item in items:
        if isinstance(item, dict) and "title" in item and "GovernedRecommendation(" not in str(item["title"]):
            normalized.append(item)
        else:
            normalized.append(recommendation_action_item(item))
    return normalized


def _decision_title(item: dict[str, Any]) -> str:
    title = str(item.get("title", "")).strip()
    if title and "GovernedRecommendation(" not in title:
        return title
    return recommendation_action_item(item).get("title", "Recommendation")


def _fix_command(item: dict[str, Any], scan_id: str) -> str | None:
    finding_id = item.get("finding_id") or item.get("recommendation_id")
    if finding_id:
        return f"venruk fix --scan {scan_id} --finding {finding_id}"
    return None


def _workspace_link(report: ScanReport, *, workspace_url: str | None) -> str:
    if workspace_url:
        base = workspace_url.rstrip("/")
        return f"{base}/repos/{report.repo_id}/scans/{report.scan_id}"
    return f"/repos/{report.repo_id}/scans/{report.scan_id}"


def _indicator_lines(report: ScanReport, diff: DiffResult | None) -> list[str]:
    summary = report.summary
    after = (diff.summary.get("after") if diff else None) or summary
    lines = [
        f"- **Grade** — {after.get('grade', summary.get('grade', 'N/A'))}",
        f"- **Score** — {after.get('overall_score', summary.get('overall_score', 0))}",
        f"- **Findings** — {after.get('finding_count', summary.get('finding_count', 0))}",
        f"- **Critical / High** — {after.get('critical_count', summary.get('critical_count', 0))} / "
        f"{after.get('high_count', summary.get('high_count', 0))}",
    ]
    if diff and diff.health_status_changed:
        before = diff.summary.get("before", {})
        lines.append(
            f"- **Health** — {before.get('health_status', 'unknown')} → "
            f"{after.get('health_status', summary.get('health_status', 'unknown'))}"
        )
    return lines


def _truncate_pr_comment(body: str, *, limit: int = PR_COMMENT_BYTE_LIMIT) -> str:
    encoded = body.encode("utf-8")
    if len(encoded) <= limit:
        return body
    marker = "\n\n... (truncated — open full report link below)\n"
    budget = limit - len(marker.encode("utf-8"))
    trimmed = encoded[: max(budget, 0)].decode("utf-8", errors="ignore").rstrip()
    return trimmed + marker


def render_pr_comment(
    report: ScanReport,
    *,
    diff: DiffResult | dict[str, Any] | None = None,
    view: dict[str, Any] | None = None,
    workspace_url: str | None = None,
) -> str:
    """Markdown PR comment — delta-first, top-3 decisions, stable output."""
    delta = _coerce_diff(diff)
    summary = report.summary
    lines = [
        "<!-- venruk-scan-report -->",
        "### Venruk Engineering Check",
        "",
    ]

    if delta is not None:
        lines.append(
            f"**Delta** · `+{delta.introduced}` introduced · "
            f"`−{delta.fixed}` fixed · `↑{delta.regressed}` regressed · "
            f"score `{delta.score_delta:+.2f}`"
        )
        lines.append("")
    else:
        lines.append(
            f"**Grade** `{summary.get('grade', 'N/A')}` · "
            f"**Score** {summary.get('overall_score', 0)} · "
            f"**Findings** {summary.get('finding_count', 0)}"
        )
        lines.append("")

    headline = report.intelligence.get("recommendations", {}).get("executive_summary", {}).get("headline")
    if headline:
        lines.append(f"> {headline}")
        lines.append("")

    decisions = _decision_items(view, report)[:3]
    if decisions:
        lines.append("**Top actions**")
        for index, item in enumerate(decisions, 1):
            title = _decision_title(item)
            cmd = _fix_command(item, report.scan_id)
            suffix = f" — `{cmd}`" if cmd else ""
            lines.append(f"{index}. {title}{suffix}")
        lines.append("")

    if delta and delta.auto_fixable > 0:
        lines.append(f"**Auto-fixable findings:** {delta.auto_fixable}")
        lines.append("")
        lines.append("```bash")
        lines.append(f"venruk fix --scan {report.scan_id}")
        lines.append("```")
        lines.append("")

    lines.append("<details><summary>Indicators</summary>")
    lines.append("")
    lines.extend(_indicator_lines(report, delta))
    lines.append("")
    lines.append("</details>")
    lines.append("")
    lines.append(f"[Open full workspace report]({_workspace_link(report, workspace_url=workspace_url)})")

    body = _truncate_pr_comment("\n".join(lines))
    body = _ISO_TS_RE.sub("", body)
    body = _UUID_RE.sub("", body)
    return body.strip()


def render_github_check(report: ScanReport, **kwargs: Any) -> dict[str, Any]:
    diff = _coerce_diff(kwargs.get("diff"))
    s = report.summary
    blocked = s.get("critical_count", 0) > 0
    conclusion = "failure" if blocked else "success"
    comment = render_pr_comment(
        report,
        diff=diff,
        view=kwargs.get("view"),
        workspace_url=kwargs.get("workspace_url"),
    )
    summary = f"Findings: {s.get('finding_count', 0)} | Score: {s.get('overall_score', 0)}"
    if diff is not None:
        summary = (
            f"Δ +{diff.introduced} / −{diff.fixed} / ↑{diff.regressed} · "
            f"Findings: {s.get('finding_count', 0)} | Score: {s.get('overall_score', 0)}"
        )
    return {
        "name": kwargs.get("name", "Venruk"),
        "head_sha": kwargs.get("head_sha", ""),
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Venruk ScanReport — grade {s.get('grade')}",
            "summary": summary,
            "text": comment[:PR_COMMENT_BYTE_LIMIT],
        },
        "external_id": report.snapshot_id,
    }


def build_pr_surface(
    report: ScanReport,
    *,
    base: Any | None = None,
    head: Any | None = None,
    diff: DiffResult | dict[str, Any] | None = None,
    view: dict[str, Any] | None = None,
    workspace_url: str | None = None,
) -> str:
    """DiffEngine → PR markdown — diff-only data source for delta section."""
    if diff is None and head is not None:
        diff = DiffEngine.compute(base, head)
    return render_pr_comment(report, diff=diff, view=view, workspace_url=workspace_url)


def export_workflow_from_face(
    project_root: str | Any,
    *,
    persona: PersonaKind | str = PersonaKind.PR,
) -> tuple[ScanReport, dict[str, Any], str]:
    from pathlib import Path

    from venruk.app.face_service import FaceService
    from venruk.contracts.snapshot import SnapshotStore

    root = Path(project_root)
    store = SnapshotStore(root)
    previous = store.load_latest()
    bundle = FaceService().build(root, persist=False, persona=persona)
    view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
    diff = DiffEngine.compute(previous, bundle.snapshot)
    comment = build_pr_surface(
        bundle.report,
        diff=diff,
        view=view,
    )
    return bundle.report, view, comment
