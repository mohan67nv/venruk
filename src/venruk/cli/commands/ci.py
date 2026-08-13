import os
from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import print_banner, print_error, print_scores, print_summary, print_findings
from venruk.core.models import Grade, ScanMode, Severity
from venruk.app.scan_service import ScanService
from venruk.core.config import load_config

app = typer.Typer(help="CI/CD Integration Gates")
console = Console(stderr=True)


def _gate_blocking_findings(result, *, severity: Severity) -> list:
    """
    Findings that should block a PR gate.

    Excludes derived architecture/tech-debt signals (root causes, chokepoints)
    so gates reflect actionable scanner results only.
    """
    from venruk.core.models import Finding

    findings: list[Finding] = list(result.findings or [])
    return [
        f
        for f in findings
        if f.severity == severity
        and not f.is_root_cause
        and f.scanner != "tech-debt"
    ]


def _check_analysis_complete(result, con: Console, strict: bool) -> bool:
    """
    F-RC1-3: check whether reachability analysis was complete.

    Always emits a visible warning when ``analysis_complete`` is False.
    When ``strict=True`` also returns False so the caller can exit with
    code 2 (distinct from the findings-based exit code 1).

    Returns True when the analysis was complete (or metadata absent),
    False when analysis was incomplete and strict mode is enabled.
    """
    attack_paths_meta = (result.metadata or {}).get("attack_paths", {})
    analysis_complete = attack_paths_meta.get("analysis_complete", True)
    if analysis_complete:
        return True
    limits_hit = attack_paths_meta.get("limits_hit", {})
    limit_keys = ", ".join(limits_hit.keys()) if limits_hit else "unknown"
    con.print(
        f"\n[bold yellow]⚠ WARNING:[/bold yellow] Reachability analysis incomplete "
        f"(limits hit: {limit_keys}). "
        "UNREACHABLE verdicts may be understated — some findings were not fully analysed. "
        "Review [bold]metadata.attack_paths.analysis_complete[/bold] in the JSON report."
    )
    if strict:
        con.print(
            "\n[bold red]❌ BLOCKED:[/bold red] "
            "--strict-reachability is set. Incomplete reachability analysis is not permitted."
        )
        return False
    return True


@app.command("review-pr")
def review_pr(
    path: Path = typer.Argument(Path("."), help="Project directory to scan."),
    fail_on_high: bool = typer.Option(True, "--fail-on-high", help="Block PR on HIGH findings in addition to CRITICAL."),
    ai: bool = typer.Option(False, "--ai", help="Generate an AI-powered code review summary for the PR."),
    strict_reachability: bool = typer.Option(
        False,
        "--strict-reachability/--no-strict-reachability",
        help=(
            "Exit with code 2 when reachability analysis was incomplete due to "
            "GA-3A guardrails. By default a warning is emitted but the gate passes."
        ),
    ),
    delta_auth: bool = typer.Option(
        False,
        "--delta-auth",
        help="Block PR when newly added API routes lack auth or rate limits (CC-DELTA-*).",
    ),
):
    """
    Run a strict scan optimized for Pull Requests.
    Exits with code 1 if critical (or high) findings are introduced.
    """
    print_banner()
    console.print("🚀 [bold cyan]Running PR Review Gate...[/bold cyan]")
    
    service = ScanService(root_path=path.resolve())

    cfg = load_config(path.resolve())
    persist = cfg.deployment.profile in ("team", "organization", "enterprise")
    result = service.scan(scan_mode=ScanMode.QUICK, persist=persist)

    print_scores(result)
    print_findings(result)
    print_summary(result)

    # Findings-based gates fire first (exit 1) so the most severe issue wins.
    blocking_critical = _gate_blocking_findings(result, severity=Severity.CRITICAL)
    blocking_high = _gate_blocking_findings(result, severity=Severity.HIGH)

    if blocking_critical:
        console.print(
            f"\n[bold red]❌ PR BLOCKED:[/bold red] "
            f"Found {len(blocking_critical)} CRITICAL findings."
        )
        raise typer.Exit(code=1)

    if fail_on_high and blocking_high:
        console.print(
            f"\n[bold red]❌ PR BLOCKED:[/bold red] "
            f"Found {len(blocking_high)} HIGH findings."
        )
        raise typer.Exit(code=1)

    if delta_auth:
        from venruk.core.git import get_changed_files, is_git_repo
        from venruk.scanners.delta import scan_delta_auth

        if is_git_repo(path.resolve()):
            changed = get_changed_files(path.resolve())
            violations = scan_delta_auth(path.resolve(), changed)
            if violations:
                console.print(
                    f"\n[bold red]❌ PR BLOCKED (delta auth):[/bold red] "
                    f"{len(violations)} new API surface issue(s)."
                )
                for violation in violations:
                    console.print(
                        f"  [red]{violation.rule_id}[/red] "
                        f"{violation.file_path}:{violation.line} — {violation.message}"
                    )
                raise typer.Exit(code=1)
        else:
            console.print(
                "[yellow]⚠ --delta-auth skipped:[/yellow] not a git repository."
            )

    # F-RC1-3: warn (or block in strict mode) when reachability analysis incomplete.
    analysis_ok = _check_analysis_complete(result, console, strict=strict_reachability)
    if not analysis_ok:
        raise typer.Exit(code=2)

    if ai:
        console.print("\n[bold magenta]🤖 Generating Gen4 PR Copilot review...[/bold magenta]")
        from venruk.copilot.integrations.github import GitHubPRIntegration
        from rich.markdown import Markdown

        findings_lines = [
            f"- [{f.severity.value}] {f.title} ({f.location.file_path if f.location else 'unknown'})"
            for f in result.findings[:20]
        ]
        summary = "\n".join(findings_lines) or "No findings."
        pr_result = GitHubPRIntegration(path.resolve()).review_pr(
            f"Grade: {result.scores.grade.value}, Critical: {result.critical_count}, High: {result.high_count}\n{summary}",
            owner=os.getenv("GITHUB_REPOSITORY_OWNER", ""),
            repo=os.getenv("GITHUB_REPOSITORY", "").split("/")[-1] if os.getenv("GITHUB_REPOSITORY") else "",
            pr_number=int(os.getenv("GITHUB_PR_NUMBER", "0") or "0"),
            post=bool(os.getenv("GITHUB_TOKEN") and os.getenv("GITHUB_PR_NUMBER")),
        )
        console.print(Markdown(pr_result.body))
        if pr_result.posted:
            console.print("[green]Posted PR comment via GitHub API.[/green]")
        elif pr_result.post_error:
            console.print(f"[dim]PR comment not posted: {pr_result.post_error}[/dim]")

    try:
        from venruk.governance.ci_policy import CIPolicyEngine as PolicyEngine, CIPolicyVerdict as PolicyVerdict

        if cfg.deployment.profile in ("team", "organization", "enterprise"):
            for ev in PolicyEngine().evaluate_scan(result):
                if ev.verdict == PolicyVerdict.BLOCK:
                    console.print(f"\n[bold red]❌ Policy BLOCK:[/bold red] {ev.message}")
                    raise typer.Exit(code=1)

            # Gen1 explain for top critical findings (wiring only — no engine changes)
            try:
                from venruk.intelligence.context import IntelligenceContextProvider
                from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
                from venruk.store import StoreFactory

                store = StoreFactory.resolve(path.resolve())
                load = IntelligenceContextProvider(store).load_latest()
                if load.ok and load.context is not None:
                    platform = EngineeringIntelligencePlatform(context=load.context)
                    platform.analyze()
                    critical = [f for f in result.findings if f.severity == Severity.CRITICAL][:3]
                    for finding in critical:
                        loc = finding.location
                        entity_hint = loc.file_path if loc else finding.id
                        exp = platform.explain(entity_hint)
                        if exp.get("found"):
                            console.print(
                                f"[dim]Gen1 explain ({entity_hint}):[/dim] "
                                f"{exp.get('explanation', exp.get('name', ''))[:120]}"
                            )
            except Exception:
                pass
    except typer.Exit:
        raise
    except Exception:
        pass

    console.print("\n[bold green]✅ PR REVIEW PASSED:[/bold green] No blocking findings detected.")


