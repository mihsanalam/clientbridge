"""Config-driven Streamlit dashboard for TravelCo."""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Iterable

import streamlit as st
from dotenv import load_dotenv

from clientbridge import ApiClient, ApiClientError, Weather, configure_logging
from clientbridge.diagnostics import read_diagnostics
from clientbridge.logging_config import log_event
from config import ConfigError, load_config

APP_LOGGER = logging.getLogger("clientbridge.app")

UNIT_LABELS = {
    "metric": ("°C", "m/s"),
    "imperial": ("°F", "mph"),
    "standard": ("K", "m/s"),
}

LOG_PATH = Path(__file__).resolve().parent / "app.log"


def row_from_weather(weather: Weather) -> dict:
    """Convert a Weather object to a dashboard table row."""
    return {
        "City": weather.city,
        "Temperature": weather.temperature,
        "Condition": weather.description,
        "Humidity": weather.humidity,
        "Wind speed": weather.wind_speed,
    }


def fetch_cities(
    client: ApiClient, cities: Iterable[str], units: str
) -> tuple[dict[str, Weather], dict[str, str]]:
    """Fetch each city independently, isolating failures to a single entry."""
    results: dict[str, Weather] = {}
    errors: dict[str, str] = {}

    for city in cities:
        try:
            results[city] = client.get_current_weather(city, units=units)
        except ApiClientError as exc:
            errors[city] = str(exc)
        except Exception as exc:  # noqa: BLE001 - one bad entry must not crash the dashboard
            errors[city] = f"Unexpected error: {exc}"

    return results, errors


def fetch_weather(
    client: ApiClient, cities: Iterable[str], units: str
) -> tuple[list[dict], dict[str, str]]:
    """Fetch each city independently, preserving partial results."""
    results, errors = fetch_cities(client, cities, units)
    return [row_from_weather(weather) for weather in results.values()], errors


def refresh_dashboard(
    client: ApiClient,
    cities: Iterable[str],
    units: str,
    cache: dict[str, dict],
    now: datetime | None = None,
) -> dict:
    """Fetch fresh data and fall back to cached rows for failing cities.

    ``cache`` maps a configured city name to ``{"row": ..., "fetched_at": ...}``.
    A city that fails keeps its last good row and is reported in ``warnings`` so
    the dashboard can show a stale-data notice instead of dropping the city.
    """
    now = now or datetime.now().astimezone()
    results, errors = fetch_cities(client, cities, units)

    rows: list[dict] = []
    warnings: list[dict] = []
    new_cache: dict[str, dict] = {}

    for city in cities:
        if city in results:
            row = row_from_weather(results[city])
            rows.append({**row, "_stale": False})
            new_cache[city] = {"row": row, "fetched_at": now}
        elif city in cache:
            cached = cache[city]
            rows.append({**cached["row"], "_stale": True})
            new_cache[city] = cached
            warnings.append(
                {
                    "city": city,
                    "fetched_at": cached["fetched_at"],
                    "error": errors.get(city, "request failed"),
                }
            )

    remaining_errors = {
        city: message for city, message in errors.items() if city not in new_cache
    }

    return {
        "rows": rows,
        "errors": remaining_errors,
        "warnings": warnings,
        "cache": new_cache,
        "now": now,
        "fresh_count": len(results),
    }


@st.cache_resource
def get_api_client(api_key: str) -> ApiClient:
    return ApiClient(api_key)


def format_timestamp(value: datetime | None = None) -> str:
    value = value or datetime.now().astimezone()
    return value.strftime("%Y-%m-%d %H:%M:%S %Z")


def format_log_time(value: str | None) -> str:
    if not value:
        return "—"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return value
    return parsed.astimezone().strftime("%Y-%m-%d %H:%M:%S")


def apply_refresh(result: dict) -> None:
    st.session_state["dashboard_rows"] = result["rows"]
    st.session_state["dashboard_errors"] = result["errors"]
    st.session_state["dashboard_warnings"] = result["warnings"]
    st.session_state["city_cache"] = result["cache"]
    if result["fresh_count"]:
        st.session_state["last_updated"] = format_timestamp(result["now"])
    log_event(
        APP_LOGGER,
        logging.INFO if not result["errors"] else logging.WARNING,
        "dashboard_refresh",
        detail=(
            f"fresh={result['fresh_count']} "
            f"stale={len(result['warnings'])} "
            f"errors={len(result['errors'])}"
        ),
    )


