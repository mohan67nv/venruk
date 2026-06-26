"""SaaS control plane CLI (Phase 4G)."""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="GA-11 SaaS control plane — tenant provisioning")
console = Console()


@app.command("provision")
def provision_tenant(
    tenant_id: str = typer.Argument(...),
    name: str = typer.Argument(...),
    region: str = typer.Option("us-east-1", "--region"),
    residency: str = typer.Option("us", "--residency"),
) -> None:
    from venruk.saas.control_plane import SaaSControlPlane

    tenant = SaaSControlPlane().provision(tenant_id, name, region=region, data_residency=residency)
    console.print(f"[green]Provisioned[/green] {tenant.tenant_id} in {tenant.region}")


@app.command("configure-sso")
def configure_sso(
    tenant_id: str = typer.Argument(...),
    provider: str = typer.Argument(..., help="oidc or saml"),
    issuer: str = typer.Option("", "--issuer"),
) -> None:
    from venruk.saas.control_plane import SaaSControlPlane

    tenant = SaaSControlPlane().configure_sso(
        tenant_id, provider, {"issuer": issuer, "provider": provider}
    )
    console.print(f"[green]SSO configured[/green] for {tenant.name} ({tenant.sso_provider})")


@app.command("list")
def list_tenants() -> None:
    from venruk.saas.control_plane import SaaSControlPlane

    table = Table(title="Tenants")
    table.add_column("ID")
    table.add_column("Name")
    table.add_column("Region")
    table.add_column("SSO")
    for t in SaaSControlPlane().list_tenants():
        table.add_row(t.tenant_id, t.name, t.region, t.sso_provider or "—")
    console.print(table)


@app.command("benchmark")
def show_benchmark(
    metric: str = typer.Argument("health_score"),
    value: float = typer.Argument(72.5),
) -> None:
    from venruk.saas.control_plane import SaaSControlPlane

    b = SaaSControlPlane().benchmark(metric, value)
    console.print(
        f"{b.metric}: {b.value} — better than {b.percentile}% "
        f"(n={b.sample_size}, opt-in pilot)"
    )
