# ClientBridge Runbook

Operational guide for the TravelCo weather dashboard. Each entry follows the
same shape: **Symptoms**, **Likely cause**, and **Fix**. Start with the
Diagnostics tab, then confirm with `app.log`.

If you are setting up for the first time, see [SETUP.md](SETUP.md).

---

## How to read `app.log`

Every request writes one JSON object per line to `app.log` in the project root
(rotated at 1 MB, three backups). Key fields:

| Field | Meaning |
| --- | --- |
| `ts` | UTC timestamp |
| `level` | `INFO`, `WARNING`, `ERROR` |
| `event` | `request`, `retry`, `request_failed`, `reachability`, `dashboard_refresh`, `config_error` |
| `city` | City the request was for |
| `attempt` | Attempt number (1-3) |
| `status_code` | HTTP status, when there was a response |
| `outcome` | `success`, `rate_limited`, `outage`, `server_error`, `network_error`, `invalid_json`, `error` |
| `detail` | Error text or retry delay |

Useful commands:

```powershell
# Windows PowerShell
Get-Content app.log | Select-String '"level": "ERROR"'
Get-Content app.log | Select-String request_failed
Get-Content app.log | Select-String '"city": "London"'
```

```bash
# macOS / Linux
grep '"level": "ERROR"' app.log
grep request_failed app.log
grep '"city": "London"' app.log
```

Tip: the in-app **Diagnostics** tab already summarizes last success, last error,
attempt/error counts, and recent failures per city.

---

## Issue 1 - Requests are rate limited (HTTP 429)

**Symptoms**

- Refreshes feel slow, then complete.
- `app.log` has `"outcome": "rate_limited"` and `"status_code": 429`.
- If retries run out: `request_failed` with `outcome=rate_limited`, and the city
  goes stale or shows an error.

**Likely cause**

- The OpenWeatherMap free tier allows a limited number of calls per minute.
  Adding many cities or pressing **Refresh Data** repeatedly can exceed it.
- A new key or a shared key may also be throttled upstream.

**Fix**

1. Stop pressing refresh; wait 1-2 minutes and try once.
2. Confirm in the log that attempts eventually succeed (attempt 3 = `success`).
3. Reduce load: trim `cities` in `config.json`, or refresh less often.
4. If 429s continue for a long time, check your usage/plan at
   https://home.openweathermap.org/ or upgrade the plan.
5. If it is safe to ignore temporarily, the dashboard keeps the last good rows
   and marks them `Stale` rather than crashing.

---

## Issue 2 - One tracked city is down

**Symptoms**

- Four cities show `Live`, but one row shows `Stale` or a red error.
- Other cities continue to work.
- `app.log` shows failures only for that city.

**Likely cause**

- The API is temporarily failing for that city (`503` outage, `500` server
  error), or the city name is misspelled (`404`), or a network blip hit that
  one request.
- If the dashboard has a previous good row, it keeps it and marks it `Stale`.

**Fix**

1. Open the **Diagnostics** tab and find the failing city's "Last error".
2. Check the city name spelling in `config.json` (e.g. `"New York"`, not
   `"NewYork"`). Save and reload after fixing.
3. Run a one-off check from the terminal:

   ```bash
   python main.py "City Name"
   ```

   A clear error confirms whether it is a city-name problem or an API problem.
4. For a temporary outage, wait and press **Refresh Data**. The row returns to
   `Live` on the next success.
5. To confirm the API as a whole is healthy, use **Check API reachability** in
   the Diagnostics tab.

---

## Issue 3 - Bad config entry stops the dashboard

**Symptoms**

- The page stops before showing weather and displays a red
  `Configuration error: ...` message.
- Nothing is fetched afterwards; `app.log` may contain a `config_error` record.

**Likely cause**

- A manual edit to `config.json` introduced one of:
  - Invalid JSON (missing comma, trailing comma, missing quote).
  - An unknown key, e.g. `"client"` instead of `"client_name"`.
  - A missing required key.
  - An unsupported `units` or `item_type` value.
  - A duplicate city (names are unique ignoring case).
  - `refresh_interval` outside 30-86400, or more than 20 cities.

