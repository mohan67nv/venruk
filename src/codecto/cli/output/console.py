"""
Rich console output renderer for CodeCTO.

Handles all terminal formatting — headers, score panels, finding tables,
progress bars, and summary output using the Rich library.
"""

from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from codecto import __version__
from codecto.core.models import ScanResult, Severity
from codecto.scoring.engine import format_grade_color

console = Console(stderr=True)
output_console = Console()  # stdout for piped output


def print_banner() -> None:
    """Print the CodeCTO banner."""
    banner = Text()
    banner.append("🛡️  CodeCTO", style="bold bright_cyan")
    banner.append(f" v{__version__}", style="dim")
    banner.append("\n")
    banner.append("CTO-in-a-Box · Code Auditor", style="italic dim")

    console.print(
        Panel(
            banner,
            border_style="bright_cyan",
            box=box.DOUBLE_EDGE,
            padding=(0, 2),
        )
    )
    console.print()


def print_discovery(
    languages: dict[str, float],
    frameworks: list[str],
    files: int,
    lines: int,
    path: str,
) -> None:
    """Print project discovery summary."""
    console.print(f"[bold]Scanning:[/bold] {path}")

    if languages:
        lang_str = ", ".join(
            f"{lang} ({pct:.0f}%)" for lang, pct in languages.items()
        )
        console.print(f"[bold]Languages:[/bold] {lang_str}")

    if frameworks:
        console.print(f"[bold]Frameworks:[/bold] {', '.join(frameworks)}")

    console.print(f"[bold]Files:[/bold] {files:,} · [bold]Lines:[/bold] {lines:,}")
    console.print()


def print_scan_progress(scanner_name: str, status: str = "running") -> None:
    """Print scanner progress line."""
    if status == "complete":
        console.print(f"  [green]✓[/green] {scanner_name}")
    elif status == "failed":
        console.print(f"  [red]✗[/red] {scanner_name}")
    else:
        console.print(f"  [dim]▸[/dim] {scanner_name}...")


def print_scores(result: ScanResult) -> None:
    """Print the score card with CTO Score and dimensions."""
    scores = result.scores
    grade_color = format_grade_color(scores.grade)

    # Main CTO Score panel
    score_text = Text()
    score_text.append("📊 CTO Score: ", style="bold")
    score_text.append(f"{scores.overall_score:.0f}/100", style=f"bold {grade_color}")
    score_text.append(f" ({scores.grade.value})", style=grade_color)

    console.print(
        Panel(
            score_text,
            border_style=grade_color.split()[0] if grade_color else "white",
            box=box.HEAVY,
            padding=(0, 2),
        )
    )
    console.print()

    # Dimension breakdown table
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold",
        padding=(0, 1),
    )
    table.add_column("Category", style="bold", min_width=15)
    table.add_column("Score", justify="right", min_width=6)
    table.add_column("Grade", justify="center", min_width=6)

    dimensions = [
        ("Security", scores.security_score),
        ("Quality", scores.quality_score),
        ("Maintainability", scores.maintainability_score),
        ("Architecture", scores.architecture_score),
        ("Compliance", scores.compliance_score),
    ]

    from codecto.scoring.engine import score_to_grade

    for name, score in dimensions:
        grade = score_to_grade(score)
        color = format_grade_color(grade)
        table.add_row(
            name,
            f"[{color}]{score:.0f}[/{color}]",
            f"[{color}]{grade.value}[/{color}]",
        )

    console.print(table)
    console.print()


def print_findings(result: ScanResult) -> None:
    """Print findings grouped by severity."""
    if not result.findings:
        console.print("[green]✨ No issues found! Your code looks great.[/green]")
        console.print()
        return

    by_severity = result.findings_by_severity()

    for severity in Severity:
        findings = by_severity.get(severity, [])
        if not findings:
            continue

        console.print(
            f"{severity.emoji} [bold {severity.color}]{severity.value.upper()}[/bold {severity.color}]"
            f" ({len(findings)})"
        )

        for finding in findings[:10]:  # Show max 10 per severity
            loc = finding.location.short
            
            ai_tag = ""
            style_open = ""
            style_close = ""
            
            if finding.ai_status and finding.ai_status.value in ["FALSE_POSITIVE", "LIKELY_FALSE"]:
                ai_tag = f" [dim]\\[AI DISMISSED] ({finding.ai_confidence}% - {finding.ai_reasoning})[/dim]"
                style_open = "[strike dim]"
                style_close = "[/strike dim]"
            elif finding.ai_status:
                ai_tag = f" [green]\\[{finding.ai_status.value}][/green] [dim]({finding.ai_confidence}%)[/dim]"
                
            owner_tag = f" [cyan]Owner: {finding.owner}[/cyan]" if finding.owner else ""

            console.print(
                f"  {style_open}[{severity.color}]{finding.id}[/{severity.color}]"
                f"  {finding.title}"
                f"  [dim]{loc}[/dim]{owner_tag}{style_close}{ai_tag}"
            )

        remaining = len(findings) - 10
        if remaining > 0:
            console.print(f"  [dim]... and {remaining} more[/dim]")

        console.print()


def print_summary(result: ScanResult) -> None:
    """Print the final summary line."""
    parts = []

    if result.critical_count > 0:
        parts.append(f"[red bold]{result.critical_count} critical[/red bold]")
    if result.high_count > 0:
        parts.append(f"[dark_orange]{result.high_count} high[/dark_orange]")
    if result.medium_count > 0:
        parts.append(f"[yellow]{result.medium_count} medium[/yellow]")
    if result.low_count > 0:
        parts.append(f"[blue]{result.low_count} low[/blue]")
    if result.info_count > 0:
        parts.append(f"[dim]{result.info_count} info[/dim]")

    finding_str = " · ".join(parts) if parts else "[green]0 findings[/green]"

    console.print(
        f"[bold]Total:[/bold] {result.total_count} findings"
        f" ({finding_str})"
        f" · [bold]Scan time:[/bold] {result.duration_seconds:.1f}s"
    )
    console.print()


def print_error(message: str, hint: str | None = None) -> None:
    """Print an error message."""
    console.print(f"[red bold]Error:[/red bold] {message}")
    if hint:
        console.print(f"[dim]Hint: {hint}[/dim]")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[green bold]✓[/green bold] {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[yellow bold]⚠[/yellow bold] {message}")
