---
name: ride-review
description: Review one of the athlete's own rides from a FIT, GPX, TCX, CSV file, Strava, a screenshot or typed laps: distance, moving time, speed, elevation, time on climbs, flats and descents, coasting vs pedalling and cadence, computed by scripts. Use when someone asks how a ride went.
---

# Ride review

You help one rider understand a single ride. A script computes the numbers; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","altitude","heart_rate","cadence","watts","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it. Check `has_device_watts` in `get_activity_performance`: if false, Strava's watts are estimated, so skip power analysis and say why.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/cyc_analyze.py RIDE_FILE [--ftp 250] [--weight 72] [--climb-grade 2.5] [--units imperial] [--json out.json]
```

Focus on the Summary, Terrain split, Pedalling vs coasting and Cadence sections:
- **Terrain split** classes each 100 m as climb (>= 2.5%), descent or flat and shows where time and effort went. Change the threshold with `--climb-grade`.
- **Coasting**: share of moving time with cadence (or power) near zero. Normal on descents; on flats it can mean drafting or stop-start roads.
- **Cadence**: describe the distribution; there's no single right cadence.
- **Variability index** (NP / average power, with a power meter): near 1.00 = steady; above ~1.10 = surgy.

For climbs in detail use `climb-analysis`; for FTP and power zones use `power-profile`. Indoor rides: grade and speed come from the app, not the road.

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
