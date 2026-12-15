"""Tests for configuration."""

from pathlib import Path

from src.utils.config import Settings, get_settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self):
        """Test default configuration values."""
        settings = Settings()

        assert settings.data_dir == Path("./data")
        assert settings.extract_retries == 3
        assert settings.log_level == "INFO"

    def test_api_urls(self):
        """Test API URL defaults."""
        settings = Settings()

        assert "api.gios.gov.pl" in settings.gios_api_base_url
        assert "open-meteo.com" in settings.open_meteo_api_base_url

    def test_ensure_directories(self, tmp_path: Path):
        """Test directory creation."""
        settings = Settings(
            data_dir=tmp_path / "data",
            raw_data_dir=tmp_path / "data" / "raw",
            staging_data_dir=tmp_path / "data" / "staging",
            marts_data_dir=tmp_path / "data" / "marts",
            sample_data_dir=tmp_path / "data" / "sample",
        )
        settings.ensure_directories()

        assert (tmp_path / "data").exists()
        assert (tmp_path / "data" / "raw").exists()


class TestGetSettings:
    """Tests for get_settings function."""

    def test_caching(self):
        """Test that settings are cached."""
        get_settings.cache_clear()

        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2
