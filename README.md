# architecure_design_patterns_python

A small calorie app for the architecture and design-patterns labs. One Python file stores activities, workout logs, and a user profile in local JSON files, then asks a public macros service for daily diet targets.

## What you can achieve

The app calculates calories from an activity and how long you do it. A session of running, walking, or any other saved activity becomes a number of calories burned, and those sessions can be added up for the last day, week, or month.

That is enough for a few real uses:

- Check how many calories a workout burns before or after you do it.
- Keep a log of sessions, drop the last one if it was entered by mistake, and see whether the week has passed a 500 kcal exercise notice.
- Add a sport that is not in the starter list, with its own calories per hour.
- Save age, gender, weight, height, and a goal to lose, maintain, or gain weight.
- Turn that profile and the recent workouts into daily targets for calories, protein, carbohydrates, and fat.

Together, this is a small activity log that connects what you did with what you might eat.

## Current architecture

This diagram shows the current architecture after applying the Adapter and Facade design patterns. The GET /targets handler delegates the targets workflow to TargetsFacade, while MacrosAdapter handles communication with the external Macros API.

```mermaid

graph TB
    client[HTTP client]

    subgraph Handlers
        getAct[GET activities]
        postAct[POST activities]
        postLog[POST log]
        undo[POST undo]
        getNotes[GET notices]
        getCal[GET calories]
        postUser[POST user]
        stats[GET stats]
        targets[GET targets]
    end

    client --> Handlers

    subgraph Facade
        facade[TargetsFacade]
    end

    subgraph Adapter
        adapter[MacrosAdapter]
    end

    subgraph Models
        data[models/data.py]
        enums[models/enums.py]
        constants[models/const.py]
    end

    subgraph Factories
        factory[factories/records.py]
    end

    subgraph Builders
        builder[builders/calories_response.py]
    end

    Handlers --> factory
    factory --> data
    Handlers --> data
    data --> enums

    targets --> facade
    facade --> factory
    facade --> data
    facade --> constants
    facade --> adapter
    adapter --> factory
    adapter -->|HTTP request| macros[External Macros API]

    getCal --> builder
    builder --> data

    getAct -->|reads| a1[activities.json]
    postAct -->|writes| a2[activities.json]
    postLog -->|reads| a3[activities.json]
    postLog -->|writes| logs1[logs.json]
    postLog -->|writes| notes1[notices.json]
    undo -->|writes| logs2[logs.json]
    getNotes -->|reads| notes2[notices.json]
    getCal -->|reads| logs3[logs.json]
    getCal -->|reads| a4[activities.json]
    postUser -->|writes| user1[user.json]

    facade -->|reads| user2[user.json]
    facade -->|reads| logs4[logs.json]
    facade -->|reads| a5[activities.json]
    facade --> bands[LIFESTYLE_ACTIVITY]

    stats -->|reads| requests[REQUESTS]
    Handlers -->|updates| requests

    stats -->|reads| singleton[Requests Singleton]
    targets -->|reads| user2[user.json]
    targets -->|reads| logs4[logs.json]
    targets -->|reads| a5[activities.json]
    targets --> bands[LIFESTYLE_ACTIVITY]
    bands --> names[ACTIVITY_FOR_API]
    names -->|calls| macros[Macros API]
    Handlers -->|decorated with| decorator[request_log decorator]
    decorator -->|updates| singleton
```

## What it does

Ten activities in `data/activities.json` each have calories burned per 60 minutes. A logged session stores the activity name, the minutes, and the time in `data/logs.json`. Burned calories are `round(calories_per_60_min * minutes / 60)` and are calculated when needed, not stored on the log.

`data/user.json` holds one profile: age, gender, weight, height, and a goal of `lose`, `maintain`, or `gain`. Saving again replaces that profile.

`GET /targets` delegates the calculation to `TargetsFacade`. The Facade reads the saved user profile, calculates calories burned during the requested period, scales the total to a weekly value, and selects the appropriate lifestyle using `LIFESTYLE_ACTIVITY`. It then uses `MacrosAdapter` to request daily diet targets from the external macros service.

The Adapter translates the application's lifestyle value into the activity value expected by the external API, builds the request, and handles communication with the service. The Facade assembles the final response containing daily calories, protein, carbohydrates, and fat.

| Lifestyle in this app | Value sent to the calculator |
|---|---|
| not active | sedentary |
| little activity | lightly_active |
| moderate | moderately_active |
| active | very_active |
| very active | extra_active |

The sample sessions in `data/logs.json` are dated around 10 October 2026. A short workout week stays under every lifestyle minimum, so the diet call uses `not active`.

## Setup

Use Python 3.9 or newer. Run these commands from the project root. The JSON paths are relative to that directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

`requirements.txt` installs Flask, which runs the app, and Ruff, which checks and formats the Python files. The app listens on `http://127.0.0.1:5000`. On macOS, port 5000 is sometimes taken by AirPlay. If startup fails, change the port at the bottom of `app.py`.

In Cursor or VS Code, saving a Python file formats it and applies Ruff fixes. That behavior comes from `.vscode/settings.json`. Install the Ruff extension (`charliermarsh.ruff`) if the editor does not format on save. The rules are in `pyproject.toml`: line length 88, and the `E`, `F`, and `I` checks. `test_e2e.py` is allowed to import `app` after it changes directory.

From the activated virtual environment you can run the same checks by hand:

```bash
ruff check .
ruff format .
```

## Requests

On macOS and Linux, use the commands in each first block. On Windows, open PowerShell and use the second block. PowerShell names `curl` something else, so the Windows commands call `curl.exe`.

Save a profile.

macOS and Linux:

```bash
curl -X POST 'http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain'
```

Windows (PowerShell):

```powershell
curl.exe -X POST "http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain"
```

List activities.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/activities
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/activities
```

Add an activity.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/activities \
  -H 'Content-Type: application/json' \
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/activities `
  -H "Content-Type: application/json" `
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```

Log a session.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log \
  -H 'Content-Type: application/json' \
  -d '{"type": "running", "minutes": 30}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log `
  -H "Content-Type: application/json" `
  -d '{"type": "running", "minutes": 30}'
```

Read notices.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/notices
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/notices
```

Undo the last log.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log/undo
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log/undo
```

Calories burned in the last day, week, or month.

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=day"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=week"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=month"
```

Daily diet targets for the same periods. A profile must already be saved.

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=day"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=week"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=month"
```

Request counter.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/stats
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/stats
```

## Test

The end-to-end test calls every endpoint, including invalid input, calorie windows, notices, undo, and diet targets from the live macros service. It restores the sample JSON files afterward.

```bash
source .venv/bin/activate
python -m unittest test_e2e.py -v
```
