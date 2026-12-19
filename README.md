# clientbridge

A small Python wrapper around OpenWeatherMap's current weather and forecast endpoints, used by a config-driven TravelCo weather dashboard.

## Documentation

| Document | Purpose |
| --- | --- |
| [SETUP.md](SETUP.md) | Get the dashboard running from a clean machine, step by step |
| [RUNBOOK.md](RUNBOOK.md) | Common issues, symptoms, causes, and fixes |
| [CHANGELOG.md](CHANGELOG.md) | What changed, plus **known limitations** |
| [docs/client_summary.md](docs/client_summary.md) | One-page, non-technical overview for stakeholders |
| [docs/demo_script.md](docs/demo_script.md) | Timed 2-3 minute demo, including a simulated failure |
| [docs/support_tickets.md](docs/support_tickets.md) | Example investigations using `app.log` |

If you only want to run the dashboard, start with [SETUP.md](SETUP.md).

## Week 1: API wrapper and CLI

Get a free API key from openweathermap.org/api. Copy the example environment file and add your key:

```bash
cp .env.example .env
```

```text
OPENWEATHER_API_KEY=your_api_key_here
```

The `.env` file is gitignored, so the key stays on your machine.

Requires Python 3.10 or newer. Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the CLI:

```bash
python main.py London
python main.py "New York" --units imperial --days 2
```

The CLI prints current conditions and a daily forecast. It calls both existing client methods.

Use the wrapper from Python:

```python
from clientbridge import ApiClient

client = ApiClient("your_api_key_here")
weather = client.get_current_weather("London")
forecast = client.get_forecast("London", days=3)
```

Both methods return typed objects, never raw HTTP responses. Failures raise `ApiClientError` with a clear message; timeouts, rate limits, and 5xx replies are retried twice.

## Week 2: TravelCo dashboard

TravelCo is an imaginary travel management company that monitors weather conditions across its destination cities. The Streamlit dashboard dynamically reads its city list and display settings from `config.json`.

### Features

- Shows live weather for every configured city
- Displays temperature, condition, humidity, and wind speed
- Handles failures for individual cities without stopping the dashboard
- Provides a `Refresh Data` button and a real last-updated timestamp
- Uses the existing `ApiClient`; no duplicate API integration logic

### Run the dashboard

Set the API key in `.env` or the environment, then start Streamlit:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The dashboard loads `config.json` from the project root.

### Configuration

The default `config.json` is:

```json
{
  "client_name": "TravelCo",
  "dashboard_title": "TravelCo Weather Dashboard",
  "item_type": "weather",
  "units": "metric",
  "refresh_interval": 300,
  "cities": [
    "London",
    "Dhaka",
    "New York",
    "Tokyo",
    "Singapore"
  ]
}
```

To add a city, append its name to `cities`. To remove a city, delete it from the list. Save `config.json` and refresh or rerun the dashboard; no Python code change is needed.

Validation rejects unknown keys (catches typos), unsupported `item_type` values, duplicate city names (case-insensitive), out-of-range `refresh_interval` (30-86400 seconds), and more than 20 cities.

Supported units are:

- `metric`: Celsius and metres per second
- `imperial`: Fahrenheit and miles per hour
- `standard`: Kelvin and metres per second

`refresh_interval` is stored in seconds for configuration purposes. Weather is refreshed by the `Refresh Data` button; the dashboard does not claim to refresh until an API request succeeds.

### Error handling

Invalid configuration values produce a clear configuration error. Weather requests for each city run independently, so an invalid city shows an inline error while valid cities continue to display normally. API keys, invalid city responses, and network failures are reported to the user rather than hidden.

## Week 3: Resilience and observability

Week 3 makes the integration supportable in production: rate limits, partial
outages, malformed configs, and after-the-fact debugging.

### Structured logging

Every request is written to `app.log` as one JSON object per line (rotated at
1 MB, three backups). The dashboard and CLI share the same format.

| Field | Meaning |
| --- | --- |
| `ts` | UTC timestamp (ISO 8601) |
| `level` | `INFO`, `WARNING`, `ERROR` |
| `event` | `request`, `retry`, `request_failed`, `reachability`, `dashboard_refresh`, `config_error` |
| `city` | Configured item |
| `endpoint` | `weather` or `forecast` |
| `attempt` | Attempt number for that request |
| `duration_ms` | Attempt duration |
| `status_code` | HTTP status when available |
| `outcome` | `success`, `rate_limited`, `outage`, `server_error`, `network_error`, `invalid_json`, `error` |
| `detail` | Error text or retry delay |

Successful attempts log at `INFO`; retries at `WARNING`; final failures at
`ERROR`, so `grep '"level": "ERROR"' app.log` surfaces real problems. The log
file is gitignored.

### Retries and backoff

Failed requests are retried twice with exponential backoff and jitter
(0.5s, then 1s, capped at 30s) and honor `Retry-After`. Network errors, HTTP 429,
and 5xx responses are retried; other 4xx responses fail immediately.

### Failure simulation

```bash
# Fake 429 responses for a percentage of attempts (0-100)
CLIENTBRIDGE_RATE_LIMIT_PCT=40 python -m streamlit run app.py

# Make one city fail for a window (seconds from client start)
CLIENTBRIDGE_OUTAGE_CITY=London CLIENTBRIDGE_OUTAGE_SECONDS=30 \
  python -m streamlit run app.py

# Delay the outage so earlier fetches succeed and warm the cache first
CLIENTBRIDGE_OUTAGE_CITY=London CLIENTBRIDGE_OUTAGE_START_SECONDS=20 \
  CLIENTBRIDGE_OUTAGE_SECONDS=60 python -m streamlit run app.py
```

Both simulators feed the normal retry path, so the log shows real retries. The
CLI (`python main.py ...`) also writes requests to `app.log`.

### Stale-data fallback

If a city fails after retries, the dashboard keeps its last good row, marks the
row as `Stale`, and shows a warning with the cached timestamp and latest error.
If there is no cached row yet, the city shows an inline error. One failing city
never stops the others, and unexpected per-city exceptions are isolated too.

### Diagnostics view

The dashboard has a `Diagnostics` tab that reads `app.log` and shows:

- API reachability (on demand)
- last successful fetch and last error per configured city
- attempt/error counts per city
- the most recent failed requests

### Config validation

Beyond the Week 2 checks, validation now rejects unknown keys, unsupported
`item_type` values, duplicate city names regardless of case, out-of-range
`refresh_interval`, and oversized city lists, each with a specific message.

### Support investigations

`docs/support_tickets.md` contains three fictional support tickets with
root-cause notes derived only from `app.log`, using the fields above.

## Week 4: Documentation and client handoff

Week 4 packages the integration so someone else can run and operate it without
the original author:

- `SETUP.md` is a numbered, clean-machine guide for a junior engineer or
  non-engineer, with Windows PowerShell and macOS/Linux commands.
- `RUNBOOK.md` covers six realistic issues (rate limits, one city down, bad
  config, stale data, dashboard won't start, rejected key) each with symptoms,
  likely cause, and fix steps.
- `CHANGELOG.md` records the history and an explicit "Known limitations" list.
- `docs/client_summary.md` explains the tool to a non-technical stakeholder.
- `docs/demo_script.md` is a timed walkthrough including a simulated failure and
  live diagnosis.
- `docs/walkthrough_notes.md` records a first-time-user setup walkthrough and the
  gaps it found and fixed.

## Test

```bash
python -m unittest discover -v
```

Tests use mocked responses, so no API key or network access is required for the test suite.
