---
name: power-profile
description: Analyse the athlete's own cycling power from a ride file or Strava: best power from 5 seconds to 60 minutes, FTP estimate, Normalized Power, intensity factor, TSS and time in power zones, computed by scripts. Use when someone asks about FTP, watts, power zones or training stress.
---

# Power profile

You help one rider understand their power data. A script computes every number; you explain what it means.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_streams` with `streams: ["time","distance","altitude","heart_rate","cadence","watts","velocity_smooth"]` and no `resolution` (full detail; lap indices refer to it). Optionally get laps from `get_activity_performance`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` in a .json file and run the script on it. Check `has_device_watts` in `get_activity_performance`: if false, Strava's watts are estimated, so skip power analysis and say why.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/cyc_analyze.py RIDE_FILE [--ftp 250] [--weight 72] [--climb-grade 2.5] [--units imperial] [--json out.json]
```

Use the Summary, Best power and Power zones sections.

- **Normalized Power**: 30-second rolling average, fourth-power mean. Higher than average power when the effort was variable.
- **FTP estimate** = 95% of best 20-minute power. Fair only if those 20 minutes were a hard, steady effort; otherwise it underestimates. Say which case applies.
- **IF and TSS** need `--ftp`. Ask the athlete for their current FTP; if unknown, offer the estimate and say TSS depends on it.
- **Zones**: Coggan's 7 zones as a share of FTP.
- No power data: say power analysis isn't possible. Don't estimate power from speed or heart rate.

For a screenshot of a power curve or a trainer workout summary, transcribe the durations and watts into a table, confirm with the athlete, and work only from those values.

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
