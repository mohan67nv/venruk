"""Autonomous engineering CLI — Gen5 governed actions (Phase 4F)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Gen5 Autonomous Engineering — governed actions")
console = Console()


@app.command("propose")
def propose_action(
    action_type: str = typer.Argument(..., help="policy_fix | scan_schedule | consolidation_ticket | jira_ticket"),
    description: str = typer.Argument(..., help="Action description."),
    evidence: str = typer.Option("", "--evidence", "-e", help="Comma-separated evidence refs."),
    tenant_id: str = typer.Option("default", "--tenant-id"),
) -> None:
    """Propose a governed action (requires approval before execution)."""
    from venruk.autonomous.engine import AutonomousEngine

    refs = tuple(x.strip() for x in evidence.split(",") if x.strip())
    action = AutonomousEngine().propose(action_type, description, refs, tenant_id=tenant_id)
    console.print(f"[green]Proposed[/green] {action.action_id} ({action.status.value})")


@app.command("approve")
def approve_action(
    action_id: str = typer.Argument(..., help="Action ID to approve."),
    approver: str = typer.Option("human", "--approver"),
) -> None:
    from venruk.autonomous.engine import AutonomousEngine

    engine = AutonomousEngine()
    action = next((a for a in engine.list_actions() if a.action_id == action_id), None)
    if not action:
        console.print(f"[red]Action not found:[/red] {action_id}")
        raise typer.Exit(1)
    engine.approve(action, approver=approver)
    console.print(f"[green]Approved[/green] {action_id}")


@app.command("execute")
def execute_action(
    action_id: str = typer.Argument(..., help="Approved action ID."),
) -> None:
    from venruk.autonomous.engine import AutonomousEngine

    engine = AutonomousEngine()
    action = next((a for a in engine.list_actions() if a.action_id == action_id), None)
    if not action:
        console.print(f"[red]Action not found:[/red] {action_id}")
        raise typer.Exit(1)

    def _executor(a):
        if a.action_type == "jira_ticket":
            from venruk.integrations.jira import jira_ticket_executor

            return jira_ticket_executor(a)
        return {"status": "simulated", "action_type": a.action_type, "ticket": f"SIM-{a.action_id[:8]}"}

    outcome = engine.execute(action, _executor)
    console.print(f"[green]Executed[/green] → {outcome}")


@app.command("audit")
def action_audit(tail: int = typer.Option(20, "--tail", "-n")) -> None:
    from venruk.autonomous.engine import AutonomousEngine

    events = AutonomousEngine().export_audit_tail(tail)
    for ev in events:
        console.print(ev)
