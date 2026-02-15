"""CLI entry point for the CMO Marketing Automation Agent."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from cmo_agent.agent import create_agent
from cmo_agent.config import load_config
from cmo_agent.integrations.notebooklm import NotebookLMRAG

app = typer.Typer(
    name="cmo-agent",
    help="CMO Marketing Automation Agent — powered by Claude, Bright Data, NotebookLM, and Gemini.",
    no_args_is_help=True,
)
console = Console()


def _run(coro):
    """Run an async coroutine from sync CLI context."""
    return asyncio.run(coro)


# ── Interactive Session ───────────────────────────────────────────────


@app.command()
def chat(
    message: str = typer.Argument(..., help="Message to send to the CMO agent"),
    model: str = typer.Option("", "--model", "-m", help="Override the model to use"),
):
    """Send a free-form message to the CMO agent."""
    config = load_config()
    if model:
        config.agent_model = model
    agent = create_agent(config)

    async def _run_chat():
        try:
            response = await agent.chat(message)
            console.print(Panel(response, title="CMO Agent", border_style="blue"))
        finally:
            await agent.close()

    _run(_run_chat())


@app.command()
def interactive():
    """Start an interactive CMO agent session with all tools enabled."""
    agent = create_agent()

    async def _run_interactive():
        try:
            console.print(
                Panel(
                    "[bold]CMO Marketing Automation Agent[/bold]\n"
                    "All tools active: Bright Data scraper, NotebookLM RAG, Gemini creative\n"
                    "Agent Teams: experimental multi-agent coordination enabled\n\n"
                    "Type your marketing tasks. Type 'quit' to exit.",
                    title="Session Started",
                    border_style="green",
                )
            )
            await agent.start_interactive_session()

            while True:
                try:
                    user_input = console.input("[bold cyan]CMO > [/bold cyan]")
                except (EOFError, KeyboardInterrupt):
                    break
                if user_input.strip().lower() in ("quit", "exit", "q"):
                    break
                if not user_input.strip():
                    continue

                response = await agent.chat(user_input)
                console.print(Panel(response, title="Agent", border_style="blue"))

        finally:
            await agent.close()
            console.print("[dim]Session ended.[/dim]")

    _run(_run_interactive())


# ── Market Research ───────────────────────────────────────────────────


@app.command()
def research(
    topic: str = typer.Argument(..., help="Market/industry topic to research"),
    competitors: Optional[list[str]] = typer.Option(None, "--competitor", "-c", help="Competitor URLs"),
    questions: Optional[list[str]] = typer.Option(None, "--question", "-q", help="Research questions"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Run a market research workflow."""
    agent = create_agent()

    async def _run_research():
        try:
            console.print(f"[bold]Researching:[/bold] {topic}")
            report = await agent.run_market_research(
                topic=topic,
                competitor_urls=competitors,
                questions=questions,
            )
            if output:
                report.save(output)
                console.print(f"[green]Report saved to {output}[/green]")

            # Display summary
            table = Table(title=f"Market Research: {topic}")
            table.add_column("Aspect", style="cyan")
            table.add_column("Details")
            table.add_row("Competitors analyzed", str(len(report.competitors)))
            table.add_row("Insights generated", str(len(report.market_insights)))
            table.add_row("Knowledge base ID", report.knowledge_base_id)
            console.print(table)

            for insight in report.market_insights:
                console.print(Panel(
                    f"[bold]{insight.get('question', 'Insight')}[/bold]\n\n"
                    f"{insight.get('answer', '')}",
                    border_style="cyan",
                ))
        finally:
            await agent.close()

    _run(_run_research())


# ── Content Creation ──────────────────────────────────────────────────


