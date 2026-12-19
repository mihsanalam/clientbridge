"""Resilience tests for retries, rate limiting, and simulated outages."""

import unittest
from unittest.mock import Mock, patch

import requests

from clientbridge import ApiClient, ApiClientError

CURRENT_WEATHER = {
    "name": "London",
    "sys": {"country": "GB"},
    "main": {"temp": 12.3, "feels_like": 11.1, "humidity": 72},
    "weather": [{"description": "light rain"}],
}


def make_response(status_code=200, payload=None, headers=None):
    response = Mock()
    response.status_code = status_code
    response.ok = 200 <= status_code < 400
    response.headers = headers or {}
    response.json.return_value = {} if payload is None else payload
    return response


class FakeRng:
    """Deterministic stand-in for random.Random used by the simulator."""

    def __init__(self, values):
        self._values = iter(values)

    def random(self):
        return next(self._values)


class RateLimitSimulationTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()

    @patch("clientbridge.client.time.sleep")
    def test_rate_limit_is_retried_then_succeeds(self, sleep):
        self.session.get.return_value = make_response(payload=CURRENT_WEATHER)
        client = ApiClient(
            "key",
            session=self.session,
            rate_limit_pct=50,
            rng=FakeRng([0.1, 0.9]),
        )

        weather = client.get_current_weather("London")

        self.assertEqual(weather.city, "London")
        self.assertEqual(self.session.get.call_count, 1)
        sleep.assert_called_once()

    @patch("clientbridge.client.time.sleep")
    def test_rate_limit_exhausts_retries_and_raises_429(self, sleep):
        client = ApiClient(
            "key",
            session=self.session,
            rate_limit_pct=100,
            rng=FakeRng([0.1, 0.1, 0.1]),
        )

        with self.assertRaises(ApiClientError) as caught:
            client.get_current_weather("London")

        self.assertEqual(caught.exception.status_code, 429)
        self.session.get.assert_not_called()
        self.assertEqual(sleep.call_count, 2)

    @patch("clientbridge.client.time.sleep")
    def test_retry_after_header_increases_backoff(self, sleep):
        self.session.get.side_effect = [
            make_response(500, {"message": "server error"}, headers={"Retry-After": "2"}),
            make_response(payload=CURRENT_WEATHER),
        ]
        client = ApiClient("key", session=self.session)

        client.get_current_weather("London")

        delay = sleep.call_args.args[0]
        self.assertGreaterEqual(delay, 2.0)


class OutageSimulationTests(unittest.TestCase):
    @patch("clientbridge.client.time.sleep")
    def test_outage_fails_only_the_matching_city(self, sleep):
        self.session = Mock()
        self.session.get.return_value = make_response(payload=CURRENT_WEATHER)
        client = ApiClient(
            "key",
            session=self.session,
            outage_city="Paris",
            outage_seconds=60,
        )

        with self.assertRaises(ApiClientError) as caught:
            client.get_current_weather("Paris")
        self.assertEqual(caught.exception.status_code, 503)
        self.session.get.assert_not_called()

        weather = client.get_current_weather("London")
        self.assertEqual(weather.city, "London")

    @patch("clientbridge.client.time.sleep")
    def test_network_timeout_still_retried(self, sleep):
        self.session = Mock()
        self.session.get.side_effect = requests.Timeout("timed out")
        client = ApiClient("key", session=self.session)

        with self.assertRaises(ApiClientError):
            client.get_current_weather("London")

        self.assertEqual(self.session.get.call_count, 3)
        self.assertEqual(sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()
