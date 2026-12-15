"""Tests for Pydantic models."""

from datetime import datetime

import pytest

from src.extract.models import (
    GIOSMeasurement,
    GIOSSensor,
    GIOSStation,
    OpenMeteoAirQuality,
    OpenMeteoWeather,
)


class TestGIOSStation:
    """Tests for GIOSStation model."""

    def test_from_api_response(self):
        """Test parsing nested API response."""
        data = {
            "id": 14,
            "stationName": "Warszawa-Komunikacyjna",
            "gegrLat": "52.219167",
            "gegrLon": "21.004167",
            "city": {
                "id": 719,
                "name": "Warszawa",
                "commune": {
                    "communeName": "Warszawa",
                    "provinceName": "MAZOWIECKIE",
                },
            },
        }
        station = GIOSStation.from_api_response(data)

        assert station.id == 14
        assert station.station_name == "Warszawa-Komunikacyjna"
        assert float(station.gegr_lat) == pytest.approx(52.219167, rel=1e-4)
        assert float(station.gegr_lon) == pytest.approx(21.004167, rel=1e-4)
        assert station.city_name == "Warszawa"
        assert station.province_name == "MAZOWIECKIE"

    def test_missing_city(self):
        """Test station without city data."""
        data = {
            "id": 1,
            "stationName": "Test Station",
            "gegrLat": "50.0",
            "gegrLon": "20.0",
        }
        station = GIOSStation.from_api_response(data)

        assert station.id == 1
        assert station.city_name is None


class TestGIOSSensor:
    """Tests for GIOSSensor model."""

    def test_from_api_response(self):
        """Test parsing sensor API response."""
        data = {
            "id": 92,
            "stationId": 14,
            "param": {
                "paramName": "pył zawieszony PM10",
                "paramFormula": "PM10",
                "paramCode": "PM10",
                "idParam": 3,
            },
        }
        sensor = GIOSSensor.from_api_response(data)

        assert sensor.id == 92
        assert sensor.station_id == 14
        assert sensor.param_code == "PM10"


class TestGIOSMeasurement:
    """Tests for GIOSMeasurement model."""

    def test_from_api_response(self):
        """Test parsing measurement."""
        data = {"date": "2024-12-15T10:00:00", "value": 32.5}
        measurement = GIOSMeasurement.from_api_response(data)

        assert measurement.date == datetime(2024, 12, 15, 10, 0, 0)
        assert measurement.value == 32.5

    def test_null_value(self):
        """Test measurement with null value."""
        data = {"date": "2024-12-15T10:00:00", "value": None}
        measurement = GIOSMeasurement.from_api_response(data)

        assert measurement.value is None


class TestOpenMeteoAirQuality:
    """Tests for OpenMeteoAirQuality model."""

    def test_from_api_response(self):
        """Test parsing Open-Meteo response."""
        data = {
            "latitude": 52.23,
            "longitude": 21.01,
            "timezone": "Europe/Warsaw",
            "hourly": {
                "time": ["2024-12-15T00:00", "2024-12-15T01:00"],
                "pm10": [28.5, 30.2],
                "pm2_5": [15.2, 16.8],
                "nitrogen_dioxide": [22.1, 24.3],
                "ozone": [45.3, 42.1],
                "sulphur_dioxide": [5.2, 5.5],
            },
        }
        aq = OpenMeteoAirQuality.from_api_response(data)

        assert aq.latitude == pytest.approx(52.23)
        assert len(aq.hourly_time) == 2
        assert aq.hourly_pm10[0] == pytest.approx(28.5)
        assert aq.hourly_pm2_5[1] == pytest.approx(16.8)


class TestOpenMeteoWeather:
    """Tests for OpenMeteoWeather model."""

    def test_from_api_response(self):
        """Test parsing weather response."""
        data = {
            "latitude": 52.23,
            "longitude": 21.01,
            "timezone": "Europe/Warsaw",
            "hourly": {
                "time": ["2024-12-15T00:00"],
                "temperature_2m": [-2.5],
                "wind_speed_10m": [8.2],
                "relative_humidity_2m": [85.0],
                "surface_pressure": [1018.5],
            },
        }
        weather = OpenMeteoWeather.from_api_response(data)

        assert weather.hourly_temperature[0] == pytest.approx(-2.5)
        assert weather.hourly_wind_speed[0] == pytest.approx(8.2)
