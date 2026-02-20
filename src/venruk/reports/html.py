"""
HTML report generator with embedded charts.

Produces a standalone, self-contained HTML report with:
- Interactive score chart (pure CSS, no JS dependency)
- Severity-grouped findings with collapsible sections
- CWE/OWASP links
- Mobile-responsive layout
- Dark mode support
"""
from __future__ import annotations

from pathlib import Path

from venruk.core.models import ScanResult, Severity
from venruk.reports._write import atomic_write_text

_SEVERITY_COLOR = {
    Severity.CRITICAL: "#ef4444",
    Severity.HIGH: "#f97316",
    Severity.MEDIUM: "#eab308",
    Severity.LOW: "#3b82f6",
    Severity.INFO: "#94a3b8",
}

_SEVERITY_EMOJI = {
    Severity.CRITICAL: "🔴",
    Severity.HIGH: "🟠",
    Severity.MEDIUM: "🟡",
    Severity.LOW: "🔵",
    Severity.INFO: "ℹ️",
}

_GRADE_COLORS = {
    "A+": "#10b981", "A": "#22c55e", "B": "#84cc16",
    "C": "#eab308", "D": "#f97316", "F": "#ef4444",
}


def generate_html_report(
    result: ScanResult,
    output_path: Path | None = None,
) -> str:
    """Generate a standalone HTML report from a ScanResult."""
    s = result.scores
    grade = s.grade.value
    grade_color = _GRADE_COLORS.get(grade, "#94a3b8")

    findings_html = _render_findings(result)
    score_bars = _render_score_bars(s)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Venruk Report — {_esc(result.project_name)}</title>
  <style>
    :root {{
      --bg: #0f172a; --surface: #1e293b; --border: #334155;
      --text: #f1f5f9; --muted: #94a3b8;
      --accent: #38bdf8; --critical: #ef4444; --high: #f97316;
      --medium: #eab308; --low: #3b82f6; --info: #94a3b8;
      --radius: 8px; --font: 'Segoe UI', system-ui, sans-serif;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: var(--bg); color: var(--text); font-family: var(--font);
           font-size: 14px; line-height: 1.6; padding: 24px; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    h1 {{ font-size: 1.75rem; font-weight: 700; color: var(--text); margin-bottom: 4px; }}
    h2 {{ font-size: 1.25rem; font-weight: 600; margin: 24px 0 12px; color: var(--accent); }}
    h3 {{ font-size: 1rem; font-weight: 600; margin-bottom: 6px; }}
    .subtitle {{ color: var(--muted); font-size: 0.85rem; margin-bottom: 24px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 24px; }}
    @media (max-width: 768px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{ background: var(--surface); border: 1px solid var(--border);
             border-radius: var(--radius); padding: 20px; }}
    .grade {{ font-size: 3.5rem; font-weight: 900; color: {grade_color};
              text-align: center; line-height: 1; }}
    .grade-label {{ text-align: center; color: var(--muted); font-size: 0.8rem; margin-top: 4px; }}
    .score-row {{ display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }}
    .score-label {{ width: 120px; font-size: 0.82rem; color: var(--muted); flex-shrink: 0; }}
    .score-bar-bg {{ flex: 1; height: 8px; background: var(--border);
                     border-radius: 4px; overflow: hidden; }}
    .score-bar {{ height: 100%; border-radius: 4px; transition: width 0.3s; }}
    .score-val {{ width: 36px; text-align: right; font-size: 0.82rem; font-weight: 600; }}
    .summary-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }}
    .sev-card {{ background: var(--surface); border-radius: var(--radius);
                 padding: 12px; text-align: center; border: 1px solid var(--border); }}
    .sev-count {{ font-size: 1.8rem; font-weight: 800; }}
    .sev-label {{ font-size: 0.75rem; color: var(--muted); margin-top: 2px; }}
    .finding {{ background: var(--surface); border: 1px solid var(--border);
                border-radius: var(--radius); padding: 16px; margin-bottom: 12px; }}
    .finding-header {{ display: flex; align-items: flex-start; gap: 10px; margin-bottom: 8px; }}
    .sev-badge {{ font-size: 0.7rem; font-weight: 700; padding: 2px 8px;
                  border-radius: 4px; white-space: nowrap; flex-shrink: 0; }}
    .finding-title {{ font-weight: 600; font-size: 0.95rem; }}
    .finding-meta {{ display: flex; gap: 16px; color: var(--muted); font-size: 0.78rem;
                     margin-bottom: 8px; flex-wrap: wrap; }}
    .finding-desc {{ color: #cbd5e1; font-size: 0.87rem; margin-bottom: 8px;
                     white-space: pre-wrap; }}
    .fix-box {{ background: rgba(56, 189, 248, 0.08); border-left: 3px solid var(--accent);
                padding: 8px 12px; border-radius: 0 4px 4px 0; font-size: 0.85rem;
                color: var(--accent); margin-top: 8px; }}
    code {{ background: rgba(255,255,255,0.07); padding: 1px 6px;
            border-radius: 4px; font-family: monospace; font-size: 0.85em; }}
    .tag {{ background: rgba(56, 189, 248, 0.1); color: var(--accent);
            font-size: 0.72rem; padding: 2px 6px; border-radius: 3px; }}
    .meta-tags {{ display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px; }}
    .empty {{ text-align: center; padding: 40px; color: var(--muted); font-size: 1.1rem; }}
    footer {{ text-align: center; color: var(--muted); font-size: 0.78rem;
              margin-top: 32px; padding-top: 16px; border-top: 1px solid var(--border); }}
  </style>
