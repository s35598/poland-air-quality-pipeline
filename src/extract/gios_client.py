"""Client for the Polish GIOŚ (Chief Inspectorate of Environmental Protection) API."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.extract.models import (
    AirQualityIndex,
    GIOSSensor,
    GIOSSensorData,
    GIOSStation,
)
from src.utils import get_logger, get_settings

logger = get_logger(__name__)


class GIOSClient:
    """Client for the GIOŚ air quality API (api.gios.gov.pl)."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.gios_api_base_url
        self.timeout = self.settings.extract_timeout_seconds

    def _get_retry_decorator(self):
        """Get retry decorator with configured settings."""
        return retry(
            stop=stop_after_attempt(self.settings.extract_retries),
            wait=wait_exponential(multiplier=self.settings.extract_backoff_factor),
            reraise=True,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2))
    def _fetch(self, endpoint: str) -> Any:
        """Fetch data from GIOŚ API with retries."""
        url = f"{self.base_url}/{endpoint}"
        logger.debug(f"Fetching: {url}")

        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(url)
            response.raise_for_status()
            return response.json()

    def get_all_stations(self) -> list[GIOSStation]:
        """Fetch all monitoring stations in Poland."""
        logger.info("Fetching all GIOŚ stations...")
        data = self._fetch("station/findAll")
        stations = [GIOSStation.from_api_response(s) for s in data]
        logger.info(f"Found {len(stations)} stations")
        return stations

    def get_stations_by_city(self, city_name: str) -> list[GIOSStation]:
        """Get stations filtered by city name (case-insensitive)."""
        all_stations = self.get_all_stations()
        city_lower = city_name.lower()
        return [s for s in all_stations if s.city_name and city_lower in s.city_name.lower()]

    def get_sensors(self, station_id: int) -> list[GIOSSensor]:
        """Get all sensors for a station."""
        logger.debug(f"Fetching sensors for station {station_id}")
        data = self._fetch(f"station/sensors/{station_id}")
        return [GIOSSensor.from_api_response(s) for s in data]

    def get_sensor_data(self, sensor_id: int, param_code: str = "") -> GIOSSensorData:
        """Get measurement data for a sensor."""
        logger.debug(f"Fetching data for sensor {sensor_id}")
        data = self._fetch(f"data/getData/{sensor_id}")
        return GIOSSensorData.from_api_response(sensor_id, param_code, data)

    def get_air_quality_index(self, station_id: int) -> AirQualityIndex:
        """Get current air quality index for a station."""
        data = self._fetch(f"aqindex/getIndex/{station_id}")
        return AirQualityIndex.from_api_response(station_id, data)

    def extract_all_data(
        self,
        output_dir: Path | None = None,
        city_filter: str | None = None,
    ) -> dict[str, Path]:
        """Extract all GIOŚ data to JSON files."""
        output_dir = output_dir or self.settings.raw_data_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_files: dict[str, Path] = {}

        # Get stations
        stations = self.get_all_stations()
        if city_filter:
            stations = [
                s for s in stations if s.city_name and city_filter.lower() in s.city_name.lower()
            ]
            logger.info(f"Filtered to {len(stations)} stations in {city_filter}")

        # Save stations
        stations_file = output_dir / f"gios_stations_{timestamp}.json"
        with open(stations_file, "w") as f:
            json.dump([s.model_dump() for s in stations], f, indent=2, default=str)
        output_files["stations"] = stations_file
        logger.info(f"Saved stations to {stations_file}")

        # Get sensors and measurements for each station
        all_sensors: list[dict] = []
        all_measurements: list[dict] = []
        all_indices: list[dict] = []

        for station in stations:
            try:
                # Sensors
                sensors = self.get_sensors(station.id)
                for sensor in sensors:
                    all_sensors.append(sensor.model_dump())

                    # Measurements
                    try:
                        sensor_data = self.get_sensor_data(sensor.id, sensor.param_code)
                        for m in sensor_data.measurements:
                            if m.value is not None:
                                all_measurements.append(
                                    {
                                        "station_id": station.id,
                                        "station_name": station.station_name,
                                        "city_name": station.city_name,
                                        "sensor_id": sensor.id,
                                        "param_code": sensor.param_code,
                                        "param_name": sensor.param_name,
                                        "date": m.date.isoformat(),
                                        "value": m.value,
                                    }
                                )
                    except Exception as e:
                        logger.warning(f"Failed to get data for sensor {sensor.id}: {e}")

                # Air quality index
                try:
                    aqi = self.get_air_quality_index(station.id)
                    all_indices.append(aqi.model_dump())
                except Exception as e:
                    logger.warning(f"Failed to get AQI for station {station.id}: {e}")

            except Exception as e:
                logger.warning(f"Failed to process station {station.id}: {e}")

        # Save sensors
        sensors_file = output_dir / f"gios_sensors_{timestamp}.json"
        with open(sensors_file, "w") as f:
            json.dump(all_sensors, f, indent=2, default=str)
        output_files["sensors"] = sensors_file
        logger.info(f"Saved {len(all_sensors)} sensors to {sensors_file}")

        # Save measurements
        measurements_file = output_dir / f"gios_measurements_{timestamp}.json"
        with open(measurements_file, "w") as f:
            json.dump(all_measurements, f, indent=2, default=str)
        output_files["measurements"] = measurements_file
        logger.info(f"Saved {len(all_measurements)} measurements to {measurements_file}")

        # Save AQI
        aqi_file = output_dir / f"gios_aqi_{timestamp}.json"
        with open(aqi_file, "w") as f:
            json.dump(all_indices, f, indent=2, default=str)
        output_files["aqi"] = aqi_file
        logger.info(f"Saved {len(all_indices)} AQI records to {aqi_file}")

        return output_files
