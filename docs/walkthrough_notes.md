# Setup Walkthrough Notes

This is a first-time-user walkthrough of the project's setup instructions,
performed by reading the README as someone who had never seen the code. The goal
was to find missing steps, unclear wording, and wrong assumptions in the
documentation, then fix them.

## How the walkthrough was done

Starting only from `README.md` on a clean Windows machine with Python 3.11
installed, each step was followed literally: copy the command, run it in the
folder that seemed right, then check whether the stated result happened.

## Gaps found and fixed

1. **Copying `.env.example` used a bash-only command.**
   - *What happened:* the README said `cp .env.example .env`. On Windows `cmd`
     this fails with "'cp' is not recognized"; the reader is left guessing.
   - *Fix:* `SETUP.md` gives `Copy-Item .env.example .env` for PowerShell and
     `cp` for macOS/Linux, and says how to open `.env` to paste the key.

2. **No virtual environment or dependency-check step.**
   - *What happened:* nothing explained how to isolate packages or what to do if
     `streamlit` is missing. A clean machine failed at `streamlit run` with
     `No module named streamlit`.
   - *Fix:* `SETUP.md` Steps 2-3 create and activate `.venv`, install from
     `requirements.txt`, and `RUNBOOK.md` Issue 5 covers the missing-module
     message.

3. **The activation error was not addressed.**
   - *What happened:* running `.\.venv\Scripts\Activate.ps1` on a default Windows
     PowerShell raised an execution-policy error.
   - *Fix:* added the one-time `Set-ExecutionPolicy -Scope Process` workaround to
     `SETUP.md` Step 2.

4. **"Where do I run this from?" was never stated.**
   - *What happened:* the reader ran `python -m streamlit run app.py` from a
     parent folder and got an unclear `file not found` error; it was not
     obvious that all commands run in the folder containing `app.py`.
   - *Fix:* `SETUP.md` Step 1 tells the reader to open a terminal in the project
     folder and how to confirm with `dir`/`ls`; `RUNBOOK.md` Issue 5 explains
     `Configuration file not found`.

5. **New API keys can be inactive for a while.**
   - *What happened:* a freshly created OpenWeatherMap key returned HTTP 401 and
     the reader assumed the setup was broken.
   - *Fix:* `SETUP.md` Step 4 and `RUNBOOK.md` Issue 6 explain that a new key can
     take minutes to ~2 hours to activate.

6. **`refresh_interval` looks like auto-refresh but is not.**
   - *What happened:* after setting a value and waiting, nothing updated. The
     README only had a one-line note far below the config block.
   - *Fix:* called this out directly in `SETUP.md` Step 6, `RUNBOOK.md` Issue 4,
     and the "Known limitations" section of `CHANGELOG.md`.

7. **No stop/rerun or restart instruction.**
   - *What happened:* after the first run the reader did not know how to stop
     the server or apply config edits.
   - *Fix:* `SETUP.md` gives `Ctrl+C`, the quick-reference table, and the reload
     steps in `RUNBOOK.md` Issue 3.

## Result

A reader who has never seen the project can now follow `SETUP.md` from a clean
machine without needing any command that is only "known from memory." Every
problem met along the way points to a matching entry in `RUNBOOK.md`, and the
limits of the current version are stated plainly in `CHANGELOG.md`.
