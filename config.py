"""Configuration loading and validation for the TravelCo dashboard."""

import json
from pathlib import Path
from typing import Any

SUPPORTED_UNITS = ("metric", "imperial", "standard")
SUPPORTED_ITEM_TYPES = ("weather",)
REQUIRED_KEYS = ("client_name", "dashboard_title", "units", "refresh_interval", "cities")
OPTIONAL_KEYS = ("item_type",)
KNOWN_KEYS = set(REQUIRED_KEYS) | set(OPTIONAL_KEYS)

MIN_REFRESH_INTERVAL = 30
MAX_REFRESH_INTERVAL = 86_400
MAX_CITIES = 20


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

    unknown_keys = sorted(set(config) - KNOWN_KEYS)
    if unknown_keys:
        raise ConfigError(
            "Unknown configuration key(s): "
            + ", ".join(unknown_keys)
            + f". Allowed keys are: {', '.join(sorted(KNOWN_KEYS))}"
        )

    if not isinstance(config["client_name"], str) or not config["client_name"].strip():
        raise ConfigError("client_name must be a non-empty string")
    if not isinstance(config["dashboard_title"], str) or not config["dashboard_title"].strip():
        raise ConfigError("dashboard_title must be a non-empty string")

    units = config["units"]
    if units not in SUPPORTED_UNITS:
        raise ConfigError(f"units must be one of: {', '.join(SUPPORTED_UNITS)}")

    item_type = config.get("item_type", "weather")
    if not isinstance(item_type, str) or item_type not in SUPPORTED_ITEM_TYPES:
        raise ConfigError(
            f"item_type must be one of: {', '.join(SUPPORTED_ITEM_TYPES)}"
        )
    config["item_type"] = item_type

    refresh_interval = config["refresh_interval"]
    if isinstance(refresh_interval, bool) or not isinstance(refresh_interval, int):
        raise ConfigError("refresh_interval must be an integer")
    if not MIN_REFRESH_INTERVAL <= refresh_interval <= MAX_REFRESH_INTERVAL:
        raise ConfigError(
            "refresh_interval must be between "
            f"{MIN_REFRESH_INTERVAL} and {MAX_REFRESH_INTERVAL} seconds"
        )

    cities = config["cities"]
    if not isinstance(cities, list) or not cities:
        raise ConfigError("cities must be a non-empty list of city names")
    if len(cities) > MAX_CITIES:
        raise ConfigError(f"cities may contain at most {MAX_CITIES} entries")

    validated_cities: list[str] = []
    seen: set[str] = set()
    for index, city in enumerate(cities):
        if not isinstance(city, str) or not city.strip():
            raise ConfigError(f"cities[{index}] must be a non-empty city name")
        cleaned = city.strip()
        key = cleaned.casefold()
        if key in seen:
            raise ConfigError(
                f"cities[{index}] duplicates '{cleaned}'. City names must be unique, "
                "ignoring case"
            )
        seen.add(key)
        validated_cities.append(cleaned)

    config["cities"] = validated_cities
    return config
