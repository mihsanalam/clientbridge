"""Structured logging for ClientBridge.

Every API interaction is written as a single JSON object per line so the log is
both easy to read with grep and easy to parse for diagnostics after an incident.
"""

import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

LOGGER_NAME = "clientbridge"
DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "app.log"

STRUCTURED_FIELDS = (
    "city",
    "endpoint",
    "attempt",
    "duration_ms",
    "status_code",
    "outcome",
    "detail",
)


class JsonLineFormatter(logging.Formatter):
    """Render each log record as one compact JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(record, "event", None) or record.getMessage(),
        }
        for field in STRUCTURED_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        return json.dumps(payload, ensure_ascii=False)


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """Log ``event`` with structured ``fields`` attached to the record."""
    logger.log(level, event, extra={"event": event, **fields})


def configure_logging(
    path: str | Path = DEFAULT_LOG_PATH,
    level: int = logging.INFO,
    console: bool = False,
) -> logging.Logger:
    """Attach a rotating JSON-lines file handler to the package logger.

    Safe to call more than once: an existing handler for the same file is reused.
    """
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False

    log_path = Path(path).resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    for handler in logger.handlers:
        if getattr(handler, "_clientbridge_file", False) and getattr(
            handler, "baseFilename", None
        ) == str(log_path):
            return logger

    file_handler = RotatingFileHandler(
        log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(JsonLineFormatter())
    file_handler._clientbridge_file = True  # type: ignore[attr-defined]
    logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        console_handler._clientbridge_console = True  # type: ignore[attr-defined]
        logger.addHandler(console_handler)

    return logger
