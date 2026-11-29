import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from app import fetch_weather
from clientbridge import ApiClientError, Weather
from config import ConfigError, load_config


VALID_CONFIG = {
    "client_name": "TravelCo",
    "dashboard_title": "TravelCo Weather Dashboard",
    "units": "metric",
    "refresh_interval": 300,
    "cities": ["London", "Dhaka"],
}


class ConfigTests(unittest.TestCase):
    def write_config(self, content):
        temporary = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".json", delete=False
        )
        temporary.write(content)
        temporary.close()
        return Path(temporary.name)

    def test_valid_configuration_loads(self):
        path = self.write_config(json.dumps(VALID_CONFIG))
        self.addCleanup(path.unlink, missing_ok=True)

        config = load_config(path)

        self.assertEqual(config["client_name"], "TravelCo")
        self.assertEqual(config["cities"], ["London", "Dhaka"])

    def test_missing_required_key_has_specific_error(self):
        config = dict(VALID_CONFIG)
        del config["cities"]
        path = self.write_config(json.dumps(config))
        self.addCleanup(path.unlink, missing_ok=True)

        with self.assertRaises(ConfigError) as caught:
            load_config(path)

        self.assertIn("cities", str(caught.exception))

    def test_invalid_json_has_readable_error(self):
        path = self.write_config('{"cities":')
        self.addCleanup(path.unlink, missing_ok=True)

        with self.assertRaises(ConfigError) as caught:
            load_config(path)

        self.assertIn("Invalid JSON", str(caught.exception))

    def test_adding_and_removing_city_updates_configured_cities(self):
        added = dict(VALID_CONFIG)
        added["cities"] = ["London", "Dhaka", "Tokyo"]
        path = self.write_config(json.dumps(added))
        self.addCleanup(path.unlink, missing_ok=True)

        self.assertEqual(load_config(path)["cities"], ["London", "Dhaka", "Tokyo"])

        removed = dict(VALID_CONFIG)
        removed["cities"] = ["London", "Tokyo"]
        path.write_text(json.dumps(removed), encoding="utf-8")

        self.assertEqual(load_config(path)["cities"], ["London", "Tokyo"])


class DashboardWeatherTests(unittest.TestCase):
    @staticmethod
    def weather(city, temperature=20.0):
        return Weather(
            city=city,
            country="Test",
            temperature=temperature,
            feels_like=temperature,
            humidity=65,
            description="clear sky",
            units="metric",
            wind_speed=4.2,
        )

    def test_invalid_city_produces_only_an_individual_error(self):
        client = Mock()
        client.get_current_weather.side_effect = [
            self.weather("London"),
            ApiClientError("city not found", 404),
            self.weather("Singapore"),
        ]

        rows, errors = fetch_weather(client, ["London", "Atlantis", "Singapore"], "metric")

        self.assertEqual([row["City"] for row in rows], ["London", "Singapore"])
        self.assertIn("Atlantis", errors)

    def test_valid_cities_continue_when_one_city_fails(self):
        client = Mock()
        client.get_current_weather.side_effect = [
            ApiClientError("city not found", 404),
            self.weather("Dhaka"),
        ]

        rows, errors = fetch_weather(client, ["Atlantis", "Dhaka"], "metric")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["City"], "Dhaka")
        self.assertEqual(set(errors), {"Atlantis"})

    def test_manual_refresh_fetches_fresh_data(self):
        client = Mock()
        client.get_current_weather.side_effect = [
            self.weather("London", 20.0),
            self.weather("London", 23.5),
        ]

        first_rows, _ = fetch_weather(client, ["London"], "metric")
        refreshed_rows, _ = fetch_weather(client, ["London"], "metric")

        self.assertEqual(first_rows[0]["Temperature"], 20.0)
        self.assertEqual(refreshed_rows[0]["Temperature"], 23.5)
        self.assertEqual(client.get_current_weather.call_count, 2)


if __name__ == "__main__":
    unittest.main()
