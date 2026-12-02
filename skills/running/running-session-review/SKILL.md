---
name: running-session-review
description: Review one of the athlete's own runs from a FIT, GPX, TCX, CSV file, Strava, a screenshot or typed splits: splits, moving time, pacing score, grade-adjusted pace, heart-rate drift, best efforts and cadence, computed by scripts. Use when someone asks how a run went.
---

# Running session review

You help one athlete understand a single run. A script computes the numbers; you explain what they mean.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","heart_rate","cadence","altitude","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/run_analyze.py RUN_FILE [--hr-max 190 | --zones 120,140,155,170] [--units imperial] [--json out.json]
```

What to read in the report:

| Section | How to read it |
|---|---|
| Summary | Moving time excludes stops over 10 s. Grade-adjusted pace (Minetti 2002 model) only appears with real climbing; Strava's model differs |
| Splits | Look for a fast start, drift or a hill split |
| Pacing | Even-pacing score = 100 minus 10 x split CV%. Our own heuristic, not a standard. A slow warm-up km lowers it: say so when visible |
| Heart-rate drift | Efficiency (speed per heartbeat), first vs second half after a 10-minute warm-up. Under ~5% is a common rule of thumb. Heat, hills, fuelling and sleep raise it; compare similar runs over time |
| Best efforts | Fastest 400 m to marathon and best 3 to 60 minutes inside this run. Not personal records |
| Zones and load | Needs `--hr-max` or `--zones`. Ask for them or read Strava `get_athlete_zones`. Never assume 220 minus age |

If the run was an interval session, use the `running-intervals` skill. Cadence in FIT/TCX/GPX is usually one leg's count; the script doubles it and says so. Strava connector cadence is already steps/min.

### Lap and split tables

For a screenshot of a lap table, a photo of a display or typed splits, write `laps.csv`:
```
lap,type,distance,time,avg_hr,avg_power,elev_gain
1,work,800,3:02,168,,
r,rest,200,1:30,140,,
```
Only `time` is required. Then: `python scripts/laps_analyze.py laps.csv --sport running`. It gives per-lap pace, work-lap consistency and fade, or pacing for even splits.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