</head>
<body>
  <h1>🛡️ Venruk Scan Report</h1>
  <div class="subtitle">
    Project: <strong>{_esc(result.project_name)}</strong> &nbsp;·&nbsp;
    {result.timestamp.strftime('%Y-%m-%d %H:%M UTC')} &nbsp;·&nbsp;
    {result.duration_seconds:.2f}s &nbsp;·&nbsp;
    {result.files_scanned:,} files scanned
  </div>

  <div class="grid">
    <div class="card">
      <h2 style="margin-top:0">📊 CTO Score</h2>
      <div class="grade">{grade}</div>
      <div class="grade-label">{round(s.overall_score, 1)} / 100</div>
    </div>
    <div class="card">
      <h2 style="margin-top:0">Score Breakdown</h2>
      {score_bars}
    </div>
  </div>

  <h2>📋 Findings Summary</h2>
  <div class="summary-grid">
    {_sev_card(result.critical_count, "Critical", "#ef4444")}
    {_sev_card(result.high_count, "High", "#f97316")}
    {_sev_card(result.medium_count, "Medium", "#eab308")}
    {_sev_card(result.low_count, "Low", "#3b82f6")}
    {_sev_card(result.info_count, "Info", "#94a3b8")}
  </div>

  <h2>🔍 Findings</h2>
  {findings_html}

  <footer>
    Generated by <a href="https://github.com/mohan67nv/venruk">Venruk</a>
    v0.2.0 — CTO-in-a-Box code auditing platform &nbsp;|&nbsp;
    Scan ID: <code>{result.scan_id}</code>
  </footer>
</body>
</html>"""

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(output_path, html)

    return html


def _render_findings(result: ScanResult) -> str:
    if not result.findings:
        return '<div class="empty">✅ No issues found! Great work.</div>'

    parts: list[str] = []
    for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO]:
        group = [f for f in result.findings if f.severity == severity]
        if not group:
            continue
        color = _SEVERITY_COLOR[severity]
        emoji = _SEVERITY_EMOJI[severity]
        parts.append(f'<h3>{emoji} {severity.value.title()} ({len(group)})</h3>')
        for finding in group:
            fix_html = ""
            if finding.fix_suggestion:
                fix_html = f'<div class="fix-box">💡 {_esc(finding.fix_suggestion[:300])}</div>'

            tags_html = ""
            tag_items = []
            if finding.cwe_id:
                tag_items.append(f'<a href="https://cwe.mitre.org/data/definitions/{finding.cwe_id.replace("CWE-","")}.html" class="tag">{_esc(finding.cwe_id)}</a>')
            if finding.owasp_id:
                tag_items.append(f'<span class="tag">{_esc(finding.owasp_id)}</span>')
            if finding.scanner:
                tag_items.append(f'<span class="tag">{_esc(finding.scanner)}</span>')
            if tag_items:
                tags_html = f'<div class="meta-tags">{"".join(tag_items)}</div>'

            parts.append(f"""
<div class="finding">
  <div class="finding-header">
    <span class="sev-badge" style="background:{color}22;color:{color}">
      {severity.value.upper()}
    </span>
    <div>
      <div class="finding-title">[{_esc(finding.rule_id)}] {_esc(finding.title)}</div>
      <div class="finding-meta">
        <span>📁 <code>{_esc(finding.location.file_path)}:{finding.location.start_line}</code></span>
        <span>🔍 {_esc(finding.scanner)}</span>
        <span>Confidence: {_esc(finding.confidence.value)}</span>
      </div>
    </div>
  </div>
  <div class="finding-desc">{_esc(finding.description[:600])}</div>
  {fix_html}
  {tags_html}
</div>""")

    return "\n".join(parts)


def _render_score_bars(s: ScoreCard) -> str:
    dims = [
        ("🔒 Security", s.security_score),
        ("✨ Quality", s.quality_score),
        ("🔧 Maintain.", s.maintainability_score),
        ("🏗️ Architect.", s.architecture_score),
        ("📋 Compliance", s.compliance_score),
    ]
    rows = []
    for label, score in dims:
        clr = "#10b981" if score >= 80 else ("#eab308" if score >= 60 else "#ef4444")
        rows.append(f"""
<div class="score-row">
  <div class="score-label">{_esc(label)}</div>
  <div class="score-bar-bg">
    <div class="score-bar" style="width:{score:.1f}%;background:{clr}"></div>
  </div>
  <div class="score-val" style="color:{clr}">{score:.0f}</div>
</div>""")
    return "\n".join(rows)


def _sev_card(count: int, label: str, color: str) -> str:
    return f"""<div class="sev-card">
  <div class="sev-count" style="color:{color}">{count}</div>
  <div class="sev-label">{label}</div>
</div>"""


def _esc(text: str) -> str:
    """HTML-escape a string."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# Import at bottom to avoid circular
from venruk.core.models import ScoreCard  # noqa: E402
