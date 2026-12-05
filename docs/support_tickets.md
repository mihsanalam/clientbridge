# ClientBridge support tickets and root-cause notes

These notes are written the way a support engineer would work a ticket: start
from the report, then confirm the cause using only `app.log`.

## Reading the log

`app.log` is JSON Lines: one object per line, each with these fields.

| Field | Meaning |
| --- | --- |
| `ts` | UTC timestamp, ISO 8601 |
| `level` | `INFO`, `WARNING`, or `ERROR` |
| `event` | `request`, `retry`, `request_failed`, `reachability`, `dashboard_refresh`, or `config_error` |
| `city` | Configured item being fetched |
| `endpoint` | `weather` or `forecast` |
| `attempt` | 1-based attempt number within one logical request |
| `duration_ms` | Time spent on that attempt |
| `status_code` | HTTP status, when there was a response |
| `outcome` | `success`, `rate_limited`, `outage`, `server_error`, `network_error`, `invalid_json`, `error` |
| `detail` | Human-readable error or retry delay |

Useful starting commands:

```bash
grep '"level": "ERROR"' app.log
grep request_failed app.log
grep '"city": "London"' app.log
```

---

## Ticket 1 - "Refreshes got slow and seemed to hang around 06:23."

**Reported symptom:** A client noticed the dashboard took several seconds to
refresh and thought a request had frozen.

**Log evidence:**

```json
{"ts":"2026-12-05T06:23:41.366+00:00","level":"WARNING","event":"request","city":"London","attempt":1,"duration_ms":0.0,"status_code":429,"outcome":"rate_limited"}
{"ts":"2026-12-05T06:23:41.367+00:00","level":"WARNING","event":"retry","city":"London","attempt":1,"outcome":"rate_limited","detail":"retry_in=0.57s"}
{"ts":"2026-12-05T06:23:41.940+00:00","level":"WARNING","event":"request","city":"London","attempt":2,"duration_ms":0.1,"status_code":429,"outcome":"rate_limited"}
{"ts":"2026-12-05T06:23:41.941+00:00","level":"WARNING","event":"retry","city":"London","attempt":2,"outcome":"rate_limited","detail":"retry_in=1.25s"}
{"ts":"2026-12-05T06:23:43.394+00:00","level":"INFO","event":"request","city":"London","attempt":3,"duration_ms":201.4,"status_code":200,"outcome":"success"}
```

**Root cause:** The upstream API returned HTTP 429 on attempts 1 and 2. The
client backed off (0.57s, then 1.25s) and the third attempt succeeded with HTTP
200. Nothing was stuck and no data was lost; the extra latency was the backoff.

**Action:** Working as designed. If 429s persist past the retry budget, raise the
API quota or slow the refresh cadence. Sustained rate limiting would appear as
`request_failed` with `outcome=rate_limited`.

---

## Ticket 2 - "London showed old data with a warning during the demo."

**Reported symptom:** London's row stayed on screen but was flagged with a
cached-data warning while the other cities looked current.

**Log evidence:**

```json
{"ts":"2026-12-05T06:23:43.395+00:00","level":"WARNING","event":"request","city":"London","attempt":1,"status_code":503,"outcome":"outage","detail":"Simulated outage for 'London'"}
{"ts":"2026-12-05T06:23:43.988+00:00","level":"WARNING","event":"request","city":"London","attempt":2,"status_code":503,"outcome":"outage"}
{"ts":"2026-12-05T06:23:45.095+00:00","level":"ERROR","event":"request_failed","city":"London","attempt":3,"status_code":503,"outcome":"outage"}
{"ts":"2026-12-05T06:23:45.277+00:00","level":"INFO","event":"request","city":"Dhaka","attempt":1,"duration_ms":182.2,"status_code":200,"outcome":"success"}
```

**Root cause:** London's calls failed with HTTP 503 for the whole outage window
(attempts 1-3), so the client raised after retries. Dhaka succeeded one moment
later, confirming the failure was scoped to a single city and not a global
outage. The dashboard kept London's last good row and showed it as stale with a
warning instead of crashing.

**Action:** Correct graceful degradation. For long outages, the stretch-goal
alert would fire once failures exceed the configured threshold.

---

## Ticket 3 - "After I edited the config, the dashboard would not load at all."

**Reported symptom:** The page stopped before showing any weather after a manual
config edit.

**Log evidence:**

```json
{"ts":"2026-12-05T06:23:45.281+00:00","level":"ERROR","logger":"clientbridge.app","event":"config_error","detail":"Unknown configuration key(s): client. Allowed keys are: cities, client_name, dashboard_title, item_type, refresh_interval, units"}
```

**Root cause:** The client added `"client"` (a typo for `client_name`) to the
config. Validation rejected the unknown key before any request was made; there
are no `request` records after that timestamp, which rules out an API failure.
The error message lists the allowed keys.

**Action:** Fix the key name and reload. This ticket also documents a fix: the
validator now rejects unknown keys and reports allowed keys, and duplicate city
detection is case-insensitive so `"London"` and `"london"` cannot both be loaded.
