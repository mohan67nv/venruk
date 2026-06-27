"""
attack-path CLI command — GA-4C.

Visualizes execution paths an attacker could take to reach a vulnerability.

GA-4C architecture change
--------------------------
This command is the first consumer migrated to the Intelligence Store read
architecture.  It no longer rescans the repository.

Old flow (pre-GA-4C):
    venruk attack-path <finding>
        → ScanService.scan()   ← rebuild graph, rerun reachability (expensive)
        → display paths

New flow (GA-4C):
    venruk attack-path <finding> [--scan-id <id>]
        → StoreFactory.resolve()
        → IntelligenceContextProvider.load_latest()  |  .load_by_id(scan_id)
        → IntelligenceContext (immutable, O(1) load)
        → display paths

The command has no knowledge of:
  - filesystem layout (.venruk/store/)
  - JSON structures or schema versions
  - which backend is in use (FilesystemStore / PostgreSQL / Supabase)

Dependency injection
--------------------
The command receives its ``IntelligenceContextProvider`` through the
``_provider_for()`` helper.  In tests, that helper can be replaced by
injecting a mock provider, keeping the command fully testable without
a real store.

Finding resolution
------------------
Finding lookup is delegated to the canonical ``find_finding()`` helper in
``venruk.cli.utils``, which searches IntelligenceContext.findings by:
  1. Exact Finding.id
  2. Finding.rule_id
  3. Case-insensitive substring of Finding.id

Fallback behaviour
------------------
If the store is not initialised or no scans exist, the command prints a
clear message and exits with code 1 — it never silently falls back to a
full rescan.  Users must run `venruk scan` first.
"""

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.tree import Tree

from venruk.cli.utils import find_finding

app = typer.Typer(help="Visualize the execution path an attacker could take to reach a vulnerability")
console = Console()


# ── Display helpers (unchanged from P0.3) ────────────────────────────────────


def _short_label(node_id: str) -> str:
    parts = node_id.split(":")
    if len(parts) >= 3:
        if parts[0] == "callable" and len(parts) >= 4:
            return parts[3]
        if parts[0] in ("func", "file"):
            return parts[-1].split("/")[-1]
    return parts[-1].split("/")[-1]


def _edge_icon(edge_type: str) -> str:
    mapping = {
        "API": "🚪",
        "CALLS": "⚙️ ",
        "CONTAINS": "📦",
        "IMPORTS": "📥",
        "EXPLOITS": "🔥",
    }
    return mapping.get(edge_type.upper(), "📄")


def _render_path(attack_path: object, index: int) -> None:
    """Render a single AttackPath as a Rich tree."""
    console.print(
        f"[bold]Path #{index}:[/bold]  "
        f"confidence [bold cyan]{attack_path.confidence.value}[/bold cyan]"  # type: ignore[attr-defined]
    )

    root_tree = Tree("🌐 Internet / External Attacker")
    current_node = root_tree

    path_nodes = attack_path.path  # type: ignore[attr-defined]
    edges = attack_path.edges  # type: ignore[attr-defined]

    for idx, node_id in enumerate(path_nodes):
        label = _short_label(node_id)
        if idx == len(path_nodes) - 1:
            current_node = current_node.add(f"🔥 [bold red]{label}[/bold red]")
        else:
            edge_type = edges[idx].edge_type if idx < len(edges) else "CALLS"
            icon = _edge_icon(edge_type)
            current_node = current_node.add(
                f"{icon} [bold yellow]{label}[/bold yellow]"
                f" [dim]via {edge_type}[/dim]"
            )

    console.print(root_tree)

    if attack_path.explain:  # type: ignore[attr-defined]
        console.print(f"  [dim]{attack_path.explain}[/dim]")  # type: ignore[attr-defined]
    if attack_path.unresolved_calls_near_path:  # type: ignore[attr-defined]
        console.print(
            f"  [yellow]⚠  {len(attack_path.unresolved_calls_near_path)} "  # type: ignore[attr-defined]
            f"unresolved call(s) near this path — confidence may be reduced[/yellow]"
        )
    console.print()


# ── Provider factory (injectable in tests) ────────────────────────────────────


def _provider_for(project_root: Path):
    """
    Resolve a store and construct a provider for *project_root*.

    This helper is the single seam where tests can inject a mock provider.
    It never falls back to a full scan.
    """
    from venruk.store import StoreFactory
    from venruk.store.exceptions import StoreNotInitializedError
    from venruk.intelligence.context import IntelligenceContextProvider

    try:
        store = StoreFactory.resolve(project_root)
    except StoreNotInitializedError:
        return None, None  # Callers check for None
    return IntelligenceContextProvider(store), store


