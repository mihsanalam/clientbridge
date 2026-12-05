"""Small wrapper around the OpenWeatherMap REST API."""

import logging
import os
import random
import time
from dataclasses import dataclass
from typing import Optional

import requests

from .exceptions import ApiClientError
from .logging_config import log_event

BASE_URL = "https://api.openweathermap.org/data/2.5"
TIMEOUT = 10
RETRIES = 2
BACKOFF_BASE = 0.5
BACKOFF_CAP = 30.0
VALID_UNITS = ("metric", "imperial", "standard")

RETRIABLE_OUTCOMES = {
    "network_error",
    "outage",
    "rate_limited",
    "server_error",
}

LOGGER = logging.getLogger("clientbridge.client")


@dataclass(frozen=True)
class Weather:
    """Current conditions at a location."""

    city: str
    country: str
    temperature: float
    feels_like: float
    humidity: int
    description: str
    units: str
    wind_speed: float = 0.0


@dataclass(frozen=True)
class ForecastDay:
    """One daily forecast entry."""

    date: str
    temperature: float
    description: str
    humidity: int


def _env_float(name: str, default: float = 0.0) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


class ApiClient:
    """Fetch current weather and a short forecast from OpenWeatherMap."""

    def __init__(
        self,
        api_key: str,
        session: Optional[requests.Session] = None,
        *,
        rate_limit_pct: Optional[float] = None,
        outage_city: Optional[str] = None,
        outage_seconds: Optional[float] = None,
        outage_start_seconds: Optional[float] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        if not api_key:
            raise ApiClientError("An API key is required")
        self.api_key = api_key
        self.session = session if session is not None else requests.Session()

        if rate_limit_pct is None:
            rate_limit_pct = _env_float("CLIENTBRIDGE_RATE_LIMIT_PCT", 0.0)
        self.rate_limit_pct = max(0.0, min(100.0, float(rate_limit_pct))) / 100.0

        if outage_city is None:
            outage_city = os.environ.get("CLIENTBRIDGE_OUTAGE_CITY")
        if outage_seconds is None:
            outage_seconds = _env_float("CLIENTBRIDGE_OUTAGE_SECONDS", 0.0)
        if outage_start_seconds is None:
            outage_start_seconds = _env_float("CLIENTBRIDGE_OUTAGE_START_SECONDS", 0.0)
        self.outage_city = outage_city.strip() if outage_city else None
        self._outage_start = time.monotonic() + max(0.0, float(outage_start_seconds))
        self._outage_until = self._outage_start + max(0.0, float(outage_seconds))

        self._rng = rng if rng is not None else random.Random()

    def get_current_weather(self, city: str, units: str = "metric") -> Weather:
        """Return the current conditions for ``city``."""
        payload = self._request("weather", city, units)
        try:
            return Weather(
                city=payload["name"],
                country=payload["sys"]["country"],
                temperature=float(payload["main"]["temp"]),
                feels_like=float(payload["main"]["feels_like"]),
                humidity=int(payload["main"]["humidity"]),
                description=payload["weather"][0]["description"],
                units=units,
                wind_speed=float(payload.get("wind", {}).get("speed", 0.0)),
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ApiClientError("Current weather response had an unexpected format") from exc

    def get_forecast(
        self, city: str, days: int = 3, units: str = "metric"
    ) -> list[ForecastDay]:
        """Return one forecast entry per day, up to ``days`` days."""
        if days < 1:
            raise ApiClientError("days must be at least 1")

        payload = self._request("forecast", city, units)
        forecasts: list[ForecastDay] = []
        seen_dates: set[str] = set()
        try:
            for item in payload["list"]:
                date = item["dt_txt"].split(" ")[0]
                if date in seen_dates:
                    continue
                seen_dates.add(date)
                forecasts.append(
                    ForecastDay(
                        date=date,
                        temperature=float(item["main"]["temp"]),
                        description=item["weather"][0]["description"],
                        humidity=int(item["main"]["humidity"]),
                    )
                )
                if len(forecasts) == days:
                    break
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ApiClientError("Forecast response had an unexpected format") from exc

        return forecasts

    def check_reachability(self, city: str = "London") -> tuple[bool, str]:
        """Make one real request and report whether the API is reachable."""
        start = time.perf_counter()
        try:
            self.get_current_weather(city)
        except ApiClientError as exc:
            log_event(
                LOGGER,
                logging.WARNING,
                "reachability",
                outcome="unreachable",
                duration_ms=self._elapsed_ms(start),
                detail=str(exc),
            )
            return False, str(exc)
        log_event(
            LOGGER,
            logging.INFO,
            "reachability",
            outcome="reachable",
            duration_ms=self._elapsed_ms(start),
        )
        return True, "API reachable"

    def _request(self, endpoint: str, city: str, units: str) -> dict:
        if not city.strip():
            raise ApiClientError("A city name is required")
        if units not in VALID_UNITS:
            raise ApiClientError(f"units must be one of: {', '.join(VALID_UNITS)}")

        url = f"{BASE_URL}/{endpoint}"
        params = {"q": city, "appid": self.api_key, "units": units}
        last_error: ApiClientError = ApiClientError("Request failed unexpectedly")

        for attempt in range(1, RETRIES + 2):
            start = time.perf_counter()
            status: Optional[int] = None
            retry_after: Optional[str] = None
            payload: Optional[dict] = None

            if self._in_simulated_outage(city):
                status, outcome = 503, "outage"
                error: Optional[ApiClientError] = ApiClientError(
                    f"Simulated outage for '{city}'", 503
                )
            elif self._simulated_rate_limited():
                status, outcome = 429, "rate_limited"
                error = ApiClientError("Simulated rate limit (HTTP 429)", 429)
            else:
                error = None
                outcome = "success"
                try:
                    response = self.session.get(url, params=params, timeout=TIMEOUT)
                except requests.RequestException as exc:
                    outcome = "network_error"
                    error = ApiClientError(f"Could not reach the weather API: {exc}")
                else:
                    status = response.status_code
                    if response.ok:
                        try:
                            payload = response.json()
                        except ValueError:
                            outcome = "invalid_json"
                            error = ApiClientError("Weather API returned invalid JSON")
                    else:
                        outcome = self._outcome_for_status(status)
                        error = ApiClientError(self._error_message(response), status)
                        retry_after = response.headers.get("Retry-After")

            duration_ms = self._elapsed_ms(start)

            if error is None:
                self._log_attempt(
                    endpoint, city, attempt, duration_ms, status, "success", None, logging.INFO
                )
                return payload or {}

            retriable = outcome in RETRIABLE_OUTCOMES
            can_retry = retriable and attempt <= RETRIES
            self._log_attempt(
                endpoint,
                city,
                attempt,
                duration_ms,
                status,
                outcome,
                str(error),
                logging.WARNING if can_retry else logging.ERROR,
            )

            if not can_retry:
                log_event(
                    LOGGER,
                    logging.ERROR,
                    "request_failed",
                    endpoint=endpoint,
                    city=city,
                    attempt=attempt,
                    status_code=status,
                    outcome=outcome,
                    detail=str(error),
                )
                raise error

            last_error = error
            self._sleep_backoff(attempt, endpoint, city, outcome, retry_after)

        raise last_error

    def _simulated_rate_limited(self) -> bool:
        return self.rate_limit_pct > 0 and self._rng.random() < self.rate_limit_pct

    def _in_simulated_outage(self, city: str) -> bool:
        if self.outage_city is None:
            return False
        now = time.monotonic()
        return (
            city.strip().casefold() == self.outage_city.casefold()
            and self._outage_start <= now < self._outage_until
        )

    def _sleep_backoff(
        self,
        attempt: int,
        endpoint: str,
        city: str,
        reason: str,
        retry_after: Optional[str],
    ) -> None:
        delay = min(BACKOFF_CAP, BACKOFF_BASE * (2 ** (attempt - 1)))
        if isinstance(retry_after, (str, int, float)):
            try:
                delay = max(delay, float(retry_after))
            except (TypeError, ValueError):
                pass
        delay += random.uniform(0, delay * 0.25)
        delay = min(delay, BACKOFF_CAP)

        log_event(
            LOGGER,
            logging.WARNING,
            "retry",
            endpoint=endpoint,
            city=city,
            attempt=attempt,
            outcome=reason,
            detail=f"retry_in={delay:.2f}s",
        )
        time.sleep(delay)

    def _log_attempt(
        self,
        endpoint: str,
        city: str,
        attempt: int,
        duration_ms: float,
        status: Optional[int],
        outcome: str,
        detail: Optional[str],
        level: int,
    ) -> None:
        log_event(
            LOGGER,
            level,
            "request",
            endpoint=endpoint,
            city=city,
            attempt=attempt,
            duration_ms=duration_ms,
            status_code=status,
            outcome=outcome,
            detail=detail,
        )

    @staticmethod
    def _elapsed_ms(start: float) -> float:
        return round((time.perf_counter() - start) * 1000, 1)

    @staticmethod
    def _outcome_for_status(status: int) -> str:
        if status == 429:
            return "rate_limited"
        if status >= 500:
            return "server_error"
        return "error"

    @staticmethod
    def _error_message(response: requests.Response) -> str:
        try:
            message = response.json().get("message")
        except (ValueError, AttributeError):
            message = None
        return message or f"Weather API returned HTTP {response.status_code}"
