# Demo Script (2-3 minutes)

Goal: show the dashboard, trigger one realistic failure, and diagnose it live
using `RUNBOOK.md`. Keep the terminal and browser visible side by side.

Record at 1280x720 or larger. Speak at a steady pace; the timings below are
guides, not hard limits.

---

## 0:00-0:20 - What it is

**On screen:** the running dashboard.

**Say:** "This is ClientBridge, a config-driven weather dashboard for TravelCo.
It tracks five cities listed in `config.json`, and each city is fetched
independently so one failure never takes down the page."

---

## 0:20-1:05 - Dashboard tour

**On screen:** point at the title, the `Last refreshed` caption, then the table.

**Say:** "Here is the title from config, the last-refreshed time, and a row per
city with temperature, condition, humidity, wind speed, and a live status.
Pressing Refresh Data fetches new values from the weather API."

**Action:** press **Refresh Data** once. Point at the updated timestamp.

---

## 1:05-1:30 - Diagnostics tab

**Action:** open the **Diagnostics** tab.

**Say:** "The Diagnostics tab reads the request log and shows per-city last
success, last error, and attempt counts. This is where support looks first."

---

## 1:30-2:10 - Simulate a failure

**Action:** stop the app in the terminal (`Ctrl+C`). Start it with a simulated
outage for London. In PowerShell:

```powershell
$env:CLIENTBRIDGE_OUTAGE_START_SECONDS="20"
$env:CLIENTBRIDGE_OUTAGE_SECONDS="120"
$env:CLIENTBRIDGE_OUTAGE_CITY="London"
python -m streamlit run app.py
```

(macOS/Linux: prefix the same variables before the command, e.g.
`CLIENTBRIDGE_OUTAGE_CITY=London CLIENTBRIDGE_OUTAGE_START_SECONDS=20 CLIENTBRIDGE_OUTAGE_SECONDS=120 python -m streamlit run app.py`.)

Reload the page once so all five cities fetch successfully and warm the cache.
Wait until around 20 seconds after the app started, then press **Refresh Data**.

**On screen:** London's row changes to `Stale` with a yellow warning naming the
cached timestamp and the latest error. The other four stay `Live`.

**Say:** "Only London is failing, and the dashboard kept its last good value,
marked it stale, and warned us. The other cities are unaffected."

---

## 2:10-2:50 - Diagnose with the runbook

**On screen:** open `RUNBOOK.md`, Issue 2 "One tracked city is down".

**Say:** "I follow the runbook: check the Diagnostics tab and the log for the
failing city."

**Action:** open Diagnostics, then run:

```powershell
Get-Content app.log | Select-String '"city": "London"'
```

(or `grep '"city": "London"' app.log` on macOS/Linux).

Point at the `request` lines with `outcome: outage` and the final
`request_failed` at `ERROR`.

**Say:** "Three attempts failed with a simulated 503 outage, so the client
raised after retries, and the dashboard fell back to the cached row. That is
working as designed. With a real outage I would wait and press Refresh Data; if
it were a city-name typo I would check the spelling in `config.json`."

**Action:** clear the simulator variables in the terminal so the normal app can
be restarted later:

```powershell
Remove-Item Env:CLIENTBRIDGE_OUTAGE_CITY, Env:CLIENTBRIDGE_OUTAGE_START_SECONDS, Env:CLIENTBRIDGE_OUTAGE_SECONDS
```

---

## 2:50-3:00 - Close

**Say:** "Setup is in SETUP.md, common failures and fixes are in RUNBOOK.md, and
known limitations are in CHANGELOG.md. Thanks for watching."

---

## Short version (30-60 seconds, for LinkedIn)

1. Show the live dashboard and press Refresh once (~10s).
2. Show the Diagnostics tab (~10s).
3. Run the London outage simulation and show the `Stale` row plus warning (~15s).
4. Show the matching ERROR lines in `app.log` and say it is diagnosed via
   RUNBOOK Issue 2 (~15s).
