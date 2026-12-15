"""Client for Open-Meteo Air Quality and Weather APIs."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.extract.models import OpenMeteoAirQuality, OpenMeteoWeather
from src.utils import get_logger, get_settings

logger = get_logger(__name__)


POLISH_CITIES = {
    "Warsaw": {"lat": 52.2297, "lon": 21.0122},
    "Krakow": {"lat": 50.0647, "lon": 19.9450},
    "Wroclaw": {"lat": 51.1079, "lon": 17.0385},
    "Poznan": {"lat": 52.4064, "lon": 16.9252},
    "Gdansk": {"lat": 54.3520, "lon": 18.6466},
    "Lodz": {"lat": 51.7592, "lon": 19.4560},
    "Katowice": {"lat": 50.2649, "lon": 19.0238},
    "Lublin": {"lat": 51.2465, "lon": 22.5684},
}


class OpenMeteoClient:
    """Client for Open-Meteo Air Quality and Weather APIs (no API key needed)."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.air_quality_url = self.settings.open_meteo_api_base_url
        self.weather_url = "https://api.open-meteo.com/v1/forecast"
        self.archive_url = "https://archive-api.open-meteo.com/v1/archive"
        self.timeout = self.settings.extract_timeout_seconds

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2))
    def _fetch(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        """Fetch data from Open-Meteo API with retries."""
        logger.debug(f"Fetching: {url} with params: {params}")

        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()

    def get_air_quality(
        self,
        lat: float,
        lon: float,
        past_days: int = 7,
        forecast_days: int = 0,
    ) -> OpenMeteoAirQuality:
        """Get air quality data for a location."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "pm10,pm2_5,nitrogen_dioxide,ozone,sulphur_dioxide",
            "past_days": past_days,
            "forecast_days": forecast_days,
            "timezone": "Europe/Warsaw",
        }
        data = self._fetch(f"{self.air_quality_url}/air-quality", params)
        return OpenMeteoAirQuality.from_api_response(data)

    def get_weather(
        self,
        lat: float,
        lon: float,
        past_days: int = 7,
        forecast_days: int = 0,
    ) -> OpenMeteoWeather:
        """Get weather data for correlation with air quality."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,wind_speed_10m,relative_humidity_2m,surface_pressure",
            "past_days": past_days,
            "forecast_days": forecast_days,
            "timezone": "Europe/Warsaw",
        }
        data = self._fetch(self.weather_url, params)
        return OpenMeteoWeather.from_api_response(data)

    def get_historical_weather(
        self,
        lat: float,
        lon: float,
        start_date: str,
        end_date: str,
    ) -> OpenMeteoWeather:
        """Get historical weather data for a date range."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,wind_speed_10m,relative_humidity_2m,surface_pressure",
            "start_date": start_date,
            "end_date": end_date,
            "timezone": "Europe/Warsaw",
        }
        data = self._fetch(self.archive_url, params)
        return OpenMeteoWeather.from_api_response(data)

    def extract_all_cities(
        self,
        output_dir: Path | None = None,
        cities: dict[str, dict[str, float]] | None = None,
        past_days: int = 7,
    ) -> dict[str, Path]:
        """Extract air quality and weather data for all Polish cities."""
        output_dir = output_dir or self.settings.raw_data_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        cities = cities or POLISH_CITIES
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_files: dict[str, Path] = {}

        all_air_quality: list[dict] = []
        all_weather: list[dict] = []

        for city_name, coords in cities.items():
            logger.info(f"Extracting data for {city_name}...")
            try:
                # Air quality
                aq = self.get_air_quality(
                    coords["lat"],
                    coords["lon"],
                    past_days=past_days,
                )
                for i, time_str in enumerate(aq.hourly_time):
                    all_air_quality.append(
                        {
                            "city": city_name,
                            "latitude": aq.latitude,
                            "longitude": aq.longitude,
                            "timestamp": time_str,
                            "pm10": aq.hourly_pm10[i] if i < len(aq.hourly_pm10) else None,
                            "pm2_5": aq.hourly_pm2_5[i] if i < len(aq.hourly_pm2_5) else None,
                            "no2": aq.hourly_no2[i] if i < len(aq.hourly_no2) else None,
                            "o3": aq.hourly_o3[i] if i < len(aq.hourly_o3) else None,
                            "so2": aq.hourly_so2[i] if i < len(aq.hourly_so2) else None,
                        }
                    )

                # Weather
                weather = self.get_weather(
                    coords["lat"],
                    coords["lon"],
                    past_days=past_days,
                )
                for i, time_str in enumerate(weather.hourly_time):
                    all_weather.append(
                        {
                            "city": city_name,
                            "latitude": weather.latitude,
                            "longitude": weather.longitude,
                            "timestamp": time_str,
                            "temperature_c": (
                                weather.hourly_temperature[i]
                                if i < len(weather.hourly_temperature)
                                else None
                            ),
                            "wind_speed_kmh": (
                                weather.hourly_wind_speed[i]
                                if i < len(weather.hourly_wind_speed)
                                else None
                            ),
                            "humidity_pct": (
                                weather.hourly_humidity[i]
                                if i < len(weather.hourly_humidity)
                                else None
                            ),
                            "pressure_hpa": (
                                weather.hourly_pressure[i]
                                if i < len(weather.hourly_pressure)
                                else None
                            ),
                        }
                    )

            except Exception as e:
                logger.error(f"Failed to extract data for {city_name}: {e}")

        # Save air quality
        aq_file = output_dir / f"open_meteo_air_quality_{timestamp}.json"
        with open(aq_file, "w") as f:
            json.dump(all_air_quality, f, indent=2)
        output_files["air_quality"] = aq_file
        logger.info(f"Saved {len(all_air_quality)} air quality records to {aq_file}")

        # Save weather
        weather_file = output_dir / f"open_meteo_weather_{timestamp}.json"
        with open(weather_file, "w") as f:
            json.dump(all_weather, f, indent=2)
        output_files["weather"] = weather_file
        logger.info(f"Saved {len(all_weather)} weather records to {weather_file}")

        return output_files