**Fix**

1. Read the error text; it names the exact problem and, for unknown keys, lists
   the allowed keys.
2. Fix `config.json` and save.
3. Reload the dashboard:
   - In the browser, press `R`, or click the "Rerun" menu option; or
   - Stop with `Ctrl+C` and restart with `python -m streamlit run app.py`.
4. Validate the JSON quickly with an online checker if the message points to a
   line/column, or compare against the example in [SETUP.md](SETUP.md#step-6---review-configjson).

---

## Issue 4 - Data looks stale (old timestamp or "Stale" rows)

**Symptoms**

- A city shows `Stale`, or the "Last refreshed" caption is older than expected.
- A yellow warning names a city and a cached timestamp with the latest error.

**Likely cause**

- The most recent fetch for that city failed after retries, so the dashboard is
  deliberately showing the last good data instead of dropping the row.
- The "Last refreshed" timestamp is the last time **any** city succeeded; it is
  not updated when every city fails.
- `refresh_interval` does not auto-refresh the page; data updates on load or when
  **Refresh Data** is pressed. A quiet page can therefore look stale.

**Fix**

1. Treat `Stale` as a signal, not a bug: check the warning text and the
   Diagnostics tab for the underlying error.
2. Press **Refresh Data** once the upstream issue is resolved.
3. If only the caption is old but all rows are `Live`, remind the user that
   refresh is manual; this is documented in [CHANGELOG.md](CHANGELOG.md).
4. If the timestamp never updates after a known-good refresh, check the log for
   `request_failed` across all cities (an API-wide problem), then use **Check API
   reachability**.

---

## Issue 5 - Dashboard will not start

**Symptoms**

- The terminal exits with an error, or the browser shows "site cannot be
  reached", before any dashboard appears.

**Likely cause and fix by message**

- **`ModuleNotFoundError: No module named 'streamlit'`** (or `requests`,
  `dotenv`): dependencies are not installed, or the virtual environment is not
  active.
  Fix: activate the environment (see [SETUP.md](SETUP.md#step-2---create-a-virtual-environment-recommended)),
  then `python -m pip install -r requirements.txt`.
- **`Configuration file not found`**: the command was run from the wrong folder,
  or `config.json` is missing.
  Fix: `cd` into the folder that contains `app.py`, then run again.
- **Port 8501 is already in use**: another Streamlit instance is running.
  Fix: stop the other instance (`Ctrl+C`), or start on another port:
  `python -m streamlit run app.py --server.port 8502`.
- **`Invalid JSON in .../config.json`**: see Issue 3.
- **`Set OPENWEATHER_API_KEY in .env or the environment`**: `.env` is missing or
  the key line is wrong. See [SETUP.md](SETUP.md#step-5---create-your-env-file-and-add-the-key).
- **`python` is not recognized**: Python is not on PATH. Try `py` or `python3`,
  or reinstall Python with "Add Python to PATH" enabled.

---

## Issue 6 - API key rejected or city not found

**Symptoms**

- Every city shows an error such as `Invalid API key` or a `401`.
- Or one specific city shows `city not found` / `404`.

**Likely cause**

- `401`: the key is wrong, has a stray space/quote, or the new key has not
  activated yet (can take up to ~2 hours).
- `404`: the city name is not recognized by OpenWeatherMap.

**Fix**

1. Open `.env` and confirm it is exactly `OPENWEATHER_API_KEY=<your key>` with no
   quotes or extra spaces.
2. Wait up to 2 hours after creating a new key, then retry.
3. Confirm the key's status at https://home.openweathermap.org/api_keys.
4. For `404`, correct the spelling in `config.json` or try a nearby larger city
   name (e.g. add the country for ambiguous names).

---

## If you cannot resolve it

1. Note the time of the failure.
2. Copy the matching `app.log` lines (the last ~50 are usually enough).
3. Include the `config.json` contents **without** any secrets.
4. Share these with the maintainer. Never share the `.env` file or API key.