@app.command("recover")
def recover(
    session_id: str = typer.Argument(..., help="Execution session ID"),
    path: Path = typer.Argument(Path("."), help="Project directory"),
):
    """EEP CI recovery loop for a failed PR gate (requires product.execution.ci_recovery)."""
    from venruk.cli.commands.execute import ci_recover

    ci_recover(session_id, path)


@app.command("release-check")
def release_check(
    path: Path = typer.Argument(Path("."), help="Project directory to scan."),
    strict_reachability: bool = typer.Option(
        False,
        "--strict-reachability/--no-strict-reachability",
        help=(
            "Exit with code 2 when reachability analysis was incomplete due to "
            "GA-3A guardrails. By default a warning is emitted but the gate passes."
        ),
    ),
):
    """
    Strict release gate for production deployments.
    Requires an A or A+ grade, and 0 security findings.
    """
    print_banner()
    console.print("🛡️ [bold magenta]Running Release Check...[/bold magenta]")

    service = ScanService(root_path=path.resolve())
    result = service.scan(scan_mode=ScanMode.FULL, persist=False)

    print_scores(result)
    print_summary(result)

    # Criteria 1: Grade A or A+
    valid_grades = [Grade.A_PLUS, Grade.A]
    if result.scores.grade not in valid_grades:
        console.print(f"\n[bold red]❌ RELEASE BLOCKED:[/bold red] Overall grade is {result.scores.grade.value}. Must be A or A+.")
        raise typer.Exit(code=1)

    # Criteria 2: Zero Security Findings (of any severity)
    security_findings = [f for f in result.findings if f.category.value == "security"]
    if security_findings:
        console.print(f"\n[bold red]❌ RELEASE BLOCKED:[/bold red] Found {len(security_findings)} Security findings.")
        raise typer.Exit(code=1)

    # F-RC1-3: warn (or block in strict mode) when reachability analysis incomplete.
    # Placed after grade/findings gates so exit 1 (findings) takes priority over exit 2 (strict).
    analysis_ok = _check_analysis_complete(result, console, strict=strict_reachability)
    if not analysis_ok:
        raise typer.Exit(code=2)

    console.print("\n[bold green]✅ RELEASE APPROVED:[/bold green] Security and Quality standards met.")
