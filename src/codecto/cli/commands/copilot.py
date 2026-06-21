import os
import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt

import json
from codecto.ai.providers import LocalProvider, DeepSeekProvider, GLMProvider
from codecto.core.cache import CacheManager
from codecto.intelligence.graph import KnowledgeGraph
from codecto.intelligence.ownership import OwnershipEngine
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

app = typer.Typer(help="Engineering Copilot")
console = Console()

MEMORY_FILE = Path(".codecto-memory.json")

def _load_memory() -> list[dict]:
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def _save_memory(memory: list[dict]):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)

def _build_context() -> str:
    """Builds the AI context from the cached findings and Knowledge Graph."""
    cache = CacheManager(Path("."))
    cached_files = cache._cache_data.get("files", {})
    
    total_findings = 0
    vuln_files = 0
    high_risk_issues = []
    ownership = OwnershipEngine(Path("."))
    
    for fp, info in cached_files.items():
        if "findings" in info and info["findings"]:
            vuln_files += 1
            owner_info = ownership.get_owner(fp)
            for f_dict in info["findings"]:
                total_findings += 1
                if f_dict.get("severity") in ("CRITICAL", "HIGH"):
                    high_risk_issues.append(f"{f_dict.get('title')} in {fp} (Owned by: {owner_info['team']})")

    context = f"""
Codebase Context:
- Vulnerable Files: {vuln_files}
- Total Findings: {total_findings}

Top Risks with Ownership:
"""
    for risk in high_risk_issues[:10]:
        context += f"- {risk}\n"
        
    return context


def run_copilot(
    provider_name: str = typer.Option("auto", "--provider", "-p", help="Provider to use: auto, deepseek, glm, or local"),
    model: str = typer.Option("deepseek-r1", "--model", "-m", help="The Ollama model to use (if local)"),
    url: str = typer.Option("http://localhost:11434", "--url", "-u", help="Ollama API URL (if local)")
):
    """
    Launch the interactive CodeCTO Engineering Copilot.
    """
    if provider_name == "auto":
        if os.getenv("DEEPSEEK_API_KEY"):
            provider_name = "deepseek"
        elif os.getenv("GLM_API_KEY"):
            provider_name = "glm"
        else:
            provider_name = "local"

    console.print(f"[bold cyan]CodeCTO Copilot Ready[/bold cyan] (Provider: {provider_name})")
    console.print("[dim]Type 'exit' or 'quit' to end the session.[/dim]\n")
    
    if provider_name == "deepseek":
        provider = DeepSeekProvider()
    elif provider_name == "glm":
        provider = GLMProvider()
    else:
        provider = LocalProvider(model=model, base_url=url)

    context = _build_context()
    system_prompt = f"""You are CodeCTO Copilot, an elite DevSecOps Engineering Assistant.
Use the following context about the user's project to answer their questions:
{context}

Respond concisely and accurately. Use Markdown for formatting.
"""

    chat_history = _load_memory()

    while True:
        try:
            user_input = Prompt.ask("\n[bold green]>[/bold green]")
            if user_input.lower() in ("exit", "quit"):
                break
            if not user_input.strip():
                continue

            chat_history.append({"role": "user", "content": user_input})
            
            # Handle Slash Commands
            if user_input.startswith("/"):
                cmd = user_input.split()[0].lower()
                if cmd == "/help":
                    console.print("[cyan]Commands: /help, /risk, /ownership, /clear[/cyan]")
                    chat_history.pop()
                    continue
                elif cmd == "/clear":
                    chat_history = []
                    _save_memory(chat_history)
                    console.print("[green]Session memory cleared.[/green]")
                    continue
                elif cmd == "/risk":
                    user_input = "What are the top risks in this project? Format as a list."
                elif cmd == "/ownership":
                    user_input = "Who owns the most vulnerable files in this project?"
                else:
                    console.print(f"[yellow]Unknown command '{cmd}'[/yellow]")
                    chat_history.pop()
                    continue
                    
            # Memory Persistence
            history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history[-10:]])
            full_prompt = f"Historical Session Memory:\n{history_text}\n\nCurrent Question: {user_input}"
            
            with console.status("[bold cyan]Copilot is thinking...[/bold cyan]"):
                response = provider.generate(prompt=full_prompt, system_prompt=system_prompt)
            
            chat_history.append({"role": "assistant", "content": response})
            _save_memory(chat_history)
            
            console.print("\n")
            console.print(Markdown(response))
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] {e}")

    console.print("\n[bold cyan]Copilot session ended.[/bold cyan]")