@app.command()
def content(
    topic: str = typer.Argument(..., help="Content topic"),
    content_type: str = typer.Option("blog", "--type", "-t", help="Content type (blog, social, email, ad)"),
    audience: str = typer.Option("general", "--audience", "-a", help="Target audience"),
    messages: Optional[list[str]] = typer.Option(None, "--message", "-m", help="Key messages"),
    tone: str = typer.Option("professional", "--tone", help="Content tone"),
    visuals: bool = typer.Option(True, "--visuals/--no-visuals", help="Generate visual assets"),
    video: bool = typer.Option(False, "--video/--no-video", help="Generate video"),
    kb_id: Optional[str] = typer.Option(None, "--kb", help="NotebookLM knowledge base ID"),
):
    """Create a content piece with copy and optional visuals."""
    agent = create_agent()

    async def _run_content():
        try:
            console.print(f"[bold]Creating {content_type} content:[/bold] {topic}")
            piece = await agent.create_content(
                topic=topic,
                content_type=content_type,
                target_audience=audience,
                key_messages=messages or [topic],
                tone=tone,
                knowledge_base_id=kb_id,
                include_visuals=visuals,
                include_video=video,
            )
            console.print(Panel(piece.body, title=piece.title, border_style="green"))
            if piece.images:
                console.print(f"[green]Images generated:[/green] {len(piece.images)} files")
                for img in piece.images:
                    console.print(f"  {img}")
            if piece.video:
                console.print(f"[green]Video generated:[/green] {piece.video}")
        finally:
            await agent.close()

    _run(_run_content())


# ── Campaign Management ──────────────────────────────────────────────


