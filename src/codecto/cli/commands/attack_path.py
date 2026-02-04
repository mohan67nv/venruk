"""
attack-path CLI command — P0.3.

Visualizes execution paths an attacker could take to reach a vulnerability,
using the canonical AttackPathBuilder output from RiskStage.

Architecture (P0.3)
-------------------
- Uses ScanService directly (not Orchestrator).
- Reads context.attack_paths and context.reachability_report from
  service.last_context after the scan pipeline completes.
- AttackPathBuilder (via RiskStage) is the sole attack-path authority.
- ReachabilityAnalyzer (via RiskStage) is the sole reachability authority.
- No direct graph traversal.  No ReachabilityEngine.  No GraphIdResolver.

Finding resolution
------------------
Finding lookup is delegated to the canonical ``find_finding()`` helper in
``codecto.cli.utils``, which searches ScanResult.findings by:
  1. Exact Finding.id
  2. Finding.rule_id
  3. Case-insensitive substring of Finding.id
"""

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.tree import Tree

from codecto.app.scan_service import ScanService
from codecto.cli.utils import find_finding

app = typer.Typer(help="Visualize the execution path an attacker could take to reach a vulnerability")
console = Console()


def _short_label(node_id: str) -> str:
    """
    Return a short display label from a canonical node ID.

    ``"callable:python:src/api/routes.py:get_users:10-25"`` → ``"get_users"``
    ``"func:src/api/routes.py:handler"``                    → ``"handler"``
    ``"file:src/api.py"``                                   → ``"api.py"``

    Mirrors the logic in ``attack_path_builder._strip_node_id``; duplicated
    here to avoid importing a private helper.
    """
    parts = node_id.split(":")
    if len(parts) >= 3:
        if parts[0] == "callable" and len(parts) >= 4:
            return parts[3]
        if parts[0] in ("func", "file"):
            return parts[-1].split("/")[-1]
    return parts[-1].split("/")[-1]


def _edge_icon(edge_type: str) -> str:
    """Return a Rich icon string for a given edge type."""
    mapping = {
        "API": "🚪",
        "CALLS": "⚙️ ",
        "CONTAINS": "📦",
        "IMPORTS": "📥",
        "EXPLOITS": "🔥",
    }
    return mapping.get(edge_type.upper(), "📄")


def _render_path(attack_path, index: int) -> None:
    """Render a single AttackPath as a Rich tree."""
    console.print(
        f"[bold]Path #{index}:[/bold]  "
        f"confidence [bold cyan]{attack_path.confidence.value}[/bold cyan]"
    )

    root_tree = Tree("🌐 Internet / External Attacker")
    current_node = root_tree

    path_nodes = attack_path.path
    edges = attack_path.edges  # list[EdgeDescriptor], len == len(path)-1

    for idx, node_id in enumerate(path_nodes):
        label = _short_label(node_id)

        if idx == len(path_nodes) - 1:
            # Vulnerability / finding node — always last
            current_node = current_node.add(f"🔥 [bold red]{label}[/bold red]")
        else:
            edge_type = edges[idx].edge_type if idx < len(edges) else "CALLS"
            icon = _edge_icon(edge_type)
            current_node = current_node.add(
                f"{icon} [bold yellow]{label}[/bold yellow]"
                f" [dim]via {edge_type}[/dim]"
            )

    console.print(root_tree)

    # Explain summary line
    if attack_path.explain:
        console.print(f"  [dim]{attack_path.explain}[/dim]")

    # Adjacent unresolved calls (advisory)
    if attack_path.unresolved_calls_near_path:
        console.print(
            f"  [yellow]⚠  {len(attack_path.unresolved_calls_near_path)} "
            f"unresolved call(s) near this path — confidence may be reduced[/yellow]"
        )

    console.print()


@app.command("run")
def run_attack_path(
    finding_id: str = typer.Argument(
        ..., help="Finding ID, rule_id, or partial ID to trace attack paths for."
    ),
) -> None:
    """
    Shows how an external attacker can chain nodes to reach a specific vulnerability.

    Uses RiskStage (ReachabilityAnalyzer + AttackPathBuilder) to produce
    confidence-rated, deterministic attack paths.
    """
    root_dir = Path(".")
    service = ScanService(root_path=root_dir.resolve())

    console.print("[dim]Scanning codebase and building knowledge graph...[/dim]")
    result = service.scan()

    # ── 1. Resolve finding_id against ScanResult.findings ────────────────────
    found = find_finding(finding_id, result.findings)

    if found is None:
        console.print(
            f"[bold red]Error:[/bold red] Finding [bold]{finding_id!r}[/bold] "
            f"not found in scan results."
        )
        raise typer.Exit(1)

    canonical_id = found.id
    vuln_title = found.title

    # ── 2. Filter canonical attack paths for this finding ────────────────────
    context = service.last_context
    all_attack_paths = context.attack_paths or [] if context else []
    paths_for_finding = [ap for ap in all_attack_paths if ap.finding_id == canonical_id]

    # ── 3. No-path branch — surface reachability verdict ─────────────────────
    if not paths_for_finding:
        report = context.reachability_report if context else None
        meta = report.finding_meta.get(canonical_id) if report else None

        if meta is not None:
            status = meta.status.value.upper()
            diag = report.finding_diagnostics.get(canonical_id)
            gap_info = ""
            if diag:
                parts = []
                if diag.hard_gaps_in_scope:
                    parts.append(f"{diag.hard_gaps_in_scope} hard gap(s)")
                if diag.soft_gaps_in_scope:
                    parts.append(f"{diag.soft_gaps_in_scope} soft gap(s)")
                if diag.depth_limit_hit:
                    parts.append("depth limit reached")
                if parts:
                    gap_info = f"\n\nAnalysis gaps: {', '.join(parts)}."
            message = (
                f"[bold yellow]Reachability: {status}[/bold yellow]\n\n"
                f"Vulnerability [bold]{vuln_title}[/bold] was analyzed but no "
                f"complete attack path was found from any detected entry point."
                f"{gap_info}"
            )
        else:
            message = (
                f"[bold yellow]No Attack Paths Found[/bold yellow]\n\n"
                f"Vulnerability [bold]{vuln_title}[/bold] exists in scan results "
                f"but was not analyzed for reachability "
                f"(no entrypoints detected or graph unavailable)."
            )

        console.print(Panel(message, title="Analysis Complete"))
        return

    # ── 4. Render all attack paths ────────────────────────────────────────────
    summary = context.attack_path_summary if context else None
    total = len(paths_for_finding)

    console.print(f"\n[bold red]🧨 Attack Paths for: {vuln_title}[/bold red]")
    if summary:
        console.print(
            f"[dim]  {summary.total_paths} total path(s) across "
            f"{summary.reachable_findings} reachable finding(s)[/dim]\n"
        )
    else:
        console.print(f"[dim]  {total} path(s) found[/dim]\n")

    for i, attack_path in enumerate(paths_for_finding, 1):
        _render_path(attack_path, i)
