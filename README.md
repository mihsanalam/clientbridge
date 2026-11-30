# clientbridge

A small Python wrapper around OpenWeatherMap's current weather and forecast endpoints, used by a config-driven TravelCo weather dashboard.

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

Supported units are:

- `metric`: Celsius and metres per second
- `imperial`: Fahrenheit and miles per hour
- `standard`: Kelvin and metres per second

`refresh_interval` is stored in seconds for configuration purposes. Weather is refreshed by the `Refresh Data` button; the dashboard does not claim to refresh until an API request succeeds.

### Error handling

Invalid configuration values produce a clear configuration error. Weather requests for each city run independently, so an invalid city shows an inline error while valid cities continue to display normally. API keys, invalid city responses, and network failures are reported to the user rather than hidden.

## Test

```bash
python -m unittest discover -v
```

Tests use mocked responses, so no API key or network access is required for the test suite.
