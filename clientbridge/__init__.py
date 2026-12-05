"""Wrapper around the OpenWeatherMap REST API."""

import logging

from .client import ApiClient, ForecastDay, Weather
from .exceptions import ApiClientError
from .logging_config import configure_logging

logging.getLogger("clientbridge").addHandler(logging.NullHandler())

__all__ = [
    "ApiClient",
    "ApiClientError",
    "ForecastDay",
    "Weather",
    "configure_logging",
]
