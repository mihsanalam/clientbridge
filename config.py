"""Configuration loading and validation for the TravelCo dashboard."""

import json
from pathlib import Path
from typing import Any

SUPPORTED_UNITS = ("metric", "imperial", "standard")
REQUIRED_KEYS = ("client_name", "dashboard_title", "units", "refresh_interval", "cities")


class ConfigError(ValueError):
    """Raised when dashboard configuration is missing or invalid."""


def load_config(path: str | Path) -> dict[str, Any]:
    """Load and validate a dashboard configuration file."""
    config_path = Path(path)

    try:
        with config_path.open("r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"Invalid JSON in {config_path}: line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except FileNotFoundError as exc:
        raise ConfigError(f"Configuration file not found: {config_path}") from exc
    except OSError as exc:
        raise ConfigError(f"Could not read configuration file {config_path}: {exc}") from exc

    if not isinstance(config, dict):
        raise ConfigError("Configuration must contain a JSON object")

    for key in REQUIRED_KEYS:
        if key not in config:
            raise ConfigError(f"Missing required configuration key: {key}")

    if not isinstance(config["client_name"], str) or not config["client_name"].strip():
        raise ConfigError("client_name must be a non-empty string")
    if not isinstance(config["dashboard_title"], str) or not config["dashboard_title"].strip():
        raise ConfigError("dashboard_title must be a non-empty string")

    units = config["units"]
    if units not in SUPPORTED_UNITS:
        raise ConfigError(
            f"units must be one of: {', '.join(SUPPORTED_UNITS)}"
        )

    refresh_interval = config["refresh_interval"]
    if (
        isinstance(refresh_interval, bool)
        or not isinstance(refresh_interval, int)
        or refresh_interval < 1
    ):
        raise ConfigError("refresh_interval must be a positive integer")

    cities = config["cities"]
    if not isinstance(cities, list) or not cities:
        raise ConfigError("cities must be a non-empty list of city names")

    validated_cities: list[str] = []
    for index, city in enumerate(cities):
        if not isinstance(city, str) or not city.strip():
            raise ConfigError(f"cities[{index}] must be a non-empty city name")
        validated_cities.append(city.strip())

    if len(set(validated_cities)) != len(validated_cities):
        raise ConfigError("cities must not contain duplicate city names")

    config["cities"] = validated_cities
    return config
