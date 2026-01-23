import typer
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from codecto.cli.output.console import print_banner, print_error
from codecto.core.models import ScanMode
from codecto.core.orchestrator import Orchestrator
from codecto.intelligence.fixer import AiFixAgent

app = typer.Typer(help="Automated remediation and PR generation")
console = Console(stderr=True)


@app.command(name="fix")
def fix(
    finding_id: str = typer.Argument(..., help="The ID of the finding to fix"),
    create_pr: bool = typer.Option(False, "--create-pr", help="Create a GitHub Pull Request with the fixes."),
    repo_name: str = typer.Option(None, "--repo", help="GitHub repository name (e.g., owner/repo). Required if --create-pr is used."),
):
    """
    Generate an AI patch for a specific finding and run it through the 4-level validation pipeline.
    """
    print_banner()
    console.print(f"🔧 [bold green]Starting Agentic Remediation for {finding_id}...[/bold green]\n")

    if create_pr and not repo_name:
        print_error("--repo is required when using --create-pr")
        raise typer.Exit(code=1)

    root_dir = Path(".")
    orchestrator = Orchestrator(root_path=root_dir.resolve())

    # 1. Run the scan to get the finding context
    console.print("[dim]Scanning codebase for finding context...[/dim]")
    result = orchestrator.run()

    target_finding = None
    for f in result.findings:
        if f.id == finding_id or f.rule_id == finding_id:
            target_finding = f
            break
            
    if not target_finding:
        console.print(f"[bold red]❌ Finding {finding_id} not found in current project state.[/bold red]")
        raise typer.Exit(1)
        
    console.print(Panel(f"[bold]{target_finding.title}[/bold]\n{target_finding.description}", title="Vulnerability Context"))
    
    # 2. Run Fix Agent
    agent = AiFixAgent(root_dir)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task1 = progress.add_task("[cyan]Generating patch via LLM...", total=None)
        
        patched_content, val_result = agent.generate_fix(target_finding)
        
        progress.update(task1, description="[green]LLM Patch Generated & Validated[/green]")
        progress.stop()

    # 3. Display Results
    console.print("\n[bold cyan]🧪 Validation Pipeline Results:[/bold cyan]")
    
    def format_pass(passed: bool) -> str:
        return "[bold green]PASS[/bold green] ✅" if passed else "[bold red]FAIL[/bold red] ❌"
        
    console.print(f"  Level 1 (Lint / Type Check): {format_pass(val_result.level1_pass)}")
    console.print(f"  Level 2 (Unit Tests):        {format_pass(val_result.level2_pass)}")
    console.print(f"  Level 3 (Security Re-Scan):  {format_pass(val_result.level3_pass)}")
    console.print(f"  Level 4 (Regression Mock):   {format_pass(val_result.level4_pass)}")
    
    console.print(f"\n[bold]Confidence Score:[/bold] {val_result.confidence_score}/100")
    
    if val_result.confidence_score >= 90:
        console.print(f"[bold green]Status: {val_result.status}[/bold green]")
        console.print("\n[dim]The patch is ready for a Pull Request.[/dim]")
        
        if create_pr:
            console.print("\n[dim]Creating GitHub Pull Request...[/dim]")
            from codecto.fixes.github_pr import create_pull_request
            url = create_pull_request(
                finding=target_finding,
                validation_result=val_result,
                patched_content=patched_content,
                repo_name=repo_name
            )
            if url:
                console.print(f"🚀 [bold magenta]Pull Request created:[/bold magenta] {url}")
            else:
                console.print("[bold red]Failed to create Pull Request.[/bold red] Ensure GITHUB_TOKEN is set and PyGithub is installed.")
                raise typer.Exit(code=1)
    elif val_result.confidence_score >= 60:
        console.print(f"[bold yellow]Status: {val_result.status}[/bold yellow]")
        console.print("\n[dim]The patch requires human review before merging.[/dim]")
        
        if create_pr:
            console.print("[yellow]Warning: Fix score is below 90. PR creation requires manual override (not implemented in MVP).[/yellow]")
    else:
        console.print(f"[bold red]Status: {val_result.status}[/bold red]")
        console.print("\n[dim]The patch has been discarded.[/dim]")
        return
