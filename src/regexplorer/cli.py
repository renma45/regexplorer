"""Click-based CLI entrypoint."""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from regexplorer.core import Regexplorer, TranslationError


@click.command()
@click.argument("description", required=False)
@click.option("--from-stdin", is_flag=True, help="Read description from stdin.")
def main(description: str | None, from_stdin: bool) -> None:
    """Translate NL pattern description into regex with ReDoS safety analysis."""
    if from_stdin:
        description = sys.stdin.read().strip()
    if not description:
        click.echo("Usage: regexplorer 'a description' or pipe via --from-stdin", err=True)
        sys.exit(2)

    console = Console()
    try:
        tr, warnings = Regexplorer().translate(description)
    except TranslationError as e:
        console.print(f"[red]Translation failed:[/red] {e}")
        sys.exit(1)

    risk_color = {
        "safe": "green",
        "low": "yellow",
        "medium": "magenta",
        "high": "red",
    }[tr.redos_analysis.risk_level]

    console.print(Panel.fit(tr.regex, title="Regex", border_style="cyan"))
    console.print(f"\n[bold]Intent:[/bold] {tr.intent}")
    console.print(f"[bold]Flags:[/bold] {', '.join(tr.flags) or '(none)'}\n")
    console.print(Panel(tr.explanation, title="Explanation", border_style="blue"))

    table = Table(title="ReDoS Analysis", show_header=True)
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Risk", f"[{risk_color}]{tr.redos_analysis.risk_level}[/{risk_color}]")
    table.add_row("Worst-case", tr.redos_analysis.worst_case_complexity)
    table.add_row("Vulnerable constructs", ", ".join(tr.redos_analysis.vulnerable_constructs) or "(none)")
    if tr.redos_analysis.attack_input_example:
        table.add_row("Attack input", tr.redos_analysis.attack_input_example)
    if tr.redos_analysis.mitigation:
        table.add_row("Mitigation", tr.redos_analysis.mitigation)
    if tr.safer_alternative:
        table.add_row("Safer alternative", tr.safer_alternative)
    console.print(table)

    if warnings:
        console.print("\n[bold yellow]Defense-in-depth warnings:[/bold yellow]")
        for w in warnings:
            console.print(f"  • {w}")


if __name__ == "__main__":
    main()
