"""Configuration management using pydantic-settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Data directories
    data_dir: Path = Field(default=Path("./data"))
    raw_data_dir: Path = Field(default=Path("./data/raw"))
    staging_data_dir: Path = Field(default=Path("./data/staging"))
    marts_data_dir: Path = Field(default=Path("./data/marts"))
    sample_data_dir: Path = Field(default=Path("./data/sample"))

    # DuckDB
    duckdb_path: Path = Field(default=Path("./data/air_quality.duckdb"))

    # API endpoints
    gios_api_base_url: str = Field(default="https://api.gios.gov.pl/pjp-api/rest")
    open_meteo_api_base_url: str = Field(default="https://air-quality-api.open-meteo.com/v1")

    # Extraction settings
    extract_retries: int = Field(default=3)
    extract_backoff_factor: float = Field(default=2.0)
    extract_timeout_seconds: int = Field(default=30)

    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="rich")

    # Dashboard
    streamlit_server_port: int = Field(default=8501)

    def ensure_directories(self) -> None:
        """Create all data directories if they don't exist."""
        for dir_path in [
            self.data_dir,
            self.raw_data_dir,
            self.staging_data_dir,
            self.marts_data_dir,
            self.sample_data_dir,
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
