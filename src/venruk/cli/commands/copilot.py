"""Venruk Engineering Copilot — GA-10 v2.0 store-backed."""
from __future__ import annotations

import os
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt

from venruk.copilot.config import CopilotConfig
from venruk.copilot.conversation.engine import ConversationEngine
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.providers.registry import ProviderRegistry
from venruk.copilot.providers.router import ModelRouter
from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.core.config import load_config

load_dotenv()

app = typer.Typer(help="Engineering Copilot")
console = Console()


def _load_platform_result(project_root: Path):
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
    from venruk.store import StoreFactory

    store = StoreFactory.resolve(project_root)
    load = IntelligenceContextProvider(store).load_latest()
    if not load.ok or load.context is None:
        return None, load.message or "No scans in store. Run `venruk scan` first."
    platform = EngineeringIntelligencePlatform(context=load.context)
    return platform.analyze(), None


def _build_engine(provider_name: str) -> ConversationEngine:
    cfg = CopilotConfig(model_provider=provider_name)
    if provider_name == "mock":
        from venruk.copilot.providers.mock import MockProvider

        reg = ProviderRegistry()
        reg.register(MockProvider())
        kernel = CopilotKernel(cfg, router=ModelRouter(reg))
    else:
        kernel = CopilotKernel(cfg, router=ModelRouter.with_defaults())
    return ConversationEngine(kernel)


def run_copilot(
    path: Path = typer.Argument(Path("."), help="Project root."),
    provider_name: str = typer.Option(
        "auto", "--provider", "-p", help="Provider: auto, deepseek, glm, local, mock"
    ),
) -> None:
    """Launch interactive copilot over Intelligence Store (Gen4 v2.0)."""
    root = path.resolve()

    if provider_name == "auto":
        if os.getenv("DEEPSEEK_API_KEY"):
            provider_name = "deepseek"
        elif os.getenv("GLM_API_KEY"):
            provider_name = "glm"
        elif os.getenv("VENRUK_COPILOT_MOCK"):
            provider_name = "mock"
        else:
            provider_name = "mock"

    platform_result, err = _load_platform_result(root)
    if err:
        console.print(f"[yellow]{err}[/yellow]")
        console.print("[dim]Continuing with limited evidence.[/dim]")
        provider_name = "mock"

    engine = _build_engine(provider_name)
    session_id = engine.start_session(project_root=str(root))

    cfg = load_config(root)
    fabric = None
    if cfg.deployment.profile in ("team", "organization", "enterprise"):
        fabric = IntelligenceRuntimeOrchestrator(root, config=cfg).resolve_fabric()

    console.print(f"[bold cyan]Venruk Copilot Ready[/bold cyan] (Gen4 v2.0, provider: {provider_name})")
    if platform_result:
        console.print(
            f"[dim]Evidence: scan {platform_result.scan_id}, "
            f"{platform_result.finding_count} findings[/dim]"
        )
    console.print("[dim]Type 'exit' or 'quit' to end. Commands: /help, /risk, /explain[/dim]\n")

    while True:
        try:
            user_input = Prompt.ask("\n[bold green]>[/bold green]")
            if user_input.lower() in ("exit", "quit"):
                break
            if not user_input.strip():
                continue

            if user_input.startswith("/"):
                cmd = user_input.split()[0].lower()
                if cmd == "/help":
                    console.print("[cyan]Commands: /help, /risk, /explain <entity_id>[/cyan]")
                    continue
                if cmd == "/risk":
                    user_input = "What are the top security risks based on stored intelligence?"
                elif cmd == "/explain":
                    parts = user_input.split(maxsplit=1)
                    if len(parts) < 2:
                        console.print("[yellow]Usage: /explain <entity_id>[/yellow]")
                        continue
                    entity_id = parts[1].strip()
                    if platform_result is None:
                        console.print("[yellow]No store evidence loaded.[/yellow]")
                        continue
                    store = StoreFactory.resolve(root)
                    load = IntelligenceContextProvider(store).load_latest()
                    if load.context:
                        platform = EngineeringIntelligencePlatform(context=load.context)
                        console.print(platform.explain(entity_id))
                    continue
                else:
                    console.print(f"[yellow]Unknown command '{cmd}'[/yellow]")
                    continue

            with console.status("[bold cyan]Copilot is thinking...[/bold cyan]"):
                response = engine.ask(
                    session_id, user_input, platform_result, fabric=fabric
                )

            console.print("\n")
            console.print(Markdown(response.answer))
            if response.citations:
                console.print(f"[dim]Citations: {', '.join(response.citations)}[/dim]")

        except KeyboardInterrupt:
            break
        except Exception as exc:
            console.print(f"[bold red]Error:[/bold red] {exc}")

    snapshot = engine.end_session(session_id)
    console.print(f"\n[bold cyan]Session ended.[/bold cyan] Snapshot: {snapshot.snapshot_id}")
