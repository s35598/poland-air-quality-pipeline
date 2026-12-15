"""Pytest configuration and fixtures."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def sample_data_dir() -> Path:
    """Return path to sample data directory."""
    return Path(__file__).parent.parent / "data" / "sample"


@pytest.fixture
def sample_stations(sample_data_dir: Path) -> list[dict]:
    """Load sample station data."""
    with open(sample_data_dir / "gios_stations_sample.json") as f:
        return json.load(f)


@pytest.fixture
def sample_measurements(sample_data_dir: Path) -> list[dict]:
    """Load sample measurement data."""
    with open(sample_data_dir / "gios_measurements_sample.json") as f:
        return json.load(f)


@pytest.fixture
def sample_air_quality(sample_data_dir: Path) -> list[dict]:
    """Load sample Open-Meteo air quality data."""
    with open(sample_data_dir / "open_meteo_air_quality_sample.json") as f:
        return json.load(f)


@pytest.fixture
def sample_weather(sample_data_dir: Path) -> list[dict]:
    """Load sample weather data."""
    with open(sample_data_dir / "open_meteo_weather_sample.json") as f:
        return json.load(f)
