"""
venruk scan — the main scanning command.

Supports module selection, profiles, incremental scanning, and CI gates.
"""

from __future__ import annotations

import os
from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import (
    print_banner,
    print_discovery,
    print_error,
    print_findings,
    print_scores,
    print_summary,
)
from venruk.core.exceptions import VenrukError, GateFailure
from venruk.core.models import ScanMode
from venruk.app.scan_service import ScanService
from venruk.fixes.engine import FixEngine
from venruk.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider
from venruk.ai.reviewer import AIReviewer
from venruk.ai.reviewer_arch import ArchitectureReviewer
from venruk.reports.generator import generate_face_report, generate_report, infer_format_from_path
from venruk.utils.logger import setup_logging


def _apply_auto_fixes(path: Path, result) -> None:
    fix_engine = FixEngine(path)
    fix_engine.process(result, auto_fix=True)


def _run_ai_explanations(result, explain: bool) -> None:
    if not explain:
        return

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
                finding.description += f"\n\n**🤖 AI Explanation:**\n{explanation}"
            except Exception as e:
                finding.description += f"\n\n**🤖 AI Explanation Failed:** {e}"


def _run_ai_arch_review(result, ai_arch: bool, manifest) -> None:
    if not ai_arch:
        return

    arch_console = Console()
    arch_console.print("\n[bold magenta]🏛️ AI Architecture Reviewer analyzing repository structure...[/bold magenta]")

    if os.getenv("DEEPSEEK_API_KEY"):
        provider = DeepSeekProvider()
    elif os.getenv("GLM_API_KEY"):
        provider = GLMProvider()
    else:
        provider = LocalProvider()

    arch_reviewer = ArchitectureReviewer(provider)
    arch_findings = arch_reviewer.review_architecture(manifest)

    if arch_findings:
        arch_console.print(f"[bold green]✓ AI detected {len(arch_findings)} architectural insights![/bold green]")
        result.findings.extend(arch_findings)


def _display_results(result, quiet: bool, path_resolved_str: str) -> None:
    if quiet:
        return

    # Convert languages list to dict for print_discovery
    lang_dict = {}
    if result.languages_detected:
        n = max(len(result.languages_detected), 1)
        for lang in result.languages_detected:
            lang_dict[lang] = 100.0 / n

    print_discovery(
        languages=lang_dict,
        frameworks=result.frameworks_detected,
        files=result.files_scanned,
        lines=result.lines_scanned,
        path=path_resolved_str,
    )
    print_scores(result)
    print_findings(result)
    print_summary(result)


def _handle_output_generation(path: Path, result, output_format, output_file, quiet: bool) -> None:
    if not (output_format or output_file):
        return

    if output_format:
        fmt = output_format.lower()
    elif output_file:
        fmt = infer_format_from_path(output_file)
    else:
        fmt = "json"

    if fmt == "console":
        return

    try:
        report_content = generate_face_report(
            path.resolve(),
            format=fmt if fmt != "md" else "markdown",
            output_path=output_file,
            persist=True,
        )
    except Exception:
        report_content = generate_report(
            result,
            format=fmt if fmt != "md" else "markdown",
            output_path=output_file,
            project_root=path.resolve(),
        )

    if output_file:
        if not quiet:
            from venruk.cli.output.console import print_success
            print_success(f"Report saved to {output_file} ({fmt} format)")
    else:
        from venruk.cli.output.console import output_console
        output_console.print(report_content)


def _persist_scan_to_store(project_root: Path, result) -> None:
    """Deprecated: use ScanService.persist_scan() — kept for import compat."""
    ScanService(root_path=project_root).persist_scan(result)


