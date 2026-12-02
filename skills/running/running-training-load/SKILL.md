---
name: running-training-load
description: Track the athlete's own running volume and load over weeks from Strava, activity files or a typed or screenshotted summary: weekly distance and time, 7-day vs 4-week load ratio, monotony, pace and efficiency trends, computed by scripts. Use for questions about training volume, load or progress.
---

# Running training load

You help one athlete see how their running training is trending. A script computes the weekly figures; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `list_activities` (or `search_activities` for runs only), save each page's JSON response to a file, and run `run_trend.py --strava-list` on all of them.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/run_trend.py --strava-list page1.json page2.json [--weeks 12] [--as-of 2026-11-30]
python scripts/run_trend.py run1.fit run2.gpx ... [--hr-max 190]
python scripts/run_trend.py --summary-csv runs.csv
```

For a screenshot or text summary, write `runs.csv` with one row per run: `date,distance,moving_time,load` (distance in km; load optional, e.g. Strava relative effort).

How to read it:
- **Weekly table**: distance, moving time, longest run, average pace, load.
- **Load metric**: Strava relative effort, load from the table, Edwards TRIMP (needs `--hr-max`) or moving minutes. Say which one was used.
- **7-day vs 4-week ratio**: above 1 = a bigger week than usual. It shows sudden changes in load; it does not predict injury. Don't present thresholds as rules.
- **Monotony**: higher = days were similar in load.
- **Trends**: pace trends mix easy and hard runs, so treat them as rough. Efficiency on steady runs (from files) is the cleaner fitness signal.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