# ── CLI command ───────────────────────────────────────────────────────────────


@app.command("run")
def run_attack_path(
    finding_id: str = typer.Argument(
        ..., help="Finding ID, rule_id, or partial ID to trace attack paths for."
    ),
    scan_id: str | None = typer.Option(
        None,
        "--scan-id",
        help="Load a specific scan by ID instead of the latest scan.",
    ),
) -> None:
    """
    Shows how an external attacker can chain nodes to reach a specific vulnerability.

    Reads persisted attack-path intelligence from the Intelligence Store.
    Run `venruk scan` first to populate the store.
    """
    root_dir = Path(".")
    project_root = root_dir.resolve()

    provider, _store = _provider_for(project_root)

    # ── 1. Store not initialized ──────────────────────────────────────────────
    if provider is None:
        console.print(
            Panel(
                "[bold red]Intelligence Store not found.[/bold red]\n\n"
                "Run [bold]venruk scan[/bold] first to build the Intelligence Store, "
                "then retry.",
                title="Store Not Initialized",
            )
        )
        raise typer.Exit(1)

    # ── 2. Load context (latest or specific scan) ─────────────────────────────
    from venruk.intelligence.context import ContextLoadStatus

    if scan_id:
        load_result = provider.load_by_id(scan_id)
    else:
        load_result = provider.load_latest()

    if not load_result.ok:
        if load_result.status == ContextLoadStatus.STORE_EMPTY:
            console.print(
                Panel(
                    "[bold yellow]No scans found in the Intelligence Store.[/bold yellow]\n\n"
                    "Run [bold]venruk scan[/bold] to add the first scan.",
                    title="Empty Store",
                )
            )
        elif load_result.status == ContextLoadStatus.SCAN_NOT_FOUND:
            console.print(
                f"[bold red]Error:[/bold red] Scan [bold]{scan_id!r}[/bold] "
                f"not found in the Intelligence Store."
            )
        else:
            console.print(
                f"[bold red]Error:[/bold red] {load_result.message}"
            )
        raise typer.Exit(1)

    ctx = load_result.context

    # ── 3. Warn if analysis was incomplete ────────────────────────────────────
    if not ctx.analysis_complete:
        console.print(
            "[yellow]⚠  Reachability analysis was incomplete "
            "(guardrail limits hit). Some paths may be missing.[/yellow]"
        )

    # ── 4. Resolve finding_id ─────────────────────────────────────────────────
    found = find_finding(finding_id, ctx.findings)
    if found is None:
        console.print(
            f"[bold red]Error:[/bold red] Finding [bold]{finding_id!r}[/bold] "
            f"not found in scan [dim]{ctx.scan_id}[/dim]."
        )
        raise typer.Exit(1)

    canonical_id = found.id
    vuln_title = found.title

    # ── 5. Get persisted attack paths for this finding ────────────────────────
    paths_for_finding = ctx.attack_paths_for_finding(canonical_id)

    # ── 6. No-path branch ─────────────────────────────────────────────────────
    if not paths_for_finding:
        meta = ctx.reachability_meta_for(canonical_id)
        diag = ctx.finding_diagnostics_for(canonical_id)

        if meta is not None:
            status = meta.status.value.upper()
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

    # ── 7. Render all attack paths ────────────────────────────────────────────
    total = len(paths_for_finding)
    manifest = ctx.scan_manifest
    console.print(f"\n[bold red]🧨 Attack Paths for: {vuln_title}[/bold red]")

    if ctx.attack_paths_block and ctx.attack_paths_block.stats:
        stats = ctx.attack_paths_block.stats
        console.print(
            f"[dim]  {stats.get('attack_paths', total)} total path(s) across "
            f"{stats.get('findings_reachable', '?')} reachable finding(s)[/dim]\n"
        )
    else:
        console.print(f"[dim]  {total} path(s) found[/dim]\n")

    if manifest:
        console.print(
            f"[dim]  Scan: {ctx.scan_id} | "
            f"Grade: {manifest.grade} | "
            f"Branch: {manifest.git_branch or 'unknown'}[/dim]\n"
        )

    for i, attack_path in enumerate(paths_for_finding, 1):
        _render_path(attack_path, i)
