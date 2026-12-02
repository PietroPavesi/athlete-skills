---
name: indoor-workout-check
description: Check the athlete's own structured or indoor workout against the plan from a ride file, Strava or a trainer-app screenshot: each step's target vs actual power or heart rate, time in range, steps on target and fade across efforts, computed by scripts. Use after a trainer session or any workout with set efforts.
---

# Indoor workout check

You help one rider see how a structured workout went against its plan. A script matches the steps and computes every number; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","altitude","heart_rate","cadence","watts","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it. Check `has_device_watts` in `get_activity_performance`: if false, Strava's watts are estimated, so skip power analysis and say why.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/plan_check.py RIDE_FILE --plan-text "10:00 @150W; 4x(5:00 @280W, 3:00 @140W); 5:00 @130W" [--ftp 250] [--tolerance 3]
python scripts/plan_check.py RIDE_FILE --plan plan.csv
python scripts/plan_check.py --laps laps.csv --plan-text "..."
```

Targets: watts (280W), a range (270-290W), % of FTP (90%, needs `--ftp`) or heart rate (150bpm). A single value allows +/-3% (`--tolerance`). Plan CSV columns: `step,type,duration,distance,target`.

How it matches: device laps when their count matches the plan; otherwise the plan is laid over the file from the best-fitting start and each hard/easy boundary snaps to the nearest sharp change in power. `--offset m:ss` sets the start by hand.

How to read it:
- **Result** per step: on target, over or under, with the difference in watts and %.
- **Time in range**: share of the step with 3-second power inside the target band. Low values with an on-target average mean surging.
- **Last work step vs first** and **consistency** show fade across the efforts.

For a trainer-app summary screenshot (targets and actuals per interval), transcribe it into `laps.csv` with `avg_power` per step, confirm with the athlete, and use `--laps`.

### Lap and split tables

For a screenshot of a lap table, a photo of a display or typed splits, write `laps.csv`:
```
lap,type,distance,time,avg_hr,avg_power,elev_gain
1,work,800,3:02,168,,
r,rest,200,1:30,140,,
```
Only `time` is required. Then: `python scripts/laps_analyze.py laps.csv --sport cycling`. It gives per-lap speed, power, W/kg and VAM, work-lap consistency and fade, or pacing for even splits.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
