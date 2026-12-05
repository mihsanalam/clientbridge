"""Read the structured app.log to answer support questions."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ERROR_OUTCOMES = {
    "error",
    "invalid_json",
    "network_error",
    "outage",
    "rate_limited",
    "server_error",
}


def read_records(log_path: str | Path) -> list[dict[str, Any]]:
    """Return every well-formed JSON record in ``log_path``."""
    path = Path(log_path)
    if not path.exists():
        return []

    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as log_file:
        for line in log_file:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                records.append(record)
    return records


def summarize(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Aggregate request outcomes per city for the diagnostics view."""
    summary: dict[str, dict[str, Any]] = {}

    for record in records:
        if record.get("event") != "request":
            continue
        city = record.get("city")
        if not city:
            continue

        entry = summary.setdefault(
            city,
            {
                "city": city,
                "attempts": 0,
                "successes": 0,
                "errors": 0,
                "last_success": None,
                "last_error": None,
                "last_outcome": None,
            },
        )
        entry["attempts"] += 1
        outcome = record.get("outcome")
        entry["last_outcome"] = outcome

        if outcome == "success":
            entry["successes"] += 1
            entry["last_success"] = record.get("ts")
        else:
            entry["errors"] += 1
            entry["last_error"] = record.get("ts")

    for entry in summary.values():
        if entry["last_outcome"] == "success":
            entry["status"] = "ok"
        elif entry["last_outcome"] in ERROR_OUTCOMES:
            entry["status"] = "failing"
        else:
            entry["status"] = "unknown"

    return summary


def recent_errors(
    records: list[dict[str, Any]], limit: int = 10
) -> list[dict[str, Any]]:
    """Return the most recent failed request records, newest first."""
    errors = [
        {
            "ts": record.get("ts"),
            "city": record.get("city"),
            "outcome": record.get("outcome"),
            "status_code": record.get("status_code"),
            "detail": record.get("detail"),
        }
        for record in records
        if record.get("event") == "request"
        and record.get("outcome") in ERROR_OUTCOMES
    ]
    return list(reversed(errors))[:limit]


def read_diagnostics(log_path: str | Path, error_limit: int = 10) -> dict[str, Any]:
    """Convenience wrapper returning per-city summary and recent errors."""
    records = read_records(log_path)
    return {
        "record_count": len(records),
        "cities": summarize(records),
        "recent_errors": recent_errors(records, error_limit),
    }
