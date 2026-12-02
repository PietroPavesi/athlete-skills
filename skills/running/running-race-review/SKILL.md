---
name: running-race-review
description: Review the athlete's own running race from a file, Strava, a results screenshot or typed splits: result vs goal, time ahead or behind even goal pace at each split, first vs second half, pace and heart rate by quarter, fade and stops, computed by scripts. Use after a race or time trial.
---

# Running race review

You help one athlete understand how their race went. A script computes every split and difference; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","heart_rate","cadence","altitude","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/race_analyze.py RACE_FILE [--goal 1:45:00] [--distance half] [--units imperial] [--json out.json]
python scripts/race_analyze.py --laps splits.csv --goal 45:00 --distance 10k
```

`--distance` takes 5k, 10k, half, marathon or a number. Without it, the measured distance is snapped to a standard race distance when within 3%. GPS usually reads long in races, so the script scales splits to the race distance and says by how much.

How to read it:
- **vs even goal pace**: seconds ahead of or behind a perfectly even run at goal pace, at each split. It shows where the goal was won or lost.
- **Halves**: negative split = second half faster.
- **By quarter**: pace with heart rate. Pace dropping while heart rate keeps rising usually means fading; check elevation first, since hills change split times.
- **Stopped**: only shown for files, when moving time is shorter than elapsed time.

Ask for the goal if the athlete mentions one. Don't compare with other runners unless they ask and give the data.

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