def render_dashboard(config: dict) -> None:
    last_updated = st.session_state.get("last_updated")
    if last_updated:
        st.caption(f"Last refreshed: {last_updated}")

    rows = st.session_state.get("dashboard_rows", [])
    errors = st.session_state.get("dashboard_errors", {})
    warnings = st.session_state.get("dashboard_warnings", [])

    if rows:
        temperature_unit, wind_unit = UNIT_LABELS[config["units"]]
        display_rows = [
            {
                "City": row["City"],
                "Temperature": f'{row["Temperature"]:.1f} {temperature_unit}',
                "Condition": row["Condition"].capitalize(),
                "Humidity": f'{row["Humidity"]}%',
                "Wind speed": f'{row["Wind speed"]:.1f} {wind_unit}',
                "Status": "Stale" if row.get("_stale") else "Live",
            }
            for row in rows
        ]
        st.dataframe(display_rows, width="stretch", hide_index=True)

    for warning in warnings:
        st.warning(
            f"{warning['city']}: showing cached data from "
            f"{format_timestamp(warning['fetched_at'])}. "
            f"Latest error: {warning['error']}"
        )

    for city, error in errors.items():
        st.error(f"{city}: {error}")

    if not rows and not errors:
        st.info("No data yet. Set OPENWEATHER_API_KEY and refresh.")


def render_diagnostics(client: ApiClient, config: dict) -> None:
    st.subheader("Diagnostics")
    report = read_diagnostics(LOG_PATH)
    summary = report["cities"]

    left, right = st.columns(2)
    with left:
        st.metric("Logged records", report["record_count"])
    with right:
        if st.button("Check API reachability"):
            reachable, message = client.check_reachability(config["cities"][0])
            st.session_state["reachability"] = (reachable, message)

    reachability = st.session_state.get("reachability")
    if reachability is None:
        st.info("API reachability has not been checked in this session.")
    elif reachability[0]:
        st.success(f"API reachable. {reachability[1]}")
    else:
        st.error(f"API unreachable. {reachability[1]}")

    table = []
    for city in config["cities"]:
        entry = summary.get(city, {})
        table.append(
            {
                "City": city,
                "Status": entry.get("status", "no data"),
                "Last success": format_log_time(entry.get("last_success")),
                "Last error": format_log_time(entry.get("last_error")),
                "Errors": entry.get("errors", 0),
                "Attempts": entry.get("attempts", 0),
            }
        )
    st.dataframe(table, width="stretch", hide_index=True)

    with st.expander("Recent errors"):
        recent = report["recent_errors"]
        if not recent:
            st.write("No errors logged.")
        else:
            st.dataframe(
                [
                    {
                        "Time": format_log_time(item["ts"]),
                        "City": item["city"],
                        "Outcome": item["outcome"],
                        "HTTP": item["status_code"] or "—",
                        "Detail": item["detail"] or "",
                    }
                    for item in recent
                ],
                width="stretch",
                hide_index=True,
            )


def main() -> None:
    load_dotenv()
    configure_logging(LOG_PATH)

    config_path = Path(__file__).resolve().parent / "config.json"
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        log_event(APP_LOGGER, logging.ERROR, "config_error", detail=str(exc))
        st.error(f"Configuration error: {exc}")
        st.stop()

    st.title(config["dashboard_title"])
    st.caption(f"Client: {config['client_name']}")

    api_key = os.environ.get("OPENWEATHER_API_KEY")
    if not api_key:
        st.error("Set OPENWEATHER_API_KEY in .env or the environment.")
        st.stop()

    client = get_api_client(api_key)
    units = config["units"]
    cities = tuple(config["cities"])
    cache_key = (units, cities)

    cache = st.session_state.setdefault("city_cache", {})

    if st.session_state.get("config_cache_key") != cache_key:
        apply_refresh(refresh_dashboard(client, cities, units, cache))
        st.session_state["config_cache_key"] = cache_key

    if st.button("Refresh Data"):
        apply_refresh(refresh_dashboard(client, cities, units, cache))

    dashboard_tab, diagnostics_tab = st.tabs(["Dashboard", "Diagnostics"])
    with dashboard_tab:
        render_dashboard(config)
    with diagnostics_tab:
        render_diagnostics(client, config)


if __name__ == "__main__":
    main()
