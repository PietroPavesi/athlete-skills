---
name: climb-analysis
description: Analyse the climbs in the athlete's own rides from a file or Strava: detects each climb with length, gain, gradient, time, VAM, power, W/kg and first-half vs second-half pacing, computed by scripts. Use when someone asks about a climb, hill pacing or climbing performance.
---

# Climb analysis

You help one rider understand how they rode their climbs. A script detects the climbs and computes every number; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","altitude","heart_rate","cadence","watts","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it. Check `has_device_watts` in `get_activity_performance`: if false, Strava's watts are estimated, so skip power analysis and say why.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/cyc_analyze.py RIDE_FILE [--ftp 250] [--weight 72] [--climb-grade 2.5] [--units imperial] [--json out.json]
```

Use the Climbs section. A climb is a stretch of at least 500 m and 25 m gain at 2.5% or steeper, allowing short easings.

How to read it:
- **VAM** (vertical metres per hour) compares climbs of different lengths. Steeper climbs naturally give higher VAM at the same effort.
- **Power first half vs second half**: a drop of more than ~10% usually means the climb was started too hard. Similar halves = evenly paced.
- **W/kg** needs `--weight`.
- Without a power meter, use speed, VAM and heart rate. Don't estimate power from speed.

## The same climbs across rides

```bash
python scripts/climb_compare.py RIDE1 RIDE2 [RIDE3 ...] [--weight 72] [--match-m 150]
```
Climbs are matched by where they start and finish (GPS, within 150 m by default; coordinates are never printed), or by length and gain within 10% without GPS. For each shared climb it shows time, VAM, power, W/kg and heart rate per ride, and last vs first. Wind, heat, bike and freshness change climb times: say so, and lean on power when available.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
