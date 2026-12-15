"""Main data extractor orchestrating all API clients."""

import json
from datetime import datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.extract.gios_client import GIOSClient
from src.extract.open_meteo_client import POLISH_CITIES, OpenMeteoClient
from src.utils import get_logger, get_settings

logger = get_logger(__name__)


class DataExtractor:
    """Orchestrates data extraction from all sources."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.gios = GIOSClient()
        self.open_meteo = OpenMeteoClient()

    def extract_all(
        self,
        output_dir: Path | None = None,
        city_filter: str | None = None,
        past_days: int = 7,
        to_parquet: bool = True,
    ) -> dict[str, list[Path]]:
        """
        Extract all air quality and weather data.

        Args:
            output_dir: Directory to save raw data
            city_filter: Optional city name filter for GIOŚ data
            past_days: Number of past days for Open-Meteo data
            to_parquet: Convert JSON to Parquet after extraction

        Returns:
            Dictionary mapping source to list of output files
        """
        output_dir = output_dir or self.settings.raw_data_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        all_files: dict[str, list[Path]] = {
            "gios": [],
            "open_meteo": [],
        }

        logger.info("=" * 60)
        logger.info("Starting data extraction...")
        logger.info("=" * 60)

        # Extract GIOŚ data
        logger.info("\n[1/2] Extracting GIOŚ data...")
        try:
            gios_files = self.gios.extract_all_data(
                output_dir=output_dir,
                city_filter=city_filter,
            )
            all_files["gios"] = list(gios_files.values())
            logger.info(f"GIOŚ extraction complete: {len(all_files['gios'])} files")
        except Exception as e:
            logger.error(f"GIOŚ extraction failed: {e}")

        # Extract Open-Meteo data
        logger.info("\n[2/2] Extracting Open-Meteo data...")
        try:
            cities = POLISH_CITIES
            if city_filter:
                cities = {
                    k: v for k, v in POLISH_CITIES.items() if city_filter.lower() in k.lower()
                }
                if not cities:
                    cities = {"Warsaw": POLISH_CITIES["Warsaw"]}

            om_files = self.open_meteo.extract_all_cities(
                output_dir=output_dir,
                cities=cities,
                past_days=past_days,
            )
            all_files["open_meteo"] = list(om_files.values())
            logger.info(f"Open-Meteo extraction complete: {len(all_files['open_meteo'])} files")
        except Exception as e:
            logger.error(f"Open-Meteo extraction failed: {e}")

        # Convert to Parquet if requested
        if to_parquet:
            logger.info("\nConverting JSON files to Parquet...")
            parquet_files = self._convert_to_parquet(all_files)
            for source, files in parquet_files.items():
                all_files[source].extend(files)

        logger.info("\n" + "=" * 60)
        logger.info("Extraction complete!")
        total_files = sum(len(f) for f in all_files.values())
        logger.info(f"Total files created: {total_files}")
        logger.info("=" * 60)

        return all_files

    def _convert_to_parquet(
        self,
        json_files: dict[str, list[Path]],
    ) -> dict[str, list[Path]]:
        """Convert JSON files to Parquet format."""
        parquet_files: dict[str, list[Path]] = {}

        for source, files in json_files.items():
            parquet_files[source] = []
            for json_path in files:
                if json_path.suffix != ".json":
                    continue

                parquet_path = json_path.with_suffix(".parquet")
                try:
                    with open(json_path) as f:
                        data = json.load(f)

                    if data:
                        table = pa.Table.from_pylist(data)
                        pq.write_table(table, parquet_path)
                        parquet_files[source].append(parquet_path)
                        logger.debug(f"Created {parquet_path}")
                except Exception as e:
                    logger.warning(f"Failed to convert {json_path} to Parquet: {e}")

        return parquet_files

    def get_latest_extraction_timestamp(self) -> str | None:
        """Get timestamp of the most recent extraction."""
        raw_dir = self.settings.raw_data_dir
        if not raw_dir.exists():
            return None

        files = list(raw_dir.glob("*.json"))
        if not files:
            return None

        latest = max(files, key=lambda f: f.stat().st_mtime)
        return datetime.fromtimestamp(latest.stat().st_mtime).isoformat()
