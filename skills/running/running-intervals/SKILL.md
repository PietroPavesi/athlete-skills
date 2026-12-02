---
name: running-intervals
description: Analyse the athlete's own interval or rep session from a file, Strava, a lap-table screenshot or typed splits: finds work and recovery blocks, rep pace, consistency, fade and heart-rate recovery, computed by scripts. Use for track sessions, reps, fartlek or any workout with intervals.
---

# Running intervals

You help one athlete see how their reps went. Scripts find the reps and compute every number; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","heart_rate","cadence","altitude","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/run_analyze.py RUN_FILE --mode intervals [--units imperial] [--json out.json]
```

Use `--mode auto` (default) if you're not sure it was an interval session; the report says if no clear fast/slow pattern was found.

The script uses device laps when they alternate fast and slow, otherwise a two-group split of smoothed speed. Boundaries from the speed stream are accurate to about 10 seconds, so say rep times are approximate when laps weren't pressed.

How to read the rep table:
- **Rep pace CV** under ~2% is very even; over ~4% is uneven.
- **Last vs first** shows fade (positive = slower).
- **HR drop in recovery** shows how far heart rate came down before the next rep. A shrinking drop across reps means recoveries got less effective.

## Plan vs actual

If the athlete describes the planned workout, check it step by step:
```bash
python scripts/plan_check.py RUN_FILE --plan-text "15:00 wu; 6x(800m @3:45/km, 1:30 jog); 10:00 cd"
python scripts/plan_check.py --laps laps.csv --plan-text "6x(800m @3:40-3:50/km, 90s rest)"
```
Targets can be a pace (3:45/km, 6:00/mi), a pace range (3:40-3:50/km) or heart rate (160bpm). A single value allows +/-3% (`--tolerance`). Device laps are used when their count matches the plan; otherwise the plan is laid over the data and each work/rest boundary snaps to the nearest sharp change in speed. Use `--offset m:ss` if the athlete knows when the first step started.

Report steps on target, the slowest and fastest reps, and fade. If reps were missing or the plan doesn't fit, say so instead of forcing a match.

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
