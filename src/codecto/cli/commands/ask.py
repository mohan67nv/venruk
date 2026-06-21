import os
import typer
from rich.console import Console
from rich.markdown import Markdown

from codecto.ai.providers import LocalProvider, DeepSeekProvider, GLMProvider
from dotenv import load_dotenv

load_dotenv()

app = typer.Typer(help="AI interaction commands (Phase 4 & 9)")
console = Console()

@app.command("ask")
def ask(
    question: str = typer.Argument(default="", help="The question you want to ask the AI."),
    compliance: bool = typer.Option(False, "--compliance", help="Generate a compliance (SOC2/GDPR) audit report based on recent scans."),
    provider_name: str = typer.Option("auto", "--provider", "-p", help="Provider to use: auto, deepseek, glm, or local"),
    model: str = typer.Option("deepseek-r1", "--model", "-m", help="The Ollama model to use (if local)"),
    url: str = typer.Option("http://localhost:11434", "--url", "-u", help="Ollama API URL (if local)")
):
    """
    Ask CodeCTO a question about your code, or run an AI compliance audit.
    """
    if not question and not compliance:
        console.print("[bold red]You must provide a question or use the --compliance flag.[/bold red]")
        raise typer.Exit(code=1)

    if provider_name == "auto":
        if os.getenv("DEEPSEEK_API_KEY"):
            provider_name = "deepseek"
        elif os.getenv("GLM_API_KEY"):
            provider_name = "glm"
        else:
            provider_name = "local"

    action_text = "Running Compliance Audit" if compliance else "Asking CodeCTO"
    console.print(f"[bold cyan]{action_text} (Provider: {provider_name})...[/bold cyan]")
    
    if provider_name == "deepseek":
        provider = DeepSeekProvider()
    elif provider_name == "glm":
        provider = GLMProvider()
    else:
        provider = LocalProvider(model=model, base_url=url)
    
    try:
        if compliance:
            from codecto.ai.reviewer import AIReviewer
            from codecto.core.cache import CacheManager
            from pathlib import Path
            
            cache_manager = CacheManager(Path("."))
            findings = []
            cached_files = cache_manager._cache_data.get("files", {})
            for fp, info in cached_files.items():
                if "findings" in info:
                    for f_dict in info["findings"]:
                        try:
                            findings.append(cache_manager._dict_to_finding(f_dict))
                        except:
                            pass
                            
            reviewer = AIReviewer(provider)
            response = reviewer.analyze_compliance(findings)
        else:
            response = provider.generate(
                prompt=question, 
                system_prompt="You are CodeCTO, a senior application security engineer and code reviewer."
            )
        
        console.print("\n")
        console.print(Markdown(response))
        console.print("\n")
    except Exception as e:
        console.print(f"[bold red]AI Error:[/bold red] {e}")

