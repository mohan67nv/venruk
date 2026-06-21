from pathlib import Path
import typer
from rich.console import Console

from codecto.cli.output.console import print_banner, print_error
from codecto.core.models import ScanMode
from codecto.core.orchestrator import Orchestrator

app = typer.Typer(help="Automated remediation and PR generation")
console = Console(stderr=True)


@app.callback(invoke_without_command=True)
def fix(
    path: Path = typer.Argument(Path("."), help="Project directory to fix."),
    create_pr: bool = typer.Option(False, "--create-pr", help="Create a GitHub Pull Request with the fixes."),
    repo_name: str = typer.Option(None, "--repo", help="GitHub repository name (e.g., owner/repo). Required if --create-pr is used."),
):
    """
    Automatically fix safe vulnerabilities and optionally open a Pull Request.
    """
    print_banner()
    console.print("🔧 [bold green]Starting Automated Remediation...[/bold green]\n")
    
    if create_pr and not repo_name:
        print_error("--repo is required when using --create-pr")
        raise typer.Exit(code=1)
        
    orchestrator = Orchestrator(root_path=path.resolve())
    
    # Run the scan
    console.print("[dim]Scanning codebase for vulnerabilities...[/dim]")
    result = orchestrator.run(scan_mode=ScanMode.FULL)
    
    # Apply fixes
    console.print("[dim]Applying deterministic fixes...[/dim]")
    from codecto.fixes.engine import FixEngine
    fix_engine = FixEngine(path.resolve())
    
    fixed_findings = fix_engine.process(result, auto_fix=True)
    fix_count = sum(1 for f in fixed_findings if getattr(f, "fix_diff", None))
    
    if fix_count == 0:
        console.print("\n✨ [bold cyan]No fixable vulnerabilities found.[/bold cyan]")
        return
        
    console.print(f"\n✅ [bold green]Successfully applied {fix_count} safe fixes locally.[/bold green]")
    
    if create_pr:
        console.print("\n[dim]Creating GitHub Pull Request...[/dim]")
        from codecto.fixes.github_pr import create_pull_request
        
        url = create_pull_request(result, repo_name=repo_name)
        if url:
            console.print(f"🚀 [bold magenta]Pull Request created:[/bold magenta] {url}")
        else:
            console.print("[bold red]Failed to create Pull Request.[/bold red] Ensure GITHUB_TOKEN is set and PyGithub is installed.")
            raise typer.Exit(code=1)