def _resolve_modules_and_mode(
    secrets: bool,
    sast: bool,
    quality: bool,
    dependencies: bool,
    architecture: bool,
    config_audit: bool,
    docker: bool,
    k8s: bool,
    terraform: bool,
    external: bool,
    all_scanners: bool,
    changed: bool,
    profile: str | None,
) -> tuple[list[str] | None, ScanMode]:
    """Determine which modules to run and the scan mode from CLI flags."""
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
        "external": external,
    }
    explicitly_selected = [name for name, enabled in selected_flags.items() if enabled]

    if all_scanners:
        from venruk.core.constants import normalize_scanner_modules

        modules = normalize_scanner_modules(list(selected_flags.keys()))
    elif explicitly_selected:
        from venruk.core.constants import normalize_scanner_modules

        modules = normalize_scanner_modules(explicitly_selected)

    scan_mode = ScanMode.QUICK
    if changed:
        scan_mode = ScanMode.CHANGED
    elif profile:
        scan_mode = ScanMode.PROFILE
    elif all_scanners:
        scan_mode = ScanMode.FULL

    return modules, scan_mode


def _maybe_apply_auto_fixes(auto_fix: bool, path: Path, result) -> None:
    """Apply automatic fixes if requested."""
    if auto_fix:
        _apply_auto_fixes(path.resolve(), result)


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
    external: bool = typer.Option(False, "--external", help="Run external ingestion scanner only (SARIF/Semgrep/Trivy)."),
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
    ai_filter: bool = typer.Option(False, "--ai-filter", help="Use AI to automatically drop false positives."),
    ai_arch: bool = typer.Option(False, "--ai-arch", help="Use AI to review full repository architecture."),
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
    no_store: bool = typer.Option(False, "--no-store", help="Do not persist scan to Intelligence Store."),
    with_runners: str | None = typer.Option(
        None,
        "--with",
        help="Compose OSS scanners before native scan: semgrep,trivy,gitleaks.",
    ),
) -> None:
    """
    Scan your project for security issues, code quality problems, and more.

    By default, runs a quick scan (secrets + quality + SAST + dependencies).
    Use --profile or specific flags to customize what gets scanned.

    Examples:

        venruk scan                     # Quick scan (default)
        venruk scan --secrets           # Only scan for secrets
        venruk scan --profile security  # Security-focused scan
        venruk scan --changed           # Only scan changed files
        venruk scan --all               # Run everything
        venruk scan . --with semgrep,trivy,gitleaks  # Compose OSS scanners
    """
    setup_logging(verbose=verbose, json_output=json_logs)

    if not quiet:
        print_banner()

    try:
        modules, scan_mode = _resolve_modules_and_mode(
            secrets=secrets,
            sast=sast,
            quality=quality,
            dependencies=dependencies,
            architecture=architecture,
            config_audit=config_audit,
            docker=docker,
            k8s=k8s,
            terraform=terraform,
            external=external,
            all_scanners=all_scanners,
            changed=changed,
            profile=profile,
        )

        service = ScanService(root_path=path.resolve())

        if git_history:
            service.config.secrets.scan_git_history = True
        if verify_secrets:
            service.config.secrets.verify_live = True

        runner_list: list[str] | None = None
        if with_runners:
            runner_list = [r.strip() for r in with_runners.split(",") if r.strip()]

        result = service.scan(
            modules=modules,
            profile=profile,
            scan_mode=scan_mode,
            changed_only=changed,
            ai_filter=ai_filter,
            persist=not no_store,
            with_runners=runner_list,
        )

        _maybe_apply_auto_fixes(auto_fix, path, result)
        _run_ai_explanations(result, explain)
        _run_ai_arch_review(result, ai_arch, service.last_manifest)

        _display_results(result, quiet, str(path.resolve()))
        _handle_output_generation(path, result, output_format, output_file, quiet)

        if block_critical and result.has_critical():
            raise GateFailure(
                f"Gate failed: {result.critical_count} critical finding(s) detected.",
                exit_code=1,
            )

    except GateFailure as e:
        print_error(str(e))
        raise typer.Exit(code=e.exit_code)

    except VenrukError as e:
        print_error(str(e), hint=e.hint)
        raise typer.Exit(code=1)

    except Exception as e:
        print_error(f"Unexpected error: {e}")
        if verbose:
            import traceback
            traceback.print_exc()
        raise typer.Exit(code=1)