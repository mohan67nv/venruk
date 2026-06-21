import typer
from rich.console import Console
from rich.markdown import Markdown

from codecto.ai.providers.local import LocalProvider

app = typer.Typer(help="AI interaction commands (Phase 4)")
console = Console()

@app.command("ask")
def ask(
    question: str = typer.Argument(..., help="The question you want to ask the AI."),
    model: str = typer.Option("deepseek-r1", "--model", "-m", help="The Ollama model to use"),
    url: str = typer.Option("http://localhost:11434", "--url", "-u", help="Ollama API URL")
):
    """
    Ask CodeCTO a question about your code or security findings.
    """
    console.print(f"[bold cyan]Asking CodeCTO (Model: {model})...[/bold cyan]")
    
    provider = LocalProvider(model=model, base_url=url)
    
    try:
        # We can implement a spinner here if needed
        response = provider.generate(
            prompt=question, 
            system_prompt="You are CodeCTO, a senior application security engineer and code reviewer."
        )
        
        console.print("\n")
        console.print(Markdown(response))
        console.print("\n")
    except Exception as e:
        console.print(f"[bold red]AI Error:[/bold red] {e}")

