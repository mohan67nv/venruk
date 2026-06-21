"""
codecto scan — the main scanning command.

Supports module selection, profiles, incremental scanning, and CI gates.
"""

from __future__ import annotations

from pathlib import Path

import typer

from codecto.cli.output.console import (
    print_banner,
    print_discovery,
    print_error,
    print_findings,
    print_scores,
    print_summary,
)
from codecto.core.exceptions import CodeCTOError, GateFailure
from codecto.core.models import ScanMode
from codecto.utils.logger import setup_logging

scan_app = typer.Typer(name="scan", help="Scan your project for issues.")


@scan_app.callback(invoke_without_command=True)
def scan(
    # ── Target ──
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to scan.",
        exists=True,
        dir_okay=True,
        file_okay=False,
    ),
    # ── Module Flags ──
    secrets: bool = typer.Option(False, "--secrets", help="Run secrets scanner only."),
    sast: bool = typer.Option(False, "--sast", help="Run SAST scanner only."),
    quality: bool = typer.Option(False, "--quality", help="Run quality analyzer only."),
    dependencies: bool = typer.Option(False, "--dependencies", "--deps", help="Run dependency scanner only."),
    architecture: bool = typer.Option(False, "--architecture", "--arch", help="Run architecture analyzer only."),
    config_audit: bool = typer.Option(False, "--config", help="Run configuration scanner only."),
    docker: bool = typer.Option(False, "--docker", help="Run Docker scanner only."),
    k8s: bool = typer.Option(False, "--k8s", help="Run Kubernetes scanner only."),
    terraform: bool = typer.Option(False, "--terraform", "--tf", help="Run Terraform/IaC scanner only."),
    all_scanners: bool = typer.Option(False, "--all", help="Run all available scanners."),
    # ── Profile ──
    profile: str | None = typer.Option(
        None,
        "--profile", "-p",
        help="Scan profile: developer, security, devops, compliance, enterprise.",
    ),
    # ── Modes ──
    changed: bool = typer.Option(False, "--changed", "-c", help="Only scan files changed in git."),
    block_critical: bool = typer.Option(False, "--block-critical", help="Exit non-zero if critical findings exist."),
    auto_fix: bool = typer.Option(False, "--auto-fix", help="Apply safe automatic fixes."),
    git_history: bool = typer.Option(False, "--git-history", help="Scan git history for secrets."),
    verify_secrets: bool = typer.Option(False, "--verify-secrets", help="Verify live secrets via API pings."),
    explain: bool = typer.Option(False, "--explain", help="Use AI to automatically explain high/critical findings."),
    # ── Output ──
    output_format: str | None = typer.Option(
        None,
        "--format", "-f",
        help="Output format: console, json, sarif, html, markdown.",
    ),
    output_file: Path | None = typer.Option(
        None,
        "--output", "-o",
        help="Write report to file.",
    ),
    # ── General ──
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging."),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress all output except findings."),
    json_logs: bool = typer.Option(False, "--json-logs", help="Output logs as JSON (for CI/CD)."),
) -> None:
    """
    Scan your project for security issues, code quality problems, and more.

    By default, runs a quick scan (secrets + quality + SAST + dependencies).
    Use --profile or specific flags to customize what gets scanned.

    Examples:

        codecto scan                     # Quick scan (default)
        codecto scan --secrets           # Only scan for secrets
        codecto scan --profile security  # Security-focused scan
        codecto scan --changed           # Only scan changed files
        codecto scan --all               # Run everything
    """
    setup_logging(verbose=verbose, json_output=json_logs)

    if not quiet:
        print_banner()

    try:
        # ── Resolve modules ──
        modules: list[str] | None = None
        selected_flags = {
            "secrets": secrets,
            "sast": sast,
            "quality": quality,
            "dependencies": dependencies,
            "architecture": architecture,
            "config_audit": config_audit,
            "docker": docker,
            "k8s": k8s,
            "terraform": terraform,
        }
        explicitly_selected = [name for name, enabled in selected_flags.items() if enabled]

        if all_scanners:
            modules = list(selected_flags.keys())
        elif explicitly_selected:
            modules = explicitly_selected

        # ── Determine scan mode ──
        scan_mode = ScanMode.QUICK
        if changed:
            scan_mode = ScanMode.CHANGED
        elif profile:
            scan_mode = ScanMode.PROFILE
        elif all_scanners:
            scan_mode = ScanMode.FULL

        # ── Run orchestrator ──
        from codecto.core.orchestrator import Orchestrator

        orchestrator = Orchestrator(root_path=path.resolve())
        
        # Override config based on CLI flags
        if git_history:
            orchestrator.config.secrets.scan_git_history = True
        if verify_secrets:
            orchestrator.config.secrets.verify_live = True
            
        result = orchestrator.run(
            modules=modules,
            profile=profile,
            scan_mode=scan_mode,
            changed_only=changed,
        )

        # ── Step 8.5: Apply Auto-Fixes ──
        if auto_fix:
            from codecto.fixes.engine import FixEngine
            fix_engine = FixEngine(path.resolve())
            fix_engine.process(result, auto_fix=True)

        # ── Step 10: AI Explanations ──
        if explain:
            import os
            from codecto.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider
            from codecto.ai.reviewer import AIReviewer
            from rich.console import Console

            explain_console = Console()
            explain_console.print("\n[bold magenta]🤖 Generating AI explanations for HIGH/CRITICAL findings...[/bold magenta]")
            
            if os.getenv("DEEPSEEK_API_KEY"):
                provider = DeepSeekProvider()
            elif os.getenv("GLM_API_KEY"):
                provider = GLMProvider()
            else:
                provider = LocalProvider()
                
            reviewer = AIReviewer(provider)
            
            for finding in result.findings:
                if finding.severity.value in ["HIGH", "CRITICAL"]:
                    try:
                        explanation = reviewer.explain_finding(finding)
                        # Append the explanation to the finding description so it renders in print_findings
                        finding.description += f"\n\n**🤖 AI Explanation:**\n{explanation}"
                    except Exception as e:
                        finding.description += f"\n\n**🤖 AI Explanation Failed:** {e}"

        # ── Display results ──
        if not quiet:
            print_discovery(
                languages=dict(
                    zip(result.languages_detected, [100.0 / max(len(result.languages_detected), 1)] * len(result.languages_detected))
                ) if result.languages_detected else {},
                frameworks=result.frameworks_detected,
                files=result.files_scanned,
                lines=result.lines_scanned,
                path=str(path.resolve()),
            )
            print_scores(result)
            print_findings(result)
            print_summary(result)

        # ── Handle output format ──
        if output_format or output_file:
            from codecto.reports.generator import generate_report, infer_format_from_path

            # Determine format
            if output_format:
                fmt = output_format.lower()
            elif output_file:
                fmt = infer_format_from_path(output_file)
            else:
                fmt = "json"

            report_content = generate_report(result, format=fmt, output_path=output_file)

            if output_file:
                if not quiet:
                    from codecto.cli.output.console import print_success
                    print_success(f"Report saved to {output_file} ({fmt} format)")
            else:
                # Print to stdout for piping
                from codecto.cli.output.console import output_console
                output_console.print(report_content)


        # ── CI Gate ──
        if block_critical and result.has_critical():
            raise GateFailure(
                f"Gate failed: {result.critical_count} critical finding(s) detected.",
                exit_code=1,
            )

    except GateFailure as e:
        print_error(str(e))
        raise typer.Exit(code=e.exit_code)

    except CodeCTOError as e:
        print_error(str(e), hint=e.hint)
        raise typer.Exit(code=1)

    except Exception as e:
        print_error(f"Unexpected error: {e}")
        if verbose:
            import traceback
            traceback.print_exc()
        raise typer.Exit(code=1)
