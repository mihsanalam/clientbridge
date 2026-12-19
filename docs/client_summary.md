# ClientBridge - Client Summary

*One page, no technical background needed.*

---

## What this tool does

ClientBridge is a weather dashboard for TravelCo. It checks the current weather
in the destinations you care about and shows them together on one page, so your
team can see conditions at a glance instead of looking up each city separately.

If one city's weather cannot be fetched, the page keeps showing the last known
value for that city and clearly marks it as out of date. The rest of the cities
keep working. The dashboard is designed to keep going rather than break.

## What data it shows

For each city on the list:

- **Temperature** in your chosen unit (°C, °F, or Kelvin)
- **Condition** - a short description such as "light rain"
- **Humidity** - percent
- **Wind speed** - in metres per second or miles per hour
- **Status** - `Live` for current data, `Stale` when showing an older saved value

It also shows when the data was last refreshed. A separate **Diagnostics** view
lists, per city, the last successful update, the last error, and recent problems,
so support can answer "what happened?" quickly.

## How to ask for changes

You do not need a developer for the common changes. They live in one simple file,
`config.json`, next to the app:

- **Add or remove a city:** edit the `cities` list. Keep the quotes and commas.
- **Change Celsius to Fahrenheit:** set `units` to `imperial` (or `metric` for
  Celsius, `standard` for Kelvin).
- **Rename the page:** change `dashboard_title` and `client_name`.

Save the file and reload the page. If the edit has a mistake, the page says so in
plain language and does not show wrong data. To request anything beyond these
settings, contact the maintainer with the change you want and why.

## Good to know

- Data updates when the page loads or when someone presses **Refresh Data**. It
  does not update by itself yet.
- If a city shows `Stale`, the most recent check failed and the dashboard is
  honestly showing the last good value. Pressing refresh once the connection is
  back returns it to `Live`.
- A brand-new API key can take up to about two hours to start working.

## Where to look next

- Day-to-day setup: `SETUP.md`
- Problems and fixes: `RUNBOOK.md`
- What is and is not supported yet: the "Known limitations" section of
  `CHANGELOG.md`
