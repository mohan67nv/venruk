"""Venruk Engineering Copilot — GA-10 store-backed (Phase 3)."""
from __future__ import annotations

import os
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt

from venruk.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.kernel import CopilotConfig, CopilotKernel
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.ai_adapter import AIProviderAdapter
from venruk.copilot.providers.mock import MockProvider
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory

load_dotenv()

app = typer.Typer(help="Engineering Copilot")
console = Console()


def _resolve_provider(provider_name: str, model: str, url: str):
    if provider_name == "mock":
        return MockProvider()
    if provider_name == "deepseek":
        return AIProviderAdapter(DeepSeekProvider())
    if provider_name == "glm":
        return AIProviderAdapter(GLMProvider())
    return AIProviderAdapter(LocalProvider(model=model, base_url=url))


def _load_platform_result(project_root: Path):
    store = StoreFactory.resolve(project_root)
    load = IntelligenceContextProvider(store).load_latest()
    if not load.ok or load.context is None:
        return None, load.message or "No scans in store. Run `venruk scan` first."
    platform = EngineeringIntelligencePlatform(context=load.context)
    return platform.analyze(), None


def run_copilot(
    path: Path = typer.Argument(Path("."), help="Project root."),
    provider_name: str = typer.Option(
        "auto", "--provider", "-p", help="Provider: auto, deepseek, glm, local, mock"
    ),
    model: str = typer.Option("deepseek-r1", "--model", "-m", help="Ollama model (local)."),
    url: str = typer.Option("http://localhost:11434", "--url", "-u", help="Ollama URL (local)."),
) -> None:
    """Launch interactive copilot over Intelligence Store (GA-10)."""
    root = path.resolve()

    if provider_name == "auto":
        if os.getenv("DEEPSEEK_API_KEY"):
            provider_name = "deepseek"
        elif os.getenv("GLM_API_KEY"):
            provider_name = "glm"
        elif os.getenv("VENRUK_COPILOT_MOCK"):
            provider_name = "mock"
        else:
            provider_name = "local"

    platform_result, err = _load_platform_result(root)
    if err:
        console.print(f"[yellow]{err}[/yellow]")
        console.print("[dim]Continuing with limited evidence (mock mode).[/dim]")
        provider_name = "mock"

    kernel = CopilotKernel(
        context_builder=ContextBuilder(),
        prompt_assembler=PromptAssembler(),
        provider=_resolve_provider(provider_name, model, url),
        config=CopilotConfig(model_provider=provider_name),
    )

    console.print(f"[bold cyan]Venruk Copilot Ready[/bold cyan] (Provider: {provider_name})")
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
                    console.print("[cyan]Commands: /help, /risk, /explain <entity_id>, /clear[/cyan]")
                    continue
                if cmd == "/clear":
                    console.print("[green]Session cleared (store-backed — no local memory file).[/green]")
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
                        exp = platform.explain(entity_id)
                        console.print(exp)
                    continue
                else:
                    console.print(f"[yellow]Unknown command '{cmd}'[/yellow]")
                    continue

            with console.status("[bold cyan]Copilot is thinking...[/bold cyan]"):
                response = kernel.ask(user_input, platform_result)

            console.print("\n")
            console.print(Markdown(response.answer))
            if response.citations:
                console.print(f"[dim]Citations: {', '.join(response.citations)}[/dim]")

        except KeyboardInterrupt:
            break
        except Exception as exc:
            console.print(f"[bold red]Error:[/bold red] {exc}")

    console.print("\n[bold cyan]Copilot session ended.[/bold cyan]")
