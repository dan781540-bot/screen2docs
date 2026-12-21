import os
import shutil
import tempfile
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from .analyzer import analyze_frames
from .builder import build_markdown
from .extractor import extract_keyframes


load_dotenv()
app = typer.Typer(add_completion=False, help="🎬 Screen2Docs: Convert screen recordings into Markdown guides.")
console = Console()


@app.command()
def generate(
    video: Path = typer.Argument(..., exists=True, readable=True, help="Path to screen recording (.mp4, .mov, .mkv)"),
    output: Path = typer.Option(Path("./output_docs"), "--output", "-o", help="Output folder for Markdown and images"),
    model: str = typer.Option(
        os.getenv("SCREEN2DOCS_MODEL", "gpt-4o-mini"),
        "--model",
        "-m",
        help="Vision model name (e.g., gpt-4o-mini, gemini-2.0-flash, qwen2.5vl:7b)",
    ),
    base_url: str | None = typer.Option(
        os.getenv("SCREEN2DOCS_BASE_URL"),
        "--base-url",
        help="Custom OpenAI-compatible endpoint (e.g. http://localhost:11434/v1 for Ollama)",
    ),
    api_key: str | None = typer.Option(
        None,
        "--api-key",
        help="API key (defaults to OPENAI_API_KEY env var, or 'ollama' for local models)",
    ),
    lang: str = typer.Option("ru", "--lang", "-l", help="Output documentation language (ru, en, es, de, etc.)"),
    context: str | None = typer.Option(None, "--context", "-c", help="Optional hint about what is shown in the video"),
    annotate: bool = typer.Option(True, "--annotate/--no-annotate", help="Draw red highlight boxes & step badges"),
    sensitivity: float = typer.Option(0.008, "--diff-threshold", help="UI change sensitivity (lower = more frames)"),
    max_frames: int = typer.Option(25, "--max-frames", help="Maximum keyframes to send to the Vision model"),
) -> None:
    resolved_key = api_key or os.getenv("OPENAI_API_KEY") or ("ollama" if base_url else None)
    if not resolved_key:
        console.print(
            "[bold red]Error:[/bold red] Missing API key. Set [cyan]OPENAI_API_KEY[/cyan] "
            "or use [cyan]--base-url http://localhost:11434/v1[/cyan] for local Ollama."
        )
        raise typer.Exit(code=1)

    console.print(
        Panel.fit(
            f"[bold cyan]Screen2Docs[/bold cyan] 🎬 ➔ 📄\n"
            f"[dim]Video:[/dim] {video.name}  |  [dim]Model:[/dim] {model}  |  [dim]Lang:[/dim] {lang}",
            border_style="cyan",
        )
    )

    temp_dir = Path(tempfile.mkdtemp(prefix="screen2docs_"))
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            t1 = progress.add_task("🔍 Detecting settled UI states via OpenCV...", total=None)
            keyframes = extract_keyframes(
                video_path=video,
                temp_dir=temp_dir,
                diff_threshold=sensitivity,
                max_frames=max_frames,
            )
            progress.update(t1, completed=True, description=f"✅ Extracted [bold]{len(keyframes)}[/bold] candidate keyframes")

            if not keyframes:
                console.print("[bold red]No frames could be extracted from the video.[/bold red]")
                raise typer.Exit(code=1)

            t2 = progress.add_task(f"🧠 Analyzing workflow with Vision AI ([cyan]{model}[/cyan])...", total=None)
            doc = analyze_frames(
                keyframes=keyframes,
                model=model,
                api_key=resolved_key,
                base_url=base_url,
                language=lang,
                context_hint=context,
            )
            progress.update(t2, completed=True, description=f"✅ Synthesized [bold]{len(doc.steps)}[/bold] clean documentation steps")

            t3 = progress.add_task("🎨 Annotating screenshots & building Markdown...", total=None)
            md_path = build_markdown(
                doc=doc,
                keyframes=keyframes,
                output_dir=output,
                annotate=annotate,
                filename="guide.md",
            )
            progress.update(t3, completed=True, description="✅ Guide saved successfully!")

        console.print(f"\n🎉 [bold green]Done![/bold green] Your documentation is ready at: [underline cyan]{md_path}[/underline cyan]")

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    app()
