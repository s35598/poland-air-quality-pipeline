"""Pydantic models for data validation during extraction."""

import contextlib
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class GIOSStation(BaseModel):
    """GIOŚ monitoring station."""

    id: int
    station_name: str = Field(alias="stationName")
    gegr_lat: str = Field(alias="gegrLat")
    gegr_lon: str = Field(alias="gegrLon")
    city_id: int | None = Field(default=None, alias="city.id")
    city_name: str | None = Field(default=None, alias="city.name")
    commune_name: str | None = Field(default=None, alias="city.commune.communeName")
    province_name: str | None = Field(default=None, alias="city.commune.provinceName")

    model_config = {"populate_by_name": True}

    @field_validator("gegr_lat", "gegr_lon", mode="before")
    @classmethod
    def convert_coords(cls, v: Any) -> str:
        return str(v) if v is not None else "0.0"

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "GIOSStation":
        """Parse nested GIOŚ API response."""
        flat = {
            "id": data.get("id"),
            "stationName": data.get("stationName"),
            "gegrLat": data.get("gegrLat"),
            "gegrLon": data.get("gegrLon"),
        }
        if city := data.get("city"):
            flat["city.id"] = city.get("id")
            flat["city.name"] = city.get("name")
            if commune := city.get("commune"):
                flat["city.commune.communeName"] = commune.get("communeName")
                flat["city.commune.provinceName"] = commune.get("provinceName")
        return cls(**flat)


class GIOSSensor(BaseModel):
    """GIOŚ sensor at a station."""

    id: int
    station_id: int = Field(alias="stationId")
    param_name: str = Field(alias="param.paramName")
    param_formula: str = Field(alias="param.paramFormula")
    param_code: str = Field(alias="param.paramCode")
    id_param: int = Field(alias="param.idParam")

    model_config = {"populate_by_name": True}

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "GIOSSensor":
        """Parse nested GIOŚ API response."""
        flat = {
            "id": data.get("id"),
            "stationId": data.get("stationId"),
        }
        if param := data.get("param"):
            flat["param.paramName"] = param.get("paramName")
            flat["param.paramFormula"] = param.get("paramFormula")
            flat["param.paramCode"] = param.get("paramCode")
            flat["param.idParam"] = param.get("idParam")
        return cls(**flat)


class GIOSMeasurement(BaseModel):
    """Single GIOŚ air quality measurement."""

    date: datetime
    value: float | None

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "GIOSMeasurement":
        """Parse GIOŚ measurement response."""
        date_str = data.get("date", "")
        date_val = datetime.fromisoformat(date_str) if date_str else datetime.now()
        return cls(date=date_val, value=data.get("value"))


class GIOSSensorData(BaseModel):
    """Full sensor data with measurements."""

    sensor_id: int
    param_code: str
    measurements: list[GIOSMeasurement]

    @classmethod
    def from_api_response(
        cls, sensor_id: int, param_code: str, data: dict[str, Any]
    ) -> "GIOSSensorData":
        """Parse GIOŚ sensor data response."""
        values = data.get("values", [])
        measurements = [GIOSMeasurement.from_api_response(v) for v in values if v.get("date")]
        return cls(sensor_id=sensor_id, param_code=param_code, measurements=measurements)


class AirQualityIndex(BaseModel):
    """GIOŚ air quality index for a station."""

    station_id: int
    calc_date: datetime | None
    index_level_name: str | None
    so2_index_level: str | None = Field(default=None)
    no2_index_level: str | None = Field(default=None)
    pm10_index_level: str | None = Field(default=None)
    pm25_index_level: str | None = Field(default=None)
    o3_index_level: str | None = Field(default=None)

    @classmethod
    def from_api_response(cls, station_id: int, data: dict[str, Any]) -> "AirQualityIndex":
        """Parse GIOŚ AQI response."""
        calc_date = None
        if date_str := data.get("stCalcDate"):
            with contextlib.suppress(ValueError):
                calc_date = datetime.fromisoformat(date_str)

        def get_level(key: str) -> str | None:
            if idx := data.get(key):
                return idx.get("indexLevelName")
            return None

        return cls(
            station_id=station_id,
            calc_date=calc_date,
            index_level_name=get_level("stIndexLevel"),
            so2_index_level=get_level("so2IndexLevel"),
            no2_index_level=get_level("no2IndexLevel"),
            pm10_index_level=get_level("pm10IndexLevel"),
            pm25_index_level=get_level("pm25IndexLevel"),
            o3_index_level=get_level("o3IndexLevel"),
        )


class OpenMeteoAirQuality(BaseModel):
    """Open-Meteo air quality data for a location."""

    latitude: float
    longitude: float
    timezone: str
    hourly_time: list[str]
    hourly_pm10: list[float | None]
    hourly_pm2_5: list[float | None]
    hourly_no2: list[float | None]
    hourly_o3: list[float | None]
    hourly_so2: list[float | None]

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "OpenMeteoAirQuality":
        """Parse Open-Meteo air quality response."""
        hourly = data.get("hourly", {})
        return cls(
            latitude=data.get("latitude", 0.0),
            longitude=data.get("longitude", 0.0),
            timezone=data.get("timezone", "UTC"),
            hourly_time=hourly.get("time", []),
            hourly_pm10=hourly.get("pm10", []),
            hourly_pm2_5=hourly.get("pm2_5", []),
            hourly_no2=hourly.get("nitrogen_dioxide", []),
            hourly_o3=hourly.get("ozone", []),
            hourly_so2=hourly.get("sulphur_dioxide", []),
        )


class OpenMeteoWeather(BaseModel):
    """Open-Meteo weather data for correlation analysis."""

    latitude: float
    longitude: float
    timezone: str
    hourly_time: list[str]
    hourly_temperature: list[float | None]
    hourly_wind_speed: list[float | None]
    hourly_humidity: list[float | None]
    hourly_pressure: list[float | None]

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "OpenMeteoWeather":
        """Parse Open-Meteo weather response."""
        hourly = data.get("hourly", {})
        return cls(
            latitude=data.get("latitude", 0.0),
            longitude=data.get("longitude", 0.0),
            timezone=data.get("timezone", "UTC"),
            hourly_time=hourly.get("time", []),
            hourly_temperature=hourly.get("temperature_2m", []),
            hourly_wind_speed=hourly.get("wind_speed_10m", []),
            hourly_humidity=hourly.get("relative_humidity_2m", []),
            hourly_pressure=hourly.get("surface_pressure", []),
        )
