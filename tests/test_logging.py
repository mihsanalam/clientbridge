"""Tests for the structured JSON-lines logging helpers."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path

from clientbridge.logging_config import JsonLineFormatter, configure_logging, log_event


class JsonLineFormatterTests(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.handler = logging.StreamHandler(self.stream)
        self.handler.setFormatter(JsonLineFormatter())
        self.logger = logging.getLogger("tests.clientbridge.formatter")
        self.logger.handlers = [self.handler]
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

    def test_record_includes_structured_fields(self):
        log_event(
            self.logger,
            logging.WARNING,
            "request",
            city="Paris",
            endpoint="weather",
            attempt=2,
            duration_ms=12.5,
            status_code=429,
            outcome="rate_limited",
            detail="Simulated rate limit",
        )

        record = json.loads(self.stream.getvalue())

        self.assertEqual(record["level"], "WARNING")
        self.assertEqual(record["event"], "request")
        self.assertEqual(record["city"], "Paris")
        self.assertEqual(record["attempt"], 2)
        self.assertEqual(record["status_code"], 429)
        self.assertEqual(record["outcome"], "rate_limited")
        self.assertIn("ts", record)


class ConfigureLoggingTests(unittest.TestCase):
    def test_writes_json_lines_to_file(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "app.log"
            logger = configure_logging(log_path, console=False)
            try:
                log_event(logger, logging.INFO, "request", city="London", outcome="success")
                line = log_path.read_text(encoding="utf-8").strip()
                record = json.loads(line)
                self.assertEqual(record["city"], "London")
                self.assertEqual(record["outcome"], "success")
            finally:
                for handler in list(logger.handlers):
                    if getattr(handler, "_clientbridge_file", False):
                        logger.removeHandler(handler)
                        handler.close()


if __name__ == "__main__":
    unittest.main()
