"""Config-driven Streamlit dashboard for TravelCo."""

import os
from datetime import datetime
from pathlib import Path
from typing import Iterable

import streamlit as st
from dotenv import load_dotenv

from clientbridge import ApiClient, ApiClientError
from config import ConfigError, load_config

UNIT_LABELS = {
    "metric": ("°C", "m/s"),
    "imperial": ("°F", "mph"),
    "standard": ("K", "m/s"),
}


def fetch_weather(
    client: ApiClient, cities: Iterable[str], units: str
) -> tuple[list[dict], dict[str, str]]:
    """Fetch each city independently, preserving partial results."""
    rows: list[dict] = []
    errors: dict[str, str] = {}

    for city in cities:
        try:
            weather = client.get_current_weather(city, units=units)
        except ApiClientError as exc:
            errors[city] = str(exc)
        else:
            rows.append(
                {
                    "City": weather.city,
                    "Temperature": weather.temperature,
                    "Condition": weather.description,
                    "Humidity": weather.humidity,
                    "Wind speed": weather.wind_speed,
                }
            )

    return rows, errors


@st.cache_resource
def get_api_client(api_key: str) -> ApiClient:
    return ApiClient(api_key)


def format_timestamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def main() -> None:
    load_dotenv()

    config_path = Path(__file__).resolve().parent / "config.json"
    try:
        config = load_config(config_path)
    except ConfigError as exc:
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

    if st.session_state.get("config_cache_key") != cache_key:
        rows, errors = fetch_weather(client, cities, units)
        st.session_state["dashboard_rows"] = rows
        st.session_state["dashboard_errors"] = errors
        st.session_state["config_cache_key"] = cache_key
        if rows:
            st.session_state["last_updated"] = format_timestamp()

    if st.button("Refresh Data"):
        rows, errors = fetch_weather(client, cities, units)
        st.session_state["dashboard_rows"] = rows
        st.session_state["dashboard_errors"] = errors
        if rows:
            st.session_state["last_updated"] = format_timestamp()

    last_updated = st.session_state.get("last_updated")
    if last_updated:
        st.caption(f"Last updated: {last_updated}")

    rows = st.session_state.get("dashboard_rows", [])
    errors = st.session_state.get("dashboard_errors", {})

    if rows:
        temperature_unit, wind_unit = UNIT_LABELS[units]
        display_rows = [
            {
                "City": row["City"],
                "Temperature": f'{row["Temperature"]:.1f} {temperature_unit}',
                "Condition": row["Condition"].capitalize(),
                "Humidity": f'{row["Humidity"]}%',
                "Wind speed": f'{row["Wind speed"]:.1f} {wind_unit}',
            }
            for row in rows
        ]
        st.dataframe(display_rows, width="stretch", hide_index=True)

    for city, error in errors.items():
        st.error(f"{city}: {error}")


if __name__ == "__main__":
    main()
