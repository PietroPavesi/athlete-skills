---
name: running-threshold
description: Estimate the athlete's own threshold pace (critical speed) from hard efforts in their runs, files or Strava, computed by scripts, and explain what it means for training paces. Use when someone asks for their threshold, tempo or critical pace.
---

# Running threshold

You help one athlete estimate their current threshold pace from their own hard efforts. Scripts compute it; you explain how reliable it is.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","heart_rate","cadence","altitude","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

From one run with hard efforts (an interval session, a race, a time trial):
```bash
python scripts/run_analyze.py RUN_FILE
```
From several hard sessions or races (better):
```bash
python scripts/run_trend.py race.fit intervals1.fit intervals2.gpx
```

The estimate is critical speed from the best 3-minute and best 12-minute efforts (distance-time model). The script only prints it when the 3-minute effort is clearly faster than the 12-minute one; otherwise it says the data has no hard efforts.

How to explain it:
- It's an estimate of the pace you could hold for roughly 30 to 60 minutes when fresh. Only as good as how hard those efforts were: from training runs it usually underestimates.
- Give the estimate with the efforts it came from (dates and distances).
- If the athlete asks for training paces, derive them from the estimate in a short table and label them as starting points to adjust by feel, not prescriptions.
- Strava `get_athlete_best_efforts` can show their recorded bests; quote them as Strava's numbers.

### From race results

From two or more recent races or time trials of different length (best between about 2 and 30 minutes):
```bash
python scripts/athlete_calc.py cs --result 1600=5:40 --result 5k=19:50
python scripts/athlete_calc.py vdot --result 10k=42:30
```
`cs` fits the distance-time model and shows how well each result fits it. `vdot` uses the Daniels and Gilbert equations and gives the pace for a 60-minute race as a threshold reference. Results should be recent (last 2 to 3 months) and all-out.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
