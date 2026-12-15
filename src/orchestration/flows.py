"""Prefect flows for pipeline orchestration."""

import subprocess
from pathlib import Path

from prefect import flow, task
from prefect.logging import get_run_logger

from src.extract import DataExtractor
from src.load import DuckDBLoader
from src.utils import get_settings


@task(name="extract_data", retries=2, retry_delay_seconds=60)
def extract_data_task(
    city_filter: str | None = None,
    past_days: int = 7,
) -> dict[str, list[Path]]:
    """Extract data from all sources."""
    logger = get_run_logger()
    logger.info("Starting data extraction...")

    extractor = DataExtractor()
    files = extractor.extract_all(
        city_filter=city_filter,
        past_days=past_days,
    )

    total_files = sum(len(f) for f in files.values())
    logger.info(f"Extraction complete: {total_files} files created")
    return files


@task(name="load_to_duckdb", retries=1)
def load_to_duckdb_task() -> dict[str, int]:
    """Load raw data into DuckDB."""
    logger = get_run_logger()
    logger.info("Loading data into DuckDB...")

    loader = DuckDBLoader()
    counts = loader.load_raw_data()

    logger.info(f"Load complete: {counts}")
    return counts


@task(name="run_dbt_models")
def run_dbt_models_task() -> bool:
    """Run dbt transformations."""
    logger = get_run_logger()
    logger.info("Running dbt models...")

    get_settings()
    dbt_project_dir = Path("dbt_project")

    if not dbt_project_dir.exists():
        logger.error("dbt_project directory not found")
        return False

    try:
        result = subprocess.run(
            ["dbt", "run", "--profiles-dir", "."],
            cwd=dbt_project_dir,
            capture_output=True,
            text=True,
            check=True,
        )
        logger.info(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"dbt run failed: {e.stderr}")
        return False


@task(name="run_dbt_tests")
def run_dbt_tests_task() -> bool:
    """Run dbt tests."""
    logger = get_run_logger()
    logger.info("Running dbt tests...")

    dbt_project_dir = Path("dbt_project")

    try:
        result = subprocess.run(
            ["dbt", "test", "--profiles-dir", "."],
            cwd=dbt_project_dir,
            capture_output=True,
            text=True,
            check=True,
        )
        logger.info(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"dbt test failed: {e.stderr}")
        return False


@task(name="export_marts")
def export_marts_task() -> list[Path]:
    """Export mart tables to Parquet."""
    logger = get_run_logger()
    logger.info("Exporting marts to Parquet...")

    loader = DuckDBLoader()
    files = loader.export_marts()

    logger.info(f"Exported {len(files)} mart files")
    return files


@flow(name="extract_pipeline")
def run_extraction(
    city_filter: str | None = None,
    past_days: int = 7,
) -> dict[str, list[Path]]:
    """Run extraction flow only."""
    return extract_data_task(city_filter=city_filter, past_days=past_days)


@flow(name="transformation_pipeline")
def run_transformation() -> bool:
    """Run transformation flow (load + dbt)."""
    load_to_duckdb_task()
    models_ok = run_dbt_models_task()
    if models_ok:
        run_dbt_tests_task()
    return models_ok


@flow(name="full_elt_pipeline")
def run_full_pipeline(
    city_filter: str | None = None,
    past_days: int = 7,
    export_marts: bool = True,
) -> dict:
    """Run the complete ELT pipeline.

    1. Extract data from APIs
    2. Load into DuckDB
    3. Run dbt transformations
    4. Run dbt tests
    5. Export marts (optional)
    """
    logger = get_run_logger()
    logger.info("=" * 60)
    logger.info("Poland Air Quality Pipeline - Full ELT Run")
    logger.info("=" * 60)

    results = {
        "extraction": None,
        "load": None,
        "transform": False,
        "tests": False,
        "export": [],
    }

    # Extract
    results["extraction"] = extract_data_task(
        city_filter=city_filter,
        past_days=past_days,
    )

    # Load
    results["load"] = load_to_duckdb_task()

    # Transform
    results["transform"] = run_dbt_models_task()

    # Test
    if results["transform"]:
        results["tests"] = run_dbt_tests_task()

    # Export
    if export_marts and results["transform"]:
        results["export"] = export_marts_task()

    logger.info("=" * 60)
    logger.info("Pipeline complete!")
    logger.info("=" * 60)

    return results
