"""Command-line interface for the air quality pipeline."""

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from src.extract import DataExtractor
from src.load import DuckDBLoader
from src.orchestration.flows import (
    run_extraction,
    run_full_pipeline,
    run_transformation,
)
from src.utils import get_logger

app = typer.Typer(
    name="air-quality",
    help="Poland Air Quality Data Pipeline CLI",
    add_completion=False,
)
console = Console()
logger = get_logger(__name__)


@app.command()
def extract(
    city: str | None = typer.Option(None, "--city", "-c", help="Filter data to a specific city"),
    days: int = typer.Option(7, "--days", "-d", help="Number of past days to fetch"),
    no_prefect: bool = typer.Option(
        False, "--no-prefect", help="Run without Prefect orchestration"
    ),
):
    """Extract data from GIOŚ and Open-Meteo APIs."""
    console.print("[bold blue]Starting data extraction...[/bold blue]")

    if no_prefect:
        extractor = DataExtractor()
        files = extractor.extract_all(city_filter=city, past_days=days)
        total = sum(len(f) for f in files.values())
        console.print(f"[green]✓ Extracted {total} files[/green]")
    else:
        run_extraction(city_filter=city, past_days=days)
        console.print("[green]✓ Extraction flow complete[/green]")


@app.command()
def load(
    sample: bool = typer.Option(False, "--sample", "-s", help="Load sample data instead of raw"),
):
    """Load raw data into DuckDB."""
    console.print("[bold blue]Loading data into DuckDB...[/bold blue]")

    loader = DuckDBLoader()
    counts = loader.load_sample_data() if sample else loader.load_raw_data()

    table = Table(title="Loaded Tables")
    table.add_column("Table", style="cyan")
    table.add_column("Rows", justify="right", style="green")

    for name, count in counts.items():
        table.add_row(name, str(count))

    console.print(table)


@app.command()
def transform():
    """Run dbt transformations."""
    console.print("[bold blue]Running dbt transformations...[/bold blue]")
    success = run_transformation()
    if success:
        console.print("[green]✓ Transformations complete[/green]")
    else:
        console.print("[red]✗ Transformations failed[/red]")
        raise typer.Exit(1)


@app.command()
def run(
    city: str | None = typer.Option(None, "--city", "-c", help="Filter data to a specific city"),
    days: int = typer.Option(7, "--days", "-d", help="Number of past days to fetch"),
    no_export: bool = typer.Option(False, "--no-export", help="Skip exporting marts to Parquet"),
):
    """Run the full ELT pipeline."""
    console.print("[bold blue]Running full ELT pipeline...[/bold blue]")

    results = run_full_pipeline(
        city_filter=city,
        past_days=days,
        export_marts=not no_export,
    )

    # Summary
    console.print("\n[bold]Pipeline Summary:[/bold]")
    console.print(f"  Extraction: {len(results.get('extraction', {}))} sources")
    console.print(f"  Load: {results.get('load', {})}")
    console.print(f"  Transform: {'✓' if results.get('transform') else '✗'}")
    console.print(f"  Tests: {'✓' if results.get('tests') else '✗'}")
    console.print(f"  Exported: {len(results.get('export', []))} files")


@app.command()
def stats():
    """Show database table statistics."""
    loader = DuckDBLoader()
    stats = loader.get_table_stats()

    table = Table(title="Database Statistics")
    table.add_column("Table", style="cyan")
    table.add_column("Rows", justify="right", style="green")

    for name, info in stats.items():
        if "row_count" in info:
            table.add_row(name, str(info["row_count"]))
        else:
            table.add_row(name, f"[red]{info.get('error', 'Error')}[/red]")

    console.print(table)


@app.command()
def export_marts(
    output_dir: Path | None = typer.Option(
        None, "--output", "-o", help="Output directory for Parquet files"
    ),
):
    """Export mart tables to Parquet files."""
    console.print("[bold blue]Exporting marts to Parquet...[/bold blue]")

    loader = DuckDBLoader()
    files = loader.export_marts(output_dir)

    for f in files:
        console.print(f"  [green]✓[/green] {f}")

    console.print(f"\n[green]Exported {len(files)} files[/green]")


if __name__ == "__main__":
    app()
