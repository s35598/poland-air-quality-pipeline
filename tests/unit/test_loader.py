"""Tests for DuckDB loader."""

import json
from pathlib import Path

import pytest

from src.load.loader import DuckDBLoader


class TestDuckDBLoader:
    """Tests for DuckDBLoader class."""

    @pytest.fixture
    def loader(self, tmp_path: Path) -> DuckDBLoader:
        """Create a loader with temp database."""
        db_path = tmp_path / "test.duckdb"
        return DuckDBLoader(db_path=db_path)

    @pytest.fixture
    def temp_raw_dir(self, tmp_path: Path, sample_stations: list) -> Path:
        """Create temp directory with sample data."""
        raw_dir = tmp_path / "raw"
        raw_dir.mkdir()

        with open(raw_dir / "gios_stations_20241215_120000.json", "w") as f:
            json.dump(sample_stations, f)

        return raw_dir

    def test_get_connection(self, loader: DuckDBLoader):
        """Test database connection."""
        with loader.get_connection() as conn:
            result = conn.execute("SELECT 1 AS test").fetchone()
            assert result[0] == 1

    def test_load_raw_data(self, loader: DuckDBLoader, temp_raw_dir: Path, sample_stations: list):
        """Test loading raw data."""
        counts = loader.load_raw_data(temp_raw_dir)

        assert counts["stations"] == len(sample_stations)

    def test_get_table_stats(self, loader: DuckDBLoader, temp_raw_dir: Path):
        """Test getting table statistics."""
        loader.load_raw_data(temp_raw_dir)
        stats = loader.get_table_stats()

        assert "raw.gios_stations" in stats
        assert "row_count" in stats["raw.gios_stations"]
