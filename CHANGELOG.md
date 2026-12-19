# Changelog

All notable changes to ClientBridge / the TravelCo weather dashboard.

## [1.0.0] - Week 4 handoff

Documentation and packaging release. No behaviour changes to the integration.

### Added

- `SETUP.md`: clean-machine setup with Windows PowerShell and macOS/Linux
  commands, API key steps, `.env` and `config.json` guidance, and a quick
  reference table.
- `RUNBOOK.md`: six operational issues with symptoms, likely cause, and fix
  steps, plus a guide to reading `app.log` and the Diagnostics tab.
- `docs/client_summary.md`: one-page, non-technical overview for stakeholders.
- `docs/demo_script.md`: a timed 2-3 minute demo script including a simulated
  failure and live diagnosis via the runbook.
- `docs/walkthrough_notes.md`: notes from a first-time-user walkthrough and the
  gaps it found.
- This changelog with an explicit "Known limitations" section.

### Changed

- `README.md` now links to the setup guide, runbook, changelog, client summary,
  and demo script.

## [0.3.0] - Week 3: resilience and observability

### Added

- Structured JSON-lines logging to `app.log` (rotated at 1 MB, three backups).
- Retries with exponential backoff and jitter, honoring `Retry-After`.
- Failure simulators for rate limits and per-city outages.
- Stale-data fallback: failing cities keep their last good row, marked `Stale`.
- `Diagnostics` tab: reachability check, per-city last success/error, recent
  errors.
- Stricter config validation (unknown keys, item type, duplicate cities,
  interval range, city-count limit).
- `docs/support_tickets.md` with three log-based root-cause investigations.

## [0.2.0] - Week 2: TravelCo dashboard

### Added

- Streamlit dashboard driven by `config.json`.
- Per-city independent fetching with inline errors.
- Manual refresh and last-updated timestamp.

## [0.1.0] - Week 1: API wrapper and CLI

### Added

- `ApiClient` wrapper over OpenWeatherMap current weather and forecast.
- Typed `Weather` and `ForecastDay` results and clear `ApiClientError` failures.
- CLI (`python main.py <city>`).

---

## Known limitations

This tool is honest about what it does not do yet. A client team should expect
these gaps:

- **No automatic refresh.** `refresh_interval` is validated and stored but does
  not drive a timer. Data refreshes on page load or when **Refresh Data** is
  pressed. A page left open will not update on its own.
- **Weather only.** `item_type` supports `weather` only; other data types are
  rejected at config load.
- **Forecast exists but is not in the dashboard.** Forecast is available through
  the Python client and the CLI, not as a dashboard tab.
- **Cache is in-memory and per session.** Cached "last good" rows live in
  Streamlit session state. Restarting the app or opening a new session starts
  with an empty cache, so a failure before the first success shows an error, not
  stale data.
- **No alerting.** There are no emails, webhooks, or dashboards alerts when a
  city fails repeatedly. Failures are only visible in the UI and `app.log`.
- **No dashboard authentication.** Anyone who can reach the URL can view it.
- **Single API key, no key rotation.** All cities share `OPENWEATHER_API_KEY`.
- **No deployment packaging.** There is no Dockerfile or hosting config; running
  it means starting Streamlit on a machine.
- **Rate handling is retry-only.** Sustained rate limiting surfaces as errors;
  there is no request queue or scheduled backoff beyond the two retries.
- **English/default weather wording** comes from the upstream API and is shown
  as returned (only the first letter is capitalized).
- **Logs and screenshots are gitignored.** Demo screenshots are local-only unless
  deliberately added to the repository.
- **No localization, theming, or custom column config** beyond `units`,
  `dashboard_title`, and `client_name`.
