"""DuckDB data loader - loads raw data into the warehouse."""

import json
from pathlib import Path

import duckdb

from src.utils import get_logger, get_settings

logger = get_logger(__name__)


class DuckDBLoader:
    """Loads raw JSON/Parquet data into DuckDB for transformation."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.settings = get_settings()
        self.db_path = db_path or self.settings.duckdb_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Get a DuckDB connection."""
        return duckdb.connect(str(self.db_path))

    def load_raw_data(self, raw_dir: Path | None = None) -> dict[str, int]:
        """Load all raw JSON files into DuckDB raw schema."""
        raw_dir = raw_dir or self.settings.raw_data_dir
        counts: dict[str, int] = {}

        with self.get_connection() as conn:
            conn.execute("CREATE SCHEMA IF NOT EXISTS raw")

            # Load GIOŚ stations
            counts["stations"] = self._load_json_to_table(
                conn, raw_dir, "gios_stations", "raw.gios_stations"
            )

            # Load GIOŚ sensors
            counts["sensors"] = self._load_json_to_table(
                conn, raw_dir, "gios_sensors", "raw.gios_sensors"
            )

            # Load GIOŚ measurements
            counts["measurements"] = self._load_json_to_table(
                conn, raw_dir, "gios_measurements", "raw.gios_measurements"
            )

            # Load GIOŚ AQI
            counts["aqi"] = self._load_json_to_table(conn, raw_dir, "gios_aqi", "raw.gios_aqi")

            # Load Open-Meteo air quality
            counts["open_meteo_air_quality"] = self._load_json_to_table(
                conn, raw_dir, "open_meteo_air_quality", "raw.open_meteo_air_quality"
            )

            # Load Open-Meteo weather
            counts["open_meteo_weather"] = self._load_json_to_table(
                conn, raw_dir, "open_meteo_weather", "raw.open_meteo_weather"
            )

        logger.info(f"Loaded data counts: {counts}")
        return counts

    def _load_json_to_table(
        self,
        conn: duckdb.DuckDBPyConnection,
        raw_dir: Path,
        file_prefix: str,
        table_name: str,
    ) -> int:
        """Load the latest JSON file matching prefix into a table."""
        json_files = sorted(
            raw_dir.glob(f"{file_prefix}_*.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )

        if not json_files:
            logger.warning(f"No files found for {file_prefix}")
            return 0

        latest_file = json_files[0]
        logger.info(f"Loading {latest_file} into {table_name}")

        try:
            with open(latest_file) as f:
                data = json.load(f)

            if not data:
                return 0

            conn.execute(f"DROP TABLE IF EXISTS {table_name}")
            conn.execute(
                f"""
                CREATE TABLE {table_name} AS
                SELECT * FROM read_json_auto('{latest_file}')
                """
            )

            count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            logger.info(f"Loaded {count} rows into {table_name}")
            return count

        except Exception as e:
            logger.error(f"Failed to load {latest_file}: {e}")
            return 0

    def load_sample_data(self, sample_dir: Path | None = None) -> dict[str, int]:
        """Load sample data for offline testing."""
        sample_dir = sample_dir or self.settings.sample_data_dir
        return self.load_raw_data(sample_dir)

    def export_marts(self, output_dir: Path | None = None) -> list[Path]:
        """Export mart tables to Parquet files."""
        output_dir = output_dir or self.settings.marts_data_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        exported: list[Path] = []

        with self.get_connection() as conn:
            tables = conn.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'marts'
                """
            ).fetchall()

            for (table_name,) in tables:
                output_file = output_dir / f"{table_name}.parquet"
                conn.execute(
                    f"""
                    COPY marts.{table_name}
                    TO '{output_file}' (FORMAT PARQUET)
                    """
                )
                exported.append(output_file)
                logger.info(f"Exported {table_name} to {output_file}")

        return exported

    def get_table_stats(self) -> dict[str, dict]:
        """Get statistics for all tables in the database."""
        stats: dict[str, dict] = {}

        with self.get_connection() as conn:
            tables = conn.execute(
                """
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema IN ('raw', 'staging', 'intermediate', 'marts')
                ORDER BY table_schema, table_name
                """
            ).fetchall()

            for schema, table in tables:
                full_name = f"{schema}.{table}"
                try:
                    count = conn.execute(f"SELECT COUNT(*) FROM {full_name}").fetchone()[0]
                    stats[full_name] = {"row_count": count}
                except Exception as e:
                    stats[full_name] = {"error": str(e)}

        return stats