@app.command()
def campaign(
    product: str = typer.Argument(..., help="Product or brand name"),
    objective: str = typer.Option(..., "--objective", "-obj", help="Campaign objective"),
    audience: str = typer.Option("general", "--audience", "-a", help="Target audience"),
    messages: Optional[list[str]] = typer.Option(None, "--message", "-m", help="Key messages"),
    budget: float = typer.Option(0.0, "--budget", "-b", help="Total campaign budget"),
    start_date: str = typer.Option("", "--start", help="Start date (YYYY-MM-DD)"),
    end_date: str = typer.Option("", "--end", help="End date (YYYY-MM-DD)"),
    kb_id: Optional[str] = typer.Option(None, "--kb", help="NotebookLM knowledge base ID"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Plan and produce a complete marketing campaign."""
    agent = create_agent()

    async def _run_campaign():
        try:
            console.print(f"[bold]Planning campaign:[/bold] {product} — {objective}")
            plan = await agent.plan_campaign(
                product_name=product,
                objective=objective,
                target_audience=audience,
                key_messages=messages or [objective],
                budget=budget,
                start_date=start_date,
                end_date=end_date,
                knowledge_base_id=kb_id,
            )
            if output:
                plan.save(output)

            # Display summary
            table = Table(title=f"Campaign: {plan.name}")
            table.add_column("Detail", style="cyan")
            table.add_column("Value")
            table.add_row("Objective", plan.objective)
            table.add_row("Audience", plan.target_audience)
            table.add_row("Channels", str(len(plan.channels)))
            table.add_row("Content pieces", str(len(plan.content_pieces)))
            table.add_row("Budget", f"${plan.total_budget:,.2f}")
            table.add_row("Timeline", f"{plan.start_date} to {plan.end_date}")
            console.print(table)

            console.print(Panel(plan.strategy_doc[:2000], title="Strategy", border_style="green"))
        finally:
            await agent.close()

    _run(_run_campaign())


# ── Creatives ─────────────────────────────────────────────────────────


@app.command()
def creatives(
    product: str = typer.Argument(..., help="Product or brand name"),
    description: str = typer.Option(..., "--desc", "-d", help="Product/campaign description"),
    style: str = typer.Option("professional", "--style", "-s", help="Visual style"),
):
    """Generate ad creatives (images + video) for a product."""
    agent = create_agent()

    async def _run_creatives():
        try:
            console.print(f"[bold]Generating creatives for:[/bold] {product}")
            result = await agent.generate_creatives(
                product_name=product,
                description=description,
                style=style,
            )
            console.print(Panel(
                json.dumps(result, indent=2, default=str),
                title="Generated Creatives",
                border_style="magenta",
            ))
        finally:
            await agent.close()

    _run(_run_creatives())


# ── Analytics ─────────────────────────────────────────────────────────


@app.command()
def analyze(
    campaign_name: str = typer.Argument(..., help="Campaign name to analyze"),
    metrics_file: Path = typer.Option(..., "--metrics", "-f", help="JSON file with metrics data"),
    period: str = typer.Option("", "--period", "-p", help="Reporting period"),
    kb_id: Optional[str] = typer.Option(None, "--kb", help="NotebookLM knowledge base ID"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Analyze campaign performance from a metrics JSON file."""
    agent = create_agent()

    async def _run_analyze():
        try:
            metrics_data = json.loads(metrics_file.read_text())
            console.print(f"[bold]Analyzing:[/bold] {campaign_name}")
            report = await agent.analyze_campaign(
                campaign_name=campaign_name,
                metrics_data=metrics_data,
                period=period,
                knowledge_base_id=kb_id,
            )
            if output:
                report.save(output)

            # Display insights
            table = Table(title=f"Analysis: {campaign_name}")
            table.add_column("#", style="dim")
            table.add_column("Insight")
            for i, insight in enumerate(report.insights, 1):
                table.add_row(str(i), insight)
            console.print(table)

            if report.recommendations:
                rec_table = Table(title="Recommendations")
                rec_table.add_column("#", style="dim")
                rec_table.add_column("Recommendation")
                for i, rec in enumerate(report.recommendations, 1):
                    rec_table.add_row(str(i), rec)
                console.print(rec_table)
        finally:
            await agent.close()

    _run(_run_analyze())


# ── Knowledge Base Management ─────────────────────────────────────────


@app.command()
def kb_create(
    title: str = typer.Argument(..., help="Knowledge base title"),
    urls: Optional[list[str]] = typer.Option(None, "--url", "-u", help="Source URLs"),
):
    """Create a NotebookLM knowledge base for marketing research."""
    config = load_config()
    rag = NotebookLMRAG(config=config)

    async def _run_kb():
        kb_id = await rag.create_knowledge_base(title=title, urls=urls)
        console.print(f"[green]Knowledge base created:[/green] {kb_id}")

    _run(_run_kb())


@app.command()
def kb_query(
    notebook_id: str = typer.Argument(..., help="Knowledge base / notebook ID"),
    question: str = typer.Option(..., "--question", "-q", help="Question to ask"),
):
    """Query a NotebookLM knowledge base."""
    config = load_config()
    rag = NotebookLMRAG(config=config)

    async def _run_query():
        result = await rag.query_notebook(notebook_id, question)
        console.print(Panel(result.answer, title="Answer", border_style="cyan"))
        if result.sources:
            console.print("[dim]Sources:[/dim]")
            for src in result.sources:
                console.print(f"  - {src}")

    _run(_run_query())


# ── Utilities ─────────────────────────────────────────────────────────


@app.command()
def config_check():
    """Verify configuration and API key availability."""
    config = load_config()

    table = Table(title="CMO Agent Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Status")

    def _mask(val: str) -> str:
        if not val:
            return "[red]NOT SET[/red]"
        return f"[green]{val[:8]}...{val[-4:]}[/green]"

    table.add_row("Anthropic API Key", _mask(config.anthropic_api_key))
    table.add_row("Bright Data Token", _mask(config.bright_data_api_token))
    table.add_row("Gemini API Key", _mask(config.gemini_api_key))
    table.add_row("Agent Model", config.agent_model)
    table.add_row("Max Turns", str(config.agent_max_turns))
    table.add_row("Agent Teams", "[green]Enabled[/green]" if config.enable_agent_teams else "[red]Disabled[/red]")
    table.add_row("NotebookLM Profile", config.notebooklm_profile)
    table.add_row("Output Dir", str(config.output_dir))

    console.print(table)


if __name__ == "__main__":
    app()
