"""Integration tests for the full pipeline."""

import shutil
from pathlib import Path

import pytest


class TestSampleDataPipeline:
    """Test pipeline with sample data."""

    @pytest.fixture
    def setup_sample_data(self, tmp_path: Path, sample_data_dir: Path) -> Path:
        """Copy sample data to temp directory for testing."""
        raw_dir = tmp_path / "raw"
        raw_dir.mkdir(parents=True)

        for src_file in sample_data_dir.glob("*.json"):
            new_name = src_file.name.replace("_sample", "_20241215_120000")
            shutil.copy(src_file, raw_dir / new_name)

        return tmp_path

    def test_sample_data_exists(self, sample_data_dir: Path):
        """Test that sample data files exist."""
        expected_files = [
            "gios_stations_sample.json",
            "gios_measurements_sample.json",
            "open_meteo_air_quality_sample.json",
            "open_meteo_weather_sample.json",
        ]

        for filename in expected_files:
            filepath = sample_data_dir / filename
            assert filepath.exists(), f"Missing sample file: {filename}"

    def test_sample_data_valid(self, sample_stations: list, sample_measurements: list):
        """Test that sample data is valid."""
        assert len(sample_stations) > 0
        assert len(sample_measurements) > 0

        for station in sample_stations:
            assert "id" in station
            assert "station_name" in station
            assert "city_name" in station

        for measurement in sample_measurements:
            assert "station_id" in measurement
            assert "param_code" in measurement
            assert "value" in measurement

    def test_loader_with_sample_data(self, setup_sample_data: Path):
        """Test loader with sample data."""
        from src.load.loader import DuckDBLoader

        loader = DuckDBLoader(db_path=setup_sample_data / "test.duckdb")
        raw_dir = setup_sample_data / "raw"

        counts = loader.load_raw_data(raw_dir)

        assert counts.get("stations", 0) > 0
        assert counts.get("measurements", 0) > 0

    def test_data_quality_checks(self, sample_measurements: list):
        """Test data quality of sample measurements."""
        for m in sample_measurements:
            assert m["value"] >= 0, "Values should be non-negative"
            assert m["value"] < 1000, "Values should be realistic"
            assert m["param_code"] in ["PM10", "PM2.5", "NO2", "SO2", "O3"]
