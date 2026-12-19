# ClientBridge Setup Guide

This guide gets the TravelCo weather dashboard running on a clean machine. Follow
the steps in order. You do not need to know Python; every command is provided.

Estimated time: 10-15 minutes.

If something goes wrong, see [RUNBOOK.md](RUNBOOK.md).

---

## Before you start

You need:

- A computer with internet access.
- Python **3.10 or newer**. Check with:

  ```bash
  python --version
  ```

  If you see `3.10` or higher, you are ready. If the command is not found, try
  `python3 --version` or `py --version`. If none work, install Python from
  https://www.python.org/downloads/ and tick "Add Python to PATH" during install.
- A free OpenWeatherMap API key. You will create one in Step 4.

---

## Step 1 - Get the project onto your machine

If you already received the project folder, open it. Otherwise clone it:

```bash
git clone <repository-url>
```

Then **open a terminal inside the project folder** (the folder that contains
`app.py` and `config.json`). All remaining commands run from this folder.

- Windows: open the folder in File Explorer, right-click an empty area, and
  choose "Open in Terminal" (or "Open PowerShell window here").
- macOS: right-click the folder and choose "New Terminal at Folder".

To confirm you are in the right place, run:

```bash
dir        # Windows PowerShell
ls         # macOS / Linux
```

You should see `app.py`, `config.json`, `requirements.txt`, and `SETUP.md`.

---

## Step 2 - Create a virtual environment (recommended)

A virtual environment keeps this project's packages separate from the rest of
your computer. Create it once per machine.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script with an "execution policy" error, run
this once in the same window, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

When the environment is active, your prompt shows `(.venv)`. You must activate
it again each time you open a new terminal.

> Skipping this step is fine if you prefer to install packages globally, but the
> commands below stay the same.

---

## Step 3 - Install the dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

This installs `requests`, `python-dotenv`, and `streamlit`. It may take a minute.

---

## Step 4 - Get an OpenWeatherMap API key

1. Go to https://home.openweathermap.org/users/sign_up and create a free account.
2. Confirm your email.
3. Open https://home.openweathermap.org/api_keys and copy your default key.
4. Leave the key page open for now.

> A brand-new key can take from a few minutes up to about 2 hours to activate.
> Until it does, requests fail with HTTP 401 "Invalid API key". This is normal;
> wait and try again. See RUNBOOK.md if it stays broken.

---

## Step 5 - Create your `.env` file and add the key

The project reads the key from a file called `.env` in the project folder. `.env`
is intentionally excluded from git, so your key stays on your machine.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Now open `.env` in a text editor and replace the placeholder with your key:

```text
OPENWEATHER_API_KEY=paste_your_key_here
```

Save the file. It should be exactly one line, with no quotes and no spaces around
the `=`.

- Windows: `notepad .env`
- macOS: `open -e .env`

---

## Step 6 - Review `config.json`

`config.json` controls which cities the dashboard shows and how values are
displayed. The file already contains a working example:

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

To change what the dashboard shows, edit this file only. No code changes needed.

- `cities`: add or remove city names inside the list. Keep the quotes and commas.
- `units`: `metric` (Celsius), `imperial` (Fahrenheit), or `standard` (Kelvin).
- `dashboard_title` / `client_name`: text shown at the top.
- `refresh_interval`: stored in seconds (30-86400). **Note:** this value is
  validated but does not auto-refresh the page yet; see "Known limitations" in
  [CHANGELOG.md](CHANGELOG.md).

> After a config edit, the dashboard validates it on load. A typo such as an
> unknown key or a missing comma stops the page with a clear red
> "Configuration error" message. To avoid surprises, keep a copy of the original.

---

## Step 7 - Start the dashboard

```bash
python -m streamlit run app.py
```

You should see output ending with a local URL such as
`http://localhost:8501`. Streamlit also opens it in your browser automatically.

To stop the dashboard, return to the terminal and press `Ctrl+C`.

---

## Step 8 - Confirm it works

The page should show:

- The title from `config.json` and the client name.
- A "Last refreshed" timestamp.
- A table with one row per configured city, showing Temperature, Condition,
  Humidity, Wind speed, and a Status of `Live`.
- A **Refresh Data** button that fetches fresh values.
- Two tabs: **Dashboard** and **Diagnostics**.

If cities show red errors instead, or the page does not load, use
[RUNBOOK.md](RUNBOOK.md).

---

## Quick reference

| Task | Command |
| --- | --- |
| Activate environment (Windows) | `.\.venv\Scripts\Activate.ps1` |
| Activate environment (mac/Linux) | `source .venv/bin/activate` |
| Install dependencies | `python -m pip install -r requirements.txt` |
| Start dashboard | `python -m streamlit run app.py` |
| Run the command-line tool | `python main.py London` |
| Run tests | `python -m unittest discover -v` |
| Stop the dashboard | `Ctrl+C` in the terminal |

Next: read [RUNBOOK.md](RUNBOOK.md) for common problems and fixes, and
[CHANGELOG.md](CHANGELOG.md) for what the tool does and does not do yet.
